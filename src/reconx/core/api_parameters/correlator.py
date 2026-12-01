"""
ReconX Stage 36 — Cross-Source Parameter Correlation, Conflict Detection
& Shared Parameter Reuse Engine.

Merges identical observations ONLY within strict same-(host, endpoint_path, method,
location, structural_path) boundaries, separates ambiguous collisions explicitly,
identifies cross-source doc/JS/URL/HTTP conflicts without over-claiming security bugs,
and groups shared reusable parameters across endpoints and API groups.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Set, Tuple

from reconx.core.api_parameters.models import (
    CaseComparisonPolicy,
    DuplicateHandlingPolicy,
    ParameterConfig,
    ParameterConflictKind,
    ParameterConflictRecord,
    ParameterCorrelationClass,
    ParameterCorrelationRecord,
    ParameterEvidenceType,
    ParameterLocation,
    ParameterRecord,
    ParameterRequiredness,
    ParameterStructuralType,
    SemanticCategory,
    SharedParameterGroup,
)
from reconx.core.api_parameters.security import classify_sensitivity


def _normalize_endpoint_path(path: str) -> str:
    p = (path or "/").strip()
    if not p.startswith("/"):
        p = "/" + p
    while "//" in p:
        p = p.replace("//", "/")
    if len(p) > 1 and p.endswith("/"):
        p = p.rstrip("/")
    return p


class ParameterCorrelator:
    """Combines, reconciles, and audits multi-source parameter inventories safely."""

    def correlate(
        self,
        raw_records: List[ParameterRecord],
        *,
        config: Optional[ParameterConfig] = None,
        session_id: str = "",
    ) -> Tuple[
        List[ParameterRecord],
        List[ParameterCorrelationRecord],
        List[ParameterConflictRecord],
        List[SharedParameterGroup],
    ]:
        cfg = config or ParameterConfig()

        # 1. Consolidate ONLY exact boundary matches:
        # (host, endpoint_path, http_method, location, normalized_name_or_orig, structural_path)
        consolidated: Dict[Tuple[str, str, str, str, str, str], ParameterRecord] = {}
        for rec in raw_records:
            ep_norm = _normalize_endpoint_path(rec.endpoint_path)
            key_name = (
                rec.normalized_name
                if cfg.case_comparison_policy == CaseComparisonPolicy.CASE_INSENSITIVE_KEY
                else rec.original_name
            )
            key = (
                rec.host.lower(),
                ep_norm,
                rec.http_method.upper() if cfg.enable_method_matching is not False else "ANY",
                rec.location.value,
                key_name,
                rec.structural_path.lower() if cfg.case_comparison_policy == CaseComparisonPolicy.CASE_INSENSITIVE_KEY else rec.structural_path,
            )

            if key not in consolidated:
                clone = rec.model_copy(deep=True)
                clone.session_id = session_id
                clone.endpoint_path = ep_norm
                for occ in clone.occurrences:
                    occ.param_key_id = clone.param_key_id
                    occ.session_id = session_id
                consolidated[key] = clone
            else:
                cur = consolidated[key]
                cur.occurrence_count += max(1, rec.occurrence_count)
                for ev in rec.evidence_types:
                    if ev not in cur.evidence_types:
                        cur.evidence_types.append(ev)
                if cur.structural_type == ParameterStructuralType.UNKNOWN and rec.structural_type != ParameterStructuralType.UNKNOWN:
                    cur.structural_type = rec.structural_type
                if not cur.declared_type and rec.declared_type:
                    cur.declared_type = rec.declared_type
                if cur.requiredness == ParameterRequiredness.UNKNOWN and rec.requiredness != ParameterRequiredness.UNKNOWN:
                    cur.requiredness = rec.requiredness
                elif rec.requiredness == ParameterRequiredness.EXPLICITLY_REQUIRED:
                    cur.requiredness = ParameterRequiredness.EXPLICITLY_REQUIRED
                if rec.confidence > cur.confidence:
                    cur.confidence = rec.confidence
                    cur.primary_evidence = rec.primary_evidence
                cur.is_deprecated = cur.is_deprecated or rec.is_deprecated
                cur.is_redacted = True

                # Preserve distinct source occurrences without collapsing duplicate counts
                for occ in rec.occurrences:
                    if (
                        cfg.duplicate_handling_policy == DuplicateHandlingPolicy.DEDUP_IDENTICAL
                        and any(o.source_stage == occ.source_stage and o.source_location == occ.source_location for o in cur.occurrences)
                    ):
                        continue
                    occ_copy = occ.model_copy(deep=True)
                    occ_copy.param_key_id = cur.param_key_id
                    occ_copy.session_id = session_id
                    cur.occurrences.append(occ_copy)

        merged_records = list(consolidated.values())

        # 2. Cross-source correlation & conflict detection grouped by (host, endpoint_path, name)
        # Never merge across hosts or applications!
        by_endpoint_name: Dict[Tuple[str, str, str], List[ParameterRecord]] = {}
        for rec in merged_records:
            name_k = rec.normalized_name if cfg.case_comparison_policy == CaseComparisonPolicy.CASE_INSENSITIVE_KEY else rec.original_name
            by_endpoint_name.setdefault((rec.host.lower(), rec.endpoint_path, name_k), []).append(rec)

        correlations: List[ParameterCorrelationRecord] = []
        conflicts: List[ParameterConflictRecord] = []

        for (host, ep_path, name_k), group in by_endpoint_name.items():
            methods = {r.http_method for r in group if r.http_method != "ANY"}
            locations = {r.location.value for r in group if r.location != ParameterLocation.UNKNOWN}
            types = {r.structural_type.value for r in group if r.structural_type != ParameterStructuralType.UNKNOWN}
            reqs = {
                r.requiredness.value for r in group
                if r.requiredness in (ParameterRequiredness.EXPLICITLY_REQUIRED, ParameterRequiredness.EXPLICITLY_OPTIONAL)
            }
            stages: Set[str] = set()
            evs: Set[ParameterEvidenceType] = set()
            for r in group:
                evs.update(r.evidence_types)
                for occ in r.occurrences:
                    stages.add(occ.source_stage)

            doc_present = ParameterEvidenceType.EXPLICITLY_DOCUMENTED in evs or ParameterEvidenceType.EXTRACTED_FROM_REQUEST_BODY in evs
            js_present = ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS in evs
            url_present = ParameterEvidenceType.EXPLICITLY_PRESENT_IN_URL in evs
            http_present = ParameterEvidenceType.EXPLICITLY_OBSERVED_IN_HTTP in evs
            hist_present = evs == {ParameterEvidenceType.HISTORICAL_ONLY}

            reasons: List[str] = []
            cls = ParameterCorrelationClass.EXACT_MATCH
            conf = 0.90

            # Ambiguous multi-record match (e.g. multiple concrete/incompatible structural paths or methods without auto-merge)
            if len(group) > 1 and (len(locations) > 1 or len(methods) > 1 or len({r.structural_path for r in group}) > 1):
                if len(locations) > 1 and cfg.enable_location_matching is not False:
                    cls = ParameterCorrelationClass.LOCATION_CONFLICT
                    conf = 0.65
                    reasons.append(f"Location divergence across sources: {sorted(locations)}")
                    conflicts.append(
                        ParameterConflictRecord(
                            session_id=session_id,
                            endpoint_path=ep_path,
                            http_method=",".join(sorted(methods)) or "ANY",
                            param_name=name_k,
                            conflict_kind=ParameterConflictKind.LOCATION_CONFLICT,
                            source_a=group[0].primary_evidence.value,
                            source_b=group[-1].primary_evidence.value,
                            detail_a=group[0].location.value,
                            detail_b=group[-1].location.value,
                        )
                    )
                elif len(methods) > 1 and cfg.enable_method_matching is not False:
                    cls = ParameterCorrelationClass.METHOD_CONFLICT
                    conf = 0.62
                    reasons.append(f"HTTP method divergence: {sorted(methods)}")
                elif cfg.enable_ambiguity_preservation is not False:
                    cls = ParameterCorrelationClass.AMBIGUOUS_MATCH
                    conf = 0.55
                    reasons.append(f"Multiple distinct records retained separately ({len(group)} candidates)")
            elif len(types) > 1 and cfg.enable_type_conflict_detection is not False:
                cls = ParameterCorrelationClass.TYPE_CONFLICT
                conf = 0.70
                reasons.append(f"Conflicting structural types: {sorted(types)}")
                conflicts.append(
                    ParameterConflictRecord(
                        session_id=session_id,
                        endpoint_path=ep_path,
                        http_method=",".join(sorted(methods)) or "ANY",
                        param_name=name_k,
                        conflict_kind=ParameterConflictKind.TYPE_CONFLICT,
                        source_a="documentation_or_source_a",
                        source_b="observation_or_source_b",
                        detail_a=sorted(types)[0],
                        detail_b=sorted(types)[-1],
                    )
                )
            elif len(stages) == 1:
                if doc_present and not (js_present or url_present or http_present):
                    cls = ParameterCorrelationClass.ENDPOINT_LEVEL_MATCH
                    conf = 0.95
                    reasons.append("Documented in spec only (unobserved in runtime/JS traffic)")
                elif hist_present:
                    cls = ParameterCorrelationClass.NO_MATCH
                    conf = 0.70
                    reasons.append("Historical archive evidence only")
                else:
                    cls = ParameterCorrelationClass.STRONG_NORMALIZED_MATCH if any("." in r.structural_path or "[" in r.structural_path for r in group) else ParameterCorrelationClass.ENDPOINT_LEVEL_MATCH
                    conf = 0.82
                    reasons.append(f"Single-stage observation ({', '.join(sorted(stages))})")
            else:
                cls = ParameterCorrelationClass.STRUCTURAL_PATH_MATCH if any("." in r.structural_path for r in group) else ParameterCorrelationClass.EXACT_MATCH
                conf = 0.96
                reasons.append(f"Multi-source corroboration across {', '.join(sorted(stages))}")

            if len(reqs) > 1 and cfg.enable_type_conflict_detection is not False:
                conflicts.append(
                    ParameterConflictRecord(
                        session_id=session_id,
                        endpoint_path=ep_path,
                        http_method=",".join(sorted(methods)) or "ANY",
                        param_name=name_k,
                        conflict_kind=ParameterConflictKind.REQUIREDNESS_CONFLICT,
                        source_a="source_a",
                        source_b="source_b",
                        detail_a=sorted(reqs)[0],
                        detail_b=sorted(reqs)[-1],
                    )
                )

            # Section 10.1 Cross-Source Comparison Findings (strictly descriptive, non-vulnerability)
            ep_m_lbl = ",".join(sorted(methods)) or "ANY"
            if doc_present and not (js_present or url_present or http_present):
                conflicts.append(
                    ParameterConflictRecord(
                        session_id=session_id,
                        endpoint_path=ep_path,
                        http_method=ep_m_lbl,
                        param_name=name_k,
                        conflict_kind=ParameterConflictKind.DOCUMENTED_UNOBSERVED,
                        source_a="stage35_spec",
                        source_b="runtime_or_js",
                        detail_a="Documented in specification",
                        detail_b="Not observed in current JS/crawl/HTTP evidence",
                    )
                )
            if (url_present or http_present) and not doc_present and any(r.location != ParameterLocation.HEADER for r in group):
                conflicts.append(
                    ParameterConflictRecord(
                        session_id=session_id,
                        endpoint_path=ep_path,
                        http_method=ep_m_lbl,
                        param_name=name_k,
                        conflict_kind=ParameterConflictKind.OBSERVED_UNDOCUMENTED,
                        source_a="collected_url_or_http",
                        source_b="stage35_spec",
                        detail_a="Present in collected URL/HTTP evidence",
                        detail_b="Absent from discovered OpenAPI/Swagger specs",
                    )
                )
            if js_present and not doc_present:
                conflicts.append(
                    ParameterConflictRecord(
                        session_id=session_id,
                        endpoint_path=ep_path,
                        http_method=ep_m_lbl,
                        param_name=name_k,
                        conflict_kind=ParameterConflictKind.JS_ABSENT_FROM_SPEC,
                        source_a="javascript",
                        source_b="stage35_spec",
                        detail_a="Referenced in client-side JavaScript",
                        detail_b="Absent from API specification",
                    )
                )
            if url_present and not js_present:
                conflicts.append(
                    ParameterConflictRecord(
                        session_id=session_id,
                        endpoint_path=ep_path,
                        http_method=ep_m_lbl,
                        param_name=name_k,
                        conflict_kind=ParameterConflictKind.URL_ABSENT_FROM_JS,
                        source_a="crawled_or_archive_url",
                        source_b="javascript",
                        detail_a="Present in crawled/URL evidence",
                        detail_b="Not referenced in collected JavaScript AST/bundles",
                    )
                )
            if hist_present:
                conflicts.append(
                    ParameterConflictRecord(
                        session_id=session_id,
                        endpoint_path=ep_path,
                        http_method=ep_m_lbl,
                        param_name=name_k,
                        conflict_kind=ParameterConflictKind.HISTORICAL_ONLY,
                        source_a="stage27_archive",
                        source_b="current_sources",
                        detail_a="Found in historical URL archive",
                        detail_b="Not observed in active sources",
                    )
                )

            if conf >= cfg.min_confidence_threshold:
                correlations.append(
                    ParameterCorrelationRecord(
                        session_id=session_id,
                        endpoint_path=ep_path,
                        http_method=ep_m_lbl,
                        param_name=name_k,
                        classification=cls,
                        confidence=round(conf, 3),
                        source_stages=sorted(stages),
                        doc_present=doc_present,
                        js_present=js_present,
                        url_present=url_present,
                        http_present=http_present,
                        historical_present=hist_present,
                        candidate_ids=[r.param_key_id for r in group],
                        reasons=reasons,
                    )
                )

        # 3. Shared Parameter Catalogue across endpoints/applications
        shared_groups = self.build_shared_catalogue(merged_records, session_id=session_id)
        return merged_records, correlations, conflicts, shared_groups

    @staticmethod
    def build_shared_catalogue(
        records: List[ParameterRecord],
        *,
        session_id: str = "",
    ) -> List[SharedParameterGroup]:
        grouped: Dict[str, List[ParameterRecord]] = {}
        for r in records:
            grouped.setdefault(r.normalized_name, []).append(r)

        shared: List[SharedParameterGroup] = []
        for norm_name, items in sorted(grouped.items()):
            endpoints = sorted({f"{i.http_method} {i.host}{i.endpoint_path}" for i in items})
            apps = sorted({i.application for i in items})
            locs = sorted({i.location.value for i in items})
            api_grps = sorted({i.api_group for i in items if i.api_group})
            sem_cat = items[0].semantic_category
            if sem_cat == SemanticCategory.UNKNOWN:
                for it in items:
                    if it.semantic_category != SemanticCategory.UNKNOWN:
                        sem_cat = it.semantic_category
                        break
            if len(endpoints) > 1 or len(apps) > 1 or sem_cat != SemanticCategory.UNKNOWN:
                shared.append(
                    SharedParameterGroup(
                        session_id=session_id,
                        normalized_name=norm_name,
                        semantic_category=sem_cat,
                        endpoint_count=len(endpoints),
                        application_count=len(apps),
                        endpoints=endpoints[:100],
                        api_groups=api_grps,
                        locations=locs,
                        evidence_confidence=max((i.confidence for i in items), default=0.7),
                    )
                )
        return shared
