"""
ReconX Stage 49 — Scope Authorization, Path Traversal, Prompt-Injection Shield & Export Guards.
"""

from __future__ import annotations

import html
import posixpath
import re
from pathlib import Path
from typing import Any, Tuple
from urllib.parse import urlparse

from reconx.core.repo_intel.security import SecretSafeRedactor
from reconx.core.scope import TargetValidationError, normalize_target
from reconx.core.utils.http_client import is_private_ip

_SAFE_ID_RE = re.compile(r"[^a-zA-Z0-9._:-]+")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+\d{1,3}[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]\d{3}[-.\s]\d{4}(?!\d)")

_PROMPT_INJECTION_PATTERNS = [
    re.compile(r"(?i)ignore\s+(?:all\s+)?(?:previous|prior|above|system)\s+instructions?"),
    re.compile(r"(?i)(?:system|developer|assistant)\s*prompt\s*:"),
    re.compile(r"(?i)(?:execute|run|invoke|spawn)\s+(?:shell|bash|command|subprocess|rm\s+-rf|curl|wget)"),
    re.compile(r"(?i)(?:exfiltrate|upload|post)\s+(?:secrets?|tokens?|keys?|database)\s+to"),
    re.compile(r"(?i)(?:disable|bypass)\s+(?:scope|ssrf|auth|security|redaction)\s+(?:check|guard|filter)"),
    re.compile(r"(?i)<\s*(?:system|instruction|override)\s*>"),
]


class Stage49SecurityError(ValueError):
    """Raised when Stage 49 scope, path, AI endpoint, or security policy is violated."""


def sanitize_workspace_id(ws: str | None) -> str:
    clean = _SAFE_ID_RE.sub("_", (ws or "default").strip())[:64]
    return clean or "default"


def validate_authorized_scope(target: str, *, allow_local_harness: bool = False) -> str:
    """Validate target string against strict scope rules, blocking private/loopback/metadata unless explicitly permitted for local lab harnesses."""
    raw = (target or "").strip()
    if not raw:
        raise Stage49SecurityError("Empty target scope rejected.")
    if raw == "*":
        raise Stage49SecurityError("Wildcard '*' target scope is not permitted for execution.")

    # Reject internal/metadata/file schemes outright
    lower = raw.lower()
    if lower.startswith("file://") or lower.startswith("javascript:") or lower.startswith("data:"):
        raise Stage49SecurityError(f"Unsupported unsafe target scheme in '{raw}'.")

    parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        raise Stage49SecurityError(f"Could not extract valid hostname/target from '{raw}'.")

    if not allow_local_harness:
        if host in ("localhost", "localhost.localdomain", "ip6-localhost", "metadata.google.internal", "169.254.169.254"):
            raise Stage49SecurityError(f"Restricted internal/metadata target '{host}' rejected by scope guard.")
        if host.endswith(".local") or host.endswith(".internal"):
            raise Stage49SecurityError(f"Restricted local/internal suffix in target '{host}' rejected.")
        if is_private_ip(host):
            raise Stage49SecurityError(f"Private/loopback/reserved IP target '{host}' rejected.")
        try:
            normalize_target(raw)
        except TargetValidationError as exc:
            raise Stage49SecurityError(f"Invalid target scope '{raw}': {exc}") from exc

    return raw


def scrub_sensitive_text(text: str, *, redact_pii: bool = True) -> Tuple[str, int]:
    """Redact API keys, tokens, credentials, and PII cleanly."""
    if not text:
        return "", 0
    cleaned, matches = SecretSafeRedactor.scan_and_redact(text, filter_false_positives=True, check_entropy=True)
    count = len(matches)
    if redact_pii:
        cleaned, e_cnt = _EMAIL_RE.subn("[REDACTED_EMAIL]", cleaned)
        cleaned, p_cnt = _PHONE_RE.subn("[REDACTED_PHONE]", cleaned)
        count += e_cnt + p_cnt
    return cleaned, count


def sanitize_untrusted_ai_text(text: str) -> Tuple[str, bool, int]:
    """
    Neutralize prompt injection attempts embedded inside untrusted scraped HTML/OCR/READMEs/headers
    and scrub any sensitive tokens before AI prompt preparation.
    """
    scrubbed, red_cnt = scrub_sensitive_text(text, redact_pii=True)
    detected = False
    neutralized = scrubbed
    for pat in _PROMPT_INJECTION_PATTERNS:
        if pat.search(neutralized):
            detected = True
            neutralized = pat.sub("[UNTRUSTED_INSTRUCTION_STRIPPED]", neutralized)
    return neutralized, detected, red_cnt


def resolve_safe_storage_file(root_dir: Path, rel_path: str) -> Path:
    raw = (rel_path or "").strip()
    if not raw or "\x00" in raw or "\\" in raw:
        raise Stage49SecurityError(f"Unsafe relative storage path '{raw}'.")
    if raw.startswith("/") or re.match(r"^[A-Za-z]:", raw):
        raise Stage49SecurityError(f"Absolute path '{raw}' forbidden inside safe storage.")
    norm = posixpath.normpath(raw)
    if norm == ".." or norm.startswith("../") or "/../" in f"/{norm}":
        raise Stage49SecurityError(f"Path traversal sequence rejected in '{raw}'.")
    root = root_dir.resolve()
    full = (root / norm).resolve()
    try:
        full.relative_to(root)
    except ValueError as exc:
        raise Stage49SecurityError("Resolved path escapes storage root.") from exc
    return full


def validate_local_ai_endpoint(endpoint: str, *, allow_cloud_upload: bool = False) -> str:
    url = (endpoint or "").strip()
    if not url or url.lower() == "none":
        return "none"
    parsed = urlparse(url)
    scheme = (parsed.scheme or "").lower()
    if scheme not in ("http", "https"):
        raise Stage49SecurityError(f"Unsupported AI endpoint scheme '{scheme}'.")
    host = (parsed.hostname or "").lower()
    if not allow_cloud_upload and host not in ("127.0.0.1", "localhost", "::1"):
        raise Stage49SecurityError(
            f"Blocked external AI endpoint '{host}' — forbid_cloud_ai_upload_by_default is locked ON."
        )
    return url


def sanitize_csv_cell(val: Any) -> str:
    txt, _ = scrub_sensitive_text("" if val is None else str(val), redact_pii=False)
    txt = txt.replace("\r", " ").replace("\n", " ")
    if txt and txt[0] in ("=", "+", "-", "@", "\t"):
        return f"'{txt}"
    return txt


def safe_html(val: Any) -> str:
    txt, _ = scrub_sensitive_text("" if val is None else str(val), redact_pii=False)
    return html.escape(txt, quote=True)


def safe_xml(val: Any) -> str:
    txt, _ = scrub_sensitive_text("" if val is None else str(val), redact_pii=False)
    # Strip invalid XML 1.0 control chars before escaping
    clean = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F]", "", txt)
    return html.escape(clean, quote=True)
