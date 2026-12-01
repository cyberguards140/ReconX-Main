"""
ReconX Stage 45 — Deterministic Snapshot Comparison, Graph History & Timeline Builder.

Implements the 15-step comparison workflow:
Validate IDs -> Scope/Target Check -> Completeness Qualification -> Load Canonical States
-> Presence/Absence/Reappearance -> Attribute Semantic Diff -> Content Hash Diff
-> Stage 44 Relationship Evolution -> Priority Triage -> Bounded Change Intervals
-> Historical Graph Delta -> Deterministic Change Event Persistence.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from reconx.core.evolution.attributes import AttributeComparator
from reconx.core.evolution.models import (
    AttributeDeltaRecord,
    ChangeEventRecord,
    ChangeFamily,
    ChangeType,
    ComparisonResultRecord,
    EVOLUTION_ENGINE_VERSION,
    EvolutionConfig,
    HistoricalGraphDelta,
    PresenceState,
    PriorityClass,
    SnapshotEntityEntry,
    SnapshotRecord,
    SnapshotRelationshipEntry,
)
from reconx.core.evolution.presence import PresenceAndAbsenceEvaluator
from reconx.core.evolution.priority import ChangePrioritizer
from reconx.core.evolution.security import redact_secrets_from_text, stable_digest, verify_snapshot_compatibility


def _confidence_label(score: float) -> str:
    if score >= 0.85:
        return "high"
    if score >= 0.60:
        return "moderate"
    return "low"


def _cid_change_id(comparison_id: str, canonical_id: str, ct: ChangeType, attr: str = "") -> str:
    return f"chg_{stable_digest(f'{comparison_id}:{canonical_id}:{ct.value}:{attr}', 20)}"


class SnapshotComparisonEngine:
    """Executes deterministic historical state comparison across two compatible snapshots."""

    @staticmethod
    def compare(
        *,
        baseline: SnapshotRecord,
        baseline_entities: List[SnapshotEntityEntry],
        baseline_rels: List[SnapshotRelationshipEntry],
        current: SnapshotRecord,
        current_entities: List[SnapshotEntityEntry],
        current_rels: List[SnapshotRelationshipEntry],
        cfg: EvolutionConfig,
        prior_absence_map: Optional[Dict[str, Dict[str, Any]]] = None,
        consecutive_misses_map: Optional[Dict[str, int]] = None,
        entity_focus: Optional[str] = None,
        app_focus: Optional[str] = None,
    ) -> Tuple[
        ComparisonResultRecord,
        List[ChangeEventRecord],
        List[AttributeDeltaRecord],
        HistoricalGraphDelta,
        List[Dict[str, Any]],  # presence records for current comparison context
    ]:
        compat_status, compat_warnings = verify_snapshot_compatibility(
            baseline,
            current,
            reject_incompatible_scopes=cfg.reject_incompatible_scopes,
            compare_complete_only=cfg.compare_complete_only,
        )

        ws = current.workspace_id
        comp_seed = f"{ws}:{baseline.snapshot_id}:{current.snapshot_id}:{EVOLUTION_ENGINE_VERSION}:{cfg.absence_policy}:{cfg.priority_profile}"
        comp_id = f"hcmp_{stable_digest(comp_seed, 16)}" if cfg.idempotent_comparisons else f"hcmp_{stable_digest(f'{comp_seed}:{datetime.now(timezone.utc).isoformat()}', 16)}"

        # Apply category filters cleanly
        ent_cats = None if cfg.entity_categories in ("", "all") else {x.strip().lower() for x in cfg.entity_categories.split(",") if x.strip()}
        chg_cats = None if cfg.change_categories in ("", "all") else {x.strip().lower() for x in cfg.change_categories.split(",") if x.strip()}

        def _ent_ok(e: SnapshotEntityEntry) -> bool:
            if ent_cats and e.entity_type.lower() not in ent_cats:
                return False
            if entity_focus and entity_focus.strip().lower() not in e.canonical_value.lower() and entity_focus.strip().lower() != e.canonical_id.lower():
                return False
            if app_focus:
                af = app_focus.strip().lower()
                if af not in e.canonical_value.lower() and af != str(e.attributes.get("application", "")).lower():
                    return False
            return True

        base_map: Dict[str, SnapshotEntityEntry] = {e.canonical_id: e for e in baseline_entities if _ent_ok(e)}
        curr_map: Dict[str, SnapshotEntityEntry] = {e.canonical_id: e for e in current_entities if _ent_ok(e)}

        base_cids = set(base_map.keys())
        curr_cids = set(curr_map.keys())
        prior_abs = prior_absence_map or {}
        miss_counts = consecutive_misses_map or {}

        changes: List[ChangeEventRecord] = []
        attr_deltas: List[AttributeDeltaRecord] = []
        presence_updates: List[Dict[str, Any]] = []

        # Bounded observation interval between baseline and current collections
        interval_start = baseline.collection_ended_at
        interval_end = current.collection_started_at

        new_cnt = 0
        prev_known_cnt = 0
        no_obs_cnt = 0
        pot_abs_cnt = 0
        conf_abs_cnt = 0
        reappear_cnt = 0
        attr_chg_cnt = 0
        content_chg_cnt = 0
        rel_chg_cnt = 0
        priority_counts: Dict[str, int] = {}

        added_nodes_g: List[Dict[str, Any]] = []
        no_obs_nodes_g: List[Dict[str, Any]] = []
        reappeared_nodes_g: List[Dict[str, Any]] = []

        def _record_priority(p: PriorityClass) -> None:
            priority_counts[p.value] = priority_counts.get(p.value, 0) + 1

        # 1. Present in Current (New, Reappeared, Retained + Attribute/Content Diff)
        for cid in sorted(curr_cids):
            ce = curr_map[cid]
            in_base = cid in base_cids
            pres, ct_pres, expl_pres = PresenceAndAbsenceEvaluator.classify_present_entity(
                canonical_id=cid,
                entity=ce,
                in_baseline=in_base,
                prior_absence_record=prior_abs.get(cid),
            )
            presence_updates.append({
                "canonical_id": cid,
                "entity_type": ce.entity_type,
                "canonical_value": ce.canonical_value,
                "presence_state": pres.value,
                "absence_evidence_notes": expl_pres,
                "consecutive_missing_complete_runs": 0,
                "observed_at": ce.observed_at,
            })

            if pres == PresenceState.REAPPEARED and cfg.enable_reappearance_detection and cfg.enable_entity_presence_diff:
                reappear_cnt += 1
                fam = ChangeFamily.NETWORK if ce.entity_type.lower() in ("port", "network_service") else ChangeFamily.ASSET_LIFECYCLE
                p_cls, p_rsn = ChangePrioritizer.assess_priority(
                    change_family=fam, change_type=ct_pres or ChangeType.REAPPEARED_ASSET,
                    entity_type=ce.entity_type, entity_value=ce.canonical_value, cfg=cfg, confidence=ce.confidence,
                )
                if not chg_cats or fam.value in chg_cats:
                    _record_priority(p_cls)
                    reappeared_nodes_g.append({"canonical_id": cid, "entity_type": ce.entity_type, "value": ce.canonical_value})
                    changes.append(ChangeEventRecord(
                        change_id=_cid_change_id(comp_id, cid, ct_pres or ChangeType.REAPPEARED_ASSET),
                        comparison_id=comp_id, workspace_id=ws, target_scope=current.target_scope,
                        canonical_id=cid, entity_type=ce.entity_type, entity_value=ce.canonical_value,
                        change_family=fam, change_type=ct_pres or ChangeType.REAPPEARED_ASSET,
                        presence_transition=f"{prior_abs.get(cid, {}).get('presence_state', 'absent')} -> reappeared",
                        priority_class=p_cls, priority_reason=p_rsn,
                        before_value=str(prior_abs.get(cid, {}).get("presence_state", "not_observed")),
                        after_value=ce.canonical_value,
                        confidence_score=ce.confidence, confidence_label=_confidence_label(ce.confidence),
                        assessment_explanation=redact_secrets_from_text(expl_pres),
                        evidence_refs=ce.obs_ref_ids if cfg.include_evidence_refs else [],
                        source_tools=ce.source_tools,
                        current_obs_at=ce.observed_at, current_collected_at=ce.collected_at,
                        change_interval_start=interval_start, change_interval_end=interval_end,
                    ))
            elif pres == PresenceState.NEWLY_OBSERVED and cfg.enable_entity_presence_diff:
                new_cnt += 1
                fam = ChangeFamily.DOMAIN_DNS if ce.entity_type.lower() in ("hostname", "subdomain", "root_domain", "dns_record") else (
                    ChangeFamily.NETWORK if ce.entity_type.lower() in ("port", "network_service", "ipv4", "ipv6") else (
                        ChangeFamily.TECHNOLOGY if ce.entity_type.lower() == "technology" else (
                            ChangeFamily.JAVASCRIPT_API if ce.entity_type.lower() in ("js_asset", "api_endpoint") else ChangeFamily.ASSET_LIFECYCLE
                        )
                    )
                )
                p_cls, p_rsn = ChangePrioritizer.assess_priority(
                    change_family=fam, change_type=ct_pres or ChangeType.NEW_ASSET,
                    entity_type=ce.entity_type, entity_value=ce.canonical_value, cfg=cfg, confidence=ce.confidence,
                )
                if not chg_cats or fam.value in chg_cats:
                    _record_priority(p_cls)
                    added_nodes_g.append({"canonical_id": cid, "entity_type": ce.entity_type, "value": ce.canonical_value})
                    changes.append(ChangeEventRecord(
                        change_id=_cid_change_id(comp_id, cid, ct_pres or ChangeType.NEW_ASSET),
                        comparison_id=comp_id, workspace_id=ws, target_scope=current.target_scope,
                        canonical_id=cid, entity_type=ce.entity_type, entity_value=ce.canonical_value,
                        change_family=fam, change_type=ct_pres or ChangeType.NEW_ASSET,
                        presence_transition="none -> newly_observed",
                        priority_class=p_cls, priority_reason=p_rsn,
                        before_value=None, after_value=ce.canonical_value,
                        confidence_score=ce.confidence, confidence_label=_confidence_label(ce.confidence),
                        assessment_explanation=redact_secrets_from_text(expl_pres),
                        evidence_refs=ce.obs_ref_ids if cfg.include_evidence_refs else [],
                        source_tools=ce.source_tools,
                        current_obs_at=ce.observed_at, current_collected_at=ce.collected_at,
                        change_interval_start=interval_start, change_interval_end=interval_end,
                    ))
            elif in_base:
                prev_known_cnt += 1
                be = base_map[cid]
                if cfg.enable_attribute_diff and ce.confidence >= cfg.min_confidence:
                    deltas = AttributeComparator.compare_entity_attributes(
                        comparison_id=comp_id,
                        canonical_id=cid,
                        entity_type=ce.entity_type,
                        before_attrs=be.attributes,
                        after_attrs=ce.attributes,
                        before_hash=be.content_hash,
                        after_hash=ce.content_hash,
                        before_confidence=be.confidence,
                        after_confidence=ce.confidence,
                        enable_semantic_dns=cfg.enable_semantic_dns_diff,
                        enable_semantic_network=cfg.enable_semantic_network_diff,
                        enable_semantic_web=cfg.enable_semantic_web_diff,
                        enable_content_hash=cfg.enable_content_hash_comparison,
                    )
                    for fam, ct_attr, arec, aexpl in deltas:
                        if fam == ChangeFamily.TECHNOLOGY and not cfg.enable_tech_lifecycle_history:
                            continue
                        if fam == ChangeFamily.INFRASTRUCTURE and not cfg.enable_infra_certificate_diff:
                            continue
                        if fam == ChangeFamily.JAVASCRIPT_API and not cfg.enable_js_api_schema_diff and arec.attribute_name != "content_hash":
                            continue
                        if chg_cats and fam.value not in chg_cats:
                            continue
                        attr_chg_cnt += 1
                        if arec.comparison_mode == "content_hash":
                            content_chg_cnt += 1
                        p_cls, p_rsn = ChangePrioritizer.assess_priority(
                            change_family=fam, change_type=ct_attr,
                            entity_type=ce.entity_type, entity_value=ce.canonical_value, cfg=cfg, confidence=ce.confidence,
                        )
                        _record_priority(p_cls)
                        chg_id = _cid_change_id(comp_id, cid, ct_attr, arec.attribute_name)
                        arec.change_id = chg_id
                        attr_deltas.append(arec)
                        changes.append(ChangeEventRecord(
                            change_id=chg_id, comparison_id=comp_id, workspace_id=ws, target_scope=current.target_scope,
                            canonical_id=cid, entity_type=ce.entity_type, entity_value=ce.canonical_value,
                            change_family=fam, change_type=ct_attr,
                            presence_transition="present -> present (modified)",
                            priority_class=p_cls, priority_reason=p_rsn,
                            before_value=redact_secrets_from_text(str(arec.before_value)),
                            after_value=redact_secrets_from_text(str(arec.after_value)),
                            changed_attribute=arec.attribute_name,
                            semantic_diff={"mode": arec.comparison_mode, "before": arec.before_value, "after": arec.after_value},
                            confidence_score=ce.confidence, confidence_label=_confidence_label(ce.confidence),
                            assessment_explanation=redact_secrets_from_text(aexpl),
                            evidence_refs=sorted(set(be.obs_ref_ids + ce.obs_ref_ids)) if cfg.include_evidence_refs else [],
                            source_tools=sorted(set(be.source_tools + ce.source_tools)),
                            baseline_obs_at=be.observed_at, current_obs_at=ce.observed_at,
                            baseline_collected_at=be.collected_at, current_collected_at=ce.collected_at,
                            change_interval_start=interval_start, change_interval_end=interval_end,
                        ))

        # 2. Missing from Current (Present in Baseline -> Absence / Collection-Incomplete Evaluation)
        for cid in sorted(base_cids - curr_cids):
            be = base_map[cid]
            pres, ct_abs, expl_abs = PresenceAndAbsenceEvaluator.classify_missing_entity(
                entity=be, baseline=baseline, current=current, cfg=cfg,
                prior_consecutive_misses=miss_counts.get(cid, 0),
            )
            misses_after = (miss_counts.get(cid, 0) + 1) if current.completeness_state.value == "complete" else miss_counts.get(cid, 0)
            presence_updates.append({
                "canonical_id": cid,
                "entity_type": be.entity_type,
                "canonical_value": be.canonical_value,
                "presence_state": pres.value,
                "absence_evidence_notes": expl_abs,
                "consecutive_missing_complete_runs": misses_after,
                "observed_at": be.observed_at,
            })
            if pres == PresenceState.POTENTIALLY_ABSENT:
                pot_abs_cnt += 1
            elif pres == PresenceState.CONFIRMED_ABSENT:
                conf_abs_cnt += 1
            else:
                no_obs_cnt += 1

            no_obs_nodes_g.append({"canonical_id": cid, "entity_type": be.entity_type, "value": be.canonical_value, "state": pres.value})
            if cfg.enable_entity_presence_diff:
                fam = ChangeFamily.ASSET_LIFECYCLE
                p_cls, p_rsn = ChangePrioritizer.assess_priority(
                    change_family=fam, change_type=ct_abs,
                    entity_type=be.entity_type, entity_value=be.canonical_value, cfg=cfg, confidence=be.confidence,
                )
                if not chg_cats or fam.value in chg_cats:
                    _record_priority(p_cls)
                    changes.append(ChangeEventRecord(
                        change_id=_cid_change_id(comp_id, cid, ct_abs),
                        comparison_id=comp_id, workspace_id=ws, target_scope=current.target_scope,
                        canonical_id=cid, entity_type=be.entity_type, entity_value=be.canonical_value,
                        change_family=fam, change_type=ct_abs,
                        presence_transition=f"present -> {pres.value}",
                        priority_class=p_cls, priority_reason=p_rsn,
                        before_value=be.canonical_value, after_value=pres.value,
                        confidence_score=be.confidence, confidence_label=_confidence_label(be.confidence),
                        assessment_explanation=redact_secrets_from_text(expl_abs),
                        evidence_refs=be.obs_ref_ids if cfg.include_evidence_refs else [],
                        source_tools=be.source_tools,
                        baseline_obs_at=be.observed_at, baseline_collected_at=be.collected_at,
                        current_collected_at=current.collection_started_at,
                        change_interval_start=interval_start, change_interval_end=interval_end,
                    ))

        # 3. Stage 44 Relationship History Comparison & Graph Delta
        added_edges_g: List[Dict[str, Any]] = []
        changed_edges_g: List[Dict[str, Any]] = []
        no_obs_edges_g: List[Dict[str, Any]] = []
        restored_edges_g: List[Dict[str, Any]] = []
        conf_deltas_g: List[Dict[str, Any]] = []

        if cfg.enable_stage44_relationship_diff:
            b_rel_map = {r.relationship_id: r for r in baseline_rels}
            c_rel_map = {r.relationship_id: r for r in current_rels}
            for rid in sorted(set(c_rel_map.keys()) - set(b_rel_map.keys())):
                cr = c_rel_map[rid]
                rel_chg_cnt += 1
                added_edges_g.append(cr.model_dump(mode="json"))
                p_cls, p_rsn = ChangePrioritizer.assess_priority(
                    change_family=ChangeFamily.RELATIONSHIP, change_type=ChangeType.NEW_RELATIONSHIP,
                    entity_type=cr.relationship_type, entity_value=f"{cr.source_value} -> {cr.target_value}",
                    cfg=cfg, confidence=cr.confidence_score,
                )
                if not chg_cats or ChangeFamily.RELATIONSHIP.value in chg_cats:
                    _record_priority(p_cls)
                    changes.append(ChangeEventRecord(
                        change_id=_cid_change_id(comp_id, rid, ChangeType.NEW_RELATIONSHIP),
                        comparison_id=comp_id, workspace_id=ws, target_scope=current.target_scope,
                        canonical_id=rid, entity_type=cr.relationship_type,
                        entity_value=f"{cr.source_value} -[{cr.relationship_type}]-> {cr.target_value}",
                        change_family=ChangeFamily.RELATIONSHIP, change_type=ChangeType.NEW_RELATIONSHIP,
                        presence_transition="none -> active", priority_class=p_cls, priority_reason=p_rsn,
                        before_value=None, after_value=cr.state,
                        confidence_score=cr.confidence_score, confidence_label=_confidence_label(cr.confidence_score),
                        assessment_explanation=f"New Stage 44 relationship observed ({cr.epistemic_class}).",
                        evidence_refs=cr.evidence_refs if cfg.include_evidence_refs else [],
                        change_interval_start=interval_start, change_interval_end=interval_end,
                    ))

            for rid in sorted(set(b_rel_map.keys()) & set(c_rel_map.keys())):
                br, cr = b_rel_map[rid], c_rel_map[rid]
                delta_c = round(cr.confidence_score - br.confidence_score, 4)
                if abs(delta_c) >= 0.05 or cr.state != br.state or cr.independent_source_count != br.independent_source_count:
                    rel_chg_cnt += 1
                    changed_edges_g.append({"relationship_id": rid, "before_state": br.state, "after_state": cr.state, "confidence_delta": delta_c})
                    conf_deltas_g.append({"relationship_id": rid, "before": br.confidence_score, "after": cr.confidence_score, "delta": delta_c})
                    if cr.state == "restored" or (br.state != "active" and cr.state == "active"):
                        ct_rel = ChangeType.RELATIONSHIP_RESTORED
                        restored_edges_g.append(cr.model_dump(mode="json"))
                    elif cr.state == "conflicting":
                        ct_rel = ChangeType.RELATIONSHIP_CONTRADICTED
                    elif cr.independent_source_count > br.independent_source_count:
                        ct_rel = ChangeType.RELATIONSHIP_CORROBORATED
                    elif delta_c >= 0.05:
                        ct_rel = ChangeType.RELATIONSHIP_CONFIDENCE_INCREASED
                    else:
                        ct_rel = ChangeType.RELATIONSHIP_CONFIDENCE_DECREASED
                    p_cls, p_rsn = ChangePrioritizer.assess_priority(
                        change_family=ChangeFamily.RELATIONSHIP, change_type=ct_rel,
                        entity_type=cr.relationship_type, entity_value=f"{cr.source_value} -> {cr.target_value}",
                        cfg=cfg, confidence=cr.confidence_score,
                    )
                    if not chg_cats or ChangeFamily.RELATIONSHIP.value in chg_cats:
                        _record_priority(p_cls)
                        changes.append(ChangeEventRecord(
                            change_id=_cid_change_id(comp_id, rid, ct_rel),
                            comparison_id=comp_id, workspace_id=ws, target_scope=current.target_scope,
                            canonical_id=rid, entity_type=cr.relationship_type,
                            entity_value=f"{cr.source_value} -[{cr.relationship_type}]-> {cr.target_value}",
                            change_family=ChangeFamily.RELATIONSHIP, change_type=ct_rel,
                            presence_transition=f"{br.state} -> {cr.state}", priority_class=p_cls, priority_reason=p_rsn,
                            before_value=f"{br.state} ({br.confidence_score:.2f})", after_value=f"{cr.state} ({cr.confidence_score:.2f})",
                            confidence_score=cr.confidence_score, confidence_label=_confidence_label(cr.confidence_score),
                            assessment_explanation=f"Relationship state/confidence evolved cleanly ({br.confidence_score:.2f} -> {cr.confidence_score:.2f}).",
                            evidence_refs=cr.evidence_refs if cfg.include_evidence_refs else [],
                            change_interval_start=interval_start, change_interval_end=interval_end,
                        ))

            for rid in sorted(set(b_rel_map.keys()) - set(c_rel_map.keys())):
                br = b_rel_map[rid]
                rel_chg_cnt += 1
                no_obs_edges_g.append(br.model_dump(mode="json"))
                if not chg_cats or ChangeFamily.RELATIONSHIP.value in chg_cats:
                    p_cls, p_rsn = ChangePrioritizer.assess_priority(
                        change_family=ChangeFamily.RELATIONSHIP, change_type=ChangeType.RELATIONSHIP_NO_LONGER_OBSERVED,
                        entity_type=br.relationship_type, entity_value=f"{br.source_value} -> {br.target_value}",
                        cfg=cfg, confidence=br.confidence_score,
                    )
                    _record_priority(p_cls)
                    changes.append(ChangeEventRecord(
                        change_id=_cid_change_id(comp_id, rid, ChangeType.RELATIONSHIP_NO_LONGER_OBSERVED),
                        comparison_id=comp_id, workspace_id=ws, target_scope=current.target_scope,
                        canonical_id=rid, entity_type=br.relationship_type,
                        entity_value=f"{br.source_value} -[{br.relationship_type}]-> {br.target_value}",
                        change_family=ChangeFamily.RELATIONSHIP, change_type=ChangeType.RELATIONSHIP_NO_LONGER_OBSERVED,
                        presence_transition="active -> not_observed_latest", priority_class=p_cls, priority_reason=p_rsn,
                        before_value=br.state, after_value="not_observed_latest",
                        confidence_score=br.confidence_score, confidence_label=_confidence_label(br.confidence_score),
                        assessment_explanation="Relationship not observed in current snapshot; historical record preserved.",
                        change_interval_start=interval_start, change_interval_end=interval_end,
                    ))

        graph_delta = HistoricalGraphDelta(
            comparison_id=comp_id,
            workspace_id=ws,
            baseline_snapshot_id=baseline.snapshot_id,
            current_snapshot_id=current.snapshot_id,
            added_nodes=added_nodes_g[:500],
            no_longer_observed_nodes=no_obs_nodes_g[:500],
            reappeared_nodes=reappeared_nodes_g[:500],
            added_edges=added_edges_g[:500],
            changed_edges=changed_edges_g[:500],
            no_longer_observed_edges=no_obs_edges_g[:500],
            restored_edges=restored_edges_g[:500],
            confidence_deltas=conf_deltas_g[:500],
        )

        warn_txt = " ".join(compat_warnings) if compat_warnings else None
        summary = (
            f"Comparison {baseline.snapshot_id} -> {current.snapshot_id}: "
            f"+{new_cnt} new, {reappear_cnt} reappeared, {no_obs_cnt} no longer observed "
            f"({pot_abs_cnt} potentially absent, {conf_abs_cnt} confirmed absent), "
            f"{attr_chg_cnt} attribute diffs ({content_chg_cnt} content hashes), "
            f"{rel_chg_cnt} relationship changes, {prev_known_cnt} retained."
        )
        comp_rec = ComparisonResultRecord(
            comparison_id=comp_id,
            workspace_id=ws,
            target_scope=current.target_scope,
            scope_definition_ref=current.scope_definition_ref,
            baseline_snapshot_id=baseline.snapshot_id,
            current_snapshot_id=current.snapshot_id,
            compatibility_status=compat_status,
            completeness_warning=warn_txt,
            missing_sources=sorted(set(current.missing_sources + baseline.missing_sources)),
            total_changes=len(changes),
            new_assets_count=new_cnt,
            previously_known_count=prev_known_cnt,
            no_longer_observed_count=no_obs_cnt,
            potentially_absent_count=pot_abs_cnt,
            confirmed_absent_count=conf_abs_cnt,
            reappeared_count=reappear_cnt,
            attribute_changes_count=attr_chg_cnt,
            content_changes_count=content_chg_cnt,
            relationship_changes_count=rel_chg_cnt,
            priority_counts=priority_counts,
            summary=summary,
            summary_data={"warnings": compat_warnings, "interval": [interval_start.isoformat(), interval_end.isoformat()]},
        )
        return comp_rec, changes, attr_deltas, graph_delta, presence_updates
