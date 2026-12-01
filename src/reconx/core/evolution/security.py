"""
ReconX Stage 45 — Security, Target/Scope Compatibility & History Immutability Controls.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any, Dict

from reconx.core.correlation.security import (
    csv_safe_cell,
    redact_secrets_from_text,
    sanitize_scope,
    sanitize_workspace_id,
    scrub_payload_secrets,
    validate_safe_export_path,
)
from reconx.core.evolution.models import SnapshotCompleteness, SnapshotRecord

MAX_BACKFILL_RECORDS = 5000
MAX_RANGE_DAYS = 3650
MAX_PAGE_LIMIT = 500

_ID_RE = re.compile(r"^[a-zA-Z0-9_.\-:]{3,128}$")


def stable_digest(payload_str: str, length: int = 24) -> str:
    return hashlib.sha256(payload_str.encode("utf-8", errors="ignore")).hexdigest()[:length]


def validate_snapshot_id(snap_id: str) -> str:
    s = (snap_id or "").strip()
    if not _ID_RE.match(s):
        raise ValueError(f"Invalid snapshot identifier format: '{snap_id}'.")
    return s


def verify_snapshot_compatibility(
    baseline: SnapshotRecord,
    current: SnapshotRecord,
    *,
    reject_incompatible_scopes: bool = True,
    compare_complete_only: bool = False,
) -> tuple[str, list[str]]:
    """
    Validate strict workspace, target, scope definition and completeness compatibility.
    Raises ValueError on cross-workspace/cross-target or incompatible scopes.
    Returns (compatibility_status, warnings_list).
    """
    if baseline.workspace_id != current.workspace_id:
        raise ValueError(
            f"Forbidden cross-workspace snapshot comparison: '{baseline.workspace_id}' vs '{current.workspace_id}'."
        )
    if baseline.target_scope != current.target_scope:
        raise ValueError(
            f"Forbidden unrelated-target comparison: '{baseline.target_scope}' vs '{current.target_scope}'."
        )
    if reject_incompatible_scopes and baseline.scope_definition_ref != current.scope_definition_ref:
        raise ValueError(
            f"Incompatible scope definitions: baseline '{baseline.scope_definition_ref}' != current '{current.scope_definition_ref}'."
        )
    if baseline.completeness_state == SnapshotCompleteness.NOT_COMPARABLE or current.completeness_state == SnapshotCompleteness.NOT_COMPARABLE:
        raise ValueError("One or both snapshots are marked NOT_COMPARABLE.")

    warnings: list[str] = []
    if compare_complete_only and (
        baseline.completeness_state != SnapshotCompleteness.COMPLETE
        or current.completeness_state != SnapshotCompleteness.COMPLETE
    ):
        raise ValueError(
            f"Strict complete-only mode forbids comparing {baseline.completeness_state.value} vs {current.completeness_state.value} snapshots."
        )

    if baseline.completeness_state != SnapshotCompleteness.COMPLETE:
        warnings.append(f"Baseline snapshot '{baseline.snapshot_id}' completeness={baseline.completeness_state.value}.")
    if current.completeness_state != SnapshotCompleteness.COMPLETE:
        warnings.append(f"Current snapshot '{current.snapshot_id}' completeness={current.completeness_state.value}.")
    if current.unavailable_tools:
        warnings.append(f"Unavailable tools in current snapshot: {', '.join(current.unavailable_tools)}.")
    if current.rate_limited_providers or current.timed_out_sources:
        warnings.append("Provider rate-limit or source timeout occurred; missing entries cannot be treated as deleted.")
    if baseline.is_reconstructed or current.is_reconstructed:
        warnings.append("Contains reconstructed snapshot(s) assembled from historical tables lacking full execution metadata.")

    status = "partial_warning" if warnings else "compatible"
    return status, warnings


__all__ = [
    "MAX_BACKFILL_RECORDS",
    "MAX_PAGE_LIMIT",
    "MAX_RANGE_DAYS",
    "csv_safe_cell",
    "redact_secrets_from_text",
    "sanitize_scope",
    "sanitize_workspace_id",
    "scrub_payload_secrets",
    "stable_digest",
    "validate_safe_export_path",
    "validate_snapshot_id",
    "verify_snapshot_compatibility",
]
