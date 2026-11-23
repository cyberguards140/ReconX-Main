"""
ReconX Stage 24 — HTTP Intelligence Scope, Normalization & Anti-SSRF Security Engine.
Enforces strict target normalization, scheme constraints, CRLF injection prevention,
DNS rebinding protection, and redirect destination boundary validation.
"""

from __future__ import annotations

import ipaddress
import re
import socket
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse, urlunparse

from reconx.core.utils.http_client import is_private_ip


class HttpSecurityValidator:
    """Enforces strict scope, anti-SSRF, and input sanitization for HTTP reconnaissance."""

    @staticmethod
    def normalize_target_url(target: str) -> str:
        """
        Normalize user-supplied target or host string into a canonical HTTP/HTTPS URL.
        Defaults to https:// if scheme is missing.
        """
        clean = target.strip()
        if not clean:
            raise ValueError("Target URL or hostname cannot be empty.")

        # Check scheme
        if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", clean):
            clean = f"https://{clean}"

        parsed = urlparse(clean)
        scheme = parsed.scheme.lower()
        if scheme not in ("http", "https"):
            raise ValueError(f"Unsupported scheme '{scheme}'. Only http and https are permitted.")

        netloc = parsed.netloc.strip().lower()
        if not netloc:
            raise ValueError("Invalid target: missing hostname or network location.")

        # Standardize path
        path = parsed.path or "/"

        return urlunparse((scheme, netloc, path, parsed.params, parsed.query, ""))

    @staticmethod
    def sanitize_headers(headers: Dict[str, str]) -> Dict[str, str]:
        """Validate header names and values to prevent CRLF/header injection."""
        sanitized: Dict[str, str] = {}
        for key, value in headers.items():
            k_str = str(key).strip()
            v_str = str(value).strip()
            # Enforce CRLF checks
            if any(ch in k_str for ch in ("\r", "\n", "\0")):
                raise ValueError(f"CRLF injection attempt detected in header name: {k_str!r}")
            if any(ch in v_str for ch in ("\r", "\n", "\0")):
                raise ValueError(f"CRLF injection attempt detected in header value for: {k_str!r}")
            sanitized[k_str] = v_str
        return sanitized

    @staticmethod
    def validate_scope(url: str, allow_private: bool = False) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Validates target URL against scope and SSRF boundaries.
        Returns: (is_valid: bool, error_message: Optional[str], resolved_ip: Optional[str])
        """
        try:
            parsed = urlparse(url)
            hostname = parsed.hostname
            if not hostname:
                return False, "Invalid URL: missing hostname.", None

            clean_host = hostname.strip("[]").lower()

            # Direct check for loopback/metadata hostnames
            if clean_host in ("localhost", "0.0.0.0", "::1", "metadata.google.internal"):
                if not allow_private:
                    return False, f"Target '{clean_host}' is a loopback/metadata address and is restricted.", None

            # Direct IP check
            if is_private_ip(clean_host):
                if not allow_private:
                    return False, f"Target IP '{clean_host}' is a private/loopback address and requires --allow-private.", clean_host

            # DNS resolution check
            try:
                addr_info = socket.getaddrinfo(clean_host, None)
                resolved_ips = [info[4][0] for info in addr_info]
            except socket.gaierror as e:
                # If DNS fails on public host, still allow execution attempt to record DNS_FAILURE
                return True, None, None

            if not resolved_ips:
                return True, None, None

            for ip in resolved_ips:
                ip_str = str(ip)
                if is_private_ip(ip_str):
                    if not allow_private:
                        return False, f"Target '{clean_host}' resolves to restricted/private IP '{ip_str}'. Blocked by SSRF safety.", ip_str

            return True, None, str(resolved_ips[0])

        except Exception as e:
            return False, f"Scope validation error: {e}", None

    @staticmethod
    def validate_redirect(
        from_url: str,
        location: str,
        allow_private: bool = False,
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Validates a redirect Location header, checking relative/absolute resolution and SSRF boundaries.
        Returns: (is_valid: bool, resolved_target_url: str, error_reason: Optional[str])
        """
        if not location:
            return False, from_url, "Empty Location header"

        # Resolve relative vs absolute
        resolved_url = urljoin(from_url, location.strip())
        parsed = urlparse(resolved_url)

        if parsed.scheme.lower() not in ("http", "https"):
            return False, resolved_url, f"Redirect to prohibited scheme: {parsed.scheme}"

        is_valid, err_msg, _ = HttpSecurityValidator.validate_scope(resolved_url, allow_private=allow_private)
        if not is_valid:
            return False, resolved_url, err_msg or "SSRF boundary violation on redirect"

        return True, resolved_url, None


http_security_validator = HttpSecurityValidator()
