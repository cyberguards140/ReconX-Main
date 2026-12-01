"""
ReconX Stage 40 — Cross-Stage Correlation, Deduplication, Conflict Detection & Stage 22 Graph Adapter.

Enriches Stages 9–39 intelligence strictly with `SOURCE_REPORTED` provenance:
- Never overwrites native ReconX DNS, HTTP, TLS, IP, technology, or infrastructure records.
- Preserves both native and external disagreements (`LOCAL_VS_PROVIDER_DISAGREEMENT`,
  `PROVIDER_DISAGREEMENT`, `TIMESTAMP_DISAGREEMENT`, `OWNERSHIP_DISAGREEMENT`,
  `VERSION_DISAGREEMENT`, `CONFIDENCE_DISAGREEMENT`, `STALE_PROVIDER_DATA`, etc.).
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional, Set, Tuple
import uuid

from reconx.core.external_intel.models import (
    ConflictKind,
    ExternalConflictRecord,
    ExternalCorrelationRecord,
    ExternalIntelConfig,
    ExternalIntelResult,
    ProviderCategory,
)
from reconx.core.infra_intel.service import infra_intel_service
from reconx.core.tech_intel.service import tech_intel_service
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import topology_service


class ExternalIntelCorrelator:
    """Deduplicates external results, correlates against native ReconX stages, and preserves conflicts."""

    def correlate(
        self,
        *,
        session_id: str,
        target: str,
        config: ExternalIntelConfig,
        results: List[ExternalIntelResult],
        native_context: Optional[Dict[str, Any]] = None,
    ) -> Tuple[List[ExternalIntelResult], List[ExternalCorrelationRecord], List[ExternalConflictRecord]]:
        deduped = self._deduplicate(results) if config.enable_query_deduplication is not False else list(results)
        if config.enable_correlation is False:
            return deduped, [], []

        ctx = dict(native_context or {})
        self._pull_stage38_and_39_context(target, ctx)

        native_subdomains: Set[str] = {str(s).lower() for s in ctx.get("native_subdomains", [])}
        native_ips: Set[str] = {str(i).lower() for i in ctx.get("native_ips", [])}
        native_asns: Set[str] = {str(a).upper() for a in ctx.get("native_asns", [])}
        native_certs: Set[str] = {str(c).lower() for c in ctx.get("native_certs", [])}
        native_urls: Set[str] = {str(u).lower() for u in ctx.get("native_urls", [])}
        native_techs: Dict[str, Optional[str]] = {str(k).lower(): v for k, v in (ctx.get("native_techs") or {}).items()}
        native_infra: Set[str] = {str(i).lower() for i in ctx.get("native_infra_providers", [])}

        correlations: List[ExternalCorrelationRecord] = []
        conflicts: List[ExternalConflictRecord] = []

        # Track per-entity external claims for cross-provider disagreement checks
        reputation_verdicts: Dict[str, List[Tuple[str, str]]] = {}
        ip_asns_by_ip: Dict[str, Dict[str, Set[str]]] = {}
        versions_by_prod: Dict[str, Dict[str, Set[str]]] = {}
        observed_times_by_entity: Dict[str, List[Tuple[str, str]]] = {}

        for res in deduped:
            ent_l = res.normalized_entity.lower()
            attrs = res.attributes or {}

            if res.cache_status == "stale" and config.enable_conflict_detection is not False:
                conflicts.append(
                    ExternalConflictRecord(
                        session_id=session_id,
                        entity_key=res.normalized_entity,
                        conflict_kind=ConflictKind.STALE_PROVIDER_DATA,
                        source_a=res.provider_id,
                        detail_a=f"Cached stale result served for {res.normalized_entity}",
                        source_b="freshness_policy",
                        detail_b="TTL expired; retained under flag_and_retain policy without erasing evidence.",
                    )
                )

            if res.is_partial and config.enable_conflict_detection is not False:
                conflicts.append(
                    ExternalConflictRecord(
                        session_id=session_id,
                        entity_key=res.normalized_entity,
                        conflict_kind=ConflictKind.INCOMPLETE_PROVIDER_RESPONSE,
                        source_a=res.provider_id,
                        detail_a=f"Incomplete payload: {res.error_status or 'partial'}",
                        source_b="completeness",
                        detail_b="Marked incomplete transparently.",
                    )
                )

            if res.observed_at:
                observed_times_by_entity.setdefault(ent_l, []).append((res.provider_id, res.observed_at.isoformat()[:10]))

            # Domain / Subdomain / DNS -> Stages 9-13
            if res.data_category in (ProviderCategory.DOMAIN_SUBDOMAIN, ProviderCategory.DNS_INTELLIGENCE):
                in_native = ent_l in native_subdomains or ent_l in native_ips
                correlations.append(
                    ExternalCorrelationRecord(
                        session_id=session_id,
                        target=target,
                        correlation_domain="domain" if res.data_category == ProviderCategory.DOMAIN_SUBDOMAIN else "dns",
                        entity_value=res.normalized_entity,
                        native_stage="stage9_13",
                        native_summary="Present in native DNS/subdomain inventory" if in_native else "Newly observed via external provider",
                        external_provider_id=res.provider_id,
                        result_id=res.result_id,
                        agreement_state="corroborated" if in_native else "enriched_new",
                    )
                )

            # IP / ASN -> Stages 14-15
            if res.data_category == ProviderCategory.IP_ASN or "asn" in attrs or "org" in attrs:
                ext_asn = _extract_asn(attrs)
                ext_org = str(attrs.get("org") or attrs.get("as") or attrs.get("isp") or "").strip()
                ip_key = res.normalized_entity if ("." in res.normalized_entity or ":" in res.normalized_entity) else target
                if ext_asn:
                    ip_asns_by_ip.setdefault(ip_key, {}).setdefault(res.provider_id, set()).add(ext_asn)
                    if native_asns:
                        in_native_asn = ext_asn in native_asns
                    else:
                        in_native_asn = ent_l in native_ips
                    state = "corroborated" if in_native_asn else ("conflict" if native_asns else "enriched_new")
                    correlations.append(
                        ExternalCorrelationRecord(
                            session_id=session_id,
                            target=target,
                            correlation_domain="ip_asn",
                            entity_value=f"{ip_key} ({ext_asn})",
                            native_stage="stage14_15",
                            native_summary=", ".join(sorted(native_asns)) or "No native ASN baseline provided",
                            external_provider_id=res.provider_id,
                            result_id=res.result_id,
                            agreement_state=state,
                            notes=f"External org={ext_org}" if ext_org else None,
                        )
                    )
                    if state == "conflict" and config.enable_conflict_detection is not False:
                        conflicts.append(
                            ExternalConflictRecord(
                                session_id=session_id,
                                entity_key=ip_key,
                                conflict_kind=ConflictKind.LOCAL_VS_PROVIDER_DISAGREEMENT,
                                source_a="native_stage14_15",
                                detail_a=f"Native ASNs: {', '.join(sorted(native_asns))}",
                                source_b=res.provider_id,
                                detail_b=f"Provider reported ASN {ext_asn} ({ext_org})",
                                resolution_note="Preserved both; provider ownership claims do not override Stage 14/15 records.",
                            )
                        )

            # CT Logs -> Stage 17
            if res.data_category == ProviderCategory.CERTIFICATE_TRANSPARENCY:
                sha = str(attrs.get("cert_sha256") or ent_l).lower()
                in_native_ct = sha in native_certs or ent_l in native_subdomains
                correlations.append(
                    ExternalCorrelationRecord(
                        session_id=session_id,
                        target=target,
                        correlation_domain="certificate",
                        entity_value=res.normalized_entity,
                        native_stage="stage17_21",
                        native_summary="Corroborated in CT/TLS certs" if in_native_ct else "Additional external CT SAN observation",
                        external_provider_id=res.provider_id,
                        result_id=res.result_id,
                        agreement_state="corroborated" if in_native_ct else "enriched_new",
                    )
                )

            # Historical URLs -> Stages 24-37
            if res.data_category == ProviderCategory.URL_HISTORICAL:
                in_native_url = ent_l in native_urls
                correlations.append(
                    ExternalCorrelationRecord(
                        session_id=session_id,
                        target=target,
                        correlation_domain="url",
                        entity_value=res.normalized_entity,
                        native_stage="stage24_37",
                        native_summary="Matched Stage 24-37 endpoint" if in_native_url else "External historical URL candidate",
                        external_provider_id=res.provider_id,
                        result_id=res.result_id,
                        agreement_state="corroborated" if in_native_url else "enriched_new",
                    )
                )

            # Internet Asset / Tech / Infra -> Stages 19-20, 38, 39
            if res.data_category in (ProviderCategory.INTERNET_ASSET, ProviderCategory.TECHNOLOGY_INFRA) or attrs.get("product") or attrs.get("server"):
                prod = str(attrs.get("product") or attrs.get("server") or "").strip()
                ver = str(attrs.get("version") or "").strip()
                if prod:
                    prod_l = prod.lower()
                    if ver:
                        versions_by_prod.setdefault(prod_l, {}).setdefault(res.provider_id, set()).add(ver)
                    matched_infra = any(prod_l in inf for inf in native_infra)
                    if prod_l in native_techs and ver and native_techs[prod_l] and native_techs[prod_l] != ver:
                        if config.enable_conflict_detection is not False:
                            conflicts.append(
                                ExternalConflictRecord(
                                    session_id=session_id,
                                    entity_key=prod,
                                    conflict_kind=ConflictKind.VERSION_DISAGREEMENT,
                                    source_a="stage38_tech_intel",
                                    detail_a=f"{prod} version={native_techs[prod_l]}",
                                    source_b=res.provider_id,
                                    detail_b=f"External indexed version={ver}",
                                )
                            )
                    correlations.append(
                        ExternalCorrelationRecord(
                            session_id=session_id,
                            target=target,
                            correlation_domain="infrastructure" if matched_infra else "technology",
                            entity_value=f"{prod} {ver}".strip(),
                            native_stage="stage38_39",
                            native_summary="Present in Stage 38/39 inventory" if (prod_l in native_techs or matched_infra) else "External tech/asset observation",
                            external_provider_id=res.provider_id,
                            result_id=res.result_id,
                            agreement_state="corroborated" if (prod_l in native_techs or matched_infra) else "enriched_new",
                        )
                    )

            # Reputation / Threat (kept strictly separate from vulnerabilities!)
            if res.data_category == ProviderCategory.REPUTATION_THREAT:
                mal_flag = _is_reputation_flagged(attrs)
                verdict = "flagged" if mal_flag else "clean"
                reputation_verdicts.setdefault(ent_l, []).append((res.provider_id, verdict))
                correlations.append(
                    ExternalCorrelationRecord(
                        session_id=session_id,
                        target=target,
                        correlation_domain="reputation",
                        entity_value=res.normalized_entity,
                        native_stage="advisory_reputation_only",
                        native_summary="Separate public reputation signal (NOT target compromise proof)",
                        external_provider_id=res.provider_id,
                        result_id=res.result_id,
                        agreement_state="enriched_new",
                        notes=res.provider_confidence_semantics,
                    )
                )

        # Cross-provider disagreement checks
        if config.enable_conflict_detection is not False:
            for ip_k, prov_map in ip_asns_by_ip.items():
                flat_asns = {a for s in prov_map.values() for a in s}
                if len(flat_asns) > 1:
                    conflicts.append(
                        ExternalConflictRecord(
                            session_id=session_id,
                            entity_key=ip_k,
                            conflict_kind=ConflictKind.OWNERSHIP_DISAGREEMENT,
                            source_a=", ".join(sorted(prov_map.keys())),
                            detail_a="; ".join(f"{p}={sorted(v)}" for p, v in sorted(prov_map.items())),
                            source_b="ownership_correlation",
                            detail_b="Providers report differing ASN ownership for the same IP.",
                        )
                    )

            for ent_k, verdicts in reputation_verdicts.items():
                distinct_v = {v for _, v in verdicts}
                if len(distinct_v) > 1:
                    conflicts.append(
                        ExternalConflictRecord(
                            session_id=session_id,
                            entity_key=ent_k,
                            conflict_kind=ConflictKind.CONFIDENCE_DISAGREEMENT,
                            source_a="reputation_providers",
                            detail_a="; ".join(f"{p}={v}" for p, v in verdicts),
                            source_b="multi_provider_consensus",
                            detail_b="Reputation providers disagree on flagged vs clean status.",
                        )
                    )

            for prod_k, prov_vers in versions_by_prod.items():
                flat_v = {v for s in prov_vers.values() for v in s}
                if len(flat_v) > 1:
                    conflicts.append(
                        ExternalConflictRecord(
                            session_id=session_id,
                            entity_key=prod_k,
                            conflict_kind=ConflictKind.VERSION_DISAGREEMENT,
                            source_a=",".join(sorted(prov_vers.keys())),
                            detail_a="; ".join(f"{p}={sorted(v)}" for p, v in sorted(prov_vers.items())),
                            source_b="version_comparison",
                            detail_b="Providers indexed conflicting product versions.",
                        )
                    )

            for ent_k, tlist in observed_times_by_entity.items():
                dates = {d for _, d in tlist}
                if len({p for p, _ in tlist}) > 1 and len(dates) > 1:
                    conflicts.append(
                        ExternalConflictRecord(
                            session_id=session_id,
                            entity_key=ent_k,
                            conflict_kind=ConflictKind.TIMESTAMP_DISAGREEMENT,
                            source_a=",".join(sorted({p for p, _ in tlist})),
                            detail_a="; ".join(f"{p}@{d}" for p, d in tlist),
                            source_b="temporal_alignment",
                            detail_b="Provider observations originate from distinct historical timestamps.",
                        )
                    )

        if config.enable_graph_integration is not False and deduped:
            self._project_graph(target, deduped)

        return deduped, correlations, conflicts

    @staticmethod
    def _deduplicate(results: List[ExternalIntelResult]) -> List[ExternalIntelResult]:
        seen: Set[Tuple[str, str, str]] = set()
        out: List[ExternalIntelResult] = []
        for r in results:
            key = (r.provider_id, r.data_category.value, r.normalized_entity.lower())
            if key in seen:
                continue
            seen.add(key)
            out.append(r)
        return out

    @staticmethod
    def _pull_stage38_and_39_context(target: str, ctx: Dict[str, Any]) -> None:
        clean_t = target.lower().strip()
        tech_map: Dict[str, Optional[str]] = dict(ctx.get("native_techs") or {})
        try:
            for sid, sess in list(getattr(tech_intel_service, "_sessions", {}).items()):
                if clean_t in sess.target.lower():
                    for det in sess.detections:
                        if not det.is_false_positive:
                            tech_map.setdefault(det.canonical_name.lower(), det.version_summary)
        except Exception:
            pass
        ctx["native_techs"] = tech_map

        infra_set: Set[str] = set(ctx.get("native_infra_providers") or [])
        try:
            for sess in list(getattr(infra_intel_service, "_sessions", {}).values()):
                if clean_t in sess.target.lower():
                    for c in sess.classifications:
                        if not c.is_false_positive:
                            infra_set.add(c.provider_name.lower())
        except Exception:
            pass
        ctx["native_infra_providers"] = list(infra_set)

    @staticmethod
    def _project_graph(target: str, results: List[ExternalIntelResult]) -> None:
        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []
        seen_n: Set[str] = set()

        def add_n(n: TopologyNode) -> None:
            if n.id not in seen_n:
                seen_n.add(n.id)
                nodes.append(n)

        t_nid = f"ext_tgt:{hashlib.sha256(target.encode('utf-8')).hexdigest()[:12]}"
        add_n(TopologyNode(id=t_nid, canonical_id=target, entity_type="TARGET", label=target))

        for r in results[:100]:
            e_nid = f"ext_ent:{hashlib.sha256(f'{r.provider_id}:{r.normalized_entity}'.encode('utf-8')).hexdigest()[:12]}"
            add_n(
                TopologyNode(
                    id=e_nid,
                    canonical_id=r.normalized_entity,
                    entity_type=r.data_category.value.upper(),
                    label=f"{r.normalized_entity} [{r.provider_id}]",
                    metadata={"provider_id": r.provider_id, "query_type": r.query_type.value},
                )
            )
            rel = (
                TopologyRelationshipType.DOMAIN_USES_CERTIFICATE
                if r.data_category == ProviderCategory.CERTIFICATE_TRANSPARENCY
                else TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME
            )
            edges.append(
                TopologyEdge(
                    id=f"edge_s40_{uuid.uuid4().hex[:12]}",
                    source_id=t_nid,
                    target_id=e_nid,
                    relationship_type=rel,
                    directionality=RelationshipDirection.DIRECTED,
                    evidence_type=EvidenceProvenanceType.SOURCE_REPORTED,
                    confidence=0.65,
                    metadata={"source": f"stage40:{r.provider_id}"},
                )
            )
        if nodes:
            topology_service.store_topology(target, nodes, edges)


def _extract_asn(attrs: Dict[str, Any]) -> Optional[str]:
    for key in ("asn",):
        val = attrs.get(key)
        if val:
            s = str(val).strip().upper()
            return s if s.startswith("AS") else f"AS{s}"
    asns = attrs.get("asns")
    if isinstance(asns, list) and asns:
        s = str(asns[0]).strip().upper()
        return s if s.startswith("AS") else f"AS{s}"
    au = attrs.get("autonomous_system")
    if isinstance(au, dict) and au.get("asn"):
        return f"AS{au['asn']}"
    org = str(attrs.get("org") or "")
    if org.upper().startswith("AS") and org[2:].split(" ", 1)[0].isdigit():
        return org.split(" ", 1)[0].upper()
    return None


def _is_reputation_flagged(attrs: Dict[str, Any]) -> bool:
    stats = attrs.get("last_analysis_stats")
    if isinstance(stats, dict) and int(stats.get("malicious") or 0) > 0:
        return True
    if attrs.get("abuseConfidenceScore") is not None and int(attrs.get("abuseConfidenceScore") or 0) >= 25:
        return True
    if attrs.get("pulse_count") is not None and int(attrs.get("pulse_count") or 0) > 0:
        return True
    if str(attrs.get("query_status") or "").lower() == "ok" and int(attrs.get("url_count") or 0) > 0:
        return True
    return False
