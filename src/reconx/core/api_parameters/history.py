"""
ReconX Stage 36 — Historical Parameter Intelligence & Deterministic Diff Engine.

Tracks snapshots across time, detects added / no-longer-observed / modified /
reclassified / deprecated / renamed-candidate parameters, and never equates
'not currently observed' with server-side deletion.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from typing import Any, Dict, List, Optional, Set, Tuple

from reconx.core.api_parameters.models import (
    ParameterChangeRecord,
    ParameterChangeType,
    ParameterConfig,
    ParameterDiffReport,
    ParameterEvidenceType,
    ParameterRecord,
    ParameterSnapshot,
)


class ParameterHistoryTracker:
    """Produces reproducible parameter snapshots and temporal change comparisons."""

    @staticmethod
    def build_digest(records: List[ParameterRecord]) -> Dict[str, Any]:
        entries: Dict[str, Any] = {}
        for r in records:
            ident = f"{r.host}::{r.http_method}::{r.endpoint_path}::{r.location.value}::{r.structural_path}"
            entries[ident] = {
                "original_name": r.original_name,
                "normalized_name": r.normalized_name,
                "location": r.location.value,
                "structural_type": r.structural_type.value,
                "declared_type": r.declared_type,
                "requiredness": r.requiredness.value,
                "sensitivity_label": r.sensitivity_label.value,
                "semantic_category": r.semantic_category.value,
                "constraints": r.constraints,
                "enum_values": r.enum_values,
                "default_value_redacted": r.default_value_redacted,
                "deprecated": r.is_deprecated,
                "application": r.application,
                "documented": ParameterEvidenceType.EXPLICITLY_DOCUMENTED in r.evidence_types,
            }
        return dict(sorted(entries.items()))

    def create_snapshot(self, session_id: str, target: str, records: List[ParameterRecord]) -> ParameterSnapshot:
        digest = self.build_digest(records)
        digest_json = json.dumps(digest, sort_keys=True, default=str)
        sha = hashlib.sha256(digest_json.encode("utf-8")).hexdigest()
        canon_key = hashlib.sha256(target.strip().lower().encode("utf-8")).hexdigest()[:24]
        return ParameterSnapshot(
            session_id=session_id,
            target=target,
            canonical_key=canon_key,
            content_sha256=sha,
            total_parameters=len(records),
            digest=digest,
            created_at=datetime.now(timezone.utc),
        )

    def compare_snapshots(
        self,
        baseline: ParameterSnapshot,
        current: ParameterSnapshot,
        *,
        config: Optional[ParameterConfig] = None,
    ) -> ParameterDiffReport:
        cfg = config or ParameterConfig()
        d1: Dict[str, Any] = baseline.digest or {}
        d2: Dict[str, Any] = current.digest or {}
        changes: List[ParameterChangeRecord] = []

        keys1 = set(d1.keys())
        keys2 = set(d2.keys())
        removed_keys = sorted(keys1 - keys2)
        added_keys = sorted(keys2 - keys1)

        matched_renames_old: Set[str] = set()
        matched_renames_new: Set[str] = set()

        # Heuristic rename candidate detection within exact same (host, method, endpoint, location, structural_type)
        if cfg.enable_renamed_candidate_detection is not False and removed_keys and added_keys:
            for rk in removed_keys:
                r_prefix = "::".join(rk.split("::")[:-1])
                r_meta = d1[rk]
                for ak in added_keys:
                    if ak in matched_renames_new:
                        continue
                    a_prefix = "::".join(ak.split("::")[:-1])
                    a_meta = d2[ak]
                    if r_prefix == a_prefix and r_meta.get("structural_type") == a_meta.get("structural_type"):
                        matched_renames_old.add(rk)
                        matched_renames_new.add(ak)
                        changes.append(
                            ParameterChangeRecord(
                                baseline_snapshot_id=baseline.snapshot_id,
                                current_snapshot_id=current.snapshot_id,
                                target=current.target,
                                param_identity=f"{rk} -> {ak}",
                                change_type=ParameterChangeType.RENAMED_CANDIDATE,
                                field_changed="name",
                                before_summary=r_meta.get("original_name"),
                                after_summary=a_meta.get("original_name"),
                            )
                        )
                        break

        for ak in added_keys:
            if ak not in matched_renames_new:
                changes.append(
                    ParameterChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        param_identity=ak,
                        change_type=ParameterChangeType.ADDED,
                        field_changed="presence",
                        before_summary="absent",
                        after_summary=f"{d2[ak].get('structural_type')} ({d2[ak].get('requiredness')})",
                    )
                )

        for rk in removed_keys:
            if rk not in matched_renames_old:
                was_doc = bool(d1[rk].get("documented"))
                ctype = ParameterChangeType.REMOVED_FROM_CURRENT_EVIDENCE if was_doc else ParameterChangeType.NO_LONGER_OBSERVED
                changes.append(
                    ParameterChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        param_identity=rk,
                        change_type=ctype,
                        field_changed="presence",
                        before_summary=f"present ({d1[rk].get('structural_type')})",
                        after_summary="no_longer_observed_in_current_collection",
                    )
                )

        for k in sorted(keys1 & keys2):
            m1, m2 = d1[k], d2[k]
            if not m1.get("deprecated") and m2.get("deprecated"):
                changes.append(
                    ParameterChangeRecord(
                        baseline_snapshot_id=baseline.snapshot_id,
                        current_snapshot_id=current.snapshot_id,
                        target=current.target,
                        param_identity=k,
                        change_type=ParameterChangeType.DEPRECATED_IN_DOCS,
                        field_changed="deprecated",
                        before_summary="false",
                        after_summary="true",
                    )
                )
            for fld, ct in (
                ("structural_type", ParameterChangeType.MODIFIED),
                ("requiredness", ParameterChangeType.MODIFIED),
                ("constraints", ParameterChangeType.MODIFIED),
                ("enum_values", ParameterChangeType.MODIFIED),
                ("default_value_redacted", ParameterChangeType.MODIFIED),
                ("sensitivity_label", ParameterChangeType.RECLASSIFIED),
                ("semantic_category", ParameterChangeType.RECLASSIFIED),
                ("application", ParameterChangeType.MODIFIED),
            ):
                if m1.get(fld) != m2.get(fld):
                    changes.append(
                        ParameterChangeRecord(
                            baseline_snapshot_id=baseline.snapshot_id,
                            current_snapshot_id=current.snapshot_id,
                            target=current.target,
                            param_identity=k,
                            change_type=ct,
                            field_changed=fld,
                            before_summary=str(m1.get(fld)),
                            after_summary=str(m2.get(fld)),
                        )
                    )

        return ParameterDiffReport(
            baseline_snapshot_id=baseline.snapshot_id,
            current_snapshot_id=current.snapshot_id,
            target=current.target,
            total_changes=len(changes),
            added_count=sum(1 for c in changes if c.change_type == ParameterChangeType.ADDED),
            no_longer_observed_count=sum(
                1 for c in changes if c.change_type in (ParameterChangeType.NO_LONGER_OBSERVED, ParameterChangeType.REMOVED_FROM_CURRENT_EVIDENCE)
            ),
            modified_count=sum(1 for c in changes if c.change_type == ParameterChangeType.MODIFIED),
            renamed_candidate_count=sum(1 for c in changes if c.change_type == ParameterChangeType.RENAMED_CANDIDATE),
            reclassified_count=sum(1 for c in changes if c.change_type == ParameterChangeType.RECLASSIFIED),
            deprecated_count=sum(1 for c in changes if c.change_type == ParameterChangeType.DEPRECATED_IN_DOCS),
            changes=changes,
        )
