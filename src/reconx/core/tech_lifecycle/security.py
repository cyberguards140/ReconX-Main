"""
ReconX Stage 41 — Lifecycle Security, Dataset Integrity, SSRF & Non-Vulnerability Guardrails.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List

from reconx.core.external_intel.security import (
    ScopeBoundaryViolationError,
    redact_secrets_from_text,
    sanitize_csv_cell,
    validate_outbound_provider_url,
    validate_safe_export_path,
)


VULNERABILITY_STATUS_NOT_ASSESSED = "not_assessed_by_lifecycle_stage"

_MAX_DATASET_BYTES = 5_000_000
_UNSAFE_PAYLOAD_PATTERNS = (
    re.compile(r"<script\b", re.IGNORECASE),
    re.compile(r"__import__\s*\(", re.IGNORECASE),
    re.compile(r"\beval\s*\(", re.IGNORECASE),
    re.compile(r"\bexec\s*\(", re.IGNORECASE),
    re.compile(r"javascript:", re.IGNORECASE),
)

__all__ = [
    "ScopeBoundaryViolationError",
    "VULNERABILITY_STATUS_NOT_ASSESSED",
    "redact_secrets_from_text",
    "sanitize_csv_cell",
    "validate_imported_dataset_payload",
    "validate_outbound_provider_url",
    "validate_safe_export_path",
]


def validate_imported_dataset_payload(raw_json: str) -> Dict[str, Any]:
    """Validate local or external lifecycle JSON dataset safely without code execution or injection."""
    if not raw_json or not isinstance(raw_json, str):
        raise ValueError("Lifecycle dataset JSON payload cannot be empty.")
    if len(raw_json.encode("utf-8", errors="ignore")) > _MAX_DATASET_BYTES:
        raise ValueError(f"Lifecycle dataset exceeds maximum permitted size ({_MAX_DATASET_BYTES} bytes).")
    for pat in _UNSAFE_PAYLOAD_PATTERNS:
        if pat.search(raw_json):
            raise ValueError("Lifecycle dataset rejected: unsafe script or dynamic execution pattern detected.")
    try:
        parsed = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid lifecycle dataset JSON: {exc.msg}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("Lifecycle dataset JSON root must be an object containing products and/or policies.")
    for key in ("products", "policies", "releases"):
        val = parsed.get(key)
        if val is not None and not isinstance(val, list):
            raise ValueError(f"Dataset field '{key}' must be a JSON array.")
    return parsed
