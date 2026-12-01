"""
ReconX Stage 43 — Deterministic Survivor Selection & Reversible Merge/Association Engine.

Never deletes raw observations. Preserves aliased IDs, source associations, relationships,
and full rollback payloads on every manual or automated merge.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.deduplication.models import (
    AgreementState,
    AssociationHistoryRecord,
    CanonicalEntityRecord,
    DecisionType,
    DedupDecisionRecord,
    IdentityAliasRecord,
    MatchCategory,
    RawObservationRecord,
)
from reconx.core.deduplication.security import verify_manual_merge_confirmation


def _now() -> datetime:
    return datetime.now(timezone.utc)


class DeterministicMerger:
    """Handles deterministic survivor selection, agreement state, preview & reversible merges."""

    @staticmethod
    def select_survivor(
        left: CanonicalEntityRecord,
        right: CanonicalEntityRecord,
        *,
        policy: str = "highest_confidence_then_oldest",
    ) -> Tuple[CanonicalEntityRecord, CanonicalEntityRecord, str]:
        """Return (survivor, absorbed, explanation)."""
        if policy == "lexicographic_canonical_id":
            if left.canonical_id <= right.canonical_id:
                return left, right, f"Selected '{left.canonical_id}' lexicographically."
            return right, left, f"Selected '{right.canonical_id}' lexicographically."

        if policy == "most_sources_then_lexicographic":
            kl = (left.distinct_source_count, left.observation_count, -left.first_observed_at.timestamp())
            kr = (right.distinct_source_count, right.observation_count, -right.first_observed_at.timestamp())
            if kl > kr or (kl == kr and left.canonical_id <= right.canonical_id):
                return left, right, f"Selected '{left.canonical_id}' with highest source corroboration ({left.distinct_source_count} sources)."
            return right, left, f"Selected '{right.canonical_id}' with highest source corroboration ({right.distinct_source_count} sources)."

        # Default: highest_confidence_then_oldest
        kl = (round(left.identity_confidence, 4), left.distinct_source_count, -left.first_observed_at.timestamp())
        kr = (round(right.identity_confidence, 4), right.distinct_source_count, -right.first_observed_at.timestamp())
        if kl > kr or (kl == kr and left.canonical_id <= right.canonical_id):
            return left, right, (
                f"Selected '{left.canonical_id}' (confidence={left.identity_confidence}, "
                f"sources={left.distinct_source_count}, first_observed={left.first_observed_at.isoformat()})."
            )
        return right, left, (
            f"Selected '{right.canonical_id}' (confidence={right.identity_confidence}, "
            f"sources={right.distinct_source_count}, first_observed={right.first_observed_at.isoformat()})."
        )

    @staticmethod
    def compute_agreement_state(
        observations: List[RawObservationRecord],
        *,
        has_conflicts: bool = False,
    ) -> Tuple[AgreementState, int, int]:
        """Distinguish same-source repetition from independent multi-source corroboration."""
        if not observations:
            return AgreementState.SINGLE_SOURCE, 0, 0
        distinct_sources = {
            (obs.source_provider or obs.source_tool or "unknown").strip().lower()
            for obs in observations
        }
        ev_refs = {obs.evidence_ref or obs.evidence_sha256 for obs in observations if (obs.evidence_ref or obs.evidence_sha256)}
        src_cnt = len(distinct_sources)
        if has_conflicts:
            return (
                AgreementState.MULTI_SOURCE_CONFLICT if src_cnt > 1 else AgreementState.SINGLE_SOURCE_CONFLICT,
                src_cnt,
                len(ev_refs),
            )
        if src_cnt > 1:
            return AgreementState.MULTI_SOURCE_CORROBORATED, src_cnt, len(ev_refs)
        if len(observations) > 1:
            return AgreementState.SAME_SOURCE_REPEATED, 1, len(ev_refs)
        return AgreementState.SINGLE_SOURCE, 1, len(ev_refs)

    @classmethod
    def preview_merge(
        cls,
        left: CanonicalEntityRecord,
        right: CanonicalEntityRecord,
        *,
        policy: str = "highest_confidence_then_oldest",
    ) -> Dict[str, Any]:
        survivor, absorbed, reason = cls.select_survivor(left, right, policy=policy)
        la, ra = left.normalized_attributes or {}, right.normalized_attributes or {}
        all_keys = sorted(set(la.keys()) | set(ra.keys()))
        matching = [k for k in all_keys if not k.startswith("_") and la.get(k) == ra.get(k)]
        conflicting = [k for k in all_keys if not k.startswith("_") and k in la and k in ra and la.get(k) != ra.get(k)]
        return {
            "left_entity": left.model_dump(mode="json"),
            "right_entity": right.model_dump(mode="json"),
            "recommended_survivor_id": survivor.canonical_id,
            "absorbed_entity_id": absorbed.canonical_id,
            "reason": reason,
            "matching_attributes": matching,
            "conflicting_attributes": conflicting,
            "combined_observations": left.observation_count + right.observation_count,
            "combined_evidence_count": left.evidence_count + right.evidence_count,
            "reversible": True,
            "impact_summary": (
                f"Re-associates {absorbed.observation_count} observation(s) from '{absorbed.canonical_id}' "
                f"to survivor '{survivor.canonical_id}', creates alias record, and preserves rollback payload."
            ),
        }

    @classmethod
    def prepare_confirmed_merge(
        cls,
        left: CanonicalEntityRecord,
        right: CanonicalEntityRecord,
        *,
        confirm: bool,
        actor: str,
        reason: str,
        policy: str = "highest_confidence_then_oldest",
    ) -> Tuple[
        CanonicalEntityRecord,
        CanonicalEntityRecord,
        IdentityAliasRecord,
        DedupDecisionRecord,
    ]:
        verify_manual_merge_confirmation(confirm, actor, left.canonical_id, right.canonical_id)
        if left.workspace_id != right.workspace_id:
            raise PermissionError("Blocked merge across different workspace boundaries.")

        survivor, absorbed, sel_reason = cls.select_survivor(left, right, policy=policy)
        rollback_payload = {
            "survivor_before": survivor.model_dump(mode="json"),
            "absorbed_before": absorbed.model_dump(mode="json"),
            "reassigned_raw_obs_ids": [],
        }

        survivor.observation_count += absorbed.observation_count
        survivor.evidence_count += absorbed.evidence_count
        survivor.distinct_source_count = max(survivor.distinct_source_count, absorbed.distinct_source_count)
        survivor.first_observed_at = min(survivor.first_observed_at, absorbed.first_observed_at)
        survivor.last_observed_at = max(survivor.last_observed_at, absorbed.last_observed_at)
        survivor.updated_at = _now()

        absorbed.status = "merged_alias"
        absorbed.survivor_of_id = survivor.canonical_id
        absorbed.updated_at = _now()

        alias = IdentityAliasRecord(
            canonical_id=survivor.canonical_id,
            workspace_id=survivor.workspace_id,
            entity_type=absorbed.entity_type,
            alias_key=absorbed.canonical_key,
            alias_value=absorbed.canonical_value,
            alias_kind="merged_survivor",
        )
        decision = DedupDecisionRecord(
            workspace_id=survivor.workspace_id,
            canonical_id=survivor.canonical_id,
            decision_type=DecisionType.MANUAL_MERGE_CONFIRMED,
            match_category=MatchCategory.CORROBORATED_MATCH,
            confidence_score=min(survivor.identity_confidence, absorbed.identity_confidence),
            reason=f"{reason} ({sel_reason})",
            confirmation_required=True,
            confirmed_by=actor,
            reversible=True,
            rollback_payload=rollback_payload,
        )
        return survivor, absorbed, alias, decision
