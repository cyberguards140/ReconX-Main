"""
ReconX Stage 43 — Data Integrity, Secret Key Redaction, Confirmation Guards & Safe Export Sanitization.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
from typing import Any, Dict, Iterable, List, Optional, Tuple
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from reconx.core.external_intel.security import (
    redact_secrets_from_text,
    sanitize_csv_cell,
    validate_safe_export_path,
)
from reconx.core.intelligence.provenance import SensitiveDataScrubber

SECRET_QUERY_KEYS = {
    "token", "apikey", "api_key", "key", "secret", "password", "passwd",
    "auth", "authorization", "bearer", "jwt", "session", "sid",
    "access_token", "refresh_token", "client_secret", "private_key", "sig", "signature",
}

_SAFE_KEY_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


def strip_control_chars(text: str, max_len: int = 2048) -> str:
    clean = _SAFE_KEY_CHARS_RE.sub("", str(text or "")).strip()
    return clean[:max_len]


def sanitize_workspace_id(workspace_id: str) -> str:
    ws = re.sub(r"[^A-Za-z0-9_.:-]", "", str(workspace_id or "").strip())
    if not ws:
        raise ValueError("workspace_id cannot be empty or invalid.")
    return ws[:64]


def scrub_secret_query_values(query_str: str) -> Tuple[str, List[str]]:
    """
    Preserve all query parameter *names* sorted deterministically while scrubbing
    any secret/token values BEFORE forming canonical identity keys.
    Returns (sorted_sanitized_query, sorted_unique_param_names).
    """
    if not query_str:
        return "", []
    pairs = parse_qsl(query_str, keep_blank_values=True)
    redacted_pairs: List[Tuple[str, str]] = []
    names: set[str] = set()
    for k, v in pairs:
        k_clean = strip_control_chars(k, max_len=256)
        if not k_clean:
            continue
        names.add(k_clean)
        low = k_clean.lower()
        if low in SECRET_QUERY_KEYS or any(tok in low for tok in ("token", "secret", "password", "passwd", "apikey", "api_key", "auth")):
            redacted_pairs.append((k_clean, "[REDACTED]"))
        else:
            redacted_pairs.append((k_clean, redact_secrets_from_text(v)))
    redacted_pairs.sort(key=lambda kv: (kv[0], kv[1]))
    return urlencode(redacted_pairs), sorted(names)


def scrub_payload_secrets(payload: Dict[str, Any]) -> Dict[str, Any]:
    return SensitiveDataScrubber.redact(payload or {}) or {}


def verify_manual_merge_confirmation(confirm: bool, actor: str, left_id: str, right_id: str) -> None:
    if not confirm:
        raise PermissionError(
            f"Blocked destructive/manual merge between '{left_id}' and '{right_id}': explicit confirmation is mandatory."
        )
    if not actor or not actor.strip():
        raise ValueError("Manual merge requires an authenticated operator actor identity.")
    if left_id == right_id:
        raise ValueError("Cannot merge a canonical entity with itself.")


def stable_hash_hex(text: str, length: int = 24) -> str:
    return hashlib.sha256((text or "").encode("utf-8", errors="replace")).hexdigest()[:length]


__all__ = [
    "SECRET_QUERY_KEYS",
    "redact_secrets_from_text",
    "sanitize_csv_cell",
    "sanitize_workspace_id",
    "scrub_payload_secrets",
    "scrub_secret_query_values",
    "stable_hash_hex",
    "strip_control_chars",
    "validate_safe_export_path",
    "verify_manual_merge_confirmation",
]
