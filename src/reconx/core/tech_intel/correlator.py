"""
ReconX Stage 38 — Evidence Correlation, Confidence Scoring, Version Resolution & False-Positive Engine.
"""

from __future__ import annotations

import hashlib
from typing import Dict, List, Optional, Set, Tuple

from reconx.core.tech_intel.ingestion import RawHit
from reconx.core.tech_intel.models import (
    ConflictKind,
    ConflictingEvidencePolicy,
    DuplicateEvidencePolicy,
    FalsePositiveAction,
    FalsePositiveOverride,
    TechCategory,
    TechConflictRecord,
    TechDetectionRecord,
    TechDetectionState,
    TechEvidenceRecord,
    TechIdentity,
    TechIntelConfig,
    TechScopeAssociation,
    TechScopeLevel,
    TechVersionRecord,
    VersionPrecision,
)


class TechnologyCorrelator:
    """Aggregates multi-stage evidence cleanly without duplicate confidence inflation."""

    def correlate(
        self,
        *,
        session_id: str,
        config: TechIntelConfig,
        raw_hits: List[RawHit],
        overrides: List[FalsePositiveOverride],
        rule_catalogue_version: str = "3.8.0",
    ) -> Tuple[List[TechIdentity], List[TechDetectionRecord], List[TechConflictRecord]]:
        excluded_rules: Set[str] = {
            o.rule_id for o in overrides if o.override_action == FalsePositiveAction.EXCLUDE_RULE and o.rule_id
        }
        rejected_techs: Dict[str, FalsePositiveOverride] = {
            o.tech_id: o for o in overrides if o.override_action == FalsePositiveAction.REJECT_DETECTION and o.tech_id
        }
        alias_overrides: Dict[str, FalsePositiveOverride] = {
            o.tech_id: o for o in overrides if o.override_action in (FalsePositiveAction.CORRECT_ALIAS, FalsePositiveAction.CORRECT_CATEGORY, FalsePositiveAction.ADJUST_CONFIDENCE) and o.tech_id
        }
        rejected_ev_ids: Set[str] = {
            o.detection_id for o in overrides if o.override_action == FalsePositiveAction.REJECT_EVIDENCE and o.detection_id
        }

        catalogue_map: Dict[str, TechIdentity] = {}
        buckets: Dict[Tuple[str, str], Dict] = {}

        for ident, ev, scope_lvl, app_orig, page_url, asset_url, ep_path, ver_val in raw_hits:
            if config.enable_false_positive_filtering is not False and ev.rule_id in excluded_rules:
                ev.is_rejected = True

            catalogue_map[ident.tech_id] = ident
            bkey = (app_orig, ident.tech_id) if config.enable_evidence_correlation is not False else (app_orig, f"{ident.tech_id}::{ev.evidence_id}")

            b = buckets.setdefault(
                bkey,
                {
                    "ident": ident,
                    "app_origin": app_orig,
                    "scope_level": scope_lvl,
                    "ev_list": [],
                    "dedup_keys": set(),
                    "versions": {},
                    "pages": set(),
                    "assets": set(),
                    "endpoints": set(),
                    "assocs": {},
                },
            )

            dkey = (ev.evidence_source.value, ev.rule_id, ev.source_location, ev.extracted_version or "")
            if config.duplicate_evidence_policy == DuplicateEvidencePolicy.DEDUP_BY_SOURCE_AND_RULE:
                if dkey in b["dedup_keys"]:
                    continue
                b["dedup_keys"].add(dkey)

            if len(b["ev_list"]) < config.max_evidence_per_tech:
                ev.session_id = session_id
                b["ev_list"].append(ev)

            if page_url:
                b["pages"].add(page_url)
            if asset_url:
                b["assets"].add(asset_url)
            if ep_path:
                b["endpoints"].add(ep_path)

            akey = (scope_lvl.value, page_url or asset_url or ep_path or app_orig)
            if akey not in b["assocs"]:
                b["assocs"][akey] = TechScopeAssociation(
                    session_id=session_id,
                    scope_level=scope_lvl,
                    entity_id=hashlib.sha256(f"{app_orig}:{akey[1]}".encode("utf-8")).hexdigest()[:16],
                    entity_label=akey[1],
                    app_origin=app_orig,
                    page_url=page_url,
                    asset_url=asset_url,
                    endpoint_path=ep_path,
                    confidence=ev.confidence_contribution,
                )

            if ver_val:
                vkey = (ver_val, ev.version_precision.value, ev.source_stage, ev.source_location)
                if vkey not in b["versions"]:
                    b["versions"][vkey] = TechVersionRecord(
                        session_id=session_id,
                        tech_id=ident.tech_id,
                        original_version=ver_val,
                        normalized_version=ver_val,
                        extraction_method=ev.matching_method.value,
                        version_precision=ev.version_precision,
                        confidence=ev.confidence_contribution,
                        source_stage=ev.source_stage,
                        source_location=ev.source_location,
                    )

        detections: List[TechDetectionRecord] = []
        all_conflicts: List[TechConflictRecord] = []

        for (_app_orig, _tk), b in sorted(buckets.items(), key=lambda x: (x[0][0], x[0][1])):
            ident: TechIdentity = b["ident"]
            ev_list: List[TechEvidenceRecord] = b["ev_list"]
            active_ev = [e for e in ev_list if not e.is_rejected]

            app_origin = b["app_origin"]
            det_id = f"tdet-{hashlib.sha256(f'{session_id}:{app_origin}:{ident.tech_id}'.encode('utf-8')).hexdigest()[:12]}"
            for e in ev_list:
                e.detection_id = det_id
                if det_id in rejected_ev_ids:
                    e.is_rejected = True

            # Distinct independent evidence sources prevent duplicate score inflation
            unique_sources: Set[str] = {f"{e.source_stage}:{e.evidence_source.value}" for e in active_ev}
            max_w = max((e.confidence_contribution for e in active_ev), default=0.0)
            bonus = min(0.14, max(0, len(unique_sources) - 1) * 0.05)
            conf = round(min(0.99, max_w + bonus), 3)

            all_spoofable = bool(active_ev) and all(e.is_spoofable_signal for e in active_ev) and len(unique_sources) == 1
            if all_spoofable:
                conf = min(conf, 0.72)

            ver_recs = list(b["versions"].values())
            for vr in ver_recs:
                vr.detection_id = det_id
            distinct_versions = sorted({v.normalized_version for v in ver_recs if v.normalized_version})

            det_conflicts: List[TechConflictRecord] = []
            if len(distinct_versions) > 1:
                for vr in ver_recs:
                    vr.version_precision = VersionPrecision.CONFLICTING
                c_rec = TechConflictRecord(
                    session_id=session_id,
                    detection_id=det_id,
                    tech_id=ident.tech_id,
                    conflict_kind=ConflictKind.VERSION_CONFLICT,
                    detail_a=f"Version candidate: {distinct_versions[0]}",
                    detail_b=f"Conflicting candidate(s): {', '.join(distinct_versions[1:])}",
                    resolution_note="Conflicting version signals preserved; not silently collapsed.",
                )
                det_conflicts.append(c_rec)
                all_conflicts.append(c_rec)

            if all_spoofable and ident.category in (TechCategory.WEB_SERVER, TechCategory.REVERSE_PROXY):
                c_spf = TechConflictRecord(
                    session_id=session_id,
                    detection_id=det_id,
                    tech_id=ident.tech_id,
                    conflict_kind=ConflictKind.SPOOF_SUSPICION,
                    detail_a=f"Header-only signal for {ident.canonical_name}",
                    detail_b="No independent non-header corroboration present",
                    resolution_note="HTTP Server/X-Powered-By header alone can be altered or spoofed.",
                )
                det_conflicts.append(c_spf)
                all_conflicts.append(c_spf)

            ver_summary: Optional[str] = None
            if len(distinct_versions) == 1:
                ver_summary = distinct_versions[0]
            elif len(distinct_versions) > 1:
                ver_summary = f"conflicting ({' vs '.join(distinct_versions[:3])})"

            if not active_ev:
                d_state = TechDetectionState.INSUFFICIENT_EVIDENCE
            elif len(distinct_versions) > 1 and config.conflicting_evidence_policy == ConflictingEvidencePolicy.PRESERVE_CONFLICTING_CANDIDATES:
                d_state = TechDetectionState.CONFLICTING
            elif all_spoofable or conf < 0.60:
                d_state = TechDetectionState.WEAK_INDICATION
            elif len(unique_sources) >= 2 and (any(v.version_precision == VersionPrecision.EXPLICIT_DISCLOSED for v in ver_recs) or conf >= 0.90):
                d_state = TechDetectionState.CONFIRMED_EXPLICIT
            elif len(unique_sources) >= 2:
                d_state = TechDetectionState.STRONGLY_SUPPORTED
            elif conf >= 0.85 and not all_spoofable:
                d_state = TechDetectionState.CONFIRMED_EXPLICIT
            else:
                d_state = TechDetectionState.SUPPORTED

            is_fp = False
            fp_list: List[FalsePositiveOverride] = []
            cname = ident.canonical_name
            cat = ident.category
            if config.enable_false_positive_filtering is not False:
                if ident.tech_id in rejected_techs:
                    is_fp = True
                    d_state = TechDetectionState.REJECTED_FALSE_POSITIVE
                    fp_list.append(rejected_techs[ident.tech_id])
                if ident.tech_id in alias_overrides:
                    ov = alias_overrides[ident.tech_id]
                    fp_list.append(ov)
                    if ov.corrected_tech_name:
                        cname = ov.corrected_tech_name
                    if ov.corrected_category:
                        cat = ov.corrected_category
                    if ov.adjusted_confidence is not None:
                        conf = max(0.0, min(1.0, float(ov.adjusted_confidence)))

            if not is_fp and conf < config.min_confidence_threshold and d_state not in (TechDetectionState.CONFLICTING,):
                continue

            rules_used = sorted({e.rule_id for e in ev_list})
            srcs_used = sorted({e.evidence_source.value for e in ev_list})
            expl_parts = [
                f"Matched {len(active_ev)} signal(s) across {len(unique_sources)} independent source(s) [{', '.join(srcs_used[:4])}]",
                f"via rules [{', '.join(rules_used[:4])}]",
            ]
            if all_spoofable:
                expl_parts.append("WARNING: header-only signal (spoofable without secondary proof)")
            if det_conflicts:
                expl_parts.append(f"Conflicts detected: {len(det_conflicts)}")
            if fp_list:
                expl_parts.append(f"Researcher override(s) applied ({len(fp_list)}), raw evidence retained")

            assocs = list(b["assocs"].values())
            for a in assocs:
                a.detection_id = det_id

            detections.append(
                TechDetectionRecord(
                    detection_id=det_id,
                    session_id=session_id,
                    tech_id=ident.tech_id,
                    canonical_name=cname,
                    vendor=ident.vendor,
                    category=cat,
                    application=b["app_origin"],
                    scope_level=b["scope_level"],
                    detection_state=d_state,
                    confidence=conf,
                    confidence_explanation="; ".join(expl_parts),
                    version_summary=ver_summary,
                    version_candidates=ver_recs,
                    evidence_records=ev_list,
                    evidence_sources=srcs_used,
                    matching_rules=rules_used,
                    page_associations=sorted(b["pages"]),
                    asset_associations=sorted(b["assets"]),
                    endpoint_associations=sorted(b["endpoints"]),
                    scope_associations=assocs,
                    conflicts=det_conflicts,
                    has_conflict=bool(det_conflicts),
                    is_false_positive=is_fp,
                    is_third_party=ident.is_third_party_integration or (cat in (TechCategory.ANALYTICS_MONITORING, TechCategory.CDN_HOSTING_EDGE)),
                    false_positive_overrides=fp_list,
                    rule_version=rule_catalogue_version,
                )
            )

        # Cross-technology server contradiction detection (e.g., Nginx + Apache simultaneously on same origin)
        srv_by_app: Dict[str, List[TechDetectionRecord]] = {}
        for d in detections:
            if not d.is_false_positive and d.category == TechCategory.WEB_SERVER:
                srv_by_app.setdefault(d.application, []).append(d)
        for app_orig, s_dets in srv_by_app.items():
            if len(s_dets) > 1:
                names = [x.canonical_name for x in s_dets]
                for d in s_dets:
                    c_mx = TechConflictRecord(
                        session_id=session_id,
                        detection_id=d.detection_id,
                        tech_id=d.tech_id,
                        conflict_kind=ConflictKind.MUTUAL_EXCLUSION_CONFLICT,
                        detail_a=d.canonical_name,
                        detail_b=f"Competes with concurrent web server signals on {app_orig}: {', '.join(n for n in names if n != d.canonical_name)}",
                        resolution_note="Competing server banners preserved; verify upstream reverse-proxy vs backend origin separation.",
                    )
                    d.conflicts.append(c_mx)
                    d.has_conflict = True
                    d.detection_state = TechDetectionState.CONFLICTING
                    all_conflicts.append(c_mx)

        detections.sort(key=lambda d: (-d.confidence, d.category.value, d.canonical_name))
        return list(catalogue_map.values()), detections, all_conflicts
