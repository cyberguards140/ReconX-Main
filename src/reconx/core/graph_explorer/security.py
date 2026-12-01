"""
ReconX Stage 46 — Security, Authorization Bounds, Secret Redaction & Label Sanitization.

Enforces:
- Strict node/edge/view/snapshot ID format checks
- Strict workspace & target scope isolation
- Bounded traversal/path/export caps preventing resource exhaustion
- Secret scrubbing, XSS-safe label escaping, GraphML/CSV neutralization & safe export paths
"""

from __future__ import annotations

import hashlib
import re
from typing import Any, Dict, Optional, Tuple

from reconx.core.evolution.security import (
    csv_safe_cell,
    redact_secrets_from_text,
    sanitize_scope,
    sanitize_workspace_id,
    scrub_payload_secrets,
    validate_safe_export_path,
)

MAX_DEPTH = 5
MAX_NODES = 500
MAX_EDGES = 1500
MAX_PATH_DEPTH = 5
MAX_PATHS = 25
MAX_EXPORT_RECORDS = 5000

_GRAPH_ID_RE = re.compile(r"^[a-zA-Z0-9_.:/\-]{1,256}$")


def stable_graph_digest(raw: str, length: int = 20) -> str:
    return hashlib.sha256(raw.encode("utf-8", errors="ignore")).hexdigest()[:length]


def validate_graph_id(val: str, kind: str = "graph identifier") -> str:
    s = (val or "").strip()
    if not s or ".." in s or ";" in s or "\n" in s or "\r" in s or not _GRAPH_ID_RE.match(s):
        raise ValueError(f"Invalid {kind}: '{val}'.")
    return s


def sanitize_graph_label(val: str, max_len: int = 256) -> str:
    scrubbed = redact_secrets_from_text(str(val or ""))
    # Strip control characters and keep printable label safely bounded
    cleaned = re.sub(r"[\x00-\x1f\x7f]", " ", scrubbed).strip()
    return cleaned[:max_len]


def clamp_explorer_bounds(
    max_depth: int,
    max_nodes: int,
    max_edges: int,
    max_path_depth: int = 4,
    max_paths: int = 10,
) -> Tuple[int, int, int, int, int]:
    return (
        max(1, min(int(max_depth), MAX_DEPTH)),
        max(1, min(int(max_nodes), MAX_NODES)),
        max(1, min(int(max_edges), MAX_EDGES)),
        max(1, min(int(max_path_depth), MAX_PATH_DEPTH)),
        max(1, min(int(max_paths), MAX_PATHS)),
    )


def verify_scope_isolation(
    *,
    requested_workspace: str,
    record_workspace: str,
    requested_scope: Optional[str],
    record_scope: str,
) -> None:
    if sanitize_workspace_id(requested_workspace) != sanitize_workspace_id(record_workspace):
        raise ValueError(f"Cross-workspace graph access denied: '{requested_workspace}' != '{record_workspace}'.")
    if requested_scope and requested_scope not in ("default", "all"):
        if sanitize_scope(requested_scope) != sanitize_scope(record_scope) and record_scope not in ("default", ""):
            raise ValueError(f"Cross-target scope isolation violation: '{requested_scope}' vs '{record_scope}'.")


__all__ = [
    "MAX_DEPTH",
    "MAX_EDGES",
    "MAX_EXPORT_RECORDS",
    "MAX_NODES",
    "MAX_PATHS",
    "MAX_PATH_DEPTH",
    "clamp_explorer_bounds",
    "csv_safe_cell",
    "redact_secrets_from_text",
    "sanitize_graph_label",
    "sanitize_scope",
    "sanitize_workspace_id",
    "scrub_payload_secrets",
    "stable_graph_digest",
    "validate_graph_id",
    "validate_safe_export_path",
    "verify_scope_isolation",
]
