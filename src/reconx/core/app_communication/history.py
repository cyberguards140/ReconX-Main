"""
ReconX Stage 37 — Historical Communication Snapshot & Deterministic Diff Engine.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Dict, List

from reconx.core.app_communication.models import (
    ApplicationCommunicationRelationship,
    CommunicationChangeRecord,
    CommunicationChangeType,
    CommunicationDiffReport,
    CommunicationSnapshot,
)


class CommunicationHistoryTracker:
    """Produces SHA-256 communication snapshots and temporal evolution diffs."""

    @staticmethod
    def build_digest(relationships: List[ApplicationCommunicationRelationship]) -> Dict[str, Any]:
        entries: Dict[str, Any] = {}
        for r in relationships:
            ident = f"{r.app_id}::{r.endpoint_host}::{r.http_method}::{r.endpoint_path}::{r.asset_id or 'none'}"
            entries[ident] = {
                "endpoint_url": r.endpoint_url,
                "classification": r.classification.value,
                "api_group": r.api_group,
                "spec_operation_id": r.spec_operation_id,
                "protocol": r.protocol.value,
                "service_category": r.service_category.value,
                "evidence_state": r.evidence_state.value,
                "is_third_party": r.is_third_party,
            }
        return dict(sorted(entries.items()))

    def create_snapshot(
        self,
        session_id: str,
        target: str,
        relationships: List[ApplicationCommunicationRelationship],
    ) -> CommunicationSnapshot:
        digest = self.build_digest(relationships)
        djson = json.dumps(digest, sort_keys=True, default=str)
        sha = hashlib.sha256(djson.encode("utf-8")).hexdigest()
        canon_key = hashlib.sha256(target.strip().lower().encode("utf-8")).hexdigest()[:24]
        return CommunicationSnapshot(
            session_id=session_id,
            target=target,
            canonical_key=canon_key,
            content_sha256=sha,
            total_relationships=len(relationships),
            digest=digest,
            created_at=datetime.now(timezone.utc),
        )

    def compare_snapshots(
        self,
        baseline: CommunicationSnapshot,
        current: CommunicationSnapshot,
    ) -> CommunicationDiffReport:
        d1 = baseline.digest or {}
        d2 = current.digest or {}
        k1, k2 = set(d1.keys()), set(d2.keys())
        changes: List[CommunicationChangeRecord] = []

        added_cnt = 0
        no_longer_cnt = 0
        mod_cnt = 0
        reassoc_cnt = 0

        for ak in sorted(k2 - k1):
            added_cnt += 1
            changes.append(
                CommunicationChangeRecord(
                    baseline_snapshot_id=baseline.snapshot_id,
                    current_snapshot_id=current.snapshot_id,
                    target=current.target,
                    subject_identity=ak,
                    change_type=CommunicationChangeType.ADDED,
                    field_changed="relationship",
                    before_summary="absent",
                    after_summary=f"{d2[ak].get('classification')} ({d2[ak].get('service_category')})",
                )
            )

        for rk in sorted(k1 - k2):
            no_longer_cnt += 1
            changes.append(
                CommunicationChangeRecord(
                    baseline_snapshot_id=baseline.snapshot_id,
                    current_snapshot_id=current.snapshot_id,
                    target=current.target,
                    subject_identity=rk,
                    change_type=CommunicationChangeType.NO_LONGER_OBSERVED,
                    field_changed="relationship",
                    before_summary=f"present ({d1[rk].get('classification')})",
                    after_summary="no_longer_observed_in_current_evidence",
                )
            )

        for mk in sorted(k1 & k2):
            m1, m2 = d1[mk], d2[mk]
            if m1.get("api_group") != m2.get("api_group"):
                reassoc_cnt += 1
                changes.append(
                    CommunicationChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        subject_identity=mk,
                        change_type=CommunicationChangeType.REASSOCIATED,
                        field_changed="api_group",
                        before_summary=str(m1.get("api_group")),
                        after_summary=str(m2.get("api_group")),
                    )
                )
            for fld, ct in (
                ("service_category", CommunicationChangeType.RECLASSIFIED),
                ("classification", CommunicationChangeType.MODIFIED),
                ("evidence_state", CommunicationChangeType.MODIFIED),
                ("spec_operation_id", CommunicationChangeType.MODIFIED),
                ("endpoint_url", CommunicationChangeType.MODIFIED),
            ):
                if m1.get(fld) != m2.get(fld):
                    mod_cnt += 1
                    changes.append(
                        CommunicationChangeRecord(
                            baseline_snapshot_id=baseline.snapshot_id,
                            current_snapshot_id=current.snapshot_id,
                            target=current.target,
                            subject_identity=mk,
                            change_type=ct,
                            field_changed=fld,
                            before_summary=str(m1.get(fld)),
                            after_summary=str(m2.get(fld)),
                        )
                    )

        return CommunicationDiffReport(
            baseline_snapshot_id=baseline.snapshot_id,
            current_snapshot_id=current.snapshot_id,
            target=current.target,
            total_changes=len(changes),
            added_count=added_cnt,
            no_longer_observed_count=no_longer_cnt,
            modified_count=mod_cnt,
            reassociated_count=reassoc_cnt,
            changes=changes,
        )
