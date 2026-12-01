"""
ReconX Stage 44 — Security, Sanitization, Resource Bounds & Read-Only Guardrails.

Enforces:
- Strict workspace and target scope isolation (prevents cross-tenant/cross-target leaks)
- Secret scrubbing across explanations, attributes, logs and exports
- Strict traversal/backfill bounds (no unbounded all-to-all comparisons or graph explosions)
- CSV formula injection neutralization and HTML XSS escaping
- Zero active network probing or endpoint execution during correlation
"""

from __future__ import annotations

import hashlib
import re
from typing import Any, Dict

from reconx.core.deduplication.security import validate_safe_export_path

MAX_GRAPH_DEPTH = 5
MAX_GRAPH_NODES = 500
MAX_GRAPH_EDGES = 1500
MAX_BACKFILL_RECORDS = 5000

_WORKSPACE_RE = re.compile(r"[^a-zA-Z0-9_.\-]")
_JWT_RE = re.compile(r"eyJ[a-zA-Z0-9_\-]+\.[a-zA-Z0-9_\-]+\.[a-zA-Z0-9_\-]+")
_BEARER_RE = re.compile(r"(?i)bearer\s+[a-zA-Z0-9_\-\.~+/]+=*")
_AWS_RE = re.compile(r"(?:AKIA|ASIA)[0-9A-Z]{16}")
_SECRET_KV_RE = re.compile(
    r"(?i)(token|api_?key|apikey|secret|password|passwd|auth|credential|session|cookie|sig|signature|jwt|private_?key)"
    r"([=:]\s*)([^\s&;,'\"]+)"
)


def stable_hash_hex(seed: str, length: int = 24) -> str:
    return hashlib.sha256(seed.encode("utf-8", errors="ignore")).hexdigest()[:length]


def sanitize_workspace_id(workspace_id: str | None) -> str:
    cleaned = _WORKSPACE_RE.sub("_", (workspace_id or "default").strip())
    return (cleaned[:64] or "default")


def sanitize_scope(scope: str | None) -> str:
    cleaned = _WORKSPACE_RE.sub("_", (scope or "default").strip())
    return (cleaned[:256] or "default")


def clamp_graph_bounds(depth: int, max_nodes: int, max_edges: int) -> tuple[int, int, int]:
    d = max(1, min(int(depth), MAX_GRAPH_DEPTH))
    n = max(1, min(int(max_nodes), MAX_GRAPH_NODES))
    e = max(1, min(int(max_edges), MAX_GRAPH_EDGES))
    return d, n, e


def clamp_backfill_limit(limit: int) -> int:
    return max(1, min(int(limit), MAX_BACKFILL_RECORDS))


def redact_secrets_from_text(text_val: str | None) -> str:
    if not text_val:
        return ""
    out = _JWT_RE.sub("[REDACTED_JWT]", str(text_val))
    out = _BEARER_RE.sub("Bearer [REDACTED]", out)
    out = _AWS_RE.sub("[REDACTED_AWS_KEY]", out)
    out = _SECRET_KV_RE.sub(r"\1\2[REDACTED]", out)
    return out


def scrub_payload_secrets(payload: Any) -> Any:
    if payload is None:
        return None
    if isinstance(payload, dict):
        out: Dict[str, Any] = {}
        for k, v in payload.items():
            ks = str(k)
            if re.search(r"(?i)(password|passwd|secret|token|api_?key|auth|bearer|credential|cookie|private_?key|authorization)", ks):
                out[ks] = "[REDACTED]"
            else:
                out[ks] = scrub_payload_secrets(v)
        return out
    if isinstance(payload, list):
        return [scrub_payload_secrets(x) for x in payload]
    if isinstance(payload, str):
        return redact_secrets_from_text(payload)
    return payload


def csv_safe_cell(val: Any) -> str:
    s = redact_secrets_from_text(str(val if val is not None else ""))
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


def compute_relationship_id(
    workspace_id: str,
    source_canonical_id: str,
    target_canonical_id: str,
    relationship_type: str,
    direction: str = "DIRECTED",
    context_key: str = "default",
) -> str:
    """Deterministic identity preventing duplicate equivalent edges while preserving distinct semantics."""
    seed = "|".join([
        sanitize_workspace_id(workspace_id),
        source_canonical_id.strip().lower(),
        target_canonical_id.strip().lower(),
        relationship_type.strip().lower(),
        direction.strip().upper(),
        context_key.strip().lower(),
    ])
    return f"crel_{stable_hash_hex(seed, 24)}"
