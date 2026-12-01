"""
ReconX Stage 46 — Unified Graph Data Adapter Across Stage 7, Stage 22, Stage 43 & Stage 44.

Never duplicates intelligence records; projects existing persisted nodes, edges,
evidence trails and conflicts with accessible visual encodings and strict secret scrubbing.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import text
from sqlalchemy.engine import Engine

from reconx.core.graph_explorer.models import (
    EdgeEvidenceState,
    GraphEdge,
    GraphNode,
    NodeCategory,
)
from reconx.core.graph_explorer.security import (
    redact_secrets_from_text,
    sanitize_graph_label,
    sanitize_workspace_id,
    scrub_payload_secrets,
)

_TYPE_TO_CATEGORY: Dict[str, NodeCategory] = {
    # A. Domain & DNS
    "root_domain": NodeCategory.DOMAIN_DNS,
    "domain": NodeCategory.DOMAIN_DNS,
    "subdomain": NodeCategory.DOMAIN_DNS,
    "hostname": NodeCategory.DOMAIN_DNS,
    "dns_record": NodeCategory.DOMAIN_DNS,
    "nameserver": NodeCategory.DOMAIN_DNS,
    "mail_server": NodeCategory.DOMAIN_DNS,
    "mx_record": NodeCategory.DOMAIN_DNS,
    "dns_provider": NodeCategory.DOMAIN_DNS,
    # B. Network
    "ip": NodeCategory.NETWORK,
    "ipv4": NodeCategory.NETWORK,
    "ipv6": NodeCategory.NETWORK,
    "cidr": NodeCategory.NETWORK,
    "asn": NodeCategory.NETWORK,
    "network_service": NodeCategory.NETWORK,
    "service": NodeCategory.NETWORK,
    "port": NodeCategory.NETWORK,
    "protocol": NodeCategory.NETWORK,
    "service_product": NodeCategory.NETWORK,
    # C. Web Application
    "application": NodeCategory.WEB_APPLICATION,
    "web_application": NodeCategory.WEB_APPLICATION,
    "vhost": NodeCategory.WEB_APPLICATION,
    "web_origin": NodeCategory.WEB_APPLICATION,
    "origin": NodeCategory.WEB_APPLICATION,
    "url": NodeCategory.WEB_APPLICATION,
    "web_page": NodeCategory.WEB_APPLICATION,
    "page": NodeCategory.WEB_APPLICATION,
    "static_asset": NodeCategory.WEB_APPLICATION,
    "http_resource": NodeCategory.WEB_APPLICATION,
    "js_asset": NodeCategory.WEB_APPLICATION,
    "script_bundle": NodeCategory.WEB_APPLICATION,
    "source_map": NodeCategory.WEB_APPLICATION,
    "api_endpoint": NodeCategory.WEB_APPLICATION,
    "endpoint": NodeCategory.WEB_APPLICATION,
    "api_group": NodeCategory.WEB_APPLICATION,
    "api_schema": NodeCategory.WEB_APPLICATION,
    "websocket_ref": NodeCategory.WEB_APPLICATION,
    "graphql_ref": NodeCategory.WEB_APPLICATION,
    "finding": NodeCategory.WEB_APPLICATION,
    # D. Technology
    "technology": NodeCategory.TECHNOLOGY,
    "software_version": NodeCategory.TECHNOLOGY,
    "framework": NodeCategory.TECHNOLOGY,
    "library": NodeCategory.TECHNOLOGY,
    "cms": NodeCategory.TECHNOLOGY,
    "runtime": NodeCategory.TECHNOLOGY,
    "auth_tech": NodeCategory.TECHNOLOGY,
    "database_tech": NodeCategory.TECHNOLOGY,
    "tech_vendor": NodeCategory.TECHNOLOGY,
    # E. Infrastructure
    "cdn_provider": NodeCategory.INFRASTRUCTURE,
    "waf_product": NodeCategory.INFRASTRUCTURE,
    "reverse_proxy": NodeCategory.INFRASTRUCTURE,
    "hosting_provider": NodeCategory.INFRASTRUCTURE,
    "cloud_platform": NodeCategory.INFRASTRUCTURE,
    "load_balancer": NodeCategory.INFRASTRUCTURE,
    "certificate": NodeCategory.INFRASTRUCTURE,
    "cert_domain_ref": NodeCategory.INFRASTRUCTURE,
    "ca_issuer": NodeCategory.INFRASTRUCTURE,
    "edge_infrastructure": NodeCategory.INFRASTRUCTURE,
    # F. Intelligence Source
    "external_provider": NodeCategory.INTELLIGENCE_SOURCE,
    "provider": NodeCategory.INTELLIGENCE_SOURCE,
    "recon_tool": NodeCategory.INTELLIGENCE_SOURCE,
    "tool_identity": NodeCategory.INTELLIGENCE_SOURCE,
    "collection_execution": NodeCategory.INTELLIGENCE_SOURCE,
    "evidence_record": NodeCategory.INTELLIGENCE_SOURCE,
    "historical_snapshot": NodeCategory.INTELLIGENCE_SOURCE,
    "correlation_assessment": NodeCategory.INTELLIGENCE_SOURCE,
    # G. Repository & Package Metadata (Stage 47)
    "repository": NodeCategory.WEB_APPLICATION,
    "repo": NodeCategory.WEB_APPLICATION,
    "package_manifest": NodeCategory.WEB_APPLICATION,
    "package": NodeCategory.TECHNOLOGY,
    "dependency": NodeCategory.TECHNOLOGY,
    "build_artifact": NodeCategory.WEB_APPLICATION,
    "release": NodeCategory.TECHNOLOGY,
}

_REL_CATEGORY_MAP: Dict[str, str] = {
    "domain_dns": "domain_dns",
    "hostname_resolves_to_ip": "domain_dns",
    "domain_has_subdomain": "domain_dns",
    "domain_publishes_dns_record": "domain_dns",
    "domain_uses_nameserver": "domain_dns",
    "domain_uses_mail_exchanger": "domain_dns",
    "hostname_aliases_cname": "domain_dns",
    "ip_belongs_to_cidr": "network",
    "ip_belongs_to_asn": "network",
    "ip_associated_with_asn": "network",
    "ip_exposes_observed_service": "network",
    "port_runs_service": "network",
    "service_runs_on_ip": "network",
    "service_uses_protocol": "network",
    "hostname_serves_web_origin": "web",
    "application_contains_page": "web",
    "page_references_resource": "web",
    "page_loads_js_asset": "web",
    "url_redirects_to_url": "web",
    "asset_references_api_endpoint": "javascript_api",
    "frontend_call_site_references_endpoint": "javascript_api",
    "endpoint_exposes_parameter": "javascript_api",
    "endpoint_documented_by_schema": "javascript_api",
    "endpoint_belongs_to_api_group": "javascript_api",
    "origin_exposes_api_endpoint": "javascript_api",
    "frontend_app_communicates_with_backend": "javascript_api",
    "application_uses_technology": "technology",
    "application_uses_framework": "technology",
    "product_belongs_to_vendor": "technology",
    "product_has_detected_version": "technology",
    "version_has_lifecycle_status": "technology",
    "service_identified_as_product": "technology",
    "domain_uses_cdn": "infrastructure",
    "domain_uses_reverse_proxy": "infrastructure",
    "domain_associated_with_certificate": "infrastructure",
    "service_associated_with_certificate": "infrastructure",
    "web_origin_hosted_by_provider": "infrastructure",
    "ip_associated_with_hosting_provider": "infrastructure",
    "obs_produced_by_tool": "intelligence",
    "obs_returned_by_provider": "intelligence",
    "entity_reported_by_provider": "intelligence",
    "tool_has_health_observation": "intelligence",
    # G. Repository & Metadata Intelligence (Stage 47)
    "repository_referenced_by_host": "repository",
    "repository_referenced_by_asset": "repository",
    "manifest_linked_to_repository": "repository",
    "uses_package_dependency": "repository",
    "host_exposes_build_artifact": "repository",
    "linked_stage43_entity": "repository",
}


def _jload(raw: Any, default: Any) -> Any:
    if raw is None or raw == "":
        return default
    if isinstance(raw, (dict, list)):
        return raw
    try:
        return json.loads(raw)
    except Exception:
        return default


def _dt(val: Any) -> Optional[datetime]:
    if not val:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    try:
        d = datetime.fromisoformat(str(val).replace("Z", "+00:00"))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def classify_edge_visuals(
    state: EdgeEvidenceState,
    has_conflicts: bool,
    confidence: float,
) -> Tuple[str, str]:
    """Return non-color visual cues (line_style, visual_badge) so color alone never carries meaning."""
    if has_conflicts or state == EdgeEvidenceState.CONFLICTING:
        return "double_wave", "[CONFLICT!]"
    if state == EdgeEvidenceState.NO_LONGER_OBSERVED:
        return "dotted", "[UNOBSERVED]"
    if state == EdgeEvidenceState.SUPERSEDED:
        return "dashed", "[SUPERSEDED]"
    if state == EdgeEvidenceState.DIRECTLY_OBSERVED:
        return ("solid" if confidence >= 0.7 else "dashed"), "[DIRECT]"
    if state == EdgeEvidenceState.SOURCE_REPORTED:
        return "solid", "[REPORTED]"
    if state == EdgeEvidenceState.DERIVED:
        return "dashed", "[DERIVED]"
    if state in (EdgeEvidenceState.INFERRED, EdgeEvidenceState.PROBABLE, EdgeEvidenceState.HYPOTHETICAL):
        return "dotted", f"[{state.value.upper()}]"
    return "dotted", "[UNVERIFIED]"


def infer_node_category(entity_type: str) -> NodeCategory:
    return _TYPE_TO_CATEGORY.get((entity_type or "").strip().lower(), NodeCategory.DOMAIN_DNS)


def infer_rel_category(rel_type: str) -> str:
    rl = (rel_type or "").strip().lower()
    if rl in _REL_CATEGORY_MAP:
        return _REL_CATEGORY_MAP[rl]
    if any(k in rl for k in ("dns", "domain", "subdomain", "mx", "ns", "cname", "hostname_resolves")):
        return "domain_dns"
    if any(k in rl for k in ("ip", "cidr", "asn", "port", "service", "protocol")):
        return "network"
    if any(k in rl for k in ("api", "js", "endpoint", "parameter", "schema", "call_site")):
        return "javascript_api"
    if any(k in rl for k in ("tech", "framework", "version", "vendor", "lifecycle")):
        return "technology"
    if any(k in rl for k in ("cdn", "waf", "proxy", "hosting", "cert", "tls", "edge")):
        return "infrastructure"
    if any(k in rl for k in ("provider", "tool", "obs", "snapshot", "evidence", "correlation")):
        return "intelligence"
    return "web"


class UnifiedGraphDataSource:
    """Reads unified traced nodes/edges/evidence from Stage 44, Stage 43, Stage 7, Stage 22."""

    @staticmethod
    def load_unified_graph(
        *,
        engine: Engine,
        workspace_id: str = "default",
        target_scope: Optional[str] = None,
        enable_stage44: bool = True,
        enable_stage7_fallback: bool = True,
        enable_stage22_merge: bool = True,
    ) -> Tuple[Dict[str, GraphNode], Dict[str, GraphEdge], Dict[str, Any]]:
        ws = sanitize_workspace_id(workspace_id)
        nodes: Dict[str, GraphNode] = {}
        edges: Dict[str, GraphEdge] = {}
        evidence_by_rel: Dict[str, List[Dict[str, Any]]] = {}
        conflicts_by_rel: Dict[str, List[Dict[str, Any]]] = {}
        source_layers_used: List[str] = []

        with engine.begin() as conn:
            tbls = {r[0] for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()}

            # 1. Stage 43 Canonical Identities
            if "dedup_canonical_entities" in tbls:
                q_ce = "SELECT canonical_id, workspace_id, target_scope, entity_type, canonical_value, display_value, normalized_attributes_json, identity_confidence, first_observed_at, last_observed_at FROM dedup_canonical_entities WHERE workspace_id=:ws AND status='active'"
                params_ce: Dict[str, Any] = {"ws": ws}
                if target_scope and target_scope not in ("default", "all"):
                    q_ce += " AND (target_scope=:sc OR target_scope='default')"
                    params_ce["sc"] = target_scope
                rows_ce = conn.execute(text(q_ce + " LIMIT 2500"), params_ce).fetchall()
                if rows_ce:
                    source_layers_used.append("stage43_canonical")
                for r in rows_ce:
                    m = dict(r._mapping)
                    cid = str(m["canonical_id"])
                    etype = str(m["entity_type"]).lower()
                    lbl = sanitize_graph_label(m["display_value"] or m["canonical_value"] or cid)
                    nodes[cid] = GraphNode(
                        graph_id=cid,
                        canonical_id=cid,
                        entity_type=etype,
                        category=infer_node_category(etype),
                        display_label=lbl,
                        normalized_identity=sanitize_graph_label(m["canonical_value"]),
                        target_scope=str(m["target_scope"] or "default"),
                        workspace_id=ws,
                        source_layer="stage43_canonical",
                        source_references=[],
                        first_observed=_dt(m.get("first_observed_at")),
                        last_observed=_dt(m.get("last_observed_at")),
                        confidence_score=float(m.get("identity_confidence") or 0.9),
                        confidence_label="high" if float(m.get("identity_confidence") or 0.9) >= 0.85 else "moderate",
                        metadata=scrub_payload_secrets(_jload(m.get("normalized_attributes_json"), {})),
                        aria_label=f"{etype} {lbl}",
                    )

            # 2. Stage 44 Relationships, Evidence & Conflicts
            if enable_stage44 and "corr_relationships" in tbls:
                if "corr_relationship_evidence" in tbls:
                    ev_rows = conn.execute(
                        text("SELECT rel_ev_id, relationship_id, obs_id, source_stage, source_tool, source_provider, directness, reliability, evidence_ref, summary, observed_at FROM corr_relationship_evidence WHERE workspace_id=:ws LIMIT 5000"),
                        {"ws": ws},
                    ).fetchall()
                    for r in ev_rows:
                        em = scrub_payload_secrets(dict(r._mapping))
                        evidence_by_rel.setdefault(str(em["relationship_id"]), []).append(em)

                if "corr_conflicts" in tbls:
                    cf_rows = conn.execute(
                        text("SELECT conflict_id, relationship_id, conflict_kind, conflicting_field, sources_json, potential_explanations_json, resolution_state, created_at FROM corr_conflicts WHERE workspace_id=:ws LIMIT 1000"),
                        {"ws": ws},
                    ).fetchall()
                    for r in cf_rows:
                        cm = scrub_payload_secrets(dict(r._mapping))
                        if cm.get("relationship_id"):
                            conflicts_by_rel.setdefault(str(cm["relationship_id"]), []).append(cm)

                q_rel = "SELECT * FROM corr_relationships WHERE workspace_id=:ws"
                p_rel: Dict[str, Any] = {"ws": ws}
                if target_scope and target_scope not in ("default", "all"):
                    q_rel += " AND (target_scope=:sc OR target_scope='default')"
                    p_rel["sc"] = target_scope
                r_rows = conn.execute(text(q_rel + " LIMIT 3000"), p_rel).fetchall()
                if r_rows:
                    source_layers_used.append("stage44_correlation")
                for r in r_rows:
                    rm = dict(r._mapping)
                    rid = str(rm["relationship_id"])
                    scid = str(rm["source_canonical_id"])
                    tcid = str(rm["target_canonical_id"])
                    sety = str(rm.get("source_entity_type") or "asset").lower()
                    tety = str(rm.get("target_entity_type") or "asset").lower()
                    sval = sanitize_graph_label(rm.get("source_value") or scid)
                    tval = sanitize_graph_label(rm.get("target_value") or tcid)
                    sc_str = str(rm.get("target_scope") or "default")

                    for nid, et, lb in ((scid, sety, sval), (tcid, tety, tval)):
                        if nid not in nodes:
                            nodes[nid] = GraphNode(
                                graph_id=nid,
                                canonical_id=nid,
                                entity_type=et,
                                category=infer_node_category(et),
                                display_label=lb,
                                normalized_identity=lb,
                                target_scope=sc_str,
                                workspace_id=ws,
                                source_layer="stage44_correlation",
                                confidence_score=float(rm.get("confidence_score") or 0.8),
                                confidence_label=str(rm.get("confidence_label") or "moderate"),
                                first_observed=_dt(rm.get("first_observed_at")),
                                last_observed=_dt(rm.get("last_observed_at")),
                                aria_label=f"{et} {lb}",
                            )

                    raw_ep = str(rm.get("epistemic_class") or "directly_observed").lower()
                    raw_hist = str(rm.get("historical_status") or rm.get("relationship_state") or "active").lower()
                    if raw_hist in ("no_longer_observed", "absent"):
                        ev_state = EdgeEvidenceState.NO_LONGER_OBSERVED
                    elif raw_hist == "superseded":
                        ev_state = EdgeEvidenceState.SUPERSEDED
                    elif bool(rm.get("has_conflicts")) or raw_ep == "conflicting":
                        ev_state = EdgeEvidenceState.CONFLICTING
                    else:
                        try:
                            ev_state = EdgeEvidenceState(raw_ep)
                        except ValueError:
                            ev_state = EdgeEvidenceState.UNVERIFIED

                    conf = float(rm.get("confidence_score") or 0.75)
                    has_conf = bool(rm.get("has_conflicts")) or ev_state == EdgeEvidenceState.CONFLICTING
                    lstyle, badge = classify_edge_visuals(ev_state, has_conf, conf)
                    stools = [sanitize_graph_label(x, 64) for x in _jload(rm.get("source_tools_json"), [])]
                    cnotes = [str(c.get("conflict_kind") or "conflict") for c in conflicts_by_rel.get(rid, [])]
                    ev_refs = [str(e.get("rel_ev_id")) for e in evidence_by_rel.get(rid, [])]

                    edges[rid] = GraphEdge(
                        relationship_id=rid,
                        source_id=scid,
                        target_id=tcid,
                        source_label=sval,
                        target_label=tval,
                        relationship_type=str(rm["relationship_type"]).lower(),
                        category=infer_rel_category(str(rm["relationship_type"])),
                        direction=str(rm.get("direction") or "directed").lower(),
                        evidence_state=ev_state,
                        confidence_score=conf,
                        confidence_label=str(rm.get("confidence_label") or "moderate"),
                        independent_source_count=int(rm.get("independent_source_count") or 1),
                        observation_count=int(rm.get("observation_count") or 1),
                        source_provenance=stools,
                        evidence_references=ev_refs,
                        has_conflicts=has_conf,
                        conflict_notes=cnotes,
                        ownership_implied=bool(rm.get("ownership_implied")),
                        rule_id=rm.get("rule_id"),
                        rule_version=rm.get("rule_version"),
                        explanation=redact_secrets_from_text(str(rm.get("explanation") or "")),
                        source_layer="stage44_correlation",
                        first_observed=_dt(rm.get("first_observed_at")),
                        last_observed=_dt(rm.get("last_observed_at")),
                        historical_state=raw_hist,
                        line_style=lstyle,
                        visual_badge=badge,
                        aria_label=f"{sval} {rm['relationship_type']} {tval} {badge}",
                    )

            # 3. Stage 7 Attack Surface Graph Integration (Read Existing Persisted Nodes & Edges)
            if enable_stage7_fallback and "attack_surface_nodes" in tbls and "attack_surface_edges" in tbls:
                # Filter by project_id matching workspace/target if specific, else read all in workspace/default
                q_s7n = "SELECT id, project_id, canonical_id, entity_type, canonical_value, scope, confidence_level, confidence_score, first_seen, last_seen, metadata_json FROM attack_surface_nodes"
                p_s7: Dict[str, Any] = {}
                if ws != "default":
                    q_s7n += " WHERE project_id = :ws"
                    p_s7["ws"] = ws
                s7_node_rows = conn.execute(text(q_s7n + " LIMIT 2000"), p_s7).fetchall()
                s7_id_to_cid: Dict[str, str] = {}
                if s7_node_rows:
                    source_layers_used.append("stage7_attack_surface")
                for r in s7_node_rows:
                    nm = dict(r._mapping)
                    row_id = str(nm["id"])
                    cid = str(nm["canonical_id"] or row_id)
                    s7_id_to_cid[row_id] = cid
                    et = str(nm.get("entity_type") or "asset").lower()
                    lb = sanitize_graph_label(nm.get("canonical_value") or cid)
                    meta = scrub_payload_secrets(_jload(nm.get("metadata_json"), {}))
                    src_t = str(meta.get("source_tool") or meta.get("source") or "stage7_correlator")
                    if cid not in nodes:
                        nodes[cid] = GraphNode(
                            graph_id=cid,
                            canonical_id=cid,
                            entity_type=et,
                            category=infer_node_category(et),
                            display_label=lb,
                            normalized_identity=lb,
                            target_scope=target_scope or "default",
                            workspace_id=ws,
                            source_layer="stage7_attack_surface",
                            source_references=[src_t],
                            first_observed=_dt(nm.get("first_seen")),
                            last_observed=_dt(nm.get("last_seen")),
                            confidence_score=float(nm.get("confidence_score") or 0.8),
                            confidence_label=str(nm.get("confidence_level") or "CONFIRMED").lower(),
                            metadata=meta,
                            aria_label=f"{et} {lb}",
                        )

                q_s7e = "SELECT id, project_id, source_id, target_id, relationship_type, confidence, source_system, metadata_json, created_at FROM attack_surface_edges"
                if ws != "default":
                    q_s7e += " WHERE project_id = :ws"
                s7_edge_rows = conn.execute(text(q_s7e + " LIMIT 3000"), p_s7).fetchall()

                s7_ev_map: Dict[str, List[Dict[str, Any]]] = {}
                if "attack_surface_evidence_links" in tbls:
                    for evr in conn.execute(text("SELECT id, edge_id, evidence_id, source_system, strength FROM attack_surface_evidence_links LIMIT 2000")).fetchall():
                        evm = dict(evr._mapping)
                        if evm.get("edge_id"):
                            s7_ev_map.setdefault(str(evm["edge_id"]), []).append(evm)

                for r in s7_edge_rows:
                    em = dict(r._mapping)
                    scid = s7_id_to_cid.get(str(em["source_id"]), str(em["source_id"]))
                    tcid = s7_id_to_cid.get(str(em["target_id"]), str(em["target_id"]))
                    if scid not in nodes or tcid not in nodes:
                        continue
                    eid = str(em["id"])
                    if eid in edges:
                        continue
                    rtype = str(em.get("relationship_type") or "related_to").lower()
                    conf = float(em.get("confidence") or 0.8)
                    ssys = str(em.get("source_system") or "stage7")
                    meta_e = scrub_payload_secrets(_jload(em.get("metadata_json"), {}))
                    raw_ep = str(meta_e.get("epistemic_class") or ("inferred" if "infer" in ssys.lower() else "directly_observed")).lower()
                    try:
                        ev_st = EdgeEvidenceState(raw_ep)
                    except ValueError:
                        ev_st = EdgeEvidenceState.DERIVED
                    lstyle, badge = classify_edge_visuals(ev_st, False, conf)
                    ev_links = s7_ev_map.get(eid, [])
                    for item in ev_links:
                        evidence_by_rel.setdefault(eid, []).append({
                            "rel_ev_id": item["id"],
                            "source_tool": item.get("source_system", ssys),
                            "evidence_ref": item.get("evidence_id"),
                            "reliability": item.get("strength", "medium"),
                            "summary": f"Stage 7 AttackSurfaceEvidenceLink ({item.get('source_system')})",
                        })
                    edges[eid] = GraphEdge(
                        relationship_id=eid,
                        source_id=scid,
                        target_id=tcid,
                        source_label=nodes[scid].display_label,
                        target_label=nodes[tcid].display_label,
                        relationship_type=rtype,
                        category=infer_rel_category(rtype),
                        direction="directed",
                        evidence_state=ev_st,
                        confidence_score=conf,
                        confidence_label="high" if conf >= 0.85 else "moderate",
                        source_provenance=[sanitize_graph_label(ssys, 64)],
                        evidence_references=[str(x["id"]) for x in ev_links],
                        ownership_implied=bool(meta_e.get("ownership_implied", False)),
                        explanation=f"Persisted Stage 7 attack surface relationship ({rtype}) via {ssys}.",
                        source_layer="stage7_attack_surface",
                        first_observed=_dt(em.get("created_at")),
                        last_observed=_dt(em.get("created_at")),
                        line_style=lstyle,
                        visual_badge=badge,
                        aria_label=f"{nodes[scid].display_label} {rtype} {nodes[tcid].display_label} {badge}",
                    )

        # 4. Stage 22 In-Memory Topology Service Merge (where target populated)
        if enable_stage22_merge and target_scope and target_scope not in ("default", "all"):
            try:
                from reconx.core.topology.service import topology_service

                t_nodes, t_edges = topology_service.get_raw_elements(target_scope)
                if t_nodes or t_edges:
                    source_layers_used.append("stage22_topology")
                    for tn in t_nodes:
                        cid = tn.canonical_id or tn.id
                        if cid not in nodes:
                            et = tn.entity_type.lower()
                            lb = sanitize_graph_label(tn.label)
                            nodes[cid] = GraphNode(
                                graph_id=cid,
                                canonical_id=cid,
                                entity_type=et,
                                category=infer_node_category(et),
                                display_label=lb,
                                normalized_identity=lb,
                                target_scope=target_scope,
                                workspace_id=ws,
                                source_layer="stage22_topology",
                                confidence_score=float(tn.confidence_score),
                                aria_label=f"{et} {lb}",
                            )
                    for te in t_edges:
                        if te.id in edges:
                            continue
                        scid, tcid = te.source_id, te.target_id
                        if scid not in nodes or tcid not in nodes:
                            continue
                        ep_val = str(getattr(te.evidence_type, "value", te.evidence_type)).lower()
                        ev_st = EdgeEvidenceState.INFERRED if "infer" in ep_val else (
                            EdgeEvidenceState.DERIVED if "deriv" in ep_val else (
                                EdgeEvidenceState.SOURCE_REPORTED if "source" in ep_val else EdgeEvidenceState.DIRECTLY_OBSERVED
                            )
                        )
                        lstyle, badge = classify_edge_visuals(ev_st, False, float(te.confidence))
                        edges[te.id] = GraphEdge(
                            relationship_id=te.id,
                            source_id=scid,
                            target_id=tcid,
                            source_label=nodes[scid].display_label,
                            target_label=nodes[tcid].display_label,
                            relationship_type=te.relationship_type.value,
                            category=infer_rel_category(te.relationship_type.value),
                            direction=te.directionality.value.lower(),
                            evidence_state=ev_st,
                            confidence_score=float(te.confidence),
                            confidence_label=str(te.confidence_level).lower(),
                            source_provenance=[sanitize_graph_label(te.source_tool or "stage22", 64)],
                            source_layer="stage22_topology",
                            explanation=f"Stage 22 Topology ({te.relationship_type.value})",
                            line_style=lstyle,
                            visual_badge=badge,
                            aria_label=f"{nodes[scid].display_label} {te.relationship_type.value} {nodes[tcid].display_label} {badge}",
                        )
            except Exception:
                pass

        # 5. Stage 47 Repository & Metadata Intelligence Overlay (Non-destructive)
        with engine.connect() as conn_r:
            tbls_r = {r[0] for r in conn_r.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()}
            if "repo_records" in tbls_r:
                q_rr = "SELECT repo_id, canonical_id, canonical_url, platform, namespace, repo_name, visibility, confidence_score, target_scope, first_observed_at, last_observed_at FROM repo_records WHERE workspace_id=:ws"
                p_rr: Dict[str, Any] = {"ws": ws}
                if target_scope and target_scope not in ("default", "all"):
                    q_rr += " AND (target_scope=:sc OR target_scope='default')"
                    p_rr["sc"] = target_scope
                repo_rows = conn_r.execute(text(q_rr + " LIMIT 500"), p_rr).fetchall()
                if repo_rows:
                    source_layers_used.append("stage47_repo_intel")
                repo_cid_map: Dict[str, str] = {}
                for rrow in repo_rows:
                    rm = dict(rrow._mapping)
                    rid = str(rm["repo_id"])
                    rcid = str(rm["canonical_id"] or rid)
                    repo_cid_map[rid] = rcid
                    lbl = sanitize_graph_label(rm.get("canonical_url") or rcid)
                    if rcid not in nodes:
                        nodes[rcid] = GraphNode(
                            graph_id=rcid,
                            canonical_id=rcid,
                            entity_type="repository",
                            category=NodeCategory.WEB_APPLICATION,
                            display_label=lbl,
                            normalized_identity=lbl,
                            target_scope=str(rm.get("target_scope") or "default"),
                            workspace_id=ws,
                            source_layer="stage47_repo_intel",
                            confidence_score=float(rm.get("confidence_score") or 0.78),
                            first_observed=_dt(rm.get("first_observed_at")),
                            last_observed=_dt(rm.get("last_observed_at")),
                            aria_label=f"repository {lbl}",
                        )
                if "repo_correlations" in tbls_r:
                    for crow in conn_r.execute(
                        text("SELECT rcorr_id, repo_id, entity_canonical_id, entity_type, entity_value, relationship_type, evidence_kind, confidence_score, explanation, target_scope FROM repo_correlations WHERE workspace_id=:ws LIMIT 1500"),
                        {"ws": ws},
                    ).fetchall():
                        cm = dict(crow._mapping)
                        scid = repo_cid_map.get(str(cm["repo_id"]))
                        tcid = str(cm["entity_canonical_id"])
                        if not scid or scid not in nodes:
                            continue
                        if tcid not in nodes:
                            et = str(cm.get("entity_type") or "package").lower()
                            tlbl = sanitize_graph_label(cm.get("entity_value") or tcid)
                            nodes[tcid] = GraphNode(
                                graph_id=tcid,
                                canonical_id=tcid,
                                entity_type=et,
                                category=infer_node_category(et),
                                display_label=tlbl,
                                normalized_identity=tlbl,
                                target_scope=str(cm.get("target_scope") or "default"),
                                workspace_id=ws,
                                source_layer="stage47_repo_intel",
                                confidence_score=float(cm.get("confidence_score") or 0.75),
                                aria_label=f"{et} {tlbl}",
                            )
                        ceid = str(cm["rcorr_id"])
                        if ceid in edges:
                            continue
                        try:
                            ev_st = EdgeEvidenceState(str(cm.get("evidence_kind") or "derived").lower())
                        except ValueError:
                            ev_st = EdgeEvidenceState.DERIVED
                        conf = float(cm.get("confidence_score") or 0.75)
                        lstyle, badge = classify_edge_visuals(ev_st, False, conf)
                        edges[ceid] = GraphEdge(
                            relationship_id=ceid,
                            source_id=scid,
                            target_id=tcid,
                            source_label=nodes[scid].display_label,
                            target_label=nodes[tcid].display_label,
                            relationship_type=str(cm["relationship_type"]).lower(),
                            category="repository",
                            direction="directed",
                            evidence_state=ev_st,
                            confidence_score=conf,
                            source_provenance=["stage47_repo_intel"],
                            explanation=redact_secrets_from_text(str(cm.get("explanation") or "")),
                            source_layer="stage47_repo_intel",
                            line_style=lstyle,
                            visual_badge=badge,
                            aria_label=f"{nodes[scid].display_label} {cm['relationship_type']} {nodes[tcid].display_label} {badge}",
                        )

            # 6. Stage 48 Visual Intelligence & Screenshot Overlay (Non-destructive; AI links clearly labeled)
            if "vis_captures" in tbls_r:
                q_vc = "SELECT capture_id, url, canonical_page_id, capture_status, target_scope, captured_at FROM vis_captures WHERE workspace_id=:ws"
                p_vc: Dict[str, Any] = {"ws": ws}
                if target_scope and target_scope not in ("default", "all"):
                    q_vc += " AND (target_scope=:sc OR target_scope='default')"
                    p_vc["sc"] = target_scope
                vcap_rows = conn_r.execute(text(q_vc + " LIMIT 400"), p_vc).fetchall()
                if vcap_rows:
                    source_layers_used.append("stage48_visual_intel")
                vcap_nid: Dict[str, str] = {}
                for vr in vcap_rows:
                    vm = dict(vr._mapping)
                    cid = str(vm["capture_id"])
                    nid = f"screenshot:{cid}"
                    vcap_nid[cid] = nid
                    lbl = sanitize_graph_label(vm.get("url") or cid)
                    if nid not in nodes:
                        nodes[nid] = GraphNode(
                            graph_id=nid, canonical_id=str(vm.get("canonical_page_id") or nid),
                            entity_type="screenshot", category=NodeCategory.WEB_APPLICATION,
                            display_label=lbl, normalized_identity=lbl,
                            target_scope=str(vm.get("target_scope") or "default"),
                            workspace_id=ws, source_layer="stage48_visual_intel",
                            first_observed=_dt(vm.get("captured_at")), last_observed=_dt(vm.get("captured_at")),
                            aria_label=f"screenshot {lbl}",
                        )
                if "vis_correlations_ai" in tbls_r:
                    for cr in conn_r.execute(
                        text("SELECT vc_id, capture_id, entity_canonical_id, entity_type, relationship_type, evidence_kind, ai_generated, confidence_score, explanation, target_scope FROM vis_correlations_ai WHERE workspace_id=:ws LIMIT 1200"),
                        {"ws": ws},
                    ).fetchall():
                        cm = dict(cr._mapping)
                        scid = vcap_nid.get(str(cm["capture_id"]))
                        tcid = str(cm["entity_canonical_id"])
                        if not scid or scid not in nodes:
                            continue
                        if tcid not in nodes:
                            et = str(cm.get("entity_type") or "visual_entity").lower()
                            cat = NodeCategory.INTELLIGENCE_SOURCE if cm.get("ai_generated") else infer_node_category(et)
                            nodes[tcid] = GraphNode(
                                graph_id=tcid, canonical_id=tcid, entity_type=et, category=cat,
                                display_label=sanitize_graph_label(tcid), normalized_identity=sanitize_graph_label(tcid),
                                target_scope=str(cm.get("target_scope") or "default"), workspace_id=ws,
                                source_layer="stage48_visual_intel", confidence_score=float(cm.get("confidence_score") or 0.7),
                                aria_label=f"{et} {tcid}",
                            )
                        veid = str(cm["vc_id"])
                        if veid in edges:
                            continue
                        raw_ek = str(cm.get("evidence_kind") or "derived").lower()
                        ev_st = EdgeEvidenceState.INFERRED if (cm.get("ai_generated") or raw_ek == "ai_suggested") else (
                            EdgeEvidenceState.DIRECTLY_OBSERVED if raw_ek == "directly_observed" else EdgeEvidenceState.DERIVED
                        )
                        conf = float(cm.get("confidence_score") or 0.7)
                        lstyle, badge = classify_edge_visuals(ev_st, False, conf)
                        if cm.get("ai_generated"):
                            badge = "[AI-SUGGESTED]"
                        edges[veid] = GraphEdge(
                            relationship_id=veid, source_id=scid, target_id=tcid,
                            source_label=nodes[scid].display_label, target_label=nodes[tcid].display_label,
                            relationship_type=str(cm["relationship_type"]).lower(), category="visual",
                            direction="directed", evidence_state=ev_st, confidence_score=conf,
                            source_provenance=["stage48_visual_intel" + ("_ai" if cm.get("ai_generated") else "")],
                            explanation=redact_secrets_from_text(str(cm.get("explanation") or "")),
                            source_layer="stage48_visual_intel", line_style=lstyle, visual_badge=badge,
                            aria_label=f"{nodes[scid].display_label} {cm['relationship_type']} {nodes[tcid].display_label} {badge}",
                        )

        # Compute accurate incident relationship counts without modifying facts
        deg: Dict[str, int] = {}
        for e in edges.values():
            deg[e.source_id] = deg.get(e.source_id, 0) + 1
            deg[e.target_id] = deg.get(e.target_id, 0) + 1
        for nid, node in nodes.items():
            node.relationship_count = deg.get(nid, 0)

        aux = {
            "evidence_by_rel": evidence_by_rel,
            "conflicts_by_rel": conflicts_by_rel,
            "source_layers": sorted(set(source_layers_used)),
        }
        return nodes, edges, aux
