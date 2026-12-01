"""
ReconX Stage 44 — Historical Correlation & Temporal Intelligence Engine.

Tracks full temporal lifecycle events (newly_discovered, corroborated,
confidence_increased, confidence_decreased, changed, no_longer_observed,
contradicted, superseded, restored, expired) while never deleting a relationship
merely because a single scan did not re-observe it.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from reconx.core.correlation.models import (
    CorrelationConfig,
    HistoricalEventType,
    HistoricalStateRecord,
    RelationshipRecord,
    RelationshipState,
)


class TemporalCorrelationTracker:
    """Computes state transitions and snapshot diffs across time-aware relationship networks."""

    @staticmethod
    def classify_transition(
        *,
        workspace_id: str,
        previous: Optional[RelationshipRecord],
        current: RelationshipRecord,
        job_id: Optional[str] = None,
    ) -> HistoricalStateRecord:
        if previous is None:
            return HistoricalStateRecord(
                workspace_id=workspace_id,
                relationship_id=current.relationship_id,
                event_type=HistoricalEventType.NEWLY_DISCOVERED,
                previous_state=None,
                new_state=current.relationship_state.value,
                previous_confidence=None,
                new_confidence=current.confidence_score,
                reason=f"Newly correlated via {current.rule_id} ({current.epistemic_class.value}).",
                job_id=job_id,
            )

        was_absent = previous.relationship_state in (
            RelationshipState.NOT_OBSERVED_LATEST,
            RelationshipState.CONFIRMED_REMOVED,
            RelationshipState.EXPIRED,
            RelationshipState.PROVIDER_WITHDRAWN,
            RelationshipState.SOURCE_UNAVAILABLE,
        )
        if was_absent and current.relationship_state in (RelationshipState.ACTIVE, RelationshipState.CORROBORATED):
            ev = HistoricalEventType.RESTORED
            reason = f"Previously '{previous.relationship_state.value}' relationship re-observed and restored."
        elif current.has_conflicts and not previous.has_conflicts:
            ev = HistoricalEventType.CONTRADICTED
            reason = "Contradictory evidence detected across sources."
        elif current.independent_source_count > previous.independent_source_count:
            ev = HistoricalEventType.CORROBORATED
            reason = f"Independent source count increased {previous.independent_source_count} -> {current.independent_source_count}."
        elif current.confidence_score - previous.confidence_score > 0.03:
            ev = HistoricalEventType.CONFIDENCE_INCREASED
            reason = f"Confidence increased {previous.confidence_score:.2f} -> {current.confidence_score:.2f}."
        elif previous.confidence_score - current.confidence_score > 0.03:
            ev = HistoricalEventType.CONFIDENCE_DECREASED
            reason = f"Confidence decreased {previous.confidence_score:.2f} -> {current.confidence_score:.2f}."
        elif current.relationship_state != previous.relationship_state or current.epistemic_class != previous.epistemic_class:
            ev = HistoricalEventType.CHANGED
            reason = f"State/epistemic updated: {previous.relationship_state.value} -> {current.relationship_state.value}."
        else:
            ev = HistoricalEventType.CHANGED
            reason = "Observation refreshed with steady confidence."

        current.historical_status = ev
        return HistoricalStateRecord(
            workspace_id=workspace_id,
            relationship_id=current.relationship_id,
            event_type=ev,
            previous_state=previous.relationship_state.value,
            new_state=current.relationship_state.value,
            previous_confidence=previous.confidence_score,
            new_confidence=current.confidence_score,
            reason=reason,
            job_id=job_id,
        )

    @staticmethod
    def evaluate_missing_and_expiry(
        *,
        existing_relationships: List[RelationshipRecord],
        seen_rel_ids: set[str],
        cfg: CorrelationConfig,
        is_full_scan: bool,
        unavailable_sources: Optional[set[str]] = None,
        job_id: Optional[str] = None,
        now: Optional[datetime] = None,
    ) -> tuple[List[RelationshipRecord], List[HistoricalStateRecord]]:
        """
        Update unseen or TTL-expired relationships safely.
        Never removes a relationship solely because a single scan skipped/missed it.
        """
        ts_now = now or datetime.now(timezone.utc)
        unavail = {s.lower() for s in (unavailable_sources or set())}
        updated: List[RelationshipRecord] = []
        events: List[HistoricalStateRecord] = []

        for rel in existing_relationships:
            if rel.relationship_id in seen_rel_ids:
                continue
            last_obs = rel.last_observed_at if rel.last_observed_at.tzinfo else rel.last_observed_at.replace(tzinfo=timezone.utc)
            if cfg.auto_expire_stale_relationships and (ts_now - last_obs) > timedelta(days=cfg.relationship_ttl_days):
                prev_st = rel.relationship_state.value
                rel.relationship_state = RelationshipState.EXPIRED
                rel.historical_status = HistoricalEventType.EXPIRED
                rel.assessed_at = ts_now
                updated.append(rel)
                events.append(
                    HistoricalStateRecord(
                        workspace_id=rel.workspace_id,
                        relationship_id=rel.relationship_id,
                        event_type=HistoricalEventType.EXPIRED,
                        previous_state=prev_st,
                        new_state=RelationshipState.EXPIRED.value,
                        previous_confidence=rel.confidence_score,
                        new_confidence=rel.confidence_score,
                        reason=f"Exceeded policy TTL ({cfg.relationship_ttl_days} days without observation).",
                        job_id=job_id,
                    )
                )
            elif is_full_scan and rel.relationship_state in (RelationshipState.ACTIVE, RelationshipState.CORROBORATED):
                prev_st = rel.relationship_state.value
                src_tools_l = {s.lower() for s in rel.source_tools}
                if src_tools_l and src_tools_l.issubset(unavail):
                    new_st = RelationshipState.SOURCE_UNAVAILABLE
                    reason = "Source tool/provider reported unavailable during run; relationship preserved."
                else:
                    new_st = RelationshipState.NOT_OBSERVED_LATEST
                    reason = "Not observed in latest full scan (retained non-destructively pending confirmation)."
                rel.relationship_state = new_st
                rel.historical_status = HistoricalEventType.NO_LONGER_OBSERVED
                rel.assessed_at = ts_now
                updated.append(rel)
                events.append(
                    HistoricalStateRecord(
                        workspace_id=rel.workspace_id,
                        relationship_id=rel.relationship_id,
                        event_type=HistoricalEventType.NO_LONGER_OBSERVED,
                        previous_state=prev_st,
                        new_state=new_st.value,
                        previous_confidence=rel.confidence_score,
                        new_confidence=rel.confidence_score,
                        reason=reason,
                        job_id=job_id,
                    )
                )
        return updated, events

    @staticmethod
    def compare_snapshots(baseline: Optional[Dict[str, Any]], current: Dict[str, Any]) -> Dict[str, Any]:
        if not baseline:
            cur_edges = current.get("edge_digest", {})
            return {
                "baseline_snapshot_id": None,
                "current_snapshot_id": current.get("snapshot_id"),
                "added_count": len(cur_edges),
                "removed_count": 0,
                "changed_count": 0,
                "unchanged_count": 0,
                "added": list(cur_edges.values())[:100],
                "removed": [],
                "changed": [],
                "summary": f"Baseline correlation snapshot recorded ({len(cur_edges)} relationships).",
            }

        b_map = baseline.get("edge_digest", {})
        c_map = current.get("edge_digest", {})
        added_ids = sorted(set(c_map.keys()) - set(b_map.keys()))
        removed_ids = sorted(set(b_map.keys()) - set(c_map.keys()))
        common_ids = sorted(set(b_map.keys()) & set(c_map.keys()))

        changed = []
        unchanged = 0
        for rid in common_ids:
            be, ce = b_map[rid], c_map[rid]
            if be.get("state") != ce.get("state") or abs(float(be.get("confidence", 0)) - float(ce.get("confidence", 0))) > 0.03:
                changed.append({"relationship_id": rid, "before": be, "after": ce})
            else:
                unchanged += 1

        return {
            "baseline_snapshot_id": baseline.get("snapshot_id"),
            "current_snapshot_id": current.get("snapshot_id"),
            "baseline_created_at": baseline.get("created_at"),
            "current_created_at": current.get("created_at"),
            "added_count": len(added_ids),
            "removed_count": len(removed_ids),
            "changed_count": len(changed),
            "unchanged_count": unchanged,
            "added": [c_map[i] for i in added_ids[:100]],
            "removed": [b_map[i] for i in removed_ids[:100]],
            "changed": changed[:100],
            "summary": f"+{len(added_ids)} new, -{len(removed_ids)} no longer active, ~{len(changed)} changed, {unchanged} unchanged.",
        }
