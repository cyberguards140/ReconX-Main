"""
ReconX Stage 36 — Header & Cookie Parameter Inventory & Classification Engine.

Inventories HTTP header and cookie names separately preserving original casing alongside
safe normalized comparison keys without storing sensitive header or cookie values.
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from reconx.core.api_parameters.models import (
    HeaderCookieCategory,
    HeaderCookieRecord,
    ParameterConfig,
    ParameterEvidenceType,
    ParameterLocation,
    ParameterOccurrence,
    ParameterRecord,
    ParameterRequiredness,
    ParameterStructuralType,
)
from reconx.core.api_parameters.security import (
    classify_sensitivity,
    redact_header_value,
    sanitize_param_name,
)
from reconx.core.http.models import CookieMetadata


_STANDARD_HEADERS = {
    "host", "user-agent", "content-length", "connection", "date", "server", "origin", "referer", "upgrade-insecure-requests"
}
_AUTH_HEADERS = {"authorization", "proxy-authorization", "www-authenticate", "x-api-key", "x-auth-token"}
_SESSION_NAMES = {"cookie", "set-cookie", "x-csrf-token", "x-xsrf-token", "session", "sessionid", "jsessionid", "phpsessid"}
_CONTENT_NEG_HEADERS = {"accept", "accept-encoding", "accept-language", "accept-charset", "content-type", "content-encoding"}
_CACHING_HEADERS = {"cache-control", "etag", "expires", "if-modified-since", "if-none-match", "pragma", "age", "vary"}
_PROXY_HEADERS = {"via", "x-forwarded-for", "x-forwarded-host", "x-forwarded-proto", "forwarded", "x-real-ip", "cf-connecting-ip"}


def classify_header_or_cookie(name: str, kind: str) -> HeaderCookieCategory:
    low = (name or "").strip().lower()
    if not low:
        return HeaderCookieCategory.UNKNOWN
    if kind == "cookie":
        if "sess" in low or "sid" in low or "csrf" in low or "xsrf" in low or "auth" in low or "token" in low:
            return HeaderCookieCategory.SESSION
        return HeaderCookieCategory.APPLICATION_SPECIFIC

    if low in _AUTH_HEADERS or "auth" in low or "api-key" in low or "token" in low:
        return HeaderCookieCategory.AUTHENTICATION
    if low in _SESSION_NAMES or "csrf" in low or "sess" in low:
        return HeaderCookieCategory.SESSION
    if low in _CONTENT_NEG_HEADERS:
        return HeaderCookieCategory.CONTENT_NEGOTIATION
    if low in _CACHING_HEADERS:
        return HeaderCookieCategory.CACHING
    if low in _PROXY_HEADERS:
        return HeaderCookieCategory.PROXY
    if low in _STANDARD_HEADERS:
        return HeaderCookieCategory.STANDARD_HTTP
    if low.startswith("x-"):
        return HeaderCookieCategory.CUSTOM
    return HeaderCookieCategory.APPLICATION_SPECIFIC


class HeaderCookieAnalyzer:
    """Separates header and cookie names from Stage 24/35 sources without retaining sensitive values."""

    def analyze_header(
        self,
        original_name: str,
        raw_value: Optional[str],
        *,
        application: str,
        host: str,
        endpoint_path: str = "/",
        http_method: str = "GET",
        source_stage: str = "stage24",
        evidence_type: ParameterEvidenceType = ParameterEvidenceType.EXPLICITLY_OBSERVED_IN_HTTP,
        source_location: str = "",
        requiredness: ParameterRequiredness = ParameterRequiredness.UNKNOWN,
        config: Optional[ParameterConfig] = None,
    ) -> Tuple[ParameterRecord, HeaderCookieRecord]:
        cfg = config or ParameterConfig()
        clean_orig, _ = sanitize_param_name(original_name)
        norm_name = clean_orig.lower()
        hc_cat = classify_header_or_cookie(norm_name, "header")
        sens, sens_reasons = classify_sensitivity(norm_name, custom_sensitive_names=cfg.custom_sensitive_names)
        redacted_val, is_red = redact_header_value(norm_name, raw_value)

        occ = ParameterOccurrence(
            source_stage=source_stage,
            source_type=evidence_type,
            source_location=source_location or f"{host}{endpoint_path}",
            original_encoded_name=clean_orig,
            decoded_name=clean_orig,
            value_redacted_summary=redacted_val,
            confidence=0.88,
        )
        rec = ParameterRecord(
            application=application,
            host=host,
            endpoint_path=endpoint_path,
            http_method=http_method.upper(),
            original_name=clean_orig,
            normalized_name=norm_name,
            structural_path=norm_name,
            location=ParameterLocation.HEADER,
            original_location="header",
            structural_type=ParameterStructuralType.STRING,
            requiredness=requiredness,
            evidence_types=[evidence_type],
            primary_evidence=evidence_type,
            confidence=0.88,
            sensitivity_label=sens,
            sensitivity_reasons=sens_reasons,
            default_value_redacted=redacted_val,
            is_redacted=True,
            occurrences=[occ],
        )
        hc = HeaderCookieRecord(
            kind="header",
            original_name=clean_orig,
            normalized_name=norm_name,
            category=hc_cat,
            is_redacted=True,
            observed_count=1,
        )
        return rec, hc

    def analyze_cookie(
        self,
        cookie: CookieMetadata | str,
        *,
        application: str,
        host: str,
        endpoint_path: str = "/",
        http_method: str = "GET",
        source_stage: str = "stage24",
        evidence_type: ParameterEvidenceType = ParameterEvidenceType.EXPLICITLY_OBSERVED_IN_HTTP,
        source_location: str = "",
        config: Optional[ParameterConfig] = None,
    ) -> Tuple[ParameterRecord, HeaderCookieRecord]:
        cfg = config or ParameterConfig()
        if isinstance(cookie, CookieMetadata):
            orig_name = cookie.name
            secure = cookie.secure
            http_only = cookie.http_only
            same_site = cookie.same_site
            c_domain = cookie.domain
            c_path = cookie.path
        else:
            orig_name = str(cookie)
            secure = http_only = same_site = c_domain = c_path = None

        clean_orig, _ = sanitize_param_name(orig_name)
        norm_name = clean_orig.lower() if cfg.case_comparison_policy.value == "case_insensitive_key" else clean_orig
        hc_cat = classify_header_or_cookie(clean_orig.lower(), "cookie")
        sens, sens_reasons = classify_sensitivity(clean_orig, custom_sensitive_names=cfg.custom_sensitive_names)

        occ = ParameterOccurrence(
            source_stage=source_stage,
            source_type=evidence_type,
            source_location=source_location or f"{host}{endpoint_path}",
            original_encoded_name=clean_orig,
            decoded_name=clean_orig,
            value_redacted_summary="[REDACTED]",
            confidence=0.90,
        )
        rec = ParameterRecord(
            application=application,
            host=host,
            endpoint_path=endpoint_path,
            http_method=http_method.upper(),
            original_name=clean_orig,
            normalized_name=norm_name,
            structural_path=clean_orig,
            location=ParameterLocation.COOKIE,
            original_location="cookie",
            structural_type=ParameterStructuralType.STRING,
            requiredness=ParameterRequiredness.UNKNOWN,
            evidence_types=[evidence_type],
            primary_evidence=evidence_type,
            confidence=0.90,
            sensitivity_label=sens,
            sensitivity_reasons=sens_reasons,
            default_value_redacted="[REDACTED]",
            is_redacted=True,
            occurrences=[occ],
        )
        hc = HeaderCookieRecord(
            kind="cookie",
            original_name=clean_orig,
            normalized_name=norm_name,
            category=hc_cat,
            cookie_secure=secure,
            cookie_http_only=http_only,
            cookie_same_site=same_site,
            cookie_domain=c_domain,
            cookie_path=c_path,
            is_redacted=True,
            observed_count=1,
        )
        return rec, hc
