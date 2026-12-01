"""
ReconX Stage 37 — Deterministic Relationship Matcher, Relative Resolver,
API Group Aggregator, Parameter Flow Builder & Unmatched/Orphan Auditor.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin, urlsplit

from reconx.core.api_intelligence.models import ApiEndpoint, ApiEndpointGroup
from reconx.core.api_parameters.models import ParameterRecord
from reconx.core.api_schema.models import NormalizedOperation
from reconx.core.app_communication.models import (
    AmbiguousHandlingPolicy,
    AppCommConfig,
    ApplicationApiGroupAssociation,
    ApplicationCommunicationRelationship,
    ApplicationIdentity,
    CommunicationDirection,
    DuplicateRelationshipPolicy,
    DynamicReferenceClassification,
    EndpointMatchingPolicy,
    EvidenceState,
    FrontendApiCallSiteRecord,
    FrontendApiClientRecord,
    FrontendAssetIdentity,
    FrontendParameterFlowRecord,
    PageIdentity,
    PossibleExplanation,
    ProtocolType,
    RelationshipClassification,
    RelationshipState,
    ServiceCategory,
    UnmatchedKind,
    UnmatchedOrOrphanRecord,
)
from reconx.core.app_communication.security import (
    classify_third_party_hint,
    normalize_host_idn,
    parse_origin_parts,
    redact_url_query_values,
)
from reconx.core.http.models import HttpResponseObservation


_PATH_PARAM_SEG_RE = re.compile(r"^(\{[^}]+\}|:[A-Za-z0-9_\-]+|<[^>]+>|\$\{[^}]+\})$")


def _clean_path(raw: Optional[str]) -> str:
    p = (raw or "/").split("?")[0].split("#")[0].strip()
    if "://" in p:
        p = urlsplit(p).path or "/"
    if not p.startswith("/"):
        p = "/" + p
    while "//" in p:
        p = p.replace("//", "/")
    if len(p) > 1 and p.endswith("/"):
        p = p.rstrip("/")
    return p


def _path_template_matches(concrete: str, template: str) -> bool:
    c_segs = [s for s in _clean_path(concrete).split("/") if s]
    t_segs = [s for s in _clean_path(template).split("/") if s]
    if len(c_segs) != len(t_segs):
        return False
    for cs, ts in zip(c_segs, t_segs):
        if cs == ts or _PATH_PARAM_SEG_RE.match(ts) or _PATH_PARAM_SEG_RE.match(cs):
            continue
        return False
    return True


def _infer_protocol(url_or_ref: str, library: str = "") -> ProtocolType:
    low = (url_or_ref or "").lower()
    if low.startswith("wss://"):
        return ProtocolType.SECURE_WEBSOCKET
    if low.startswith("ws://"):
        return ProtocolType.WEBSOCKET
    if library == "websocket":
        return ProtocolType.SECURE_WEBSOCKET
    if library == "eventsource":
        return ProtocolType.SERVER_SENT_EVENTS
    if library == "graphql" or "graphql" in low:
        return ProtocolType.GRAPHQL_OVER_HTTP
    if low.startswith("http://"):
        return ProtocolType.HTTP
    if low.startswith("https://") or low.startswith("/"):
        return ProtocolType.HTTPS
    return ProtocolType.UNKNOWN


def _infer_direction(protocol: ProtocolType, service_cat: ServiceCategory, is_third: bool) -> CommunicationDirection:
    if protocol in (ProtocolType.WEBSOCKET, ProtocolType.SECURE_WEBSOCKET):
        return CommunicationDirection.FRONTEND_TO_WEBSOCKET
    if protocol == ProtocolType.SERVER_SENT_EVENTS:
        return CommunicationDirection.FRONTEND_TO_EVENTSOURCE
    if protocol == ProtocolType.GRAPHQL_OVER_HTTP:
        return CommunicationDirection.FRONTEND_TO_GRAPHQL
    if is_third:
        return CommunicationDirection.FRONTEND_TO_THIRD_PARTY
    if service_cat == ServiceCategory.INTERNAL_SERVICE:
        return CommunicationDirection.FRONTEND_TO_INTERNAL_SERVICE
    if protocol in (ProtocolType.HTTP, ProtocolType.HTTPS):
        return CommunicationDirection.FRONTEND_TO_HTTP_API
    return CommunicationDirection.UNKNOWN


class CommunicationRelationshipMatcher:
    """Matches frontend clients & call sites to backend endpoints, specs, HTTP obs & params."""

    def match_all(
        self,
        *,
        session_id: str,
        config: AppCommConfig,
        applications: List[ApplicationIdentity],
        pages: List[PageIdentity],
        assets: List[FrontendAssetIdentity],
        clients: List[FrontendApiClientRecord],
        call_sites: List[FrontendApiCallSiteRecord],
        endpoints: List[ApiEndpoint],
        api_groups: List[ApiEndpointGroup],
        spec_operations: List[Tuple[str, NormalizedOperation, str]],
        parameters: List[ParameterRecord],
        http_observations: List[HttpResponseObservation],
    ) -> Dict[str, Any]:
        app_by_id = {a.app_id: a for a in applications}
        asset_by_id = {a.asset_id: a for a in assets}
        client_by_id = {c.client_id: c for c in clients}

        # Index client base URLs per asset and per app for relative resolution
        base_urls_by_asset: Dict[str, List[str]] = {}
        base_urls_by_app: Dict[str, List[str]] = {}
        for c in clients:
            if c.configured_base_url:
                base_urls_by_asset.setdefault(c.asset_id, [])
                if c.configured_base_url not in base_urls_by_asset[c.asset_id]:
                    base_urls_by_asset[c.asset_id].append(c.configured_base_url)
                base_urls_by_app.setdefault(c.app_id, [])
                if c.configured_base_url not in base_urls_by_app[c.app_id]:
                    base_urls_by_app[c.app_id].append(c.configured_base_url)

        # Page association index (asset_id -> first/primary page_id)
        page_by_asset: Dict[str, Optional[str]] = {
            a.asset_id: (a.page_ids[0] if a.page_ids else None)
            for a in assets
        }

        # API group name lookup by endpoint_id
        group_name_by_ep_id: Dict[str, str] = {}
        for g in api_groups:
            lbl = g.resource_noun or g.base_url
            for eid in g.endpoint_ids:
                group_name_by_ep_id[eid] = lbl

        # Pre-index HTTP observations cleanly (never replaying!)
        http_obs_index: Dict[Tuple[str, str], List[HttpResponseObservation]] = {}
        for obs in http_observations:
            _, oh, _, opath = parse_origin_parts(obs.final_url or obs.requested_url)
            http_obs_index.setdefault((oh, _clean_path(opath)), []).append(obs)

        relationships: List[ApplicationCommunicationRelationship] = []
        matched_endpoint_ids: Set[str] = set()
        matched_spec_ops: Set[str] = set()
        assets_with_refs: Set[str] = set()
        dedup_seen: Dict[Tuple[str, ...], ApplicationCommunicationRelationship] = {}

        # Pre-index endpoints ONCE (eliminates O(N*M) host/IDN parsing & full linear scans)
        ep_pre = []
        ep_by_path: Dict[str, List[tuple]] = {}
        tmpl_by_sig: Dict[Tuple[int, str, str], List[tuple]] = {}
        spec_by_path: Dict[str, List[Tuple[str, NormalizedOperation, str]]] = {}
        spec_tmpl_by_len: Dict[int, List[Tuple[str, NormalizedOperation, str]]] = {}

        for ep in endpoints:
            ep_orig, ep_host, ep_port, _ep_path = parse_origin_parts(ep.canonical_url or ep.base_url, ep.host or "")
            ep_host = normalize_host_idn(ep.host or ep_host)
            ep_clean = _clean_path(ep.canonical_path)
            ep_segs = [s for s in ep_clean.split("/") if s]
            entry = (ep, ep_orig, ep_host, ep_port, ep_clean, ep_segs)
            ep_pre.append(entry)
            ep_by_path.setdefault(ep_clean, []).append(entry)
            if any(_PATH_PARAM_SEG_RE.match(s) for s in ep_segs):
                p0 = "*" if (len(ep_segs) < 1 or _PATH_PARAM_SEG_RE.match(ep_segs[0])) else ep_segs[0]
                p1 = "*" if (len(ep_segs) < 2 or _PATH_PARAM_SEG_RE.match(ep_segs[1])) else ep_segs[1]
                tmpl_by_sig.setdefault((len(ep_segs), p0, p1), []).append(entry)

        for sid, sop, srv in spec_operations:
            sp_clean = _clean_path(sop.normalized_path)
            spec_by_path.setdefault(sp_clean, []).append((sid, sop, srv))
            sp_segs = [s for s in sp_clean.split("/") if s]
            if any(_PATH_PARAM_SEG_RE.match(s) for s in sp_segs):
                spec_tmpl_by_len.setdefault(len(sp_segs), []).append((sid, sop, srv))

        for cs in call_sites:
            assets_with_refs.add(cs.asset_id)
            app = app_by_id.get(cs.app_id)
            if not app:
                continue
            asset = asset_by_id.get(cs.asset_id)
            linked_client = client_by_id.get(cs.client_id) if cs.client_id else None
            page_id = page_by_asset.get(cs.asset_id)

            raw_ref = (cs.referenced_endpoint or "/").strip()
            candidates: List[Tuple[str, str, str, Optional[int], str]] = []

            if "://" in raw_ref:
                orig, ch, cport, cpath = parse_origin_parts(raw_ref, app.host)
                candidates.append((raw_ref, orig, ch, cport, cpath))
                res_rule = "absolute_reference"
            elif config.enable_relative_url_resolution is not False:
                res_bases: List[Tuple[str, str]] = []
                if linked_client and linked_client.configured_base_url and config.enable_base_url_resolution is not False:
                    res_bases.append((linked_client.configured_base_url, "linked_client_base_url"))
                elif cs.asset_id in base_urls_by_asset and config.enable_base_url_resolution is not False:
                    for b in base_urls_by_asset[cs.asset_id]:
                        res_bases.append((b, "asset_client_base_url"))
                else:
                    res_bases.append((app.origin or app.base_url, "application_origin"))

                for b_url, rmode in res_bases:
                    full_u = urljoin(b_url.rstrip("/") + "/", raw_ref.lstrip("/")) if b_url else raw_ref
                    orig, ch, cport, cpath = parse_origin_parts(full_u, app.host)
                    candidates.append((full_u, orig, ch, cport, cpath))
                res_rule = res_bases[0][1] if len(res_bases) == 1 else "ambiguous_base_urls"
            else:
                candidates.append((raw_ref, app.origin, app.host, app.port, _clean_path(raw_ref)))
                res_rule = "relative_unresolved"

            is_ambig_base = len(candidates) > 1
            for cand_url, cand_orig, cand_host, cand_port, cand_path in candidates[:10]:
                clean_p = _clean_path(cand_path)
                c_segs = [s for s in clean_p.split("/") if s]
                is_third, svc_cat_str = (
                    classify_third_party_hint(cand_host, app.host, cand_url)
                    if config.enable_third_party_classification is not False
                    else (False, "application_backend")
                )
                svc_cat = ServiceCategory(svc_cat_str) if svc_cat_str in ServiceCategory._value2member_map_ else ServiceCategory.UNKNOWN
                proto = _infer_protocol(cand_url, cs.library)
                direction = _infer_direction(proto, svc_cat, is_third)

                # Indexed lookup across exact & parameterized Stage 34 backend endpoints
                ep_matches: List[Tuple[ApiEndpoint, RelationshipClassification, float, List[str], List[str]]] = []
                search_pool: List[tuple] = list(ep_by_path.get(clean_p, []))
                if config.enable_path_template_matching is not False:
                    nseg = len(c_segs)
                    c0 = c_segs[0] if nseg >= 1 else ""
                    c1 = c_segs[1] if nseg >= 2 else ""
                    for k0 in ((c0, "*") if c0 else ("*",)):
                        for k1 in ((c1, "*") if c1 else ("*",)):
                            search_pool.extend(tmpl_by_sig.get((nseg, k0, k1), []))
                if config.endpoint_matching_policy == EndpointMatchingPolicy.FLEXIBLE_SUFFIX and not search_pool:
                    search_pool = ep_pre

                seen_cand_ep_ids: Set[str] = set()
                for ep, _ep_orig, ep_host, ep_port, ep_clean, _ep_segs in search_pool:
                    if ep.endpoint_id in seen_cand_ep_ids:
                        continue
                    seen_cand_ep_ids.add(ep.endpoint_id)
                    if not ep_host:
                        ep_host = normalize_host_idn(app.host)
                    host_ok = (ep_host == cand_host) if config.enable_host_matching is not False else True
                    origin_ok = True
                    if config.enable_origin_matching is not False:
                        origin_ok = host_ok and (cand_port == ep_port)

                    exact_p = ep_clean == clean_p
                    tmpl_p = False if exact_p else (
                        config.enable_path_template_matching is not False and _path_template_matches(clean_p, ep_clean)
                    )
                    if not (exact_p or tmpl_p):
                        if config.endpoint_matching_policy == EndpointMatchingPolicy.FLEXIBLE_SUFFIX and clean_p.endswith(ep_clean):
                            tmpl_p = True
                        else:
                            continue

                    if not origin_ok and config.endpoint_matching_policy == EndpointMatchingPolicy.STRICT_ORIGIN_METHOD_PATH:
                        continue

                    rules = [res_rule]
                    conflicts = []
                    ep_method = (ep.http_method or "GET").upper()
                    cs_method = (cs.http_method or "").upper()
                    method_match = (not cs_method) or (cs_method == ep_method) or (ep_method in [m.upper() for m in ep.methods_declared])
                    if not method_match:
                        conflicts.append(f"Method mismatch: JS calls {cs_method} vs endpoint {ep_method}")
                        if config.endpoint_matching_policy == EndpointMatchingPolicy.STRICT_ORIGIN_METHOD_PATH and config.enable_method_matching is not False:
                            continue

                    if exact_p and origin_ok and method_match:
                        cls = (
                            RelationshipClassification.EXACT_BASE_URL_RESOLUTION
                            if "base_url" in res_rule
                            else RelationshipClassification.EXACT_STATIC_REFERENCE
                        )
                        conf = 0.96 if res_rule != "ambiguous_base_urls" else 0.72
                        rules.append("exact_endpoint_match")
                    elif tmpl_p and origin_ok:
                        cls = RelationshipClassification.STRONG_NORMALIZED_MATCH
                        conf = 0.88 if method_match else 0.72
                        rules.append("path_template_match")
                    elif exact_p and not host_ok:
                        cls = RelationshipClassification.PARTIAL_PATH_MATCH
                        conf = 0.55
                        conflicts.append(f"Host mismatch: resolved '{cand_host}' vs endpoint '{ep_host}'")
                    else:
                        cls = RelationshipClassification.STRONG_NORMALIZED_MATCH
                        conf = 0.82 if method_match else 0.68
                        rules.append("normalized_match")

                    if is_ambig_base or (cs.resolution_classification != DynamicReferenceClassification.FULLY_RESOLVED_STATIC):
                        if cs.resolution_classification != DynamicReferenceClassification.FULLY_RESOLVED_STATIC:
                            rules.append(f"dynamic:{cs.resolution_classification.value}")
                            conf = min(conf, 0.68)
                        if is_ambig_base:
                            cls = RelationshipClassification.AMBIGUOUS_RELATIONSHIP
                            conflicts.append("Multiple candidate base URLs apply")

                    ep_matches.append((ep, cls, conf, rules, conflicts))

                # If multiple competing endpoints matched cleanly and ambiguous preservation is ON
                ambiguous_multi = len(ep_matches) > 1 and config.ambiguous_match_handling == AmbiguousHandlingPolicy.PRESERVE_SEPARATE_AMBIGUOUS

                # Correlate Stage 35 spec operation via pre-indexed map
                spec_op_id: Optional[str] = None
                if config.enable_spec_correlation is not False:
                    spec_pool = spec_by_path.get(clean_p) or spec_tmpl_by_len.get(len(c_segs), [])
                    for _sid, sop, _srv in spec_pool:
                        if _clean_path(sop.normalized_path) == clean_p or _path_template_matches(clean_p, sop.normalized_path):
                            spec_op_id = sop.operation_id or f"{sop.http_method}:{sop.normalized_path}"
                            matched_spec_ops.add(spec_op_id)
                            break

                # Check Stage 24 HTTP observation corroboration (never overwrites static provenance!)
                obs_list = http_obs_index.get((cand_host, clean_p), [])
                supporting = [f"Static {cs.library} call at {cs.source_location}:{cs.source_line or 0}"]
                if obs_list:
                    supporting.append(f"Corroborated by {len(obs_list)} Stage 24 HTTP observation(s)")
                if spec_op_id:
                    supporting.append(f"Documented in Stage 35 spec operation '{spec_op_id}'")

                if ep_matches:
                    emit_list = ep_matches if ambiguous_multi or config.duplicate_relationship_handling == DuplicateRelationshipPolicy.KEEP_ALL_OCCURRENCES else [max(ep_matches, key=lambda x: x[2])]
                    for ep, cls, conf, rules, conflicts in emit_list:
                        matched_endpoint_ids.add(ep.endpoint_id)
                        if ambiguous_multi:
                            cls = RelationshipClassification.AMBIGUOUS_RELATIONSHIP
                            conflicts = conflicts + [f"{len(ep_matches)} candidate endpoints matched"]
                        if cs.resolution_classification != DynamicReferenceClassification.FULLY_RESOLVED_STATIC and not ambiguous_multi:
                            cls = RelationshipClassification.DYNAMIC_REFERENCE
                        elif spec_op_id and cls == RelationshipClassification.STRONG_NORMALIZED_MATCH:
                            cls = RelationshipClassification.SPECIFICATION_CORRELATED_MATCH

                        rel = ApplicationCommunicationRelationship(
                            session_id=session_id,
                            app_id=app.app_id,
                            page_id=page_id,
                            asset_id=cs.asset_id,
                            client_id=cs.client_id,
                            call_site_id=cs.call_site_id,
                            endpoint_id=ep.endpoint_id,
                            endpoint_url=redact_url_query_values(cand_url),
                            endpoint_host=cand_host,
                            endpoint_path=ep.canonical_path,
                            http_method=(cs.http_method or ep.http_method or "GET").upper(),
                            api_group=group_name_by_ep_id.get(ep.endpoint_id) or (ep.resource_noun if hasattr(ep, "resource_noun") else None),
                            spec_operation_id=spec_op_id,
                            classification=cls,
                            protocol=proto,
                            direction=direction,
                            service_category=svc_cat,
                            evidence_state=cs.evidence_state,
                            relationship_state=RelationshipState.AMBIGUOUS if cls == RelationshipClassification.AMBIGUOUS_RELATIONSHIP else RelationshipState.ACTIVE,
                            is_third_party=is_third,
                            confidence=round(min(0.99, conf + (0.02 if obs_list else 0.0)), 3),
                            rules_applied=rules,
                            supporting_evidence=supporting,
                            conflicting_evidence=conflicts,
                        )
                        self._add_rel_dedup(rel, relationships, dedup_seen, config)
                else:
                    # Unmatched or spec/HTTP/dynamic/third-party reference without Stage 34 endpoint match
                    if spec_op_id:
                        cls = RelationshipClassification.SPECIFICATION_CORRELATED_MATCH
                        ev_st = EvidenceState.SPEC_RELATIONSHIP_DOCUMENTED
                        r_st = RelationshipState.ACTIVE
                        conf = 0.85
                    elif obs_list:
                        cls = RelationshipClassification.HTTP_OBSERVED_MATCH
                        ev_st = EvidenceState.HTTP_COMMUNICATION_OBSERVED
                        r_st = RelationshipState.ACTIVE
                        conf = 0.88
                    elif cs.resolution_classification != DynamicReferenceClassification.FULLY_RESOLVED_STATIC:
                        cls = RelationshipClassification.DYNAMIC_REFERENCE
                        ev_st = cs.evidence_state
                        r_st = RelationshipState.INFERRED
                        conf = 0.45
                    else:
                        cls = RelationshipClassification.UNMATCHED_REFERENCE
                        ev_st = cs.evidence_state
                        r_st = RelationshipState.UNMATCHED
                        conf = cs.confidence

                    rel = ApplicationCommunicationRelationship(
                        session_id=session_id,
                        app_id=app.app_id,
                        page_id=page_id,
                        asset_id=cs.asset_id,
                        client_id=cs.client_id,
                        call_site_id=cs.call_site_id,
                        endpoint_id=None,
                        endpoint_url=redact_url_query_values(cand_url),
                        endpoint_host=cand_host,
                        endpoint_path=clean_p,
                        http_method=(cs.http_method or "GET").upper(),
                        api_group=None,
                        spec_operation_id=spec_op_id,
                        classification=cls,
                        protocol=proto,
                        direction=direction,
                        service_category=svc_cat,
                        evidence_state=ev_st,
                        relationship_state=r_st,
                        is_third_party=is_third,
                        confidence=round(conf, 3),
                        rules_applied=[res_rule],
                        supporting_evidence=supporting,
                    )
                    self._add_rel_dedup(rel, relationships, dedup_seen, config)

        # Standalone observed Stage 24 HTTP API observations not seen in JS
        for obs in http_observations:
            orig, oh, _, opath = parse_origin_parts(obs.final_url or obs.requested_url)
            cp = _clean_path(opath)
            m_up = obs.method.value if hasattr(obs.method, "value") else str(obs.method)
            already = any(r.endpoint_host == oh and _clean_path(r.endpoint_path) == cp and r.http_method == m_up for r in relationships)
            if not already:
                target_app = applications[0] if applications else None
                if not target_app:
                    continue
                is_third, svc_str = classify_third_party_hint(oh, target_app.host, obs.final_url or "")
                svc_cat = ServiceCategory(svc_str) if svc_str in ServiceCategory._value2member_map_ else ServiceCategory.UNKNOWN
                rel = ApplicationCommunicationRelationship(
                    session_id=session_id,
                    app_id=target_app.app_id,
                    endpoint_url=redact_url_query_values(obs.final_url or obs.requested_url),
                    endpoint_host=oh,
                    endpoint_path=cp,
                    http_method=m_up,
                    classification=RelationshipClassification.HTTP_OBSERVED_MATCH,
                    protocol=ProtocolType.HTTPS if (obs.final_url or "").startswith("https://") else ProtocolType.HTTP,
                    direction=_infer_direction(ProtocolType.HTTPS, svc_cat, is_third),
                    service_category=svc_cat,
                    evidence_state=EvidenceState.HTTP_COMMUNICATION_OBSERVED,
                    relationship_state=RelationshipState.ACTIVE,
                    is_third_party=is_third,
                    confidence=0.92,
                    rules_applied=["direct_stage24_http_observation"],
                    supporting_evidence=[f"Observed HTTP {obs.status_code} response on {cp}"],
                )
                relationships.append(rel)

        # Cap per-app relationships cleanly if needed
        if len(relationships) > config.max_relationships_per_app:
            relationships = relationships[: config.max_relationships_per_app]

        # Build API Group Associations (Section 7)
        group_assocs: List[ApplicationApiGroupAssociation] = []
        if config.enable_application_grouping is not False:
            grp_buckets: Dict[Tuple[str, str, str], List[ApplicationCommunicationRelationship]] = {}
            for r in relationships:
                gname = r.api_group or (r.service_category.value if r.is_third_party else r.endpoint_host)
                grp_buckets.setdefault((r.app_id, gname, r.endpoint_host), []).append(r)
            for (aid, gname, bhost), items in sorted(grp_buckets.items()):
                ep_set = {f"{x.http_method} {x.endpoint_path}" for x in items}
                group_assocs.append(
                    ApplicationApiGroupAssociation(
                        session_id=session_id,
                        app_id=aid,
                        api_group_name=gname,
                        backend_host=bhost,
                        base_url=f"https://{bhost}",
                        service_category=items[0].service_category,
                        protocol=items[0].protocol,
                        is_third_party=items[0].is_third_party,
                        endpoint_count=len(ep_set),
                        relationship_count=len(items),
                        evidence_state=items[0].evidence_state,
                        confidence=round(sum(x.confidence for x in items) / max(1, len(items)), 3),
                    )
                )

        # Build Frontend Parameter Flows (Section 10) connecting Call Site -> Stage 36 ParameterRecord
        param_flows: List[FrontendParameterFlowRecord] = []
        params_by_path: Dict[str, List[ParameterRecord]] = {}
        for pr in parameters:
            params_by_path.setdefault(_clean_path(pr.endpoint_path), []).append(pr)

        cs_by_id = {c.call_site_id: c for c in call_sites}
        for rel in relationships:
            cp = _clean_path(rel.endpoint_path)
            matched_ps = params_by_path.get(cp, [])
            seen_pnames: Set[str] = set()
            for pr in matched_ps[:50]:
                seen_pnames.add(pr.normalized_name)
                param_flows.append(
                    FrontendParameterFlowRecord(
                        session_id=session_id,
                        relationship_id=rel.relationship_id,
                        app_id=rel.app_id,
                        asset_id=rel.asset_id,
                        call_site_id=rel.call_site_id,
                        endpoint_path=rel.endpoint_path,
                        param_key_id=pr.param_key_id,
                        param_name=pr.original_name,
                        location=pr.location.value,
                        structural_path=pr.structural_path,
                        declared_type=pr.declared_type,
                        requiredness=pr.requiredness.value,
                        sensitivity_label=pr.sensitivity_label.value,
                        source_evidence=pr.primary_evidence.value,
                        confidence=pr.confidence,
                        is_redacted=True,
                    )
                )
            cs_obj = cs_by_id.get(rel.call_site_id or "")
            if cs_obj:
                for pname in cs_obj.parameter_names:
                    if pname.lower() not in seen_pnames:
                        seen_pnames.add(pname.lower())
                        param_flows.append(
                            FrontendParameterFlowRecord(
                                session_id=session_id,
                                relationship_id=rel.relationship_id,
                                app_id=rel.app_id,
                                asset_id=rel.asset_id,
                                call_site_id=rel.call_site_id,
                                endpoint_path=rel.endpoint_path,
                                param_name=pname,
                                location="QUERY",
                                structural_path=pname,
                                requiredness="unknown",
                                sensitivity_label="no_sensitivity_signal",
                                source_evidence=rel.evidence_state.value,
                                confidence=rel.confidence,
                                is_redacted=True,
                            )
                        )

        # Build Unmatched Frontend Refs & Orphaned Backend Endpoints (Section 12)
        unmatched_orphans: List[UnmatchedOrOrphanRecord] = []
        for rel in relationships:
            if rel.classification in (RelationshipClassification.UNMATCHED_REFERENCE, RelationshipClassification.DYNAMIC_REFERENCE):
                expl = (
                    PossibleExplanation.DYNAMIC_REFERENCE_UNRESOLVED
                    if rel.classification == RelationshipClassification.DYNAMIC_REFERENCE
                    else (
                        PossibleExplanation.EXTERNAL_INTEGRATION
                        if rel.is_third_party
                        else PossibleExplanation.NOT_DISCOVERED
                    )
                )
                unmatched_orphans.append(
                    UnmatchedOrOrphanRecord(
                        session_id=session_id,
                        kind=UnmatchedKind.UNMATCHED_FRONTEND_REF,
                        app_id=rel.app_id,
                        asset_id=rel.asset_id,
                        subject=f"{rel.http_method} {rel.endpoint_url}",
                        http_method=rel.http_method,
                        possible_explanation=expl,
                        evidence_state=rel.evidence_state,
                    )
                )

        for ep in endpoints:
            if ep.endpoint_id not in matched_endpoint_ids:
                unmatched_orphans.append(
                    UnmatchedOrOrphanRecord(
                        session_id=session_id,
                        kind=UnmatchedKind.ORPHANED_BACKEND_ENDPOINT,
                        endpoint_id=ep.endpoint_id,
                        subject=f"{ep.http_method} {ep.canonical_url or ep.canonical_path}",
                        http_method=ep.http_method,
                        possible_explanation=PossibleExplanation.NOT_REFERENCED_IN_FRONTEND,
                        evidence_state=EvidenceState.INFERRED_RELATIONSHIP,
                    )
                )

        for _sid, sop, _srv in spec_operations:
            op_key = sop.operation_id or f"{sop.http_method}:{sop.normalized_path}"
            if op_key not in matched_spec_ops:
                unmatched_orphans.append(
                    UnmatchedOrOrphanRecord(
                        session_id=session_id,
                        kind=UnmatchedKind.UNREFERENCED_SPEC_OPERATION,
                        subject=f"{sop.http_method} {sop.normalized_path} ({op_key})",
                        http_method=sop.http_method,
                        possible_explanation=PossibleExplanation.BACKEND_ONLY_ENDPOINT,
                        evidence_state=EvidenceState.SPEC_RELATIONSHIP_DOCUMENTED,
                    )
                )

        for a in assets:
            if a.asset_id not in assets_with_refs:
                unmatched_orphans.append(
                    UnmatchedOrOrphanRecord(
                        session_id=session_id,
                        kind=UnmatchedKind.ASSET_WITHOUT_API_REFS,
                        app_id=a.app_id,
                        asset_id=a.asset_id,
                        subject=a.normalized_url,
                        possible_explanation=PossibleExplanation.NOT_DISCOVERED,
                        evidence_state=EvidenceState.UNVERIFIED_RELATIONSHIP,
                    )
                )

        return {
            "relationships": relationships,
            "group_associations": group_assocs,
            "parameter_flows": param_flows,
            "unmatched_orphans": unmatched_orphans,
        }

    @staticmethod
    def _add_rel_dedup(
        rel: ApplicationCommunicationRelationship,
        out: List[ApplicationCommunicationRelationship],
        dedup_seen: Dict[Tuple[str, ...], ApplicationCommunicationRelationship],
        config: AppCommConfig,
    ) -> None:
        if config.duplicate_relationship_handling == DuplicateRelationshipPolicy.KEEP_ALL_OCCURRENCES:
            out.append(rel)
            return
        rel_orig, _, _, _ = parse_origin_parts(rel.endpoint_url, rel.endpoint_host)
        dkey = (
            rel.app_id,
            rel.asset_id or "",
            rel_orig or rel.endpoint_host,
            rel.endpoint_id or "",
            _clean_path(rel.endpoint_path),
            rel.http_method,
            rel.classification.value,
        )
        if dkey not in dedup_seen:
            dedup_seen[dkey] = rel
            out.append(rel)
        else:
            existing = dedup_seen[dkey]
            for s_ev in rel.supporting_evidence:
                if s_ev not in existing.supporting_evidence:
                    existing.supporting_evidence.append(s_ev)
            existing.confidence = max(existing.confidence, rel.confidence)
