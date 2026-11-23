"""
ReconX Stage 24 — HTTP Header & Cookie Intelligence Subsystem.
Parses, normalizes, and extracts structured intelligence from response headers and Set-Cookie attributes,
guaranteeing case-insensitive access, unknown header retention, and default sensitive cookie redaction.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.http.models import CookieMetadata, HttpHeaderObservation

SECURITY_HEADERS = {
    "strict-transport-security",
    "content-security-policy",
    "x-frame-options",
    "x-content-type-options",
    "referrer-policy",
    "permissions-policy",
    "cross-origin-opener-policy",
    "cross-origin-embedder-policy",
    "cross-origin-resource-policy",
    "access-control-allow-origin",
    "access-control-allow-methods",
    "access-control-allow-headers",
    "access-control-allow-credentials",
}


class HeaderIntelligenceEngine:
    """Processes HTTP response headers and cookies with strict redaction and provenance."""

    @staticmethod
    def parse_headers(raw_headers: Dict[str, Any]) -> Tuple[Dict[str, str], List[HttpHeaderObservation]]:
        """
        Processes raw headers dictionary into:
        - normalized_map: lowercase header name -> value
        - observations: List of HttpHeaderObservation retaining original casing
        """
        normalized_map: Dict[str, str] = {}
        observations: List[HttpHeaderObservation] = []

        for original_name, val in raw_headers.items():
            norm_name = str(original_name).strip().lower()
            val_str = str(val).strip()

            normalized_map[norm_name] = val_str
            observations.append(
                HttpHeaderObservation(
                    name=norm_name,
                    original_name=str(original_name).strip(),
                    value=val_str,
                    is_security_header=norm_name in SECURITY_HEADERS,
                    is_custom=norm_name.startswith("x-") or norm_name.startswith("cf-"),
                )
            )

        return normalized_map, observations

    @staticmethod
    def parse_cookies(
        set_cookie_headers: List[str] | str | None,
        redact_values: bool = True,
    ) -> List[CookieMetadata]:
        """
        Parses Set-Cookie header(s) into structured CookieMetadata with sensitive value redaction.
        """
        if not set_cookie_headers:
            return []

        if isinstance(set_cookie_headers, str):
            raw_cookies = [set_cookie_headers]
        else:
            raw_cookies = list(set_cookie_headers)

        parsed_cookies: List[CookieMetadata] = []

        for raw in raw_cookies:
            if not raw or not raw.strip():
                continue

            # Split attributes by semicolon
            parts = [p.strip() for p in raw.split(";") if p.strip()]
            if not parts:
                continue

            # First part is name=value
            first = parts[0]
            if "=" in first:
                name, val = first.split("=", 1)
            else:
                name, val = first, ""

            c_name = name.strip()
            c_val = val.strip()

            domain: Optional[str] = None
            path: Optional[str] = None
            expires: Optional[str] = None
            max_age: Optional[int] = None
            secure = False
            http_only = False
            same_site: Optional[str] = None
            partitioned = False
            host_only = False

            for attr in parts[1:]:
                attr_lower = attr.lower()
                if attr_lower == "secure":
                    secure = True
                elif attr_lower == "httponly":
                    http_only = True
                elif attr_lower == "partitioned":
                    partitioned = True
                elif attr_lower.startswith("domain="):
                    domain = attr.split("=", 1)[1].strip()
                elif attr_lower.startswith("path="):
                    path = attr.split("=", 1)[1].strip()
                elif attr_lower.startswith("expires="):
                    expires = attr.split("=", 1)[1].strip()
                elif attr_lower.startswith("max-age="):
                    try:
                        max_age = int(attr.split("=", 1)[1].strip())
                    except ValueError:
                        pass
                elif attr_lower.startswith("samesite="):
                    same_site = attr.split("=", 1)[1].strip()

            if not domain:
                host_only = True

            masked_val = "[REDACTED]"
            if not redact_values:
                masked_val = c_val

            parsed_cookies.append(
                CookieMetadata(
                    name=c_name,
                    domain=domain,
                    path=path or "/",
                    expires=expires,
                    max_age=max_age,
                    secure=secure,
                    http_only=http_only,
                    same_site=same_site,
                    partitioned=partitioned,
                    host_only=host_only,
                    size=len(raw),
                    raw_value_masked=masked_val,
                    is_redacted=redact_values,
                )
            )

        return parsed_cookies


header_intelligence_engine = HeaderIntelligenceEngine()
