"""
ReconX Stage 38 — Historical Technology Snapshots & Rule-Version-Aware Diff Engine.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Dict, List

from reconx.core.tech_intel.models import (
    TechChangeRecord,
    TechChangeType,
    TechDetectionRecord,
    TechDiffReport,
    TechSnapshot,
)


class TechnologyHistoryTracker:
    """Produces SHA-256 technology snapshots and rule-version-aware diffs."""

    @staticmethod
    def build_digest(detections: List[TechDetectionRecord]) -> Dict[str, Any]:
        entries: Dict[str, Any] = {}
        for d in detections:
            ident = f"{d.application}::{d.tech_id}"
            entries[ident] = {
                "canonical_name": d.canonical_name,
                "category": d.category.value,
                "version_summary": d.version_summary,
                "detection_state": d.detection_state.value,
                "confidence": d.confidence,
                "evidence_sources": sorted(d.evidence_sources),
                "is_false_positive": d.is_false_positive,
                "is_third_party": d.is_third_party,
                "rule_version": d.rule_version,
            }
        return dict(sorted(entries.items()))

    def create_snapshot(
        self,
        session_id: str,
        target: str,
        detections: List[TechDetectionRecord],
        rule_catalogue_version: str = "3.8.0",
    ) -> TechSnapshot:
        active = [d for d in detections if not d.is_false_positive]
        digest = self.build_digest(active)
        sha = hashlib.sha256(json.dumps(digest, sort_keys=True, default=str).encode("utf-8")).hexdigest()
        canon_key = hashlib.sha256(target.strip().lower().encode("utf-8")).hexdigest()[:24]
        return TechSnapshot(
            session_id=session_id,
            target=target,
            canonical_key=canon_key,
            rule_catalogue_version=rule_catalogue_version,
            content_sha256=sha,
            total_technologies=len(active),
            digest=digest,
            created_at=datetime.now(timezone.utc),
        )

    def compare_snapshots(self, baseline: TechSnapshot, current: TechSnapshot) -> TechDiffReport:
        d1 = baseline.digest or {}
        d2 = current.digest or {}
        k1, k2 = set(d1.keys()), set(d2.keys())
        rule_changed = baseline.rule_catalogue_version != current.rule_catalogue_version

        changes: List[TechChangeRecord] = []
        added_cnt = 0
        no_longer_cnt = 0
        ver_cnt = 0
        reclass_cnt = 0
        conf_cnt = 0

        if rule_changed:
            changes.append(
                TechChangeRecord(
                    baseline_snapshot_id=baseline.snapshot_id,
                    current_snapshot_id=current.snapshot_id,
                    target=current.target,
                    subject_identity="rule_catalogue",
                    change_type=TechChangeType.RULE_UPDATED,
                    field_changed="rule_catalogue_version",
                    before_summary=baseline.rule_catalogue_version,
                    after_summary=current.rule_catalogue_version,
                    rule_version_changed=True,
                )
            )

        for ak in sorted(k2 - k1):
            added_cnt += 1
            changes.append(
                TechChangeRecord(
                    baseline_snapshot_id=baseline.snapshot_id,
                    current_snapshot_id=current.snapshot_id,
                    target=current.target,
                    subject_identity=ak,
                    change_type=TechChangeType.ADDED,
                    field_changed="technology",
                    before_summary="absent",
                    after_summary=f"{d2[ak].get('canonical_name')} {d2[ak].get('version_summary') or ''}".strip(),
                    rule_version_changed=rule_changed,
                )
            )

        for rk in sorted(k1 - k2):
            no_longer_cnt += 1
            changes.append(
                TechChangeRecord(
                    baseline_snapshot_id=baseline.snapshot_id,
                    current_snapshot_id=current.snapshot_id,
                    target=current.target,
                    subject_identity=rk,
                    change_type=TechChangeType.NO_LONGER_OBSERVED,
                    field_changed="technology",
                    before_summary=f"{d1[rk].get('canonical_name')} ({d1[rk].get('detection_state')})",
                    after_summary="no_longer_observed_in_current_evidence",
                    rule_version_changed=rule_changed,
                )
            )

        for mk in sorted(k1 & k2):
            m1, m2 = d1[mk], d2[mk]
            if m1.get("version_summary") != m2.get("version_summary"):
                ver_cnt += 1
                changes.append(
                    TechChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=mk,
                        change_type=TechChangeType.VERSION_CHANGED,
                        field_changed="version_summary",
                        before_summary=str(m1.get("version_summary") or "unknown"),
                        after_summary=str(m2.get("version_summary") or "unknown"),
                        rule_version_changed=rule_changed,
                    )
                )
            if m1.get("category") != m2.get("category") or m1.get("detection_state") != m2.get("detection_state"):
                reclass_cnt += 1
                changes.append(
                    TechChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=mk,
                        change_type=TechChangeType.RECLASSIFIED,
                        field_changed="category/state",
                        before_summary=f"{m1.get('category')}/{m1.get('detection_state')}",
                        after_summary=f"{m2.get('category')}/{m2.get('detection_state')}",
                        rule_version_changed=rule_changed,
                    )
                )
            if abs(float(m1.get("confidence", 0)) - float(m2.get("confidence", 0))) >= 0.05:
                conf_cnt += 1
                changes.append(
                    TechChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=mk,
                        change_type=TechChangeType.CONFIDENCE_CHANGED,
                        field_changed="confidence",
                        before_summary=str(m1.get("confidence")),
                        after_summary=str(m2.get("confidence")),
                        rule_version_changed=rule_changed,
                    )
                )
            if m1.get("evidence_sources") != m2.get("evidence_sources"):
                changes.append(
                    TechChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=mk,
                        change_type=TechChangeType.EVIDENCE_SOURCE_CHANGED,
                        field_changed="evidence_sources",
                        before_summary=", ".join(m1.get("evidence_sources") or []),
                        after_summary=", ".join(m2.get("evidence_sources") or []),
                        rule_version_changed=rule_changed,
                    )
                )

        return TechDiffReport(
            baseline_snapshot_id=baseline.snapshot_id,
            current_snapshot_id=current.snapshot_id,
            target=current.target,
            baseline_rule_version=baseline.rule_catalogue_version,
            current_rule_version=current.rule_catalogue_version,
            rule_version_changed=rule_changed,
            total_changes=len(changes),
            added_count=added_cnt,
            no_longer_observed_count=no_longer_cnt,
            version_changed_count=ver_cnt,
            reclassified_count=reclass_cnt,
            confidence_changed_count=conf_cnt,
            changes=changes,
        )
