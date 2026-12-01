"""
ReconX Stage 40 — External Intelligence Snapshot & Temporal Drift Tracker.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Dict, List

from reconx.core.external_intel.models import (
    ExtChangeType,
    ExternalChangeRecord,
    ExternalConflictRecord,
    ExternalDiffReport,
    ExternalIntelResult,
    ExternalSnapshot,
)


class ExternalHistoryTracker:
    """Computes deterministic SHA-256 digests and diff reports across Stage 40 sessions."""

    @staticmethod
    def build_digest(
        results: List[ExternalIntelResult],
        conflicts: List[ExternalConflictRecord],
    ) -> Dict[str, Any]:
        items: Dict[str, Any] = {}
        for r in results:
            key = f"{r.provider_id}::{r.query_type.value}::{r.normalized_entity}"
            items[key] = {
                "provider_id": r.provider_id,
                "entity": r.normalized_entity,
                "attributes": r.attributes,
                "confidence": r.provider_confidence_raw,
                "cache_status": r.cache_status,
            }
        conf_keys = sorted(f"{c.entity_key}::{c.conflict_kind.value}" for c in conflicts)
        return {"results": dict(sorted(items.items())), "conflict_keys": conf_keys}

    def create_snapshot(
        self,
        session_id: str,
        target: str,
        results: List[ExternalIntelResult],
        conflicts: List[ExternalConflictRecord],
    ) -> ExternalSnapshot:
        digest = self.build_digest(results, conflicts)
        sha = hashlib.sha256(json.dumps(digest, sort_keys=True, default=str).encode("utf-8")).hexdigest()
        canon_key = hashlib.sha256(target.strip().lower().encode("utf-8")).hexdigest()[:24]
        return ExternalSnapshot(
            session_id=session_id,
            target=target,
            canonical_key=canon_key,
            content_sha256=sha,
            total_results=len(results),
            digest=digest,
            created_at=datetime.now(timezone.utc),
        )

    def compare_snapshots(self, baseline: ExternalSnapshot, current: ExternalSnapshot) -> ExternalDiffReport:
        d1 = baseline.digest or {}
        d2 = current.digest or {}
        r1, r2 = d1.get("results", {}), d2.get("results", {})
        c1, c2 = set(d1.get("conflict_keys", [])), set(d2.get("conflict_keys", []))

        changes: List[ExternalChangeRecord] = []
        newly = 0
        removed = 0
        attr_chg = 0
        conf_chg = 0

        for k, cur_v in r2.items():
            if k not in r1:
                newly += 1
                changes.append(
                    ExternalChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=k,
                        change_type=ExtChangeType.NEWLY_OBSERVED,
                        field_changed="external_result",
                        after_summary=json.dumps(cur_v.get("attributes", {}), default=str)[:200],
                    )
                )
            elif r1[k].get("attributes") != cur_v.get("attributes"):
                attr_chg += 1
                changes.append(
                    ExternalChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=k,
                        change_type=ExtChangeType.ATTRIBUTES_CHANGED,
                        field_changed="attributes",
                        before_summary=json.dumps(r1[k].get("attributes", {}), default=str)[:200],
                        after_summary=json.dumps(cur_v.get("attributes", {}), default=str)[:200],
                    )
                )

        for k, old_v in r1.items():
            if k not in r2:
                removed += 1
                changes.append(
                    ExternalChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=k,
                        change_type=ExtChangeType.NO_LONGER_OBSERVED,
                        field_changed="external_result",
                        before_summary=json.dumps(old_v.get("attributes", {}), default=str)[:200],
                    )
                )

        for new_cf in sorted(c2 - c1):
            conf_chg += 1
            changes.append(
                ExternalChangeRecord(
                    baseline_snapshot_id=baseline.snapshot_id,
                    current_snapshot_id=current.snapshot_id,
                    target=current.target,
                    subject_identity=new_cf,
                    change_type=ExtChangeType.CONFLICT_EMERGED,
                    field_changed="conflict",
                    after_summary=new_cf,
                )
            )

        return ExternalDiffReport(
            baseline_snapshot_id=baseline.snapshot_id,
            current_snapshot_id=current.snapshot_id,
            target=current.target,
            total_changes=len(changes),
            newly_observed_count=newly,
            no_longer_observed_count=removed,
            attributes_changed_count=attr_chg,
            conflict_emerged_count=conf_chg,
            changes=changes,
        )
