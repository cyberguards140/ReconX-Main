"""
ReconX Stage 41 — Longitudinal Technology & Lifecycle Snapshot Diff Tracker.

Distinguishes `not_observed_in_later_scan` from confirmed removal and detects
newly detected technologies, version changes, version confidence transitions,
lifecycle status shifts, support date updates, and new EOL announcements.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Dict, List

from reconx.core.tech_lifecycle.models import (
    LifecycleChangeRecord,
    LifecycleChangeType,
    LifecycleDiffReport,
    LifecycleEvaluation,
    LifecycleSnapshot,
)


class LifecycleHistoryTracker:
    """Computes SHA-256 snapshots and historical deltas cleanly across sessions."""

    @staticmethod
    def build_digest(evaluations: List[LifecycleEvaluation]) -> Dict[str, Any]:
        items: Dict[str, Any] = {}
        for e in evaluations:
            key = f"{e.application}::{e.product_id or e.product_name}".lower()
            items[key] = {
                "product_id": e.product_id,
                "product_name": e.product_name,
                "vendor_name": e.vendor_name,
                "version": e.normalized_version,
                "version_confidence": round(e.version_identification_confidence, 2),
                "lifecycle_status": e.lifecycle_status.value,
                "eol_date": e.eol_date,
                "standard_support_end": e.standard_support_end,
                "has_conflict": e.has_conflict,
            }
        return {"evaluations": dict(sorted(items.items()))}

    def create_snapshot(self, session_id: str, target: str, evaluations: List[LifecycleEvaluation]) -> LifecycleSnapshot:
        digest = self.build_digest(evaluations)
        sha = hashlib.sha256(json.dumps(digest, sort_keys=True, default=str).encode("utf-8")).hexdigest()
        canon_key = hashlib.sha256(target.strip().lower().encode("utf-8")).hexdigest()[:24]
        return LifecycleSnapshot(
            session_id=session_id,
            target=target,
            canonical_key=canon_key,
            content_sha256=sha,
            total_evaluated=len(evaluations),
            digest=digest,
            created_at=datetime.now(timezone.utc),
        )

    def compare_snapshots(self, baseline: LifecycleSnapshot, current: LifecycleSnapshot) -> LifecycleDiffReport:
        m1 = (baseline.digest or {}).get("evaluations", {})
        m2 = (current.digest or {}).get("evaluations", {})
        changes: List[LifecycleChangeRecord] = []

        newly = 0
        not_obs = 0
        ver_chg = 0
        st_chg = 0
        eol_ann = 0

        for k, cur in m2.items():
            if k not in m1:
                newly += 1
                changes.append(
                    LifecycleChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=k,
                        change_type=LifecycleChangeType.TECH_NEWLY_DETECTED,
                        field_changed="technology",
                        after_summary=f"{cur.get('product_name')} v{cur.get('version') or 'unknown'} ({cur.get('lifecycle_status')})",
                    )
                )
                continue

            old = m1[k]
            if old.get("version") != cur.get("version"):
                ver_chg += 1
                changes.append(
                    LifecycleChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=k,
                        change_type=LifecycleChangeType.VERSION_CHANGED,
                        field_changed="normalized_version",
                        before_summary=str(old.get("version")),
                        after_summary=str(cur.get("version")),
                    )
                )
            if old.get("lifecycle_status") != cur.get("lifecycle_status"):
                st_chg += 1
                changes.append(
                    LifecycleChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=k,
                        change_type=LifecycleChangeType.LIFECYCLE_STATUS_CHANGED,
                        field_changed="lifecycle_status",
                        before_summary=str(old.get("lifecycle_status")),
                        after_summary=str(cur.get("lifecycle_status")),
                    )
                )
            if old.get("eol_date") != cur.get("eol_date"):
                if cur.get("eol_date") and not old.get("eol_date"):
                    eol_ann += 1
                    ct = LifecycleChangeType.NEW_EOL_ANNOUNCEMENT
                else:
                    ct = LifecycleChangeType.SUPPORT_DATES_CHANGED
                changes.append(
                    LifecycleChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=k,
                        change_type=ct,
                        field_changed="eol_date",
                        before_summary=str(old.get("eol_date")),
                        after_summary=str(cur.get("eol_date")),
                    )
                )
            if old.get("vendor_name") != cur.get("vendor_name"):
                changes.append(
                    LifecycleChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=k,
                        change_type=LifecycleChangeType.VENDOR_PRODUCT_CHANGED,
                        field_changed="vendor_name",
                        before_summary=str(old.get("vendor_name")),
                        after_summary=str(cur.get("vendor_name")),
                    )
                )
            if old.get("version_confidence") != cur.get("version_confidence"):
                changes.append(
                    LifecycleChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=k,
                        change_type=LifecycleChangeType.VERSION_CONFIDENCE_CHANGED,
                        field_changed="version_confidence",
                        before_summary=str(old.get("version_confidence")),
                        after_summary=str(cur.get("version_confidence")),
                    )
                )

        # Conservative delta distinction: absence in later observation = NOT_OBSERVED_IN_LATER_SCAN (not proof of removal!)
        for k, old in m1.items():
            if k not in m2:
                not_obs += 1
                changes.append(
                    LifecycleChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=k,
                        change_type=LifecycleChangeType.NOT_OBSERVED_IN_LATER_SCAN,
                        field_changed="observation_presence",
                        before_summary=f"{old.get('product_name')} v{old.get('version') or 'unknown'}",
                        after_summary="not_observed_in_later_scan (absence does not prove confirmed removal)",
                    )
                )

        return LifecycleDiffReport(
            baseline_snapshot_id=baseline.snapshot_id,
            current_snapshot_id=current.snapshot_id,
            target=current.target,
            total_changes=len(changes),
            newly_detected_count=newly,
            not_observed_count=not_obs,
            version_changed_count=ver_chg,
            status_changed_count=st_chg,
            new_eol_announced_count=eol_ann,
            changes=changes,
        )
