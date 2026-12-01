"""
ReconX Stage 40 — Outbound Scope Boundaries, SSRF Defense, Secret Masking & Disclosure Controls.
"""

from __future__ import annotations

import ipaddress
import re
from threading import RLock
from typing import Iterable, Optional, Set, Tuple
from urllib.parse import urlsplit

from reconx.core.external_intel.models import ExternalIntelConfig, QueryType
from reconx.core.infra_intel.security import (
    is_public_safe_host_or_ip,
    normalize_ip_address,
    redact_excerpt,
    sanitize_csv_cell,
    sanitize_domain,
    sanitize_source_location,
    validate_safe_export_path,
)


__all__ = [
    "ScopeBoundaryViolationError",
    "check_public_submission_gate",
    "is_public_safe_host_or_ip",
    "mask_secret",
    "normalize_ip_address",
    "redact_excerpt",
    "redact_secrets_from_text",
    "register_runtime_secret",
    "sanitize_csv_cell",
    "sanitize_domain",
    "sanitize_source_location",
    "validate_outbound_identifier",
    "validate_outbound_provider_url",
    "validate_safe_export_path",
]


class ScopeBoundaryViolationError(ValueError):
    """Raised when an external query would violate private IP/domain, SSRF, or disclosure scope."""


_RUNTIME_SECRET_LOCK = RLock()
_KNOWN_RUNTIME_SECRETS: Set[str] = set()

_GENERIC_SECRET_PATTERNS = [
    re.compile(r"([?&](?:api_?key|apikey|token|key|secret|auth|password)=)([^&\s'\"]+)", re.IGNORECASE),
    re.compile(r"\b(?:Bearer|Basic)\s+[A-Za-z0-9\-._~+/=]{6,}", re.IGNORECASE),
    re.compile(r"\b(?:sk_live|sk_test|ghp|gho|AKIA)[A-Za-z0-9_-]{8,}\b"),
]

_SENSITIVE_DEFAULT_SUFFIXES = (".local", ".internal", ".corp", ".home", ".lan", ".localhost", ".invalid")


def register_runtime_secret(secret_value: Optional[str]) -> None:
    if not secret_value or len(str(secret_value).strip()) < 6:
        return
    with _RUNTIME_SECRET_LOCK:
        _KNOWN_RUNTIME_SECRETS.add(str(secret_value).strip())


def mask_secret(raw: Optional[str]) -> str:
    s = (raw or "").strip()
    if not s:
        return "[UNSET]"
    if len(s) <= 8:
        return "*" * max(3, len(s))
    return f"{s[:4]}{'*' * min(12, len(s) - 8)}{s[-4:]}"


def redact_secrets_from_text(
    text: Optional[str],
    extra_secrets: Optional[Iterable[str]] = None,
    *,
    max_len: Optional[int] = None,
) -> str:
    if text is None:
        return ""
    raw = str(text)
    if max_len is not None:
        out = redact_excerpt(raw, max_len=max_len)
    else:
        out = "".join(ch if ord(ch) >= 32 or ch in "\t\n\r" else "?" for ch in raw)
    for pat in _GENERIC_SECRET_PATTERNS:
        if pat.groups >= 2:
            out = pat.sub(r"\1[REDACTED]", out)
        else:
            out = pat.sub("[REDACTED]", out)

    with _RUNTIME_SECRET_LOCK:
        secrets_snapshot = list(_KNOWN_RUNTIME_SECRETS)
    for ex in extra_secrets or ():
        if ex and len(str(ex).strip()) >= 6:
            secrets_snapshot.append(str(ex).strip())

    for sec in sorted(secrets_snapshot, key=len, reverse=True):
        if sec in out:
            out = out.replace(sec, "[REDACTED]")
    return out


def validate_outbound_provider_url(url: str, allowed_hosts: Iterable[str]) -> str:
    """Enforce HTTPS-only public endpoint belonging strictly to provider's allowlisted hosts."""
    clean = (url or "").strip()
    if not clean or any(ch in clean for ch in ("\r", "\n", "\x00")):
        raise ScopeBoundaryViolationError("Outbound provider URL contains illegal characters.")
    parsed = urlsplit(clean)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ScopeBoundaryViolationError("External intelligence providers MUST use explicit HTTPS URLs.")
    host = parsed.hostname.lower().rstrip(".")
    allowed = {h.lower().rstrip(".") for h in allowed_hosts if h}
    if host not in allowed:
        raise ScopeBoundaryViolationError(f"Blocked outbound request to non-allowlisted provider host '{host}'.")
    if not is_public_safe_host_or_ip(host):
        raise ScopeBoundaryViolationError(f"Blocked SSRF risk host '{host}' in provider endpoint.")
    return clean


def validate_outbound_identifier(
    identifier: str,
    query_type: QueryType,
    config: ExternalIntelConfig,
) -> Tuple[str, str]:
    """
    Validate target domain/IP/URL strictly before allowing any external provider lookup.
    Returns (normalized_identifier, identifier_kind).
    """
    raw = (identifier or "").strip()
    if not raw or any(ch in raw for ch in ("\r", "\n", "\x00")):
        raise ScopeBoundaryViolationError("Empty or control-character identifier cannot be sent externally.")

    if config.enable_external_disclosure is False:
        raise ScopeBoundaryViolationError("External disclosure is disabled (`enable_external_disclosure=False`).")

    # Reject internal/private IPs & local-only hostnames unless explicitly relaxed (never relaxed if exclude_internal_ips=True)
    host_candidate = raw
    id_kind = "domain"

    if query_type in (QueryType.IP_LOOKUP, QueryType.ASN_LOOKUP) or raw.upper().startswith("AS"):
        if raw.upper().startswith("AS") and raw[2:].isdigit():
            asn_num = int(raw[2:])
            if asn_num <= 0:
                raise ScopeBoundaryViolationError(f"Invalid ASN identifier '{raw}'.")
            return f"AS{asn_num}", "asn"
        try:
            cip, _ver, scope = normalize_ip_address(raw)
            id_kind = "ip"
            if (config.exclude_internal_ips is not False or config.exclude_private_assets is not False) and scope != "PUBLIC":
                raise ScopeBoundaryViolationError(
                    f"Refused to disclose {scope} IP '{cip}' to external intelligence provider."
                )
            return cip, id_kind
        except ValueError:
            pass

    if "://" in raw or query_type in (QueryType.URL_HISTORY, QueryType.URL_SCAN_SUBMIT) or (
        query_type == QueryType.REPUTATION and ("/" in raw or "?" in raw)
    ):
        parsed = urlsplit(raw if "://" in raw else f"https://{raw}")
        host_candidate = (parsed.hostname or "").lower().rstrip(".")
        id_kind = "url"
        if not host_candidate:
            raise ScopeBoundaryViolationError("Malformed URL cannot be submitted externally.")
        if parsed.username or parsed.password:
            raise ScopeBoundaryViolationError("Refused to transmit URL containing embedded credentials.")
        if config.exclude_authenticated_urls is not False and (
            parsed.query or any(k in raw.lower() for k in ("token=", "session=", "auth=", "apikey=", "password=", "/admin"))
        ):
            # Strip query params or refuse if query_type is direct submission
            if query_type == QueryType.URL_SCAN_SUBMIT:
                raise ScopeBoundaryViolationError("Refused to submit URL with sensitive/authenticated parameters publicly.")
            clean_url = f"{parsed.scheme}://{host_candidate}{parsed.path or '/'}"
            raw_norm = clean_url
        else:
            raw_norm = raw

        if not is_public_safe_host_or_ip(host_candidate) and (
            config.exclude_private_assets is not False or config.exclude_internal_ips is not False
        ):
            raise ScopeBoundaryViolationError(
                f"Refused to disclose private/internal/metadata URL host '{host_candidate}' externally."
            )
        return raw_norm if id_kind == "url" else host_candidate, id_kind

    clean_dom = sanitize_domain(host_candidate)
    if clean_dom == "unknown.invalid":
        raise ScopeBoundaryViolationError(f"Invalid domain identifier '{raw}'.")

    # Reject literal IP if passed into domain lookup when private
    try:
        cip, _v, scope = normalize_ip_address(clean_dom)
        if config.exclude_internal_ips is not False and scope != "PUBLIC":
            raise ScopeBoundaryViolationError(f"Refused to disclose {scope} IP '{cip}' externally.")
        return cip, "ip"
    except ValueError:
        pass

    if config.exclude_private_assets is not False and (
        not is_public_safe_host_or_ip(clean_dom) or clean_dom.endswith(_SENSITIVE_DEFAULT_SUFFIXES)
    ):
        raise ScopeBoundaryViolationError(f"Refused to disclose internal/local hostname '{clean_dom}' externally.")

    if config.exclude_sensitive_domains is not False and config.sensitive_domain_patterns:
        for tok in [p.strip().lower() for p in config.sensitive_domain_patterns.split(",") if p.strip()]:
            if tok in clean_dom:
                raise ScopeBoundaryViolationError(
                    f"Blocked external query for sensitive-excluded domain matching '{tok}'."
                )

    return clean_dom, "domain"


def check_public_submission_gate(
    provider_id: str,
    identifier: str,
    query_type: QueryType,
    config: ExternalIntelConfig,
) -> Optional[str]:
    """Require explicit disclosure confirmation before submitting targets to public scan/reputation submit APIs."""
    if query_type == QueryType.URL_SCAN_SUBMIT:
        if config.enable_public_submissions is not True or config.public_submission_confirmed is not True:
            return (
                f"Blocked public scan submission to '{provider_id}' for '{identifier}': requires explicit "
                "`enable_public_submissions=True` AND `public_submission_confirmed=True` "
                "(submitted identifiers may be publicly indexed and retained by the provider)."
            )
    if query_type == QueryType.REPUTATION and config.enable_reputation_queries is False:
        return f"Reputation query to '{provider_id}' skipped because `enable_reputation_queries=False`."
    return None
