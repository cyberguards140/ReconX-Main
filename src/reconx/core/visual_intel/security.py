"""
ReconX Stage 48 — Visual Scope, Redirect Anti-SSRF, Path Traversal, Secret/PII & Export Guards.

Reuses Stage 24 HttpSecurityValidator & Stage 47 SecretSafeRedactor cleanly.
"""

from __future__ import annotations

import html
import ipaddress
import os
import posixpath
import re
import socket
from pathlib import Path
from typing import Any, Iterable, Optional, Tuple
from urllib.parse import urlparse

from reconx.core.http.security import HttpSecurityValidator
from reconx.core.repo_intel.security import SecretSafeRedactor

_SAFE_WS_RE = re.compile(r"[^a-zA-Z0-9._:-]+")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+\d{1,3}[-.\s]?)?(?:\(\d{3}\)|\d{3})[-.\s]\d{3}[-.\s]\d{4}(?!\d)")


class VisualScopeViolationError(ValueError):
    """Raised when a URL/redirect escapes authorized target scope."""


class VisualSsrfBlockedError(ValueError):
    """Raised when a target or redirect points to loopback/private/metadata/local scheme."""


class VisualPathSafetyError(ValueError):
    """Raised when artifact path traversal or unsafe file access is attempted."""


def sanitize_workspace_id(ws: Optional[str]) -> str:
    clean = _SAFE_WS_RE.sub("_", (ws or "default").strip())[:64]
    return clean or "default"


class VisualScopeAndSsrfGuard:
    """Validates schemes, hostnames, resolved IPs, redirect chains, and authorized target scope."""

    ALLOWED_SCHEMES = frozenset({"http", "https"})
    BLOCKED_HOSTS = frozenset({
        "localhost",
        "localhost.localdomain",
        "ip6-localhost",
        "metadata",
        "metadata.google.internal",
        "metadata.goog",
        "169.254.169.254",
    })

    @classmethod
    def _is_unsafe_ip(cls, ip_str: str) -> bool:
        try:
            ip_obj = ipaddress.ip_address(ip_str.split("%")[0].strip("[]"))
        except ValueError:
            return False
        return bool(
            ip_obj.is_private
            or ip_obj.is_loopback
            or ip_obj.is_link_local
            or ip_obj.is_multicast
            or ip_obj.is_reserved
            or ip_obj.is_unspecified
        )

    @classmethod
    def validate_url(
        cls,
        url: str,
        *,
        target_scope: Optional[str] = None,
        allowed_hosts: Optional[Iterable[str]] = None,
        allow_local_harness: bool = False,
        resolve_dns: bool = False,
    ) -> str:
        raw = (url or "").strip()
        if not raw:
            raise VisualSsrfBlockedError("Empty URL rejected.")
        parsed = urlparse(raw)
        scheme = (parsed.scheme or "").lower()
        if scheme not in cls.ALLOWED_SCHEMES:
            raise VisualSsrfBlockedError(f"Unsupported scheme '{scheme}'; only http/https allowed.")
        host = (parsed.hostname or "").strip().lower().rstrip(".")
        if not host:
            raise VisualSsrfBlockedError("Missing URL hostname rejected.")

        if not allow_local_harness:
            if host in cls.BLOCKED_HOSTS or host.endswith(".local") or host.endswith(".internal"):
                raise VisualSsrfBlockedError(f"Restricted internal/metadata host '{host}' blocked by SSRF guard.")
            if cls._is_unsafe_ip(host):
                raise VisualSsrfBlockedError(f"Private/loopback/reserved IP '{host}' blocked by SSRF guard.")
            ok_s24, err_s24, _ = HttpSecurityValidator.validate_scope(raw, allow_private=False)
            if not ok_s24:
                raise VisualSsrfBlockedError(err_s24 or f"Stage 24 scope validator rejected '{host}'.")

        if resolve_dns and not allow_local_harness:
            try:
                for _f, _t, _p, _c, sockaddr in socket.getaddrinfo(host, parsed.port or (443 if scheme == "https" else 80)):
                    if cls._is_unsafe_ip(sockaddr[0]):
                        raise VisualSsrfBlockedError(f"DNS resolution for '{host}' returned unsafe IP '{sockaddr[0]}'.")
            except VisualSsrfBlockedError:
                raise
            except socket.gaierror:
                pass

        # Target scope enforcement
        allowed_set = {h.strip().lower() for h in (allowed_hosts or []) if h and h.strip()}
        if target_scope and target_scope not in ("default", "all", "*"):
            ts_clean = target_scope.strip().lower()
            if ts_clean.startswith("http://") or ts_clean.startswith("https://"):
                ts_clean = (urlparse(ts_clean).hostname or "").lower()
            ts_clean = ts_clean.split(":")[0]
            if ts_clean:
                allowed_set.add(ts_clean)
        if allowed_set:
            if not any(host == a or host.endswith(f".{a}") for a in allowed_set):
                raise VisualScopeViolationError(f"Host '{host}' is outside authorized target scope ({sorted(allowed_set)}).")
        return raw


def redact_visual_text(text: str, *, redact_pii: bool = True) -> Tuple[str, int]:
    """Scrub secrets and optional PII (email/phone) cleanly before DB storage or UI display."""
    if not text:
        return "", 0
    cleaned, matches = SecretSafeRedactor.scan_and_redact(text, filter_false_positives=True, check_entropy=True)
    red_cnt = len(matches)
    if redact_pii:
        cleaned, e_cnt = _EMAIL_RE.subn("[REDACTED_EMAIL]", cleaned)
        cleaned, p_cnt = _PHONE_RE.subn("[REDACTED_PHONE]", cleaned)
        red_cnt += e_cnt + p_cnt
    return cleaned, red_cnt


def safe_artifact_rel_path(rel_path: str) -> str:
    raw = (rel_path or "").strip()
    if not raw or "\x00" in raw or "\\" in raw:
        raise VisualPathSafetyError(f"Unsafe artifact relative path '{raw}'.")
    if raw.startswith("/") or re.match(r"^[A-Za-z]:", raw):
        raise VisualPathSafetyError(f"Absolute artifact path '{raw}' forbidden.")
    norm = posixpath.normpath(raw)
    if norm == ".." or norm.startswith("../") or "/../" in f"/{norm}":
        raise VisualPathSafetyError(f"Path traversal rejected in '{raw}'.")
    return norm


def resolve_safe_artifact_file(base_dir: Path, rel_path: str) -> Path:
    norm = safe_artifact_rel_path(rel_path)
    base_resolved = base_dir.resolve()
    full = (base_resolved / norm).resolve()
    try:
        full.relative_to(base_resolved)
    except ValueError as exc:
        raise VisualPathSafetyError("Resolved artifact path escaped storage root.") from exc
    return full


def sanitize_csv_cell(val: Any) -> str:
    txt, _ = redact_visual_text("" if val is None else str(val), redact_pii=False)
    txt = txt.replace("\r", " ").replace("\n", " ")
    if txt and txt[0] in ("=", "+", "-", "@", "\t"):
        return f"'{txt}"
    return txt


def safe_html(val: Any) -> str:
    txt, _ = redact_visual_text("" if val is None else str(val), redact_pii=False)
    return html.escape(txt, quote=True)
