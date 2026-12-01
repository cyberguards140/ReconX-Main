"""
ReconX Stage 37 — Security Hardening, Secret Redaction & Host/URL Normalization.

Reuses Stage 36 privacy guards (`redact_url_query_values`, `sanitize_csv_cell`,
`validate_safe_export_path`, `sanitize_param_name`) while adding strict IDN/punycode
host normalization, scheme/protocol verification, and bounded JS excerpt redaction
without ever issuing active HTTP requests.
"""

from __future__ import annotations

import re
from typing import Any, List, Optional, Tuple
from urllib.parse import urlsplit, urlunsplit

from reconx.core.api_parameters.security import (
    redact_url_query_values,
    sanitize_csv_cell,
    sanitize_param_name,
    validate_safe_export_path,
    value_looks_secret,
)


__all__ = [
    "BOUNDED_EXCERPT_MAX",
    "THIRD_PARTY_SERVICE_HINTS",
    "classify_third_party_hint",
    "hosts_match_boundary",
    "normalize_host_idn",
    "redact_excerpt",
    "redact_header_names_only",
    "redact_url_query_values",
    "sanitize_csv_cell",
    "sanitize_param_name",
    "sanitize_source_location",
    "validate_safe_export_path",
]

BOUNDED_EXCERPT_MAX = 2000

_SECRET_INLINE_PATTERNS = [
    re.compile(r"(Authorization|X-API-Key|X-Auth-Token|Cookie|Set-Cookie)\s*[:=]\s*(['\"`])[^'\"`]{1,300}\2", re.IGNORECASE),
    re.compile(r"(bearer|basic)\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
    re.compile(r"(token|password|passwd|secret|api_?key|client_secret)\s*[:=]\s*(['\"`])[^'\"`]{1,200}\2", re.IGNORECASE),
    re.compile(r"([?&](?:api_?key|apikey|token|access_token|refresh_token|id_token|password|passwd|pwd|secret|client_secret|auth|session|session_?id|sid|key|code|signature|sig)=)([^&#'\"`\s]{1,200})", re.IGNORECASE),
    re.compile(r"(https?://)[^/@\s'\"`]+:[^/@\s'\"`]+@", re.IGNORECASE),
    re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{4,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{16,}\b"),
    re.compile(r"\bsk_(?:live|test)_[A-Za-z0-9]{12,}\b"),
]

THIRD_PARTY_SERVICE_HINTS = {
    "stripe.com": "payment_service",
    "paypal.com": "payment_service",
    "braintreegateway.com": "payment_service",
    "adyen.com": "payment_service",
    "google-analytics.com": "analytics_service",
    "googletagmanager.com": "analytics_service",
    "segment.io": "analytics_service",
    "segment.com": "analytics_service",
    "mixpanel.com": "analytics_service",
    "amplitude.com": "analytics_service",
    "hotjar.com": "analytics_service",
    "sentry.io": "analytics_service",
    "datadoghq.com": "analytics_service",
    "auth0.com": "auth_service",
    "okta.com": "auth_service",
    "cognito-idp": "auth_service",
    "accounts.google.com": "auth_service",
    "login.microsoftonline.com": "auth_service",
    "intercom.io": "third_party_api",
    "cdn.jsdelivr.net": "content_service",
    "unpkg.com": "content_service",
    "cdnjs.cloudflare.com": "content_service",
}


def normalize_host_idn(raw_host: Optional[str]) -> str:
    """Normalize hostnames safely including IDN -> lowercase punycode ASCII."""
    if not raw_host:
        return ""
    clean = "".join(ch for ch in str(raw_host).strip() if ord(ch) >= 32 and ch != "\x7f")
    clean = clean.strip(".").lower()
    if clean.startswith("[") and clean.endswith("]"):
        return clean
    try:
        return clean.encode("idna").decode("ascii").lower()
    except Exception:
        return clean


def parse_origin_parts(url_or_origin: Optional[str], fallback_host: str = "") -> Tuple[str, str, Optional[int], str]:
    """Return `(origin, normalized_host, port, path)` stripping userinfo & secrets."""
    s = (url_or_origin or "").strip()
    if not s:
        h = normalize_host_idn(fallback_host)
        return (f"https://{h}" if h else ""), h, None, "/"
    if "://" not in s and not s.startswith("/"):
        s = f"https://{s}"
    try:
        parts = urlsplit(s)
        scheme = (parts.scheme or "https").lower()
        host = normalize_host_idn(parts.hostname or fallback_host)
        port = parts.port
        path = parts.path or "/"
        netloc = f"{host}:{port}" if port else host
        origin = f"{scheme}://{netloc}" if host else ""
        return origin, host, port, path
    except Exception:
        h = normalize_host_idn(fallback_host)
        return (f"https://{h}" if h else ""), h, None, "/"


def registrable_suffix(host: str) -> str:
    parts = [p for p in normalize_host_idn(host).split(".") if p]
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return host


def hosts_match_boundary(candidate_host: str, target_host: str, *, include_subdomains: bool = True) -> bool:
    ch = normalize_host_idn(candidate_host)
    th = normalize_host_idn(target_host)
    if not ch or not th:
        return False
    if ch == th:
        return True
    if include_subdomains and ch.endswith(f".{th}"):
        return True
    return False


def classify_third_party_hint(host: str, app_host: str, url_or_path: str = "") -> Tuple[bool, str]:
    """Conservatively determine third-party status and descriptive service category."""
    ch = normalize_host_idn(host)
    ah = normalize_host_idn(app_host)
    low_url = (url_or_path or "").lower()
    if not ch or not ah:
        if any(k in low_url for k in ("/auth", "/oauth", "/login", "/token", "/sso")):
            return False, "auth_service"
        return False, "application_backend"

    is_same_app = ch == ah
    is_same_site = registrable_suffix(ch) == registrable_suffix(ah) and bool(registrable_suffix(ah))
    is_third = not is_same_site

    if low_url.startswith("wss://") or low_url.startswith("ws://"):
        return is_third, "websocket_service"
    for dom, cat in THIRD_PARTY_SERVICE_HINTS.items():
        if ch == dom or ch.endswith(f".{dom}") or dom in ch:
            return is_third, cat
    if is_third:
        return True, "third_party_api"
    if not is_same_app:
        return False, "internal_service"
    if any(k in low_url for k in ("/auth", "/oauth", "/login", "/token", "/sso")):
        return False, "auth_service"
    return False, "application_backend"


def redact_excerpt(raw_text: Optional[str], *, max_len: int = 240, custom_sensitive: Optional[List[str]] = None) -> str:
    """Strip inline credentials, secret tokens, and clamp length safely."""
    if not raw_text:
        return ""
    cleaned = "".join(ch for ch in str(raw_text) if ord(ch) >= 32 or ch in "\t ")
    for pat in _SECRET_INLINE_PATTERNS:
        if pat.pattern.startswith("([?&]") or pat.pattern.startswith("(https?://)"):
            cleaned = pat.sub(r"\1[REDACTED]", cleaned)
        else:
            cleaned = pat.sub("[REDACTED]", cleaned)
    for kw in (custom_sensitive or []):
        k = (kw or "").strip()
        if k:
            cleaned = re.sub(
                rf"\b{re.escape(k)}\s*[:=]\s*(['\"`])[^'\"`]{{1,200}}\1",
                f"{k}=[REDACTED]",
                cleaned,
                flags=re.IGNORECASE,
            )
            cleaned = re.sub(
                rf"([?&]{re.escape(k)}=)([^&#'\"`\s]{{1,200}})",
                r"\1[REDACTED]",
                cleaned,
                flags=re.IGNORECASE,
            )
    if value_looks_secret(cleaned):
        return "[REDACTED_EXCERPT]"
    cap = max(32, min(max_len, BOUNDED_EXCERPT_MAX))
    return cleaned[:cap] + ("..." if len(cleaned) > cap else "")


def sanitize_source_location(url_or_path: Optional[str]) -> str:
    """Strip query secrets & userinfo from source asset/page/endpoint URLs."""
    s = (url_or_path or "").strip()
    if not s:
        return ""
    if "://" in s or "?" in s:
        return redact_url_query_values(s)
    return "".join(ch for ch in s if ord(ch) >= 32 and ch != "\x7f")[:512]


def redact_header_names_only(header_names: List[str], *, extra_sensitive: Optional[List[str]] = None) -> List[str]:
    """Retain ONLY safe normalized header names (never values)."""
    out: List[str] = []
    seen = set()
    for h in header_names:
        name = "".join(ch for ch in str(h).strip() if ord(ch) >= 32 and ch != "\x7f")[:128]
        if not name:
            continue
        low = name.lower()
        if low not in seen:
            seen.add(low)
            out.append(name)
    return out
