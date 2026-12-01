"""
ReconX Stage 36 — Sensitivity Classification, Mandatory Redaction & Input Hardening.

Enforces non-overridable sensitive-value redaction across query values, headers,
cookies, examples, logs, exceptions, and exported artifacts while providing conservative,
non-conclusive heuristic sensitivity labels.
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlsplit, urlunsplit

from reconx.core.api_parameters.models import (
    SensitivityLabel,
)


MAX_PARAM_NAME_LENGTH = 512
MAX_VALUE_SUMMARY_LENGTH = 64

AUTH_SENSITIVE_NAMES = {
    "authorization",
    "proxy-authorization",
    "x-api-key",
    "api_key",
    "apikey",
    "api-key",
    "token",
    "access_token",
    "refresh_token",
    "id_token",
    "password",
    "passwd",
    "pwd",
    "secret",
    "client_secret",
    "private_key",
    "credential",
    "credentials",
    "signature",
    "sig",
    "jwt",
    "bearer",
    "oauth_token",
    "x-auth-token",
}

SESSION_SENSITIVE_NAMES = {
    "session",
    "sessionid",
    "session_id",
    "jsessionid",
    "phpsessid",
    "asp.net_sessionid",
    "sid",
    "cookie",
    "set-cookie",
    "csrf",
    "csrftoken",
    "xsrf",
    "_csrf",
    "nonce",
    "state",
}

PII_CANDIDATE_NAMES = {
    "email",
    "e-mail",
    "mail",
    "phone",
    "phone_number",
    "mobile",
    "ssn",
    "dob",
    "birth_date",
    "address",
    "street",
    "zipcode",
    "postal_code",
    "first_name",
    "last_name",
    "full_name",
    "passport",
    "national_id",
    "credit_card",
    "card_number",
    "cvv",
    "iban",
    "account_number",
    "lat",
    "lng",
    "latitude",
    "longitude",
    "geolocation",
}

INTERNAL_METADATA_NAMES = {
    "file",
    "filepath",
    "file_path",
    "filename",
    "path",
    "dir",
    "redirect",
    "redirect_uri",
    "next",
    "return_url",
    "callback",
    "dest",
    "url",
    "uri",
    "host",
    "internal_id",
    "tenant_id",
    "org_id",
    "debug",
    "trace",
}

_SECRET_VALUE_REGEXES = [
    re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
    re.compile(r"Basic\s+[A-Za-z0-9+/=]{6,}", re.IGNORECASE),
    re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{4,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{12,}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]

_HIGH_RISK_HEADERS = {
    "authorization",
    "proxy-authorization",
    "cookie",
    "set-cookie",
    "x-api-key",
    "x-auth-token",
    "x-csrf-token",
    "x-xsrf-token",
}

_SAFE_PLACEHOLDERS = {"", "<REDACTED>", "[REDACTED]", "REDACTED", "EXAMPLE", "YOUR_TOKEN", "YOUR_API_KEY"}


def sanitize_param_name(raw_name: str, *, max_len: int = MAX_PARAM_NAME_LENGTH) -> Tuple[str, bool]:
    """Clamp excessively long or control-character parameter names cleanly."""
    cleaned = "".join(ch for ch in (raw_name or "") if ord(ch) >= 32 and ch != "\x7f")
    truncated = len(cleaned) > max_len
    return cleaned[:max_len], truncated


def classify_sensitivity(
    name: str,
    *,
    structural_path: str = "",
    custom_sensitive_names: Optional[List[str]] = None,
) -> Tuple[SensitivityLabel, List[str]]:
    """
    Heuristically classify parameter sensitivity without asserting presence or absence of a vulnerability.
    """
    candidates = {n.lower().strip() for n in (name or "").replace(".", "_").replace("[", "_").replace("]", "").split("_") if n}
    full_low = (name or "").strip().lower()
    path_low = (structural_path or "").strip().lower()
    reasons: List[str] = []

    custom_set = {c.strip().lower() for c in (custom_sensitive_names or []) if c.strip()}
    if full_low in custom_set or candidates & custom_set:
        reasons.append("matched custom sensitivity rule")
        return SensitivityLabel.POTENTIALLY_SENSITIVE, reasons

    if full_low in AUTH_SENSITIVE_NAMES or candidates & AUTH_SENSITIVE_NAMES or any(
        kw in full_low for kw in ("password", "secret", "token", "apikey", "api_key", "private_key", "credential")
    ):
        reasons.append(f"name '{full_low}' matches authentication/credential heuristic")
        return SensitivityLabel.AUTHENTICATION_RELATED, reasons

    if full_low in SESSION_SENSITIVE_NAMES or candidates & SESSION_SENSITIVE_NAMES or "sess" in full_low or "csrf" in full_low:
        reasons.append(f"name '{full_low}' matches session/CSRF identifier heuristic")
        return SensitivityLabel.SESSION_RELATED, reasons

    if full_low in PII_CANDIDATE_NAMES or candidates & PII_CANDIDATE_NAMES or any(
        kw in path_low for kw in ("email", "phone", "address", "ssn", "credit_card", "dob")
    ):
        reasons.append(f"name '{full_low}' matches personal/financial/location data heuristic")
        return SensitivityLabel.PERSONAL_DATA_CANDIDATE, reasons

    if full_low in INTERNAL_METADATA_NAMES or candidates & INTERNAL_METADATA_NAMES:
        reasons.append(f"name '{full_low}' matches internal path/routing/metadata heuristic")
        return SensitivityLabel.INTERNAL_METADATA_CANDIDATE, reasons

    if not full_low:
        return SensitivityLabel.UNKNOWN, ["empty parameter identifier"]

    return SensitivityLabel.NO_SENSITIVITY_SIGNAL, []


def value_looks_secret(raw_value: Optional[str]) -> bool:
    if not raw_value:
        return False
    val = str(raw_value)
    return any(pat.search(val) for pat in _SECRET_VALUE_REGEXES)


def redact_parameter_value(
    param_name: str,
    raw_value: Optional[str],
    *,
    sensitivity: Optional[SensitivityLabel] = None,
    always_redact_values: bool = True,
) -> Tuple[Optional[str], bool]:
    """
    Mandatory Stage 36 redaction: NEVER return or store sensitive credentials/tokens/session values.
    Returns (safe_summary_or_None, was_redacted).
    """
    if raw_value is None or str(raw_value) == "":
        return None, False

    val_str = str(raw_value)
    if val_str.strip().upper() in _SAFE_PLACEHOLDERS:
        return "[REDACTED]", True

    sens = sensitivity or classify_sensitivity(param_name)[0]
    if always_redact_values or sens != SensitivityLabel.NO_SENSITIVITY_SIGNAL or value_looks_secret(val_str):
        # Never persist raw secrets or request values unnecessarily
        if sens in (
            SensitivityLabel.AUTHENTICATION_RELATED,
            SensitivityLabel.SESSION_RELATED,
            SensitivityLabel.POTENTIALLY_SENSITIVE,
        ) or value_looks_secret(val_str):
            return "[REDACTED]", True
        # Non-sensitive scalar type/length summary only (no raw value leaked)
        if val_str.isdigit():
            return "<int>", True
        if val_str.lower() in ("true", "false"):
            return "<bool>", True
        return f"<len:{min(len(val_str), 999)}>", True

    return f"<len:{min(len(val_str), 999)}>", True


def redact_url_query_values(url: str) -> str:
    """
    Strip URL userinfo and mask all query-string values cleanly while preserving key names and order.
    """
    if not url:
        return ""
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        netloc = f"{host}:{parts.port}" if parts.port else (host or parts.netloc)
        if not parts.query:
            return urlunsplit((parts.scheme, netloc, parts.path, "", parts.fragment))

        tokens = re.split(r"(&|;)", parts.query)
        masked_parts = []
        for tok in tokens:
            if tok in ("&", ";"):
                masked_parts.append(tok)
            elif "=" in tok:
                k, v = tok.split("=", 1)
                masked_parts.append(f"{k}=" + ("[REDACTED]" if v else ""))
            else:
                masked_parts.append(tok)
        return urlunsplit((parts.scheme, netloc, parts.path, "".join(masked_parts), parts.fragment))
    except Exception:
        return url.split("?")[0] + "?[REDACTED_QUERY]"


def redact_header_value(header_name: str, header_value: Optional[str]) -> Tuple[Optional[str], bool]:
    low = (header_name or "").strip().lower()
    if low in _HIGH_RISK_HEADERS or "token" in low or "auth" in low or "key" in low or "secret" in low or value_looks_secret(header_value):
        return "[REDACTED]", True
    if header_value:
        return "[OBSERVED_REDACTED]", True
    return None, False


def validate_safe_export_path(output_path: str, base_dir: Optional[str] = None) -> Path:
    """Prevent path traversal when writing Stage 36 report exports to disk."""
    if not output_path or "\x00" in output_path:
        raise ValueError("Invalid export path")
    resolved = Path(output_path).resolve(strict=False)
    if base_dir:
        base_resolved = Path(base_dir).resolve(strict=False)
        try:
            resolved.relative_to(base_resolved)
        except ValueError as exc:
            raise PermissionError(f"Export path traversal blocked outside '{base_resolved}': {output_path}") from exc
    return resolved


def sanitize_csv_cell(value: Any) -> str:
    """Neutralize spreadsheet formula injection (=, +, -, @) while converting cleanly to string."""
    s = "" if value is None else str(value)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s
