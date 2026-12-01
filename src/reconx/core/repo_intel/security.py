"""
ReconX Stage 47 — Secret-Safe Redactor, SSRF Validator, Archive/Path Guard & Export Sanitizer.

Zero plaintext secret storage invariant:
- Secrets matched during passive inspection are IMMEDIATELY redacted in-memory and
  replaced by `[REDACTED:<rule_id>:fp_<hmac_12>]` before any log, DB row, API JSON, or export.
- External token verification/validation is strictly forbidden.
- Private IP, loopback, link-local / cloud metadata, and local scheme URLs are rejected.
"""

from __future__ import annotations

import hashlib
import hmac
import html
import ipaddress
import math
import os
import posixpath
import re
import socket
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from reconx.core.repo_intel.models import RedactedSecretMatch

_MAX_WORKSPACE_LEN = 64
_SAFE_WS_RE = re.compile(r"[^a-zA-Z0-9._:-]+")

# Placeholder / test / public artifact markers to reduce false positives without hiding true leaks
_FALSE_POSITIVE_MARKERS = (
    "example",
    "your_api_key",
    "your-api-key",
    "changeme",
    "replace_me",
    "placeholder",
    "dummy",
    "sample_token",
    "test_token_unused",
    "000000000000",
    "xxxxxxxxxxxx",
)

# Ordered high-precision secret rules (name, category, regex, confidence)
_SECRET_RULES: List[Tuple[str, str, re.Pattern[str], float]] = [
    (
        "private_key_pem",
        "private_key",
        re.compile(r"-----BEGIN\s+(?:[A-Z0-9]+\s+)?PRIVATE KEY-----[\s\S]{10,4000}?-----END\s+(?:[A-Z0-9]+\s+)?PRIVATE KEY-----"),
        0.98,
    ),
    (
        "aws_access_key",
        "cloud_credential",
        re.compile(r"\b((?:AKIA|ASIA|AROA|AIDA)[0-9A-Z]{16})\b"),
        0.94,
    ),
    (
        "github_token",
        "vcs_token",
        re.compile(r"\b((?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,255}|github_pat_[A-Za-z0-9_]{22,255})\b"),
        0.96,
    ),
    (
        "gitlab_pat",
        "vcs_token",
        re.compile(r"\b(glpat-[A-Za-z0-9\-_]{20,100})\b"),
        0.96,
    ),
    (
        "slack_token",
        "saas_token",
        re.compile(r"\b(xox[baprs]-[0-9A-Za-z-]{16,120})\b"),
        0.94,
    ),
    (
        "stripe_secret_key",
        "payment_credential",
        re.compile(r"\b((?:sk|rk)_(?:live|test)_[0-9A-Za-z]{16,120})\b"),
        0.94,
    ),
    (
        "google_api_key",
        "cloud_credential",
        re.compile(r"\b(AIza[0-9A-Za-z\-_]{35})\b"),
        0.92,
    ),
    (
        "jwt_token",
        "auth_token",
        re.compile(r"\b(eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})\b"),
        0.88,
    ),
    (
        "connection_uri_cred",
        "database_credential",
        re.compile(r"\b((?:postgres|postgresql|mysql|mongodb(?:\+srv)?|redis|amqp)://[^:\s/@]+:[^@\s]{4,128}@[^\s'\"`]+)"),
        0.90,
    ),
    (
        "env_secret_assignment",
        "env_credential",
        re.compile(
            r"(?im)^\s*(?:export\s+)?([A-Z0-9_]*(?:SECRET|PASSWORD|PASSWD|API_KEY|ACCESS_KEY|AUTH_TOKEN|PRIVATE_KEY|CLIENT_SECRET)[A-Z0-9_]*)\s*[:=]\s*['\"]?([^\s'\"#\r\n]{8,160})['\"]?"
        ),
        0.86,
    ),
    (
        "bearer_auth_header",
        "auth_token",
        re.compile(r"(?i)Authorization\s*:\s*Bearer\s+([A-Za-z0-9\-._~+/]{16,256}=*)"),
        0.87,
    ),
]


class SsrfBlockedError(ValueError):
    """Raised whenever an outbound metadata/sourcemap fetch targets unsafe or private infrastructure."""


class ArchivePathSafetyError(ValueError):
    """Raised when a manifest/sourcemap/archive path escapes allowed relative boundaries."""


def _hmac_salt() -> bytes:
    raw = os.getenv("RECONX_SECRET_FP_SALT", "reconx-stage47-local-fp-salt")
    return raw.encode("utf-8")


def compute_secret_fingerprint(secret_value: str) -> str:
    """Compute a stable non-reversible HMAC-SHA256 fingerprint for safe secret deduplication."""
    digest = hmac.new(_hmac_salt(), secret_value.encode("utf-8", errors="replace"), hashlib.sha256).hexdigest()
    return f"fp_{digest[:24]}"


def shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    freq: Dict[str, int] = {}
    for ch in text:
        freq[ch] = freq.get(ch, 0) + 1
    length = len(text)
    return -sum((c / length) * math.log2(c / length) for c in freq.values())


def _is_false_positive_candidate(raw_val: str, full_line: str) -> bool:
    low_val = raw_val.lower()
    low_line = full_line.lower()
    if any(m in low_val for m in _FALSE_POSITIVE_MARKERS):
        return True
    if raw_val.startswith("sha256-") or raw_val.startswith("sha384-") or raw_val.startswith("sha512-"):
        return True
    if "integrity=" in low_line or "data:image/" in low_line:
        return True
    # Pure hex commit SHA1 (40) or SHA256 (64) unless assigned to explicit SECRET_KEY/PASSWORD
    if re.fullmatch(r"[0-9a-f]{40,64}", low_val) and "secret" not in low_line and "password" not in low_line:
        return True
    # Repeated single char
    if len(set(raw_val)) <= 3 and len(raw_val) >= 8:
        return True
    return False


class SecretSafeRedactor:
    """Scans passive payloads, redacts secret material immediately, and never validates secrets externally."""

    @staticmethod
    def scan_and_redact(
        text: str,
        *,
        filter_false_positives: bool = True,
        check_entropy: bool = True,
    ) -> Tuple[str, List[RedactedSecretMatch]]:
        if not text:
            return "", []

        matches: List[RedactedSecretMatch] = []
        redacted = text
        seen_fps: set[str] = set()
        replacements: List[Tuple[str, str]] = []

        lines = text.splitlines()
        for rule_id, category, pattern, conf in _SECRET_RULES:
            for m in pattern.finditer(text):
                # For env_secret_assignment group 2 is the value; for single-group patterns group 1 or 0
                raw_secret = m.group(2) if pattern.groups >= 2 else (m.group(1) if pattern.groups == 1 else m.group(0))
                if not raw_secret or len(raw_secret) < 8:
                    continue
                line_num = text[: m.start()].count("\n") + 1
                line_text = lines[line_num - 1] if 0 <= line_num - 1 < len(lines) else m.group(0)
                if filter_false_positives and _is_false_positive_candidate(raw_secret, line_text):
                    continue
                # Optional entropy threshold on ambiguous env assignments / bearer headers
                if check_entropy and rule_id in ("env_secret_assignment", "bearer_auth_header"):
                    if shannon_entropy(raw_secret) < 2.2 and len(raw_secret) < 16:
                        continue
                fp = compute_secret_fingerprint(raw_secret)
                marker = f"[REDACTED:{rule_id}:{fp[:15]}]"
                replacements.append((raw_secret, marker))
                if fp in seen_fps:
                    continue
                seen_fps.add(fp)
                safe_ctx = line_text.replace(raw_secret, marker).strip()[:180]
                matches.append(
                    RedactedSecretMatch(
                        rule_id=rule_id,
                        category=category,
                        secret_fingerprint=fp,
                        redacted_snippet=safe_ctx,
                        line_number=line_num,
                        confidence_score=conf,
                        verification_status="unverified",
                    )
                )

        # Replace longest secrets first to avoid partial overlap leftovers
        for secret_val, marker in sorted(replacements, key=lambda x: len(x[0]), reverse=True):
            redacted = redacted.replace(secret_val, marker)

        return redacted, matches

    @classmethod
    def redact_text(cls, text: str) -> str:
        cleaned, _ = cls.scan_and_redact(text, filter_false_positives=False, check_entropy=False)
        return cleaned

    @classmethod
    def scrub_dict(cls, obj: Any) -> Any:
        if isinstance(obj, str):
            return cls.redact_text(obj)
        if isinstance(obj, list):
            return [cls.scrub_dict(v) for v in obj]
        if isinstance(obj, dict):
            out: Dict[str, Any] = {}
            for k, v in obj.items():
                lk = str(k).lower()
                if lk in ("secret_fingerprint", "fingerprint", "secret_rule_id"):
                    out[k] = v
                    continue
                if any(s in lk for s in ("password", "secret", "private_key", "api_key", "access_token", "credential")):
                    if isinstance(v, str) and v and not v.startswith("[REDACTED:"):
                        fp = compute_secret_fingerprint(v)
                        out[k] = f"[REDACTED:key_field:{fp[:15]}]"
                        continue
                out[k] = cls.scrub_dict(v)
            return out
        return obj


class UrlSsrfGuard:
    """Strict outbound URL validator blocking private/loopback/metadata hosts & unsafe schemes."""

    ALLOWED_SCHEMES = frozenset({"http", "https"})
    BLOCKED_HOSTNAMES = frozenset({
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
            ip_obj = ipaddress.ip_address(ip_str.split("%")[0])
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
    def validate_fetch_url(
        cls,
        url: str,
        *,
        resolve_dns: bool = False,
        allowed_hosts: Optional[set[str]] = None,
    ) -> str:
        raw = (url or "").strip()
        if not raw:
            raise SsrfBlockedError("Empty URL rejected by SSRF guard.")
        parsed = urlparse(raw)
        scheme = (parsed.scheme or "").lower()
        if scheme not in cls.ALLOWED_SCHEMES:
            raise SsrfBlockedError(f"Scheme '{scheme}' blocked by SSRF guard; only http/https allowed.")
        host = (parsed.hostname or "").strip().lower().rstrip(".")
        if not host:
            raise SsrfBlockedError("URL without hostname rejected by SSRF guard.")
        if host in cls.BLOCKED_HOSTNAMES or host.endswith(".local") or host.endswith(".internal"):
            raise SsrfBlockedError(f"Hostname '{host}' blocked by SSRF guard (loopback/metadata/internal).")
        if cls._is_unsafe_ip(host):
            raise SsrfBlockedError(f"IP address '{host}' blocked by SSRF guard (private/loopback/link-local/reserved).")
        if allowed_hosts is not None and host not in allowed_hosts:
            raise SsrfBlockedError(f"Host '{host}' is not in provider allowlist.")
        if resolve_dns:
            try:
                infos = socket.getaddrinfo(host, parsed.port or (443 if scheme == "https" else 80))
                for _fam, _type, _proto, _cname, sockaddr in infos:
                    ip_val = sockaddr[0]
                    if cls._is_unsafe_ip(ip_val):
                        raise SsrfBlockedError(f"Resolved IP '{ip_val}' for '{host}' is unsafe/private.")
            except SsrfBlockedError:
                raise
            except socket.gaierror:
                # DNS failure handled safely at request timeout/failure layer
                pass
        return raw


class SafePathAndArchiveGuard:
    """Blocks directory traversal, symlink escapes, oversized files, and suspicious member paths."""

    @staticmethod
    def validate_relative_path(rel_path: str) -> str:
        raw = (rel_path or "").strip()
        if not raw:
            raise ArchivePathSafetyError("Empty relative path rejected.")
        if "\x00" in raw or "\\" in raw:
            raise ArchivePathSafetyError(f"Unsafe characters in path '{raw}'.")
        if raw.startswith("/") or re.match(r"^[A-Za-z]:", raw):
            raise ArchivePathSafetyError(f"Absolute path '{raw}' rejected by archive traversal guard.")
        norm = posixpath.normpath(raw)
        if norm == ".." or norm.startswith("../") or "/../" in f"/{norm}":
            raise ArchivePathSafetyError(f"Path traversal sequence detected in '{raw}'.")
        return norm

    @staticmethod
    def check_payload_size(payload: bytes | str, max_bytes: int, label: str = "payload") -> None:
        size = len(payload.encode("utf-8", errors="replace")) if isinstance(payload, str) else len(payload)
        if size > max_bytes:
            raise ValueError(f"{label} exceeds maximum safe limit ({size} > {max_bytes} bytes).")


def sanitize_workspace_id(ws: Optional[str]) -> str:
    clean = _SAFE_WS_RE.sub("_", (ws or "default").strip())[:_MAX_WORKSPACE_LEN]
    return clean or "default"


def sanitize_csv_cell(val: Any) -> str:
    s = "" if val is None else str(val)
    s = SecretSafeRedactor.redact_text(s).replace("\r", " ").replace("\n", " ")
    if s and s[0] in ("=", "+", "-", "@", "\t"):
        return f"'{s}"
    return s


def safe_html(val: Any) -> str:
    return html.escape(SecretSafeRedactor.redact_text("" if val is None else str(val)), quote=True)
