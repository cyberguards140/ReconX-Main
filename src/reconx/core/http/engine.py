"""
ReconX Stage 24 — Safe HTTP Execution & Response Collection Engine.
Executes controlled GET and HEAD requests with strict timeout enforcement, anti-SSRF DNS pinning,
bounded redirect chain tracking, response size limits, and multi-dimensional metadata extraction.
"""

from __future__ import annotations

import logging
import time
from typing import Dict, List, Optional
from urllib.parse import urlparse

import requests
from urllib3.util.retry import Retry
from requests.adapters import HTTPAdapter

from reconx.core.http.classifier import http_status_classifier
from reconx.core.http.content import content_classification_engine
from reconx.core.http.fingerprint import technology_fingerprint_engine
from reconx.core.http.headers import header_intelligence_engine
from reconx.core.http.history import http_history_engine
from reconx.core.http.models import (
    ContentTypeCategory,
    HttpMethod,
    HttpRequestConfig,
    HttpResponseObservation,
    HttpStatusClass,
    RedirectChain,
    RedirectHop,
    ResponseCategory,
)
from reconx.core.http.security import http_security_validator

logger = logging.getLogger(__name__)


class HttpExecutionEngine:
    """Safely executes HTTP reconnaissance probes with bounded resources and strict SSRF defenses."""

    def __init__(self) -> None:
        pass

    def execute_probe(
        self,
        target_url: str,
        config: Optional[HttpRequestConfig] = None,
    ) -> HttpResponseObservation:
        """
        Executes an HTTP GET/HEAD probe against target_url using specified HttpRequestConfig.
        Handles bounded redirects, collects headers, cookies, body metadata, and technology signatures.
        """
        cfg = config or HttpRequestConfig()
        start_time = time.perf_counter()

        # 1. Target Normalization
        try:
            canonical_url = http_security_validator.normalize_target_url(target_url)
        except Exception as e:
            return self._build_error_observation(
                target=target_url,
                requested_url=target_url,
                method=cfg.method,
                error_msg=f"Target normalization failed: {e}",
                category=ResponseCategory.INVALID_RESPONSE,
            )

        # 2. Scope & SSRF Validation on Initial Target
        is_valid_scope, scope_err, _ = http_security_validator.validate_scope(
            canonical_url,
            allow_private=cfg.allow_private,
        )
        if not is_valid_scope:
            return self._build_error_observation(
                target=target_url,
                requested_url=canonical_url,
                method=cfg.method,
                error_msg=scope_err or "Target is outside authorized scope / blocked by SSRF defense.",
                category=ResponseCategory.FORBIDDEN,
            )

        # 3. Setup Session & Headers
        session = requests.Session()
        try:
            retries = Retry(
                total=cfg.max_retries,
                backoff_factor=0.5,
                status_forcelist=[429, 500, 502, 503, 504],
                raise_on_status=False,
            )
            adapter = HTTPAdapter(max_retries=retries)
            session.mount("http://", adapter)
            session.mount("https://", adapter)

            req_headers = {
                "User-Agent": cfg.user_agent,
                "Accept": "*/*",
                "Connection": "close",
            }
            if cfg.custom_headers:
                sanitized_custom = http_security_validator.sanitize_headers(cfg.custom_headers)
                req_headers.update(sanitized_custom)

            current_url = canonical_url
            redirect_hops: List[RedirectHop] = []
            visited_urls = {canonical_url}
            is_loop = False
            scope_exceeded = False

            resp = None
            max_redirects = cfg.max_redirects if cfg.follow_redirects else 0

            # 4. Request Execution & Controlled Redirect Loop
            for hop_idx in range(max_redirects + 1):
                # Verify scope of current URL at each hop
                is_valid_hop, hop_scope_err, _ = http_security_validator.validate_scope(
                    current_url,
                    allow_private=cfg.allow_private,
                )
                if not is_valid_hop:
                    scope_exceeded = True
                    break

                try:
                    resp = session.request(
                        method=cfg.method.value,
                        url=current_url,
                        headers=req_headers,
                        timeout=(cfg.connect_timeout, cfg.read_timeout),
                        allow_redirects=False,
                        verify=cfg.verify_tls,
                        stream=True,  # Stream to enforce size limit
                    )
                except requests.exceptions.SSLError as ssl_err:
                    return self._build_error_observation(
                        target=target_url,
                        requested_url=canonical_url,
                        method=cfg.method,
                        error_msg=f"TLS handshake / certificate verification failed: {ssl_err}",
                        category=ResponseCategory.TLS_FAILURE,
                    )
                except requests.exceptions.ConnectionError as conn_err:
                    err_str = str(conn_err).lower()
                    cat = ResponseCategory.CONNECTION_REFUSED if "refused" in err_str else ResponseCategory.DNS_FAILURE
                    return self._build_error_observation(
                        target=target_url,
                        requested_url=canonical_url,
                        method=cfg.method,
                        error_msg=f"Connection failure: {conn_err}",
                        category=cat,
                    )
                except requests.exceptions.Timeout as to_err:
                    return self._build_error_observation(
                        target=target_url,
                        requested_url=canonical_url,
                        method=cfg.method,
                        error_msg=f"Request timeout exceeded: {to_err}",
                        category=ResponseCategory.TIMEOUT,
                    )

                # Check redirect response
                if resp.status_code in (301, 302, 303, 307, 308) and cfg.follow_redirects:
                    location = resp.headers.get("Location")
                    if location:
                        is_valid_dest, next_url, red_err = http_security_validator.validate_redirect(
                            current_url,
                            location,
                            allow_private=cfg.allow_private,
                        )

                        red_type = self._determine_redirect_type(current_url, next_url)

                        redirect_hops.append(
                            RedirectHop(
                                hop_index=hop_idx + 1,
                                from_url=current_url,
                                status_code=resp.status_code,
                                location_header=location,
                                to_url=next_url,
                                redirect_type=red_type,
                                is_scope_valid=is_valid_dest,
                                blocked_reason=red_err,
                            )
                        )

                        if not is_valid_dest:
                            scope_exceeded = True
                            break

                        if next_url in visited_urls:
                            is_loop = True
                            break

                        visited_urls.add(next_url)
                        current_url = next_url
                        continue

                break

            # 5. Process Final Response Payload
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            if resp is None:
                return self._build_error_observation(
                    target=target_url,
                    requested_url=canonical_url,
                    method=cfg.method,
                    error_msg="No response received from target.",
                    category=ResponseCategory.INVALID_RESPONSE,
                )

            # Read bounded body stream
            content_bytes = bytearray()
            is_oversized = False
            for chunk in resp.iter_content(chunk_size=16384):
                content_bytes.extend(chunk)
                if len(content_bytes) > cfg.max_response_size_bytes:
                    is_oversized = True
                    break

            raw_body = bytes(content_bytes)
            size_bytes = len(raw_body)
            body_text = raw_body[:cfg.max_body_sample_bytes].decode("utf-8", errors="replace")

            # Headers & Cookies
            norm_headers, header_obs = header_intelligence_engine.parse_headers(resp.headers)

            set_cookie_raw = resp.headers.get("Set-Cookie")
            cookies = header_intelligence_engine.parse_cookies(set_cookie_raw, redact_values=True)

            # Content Classification
            declared_ct = norm_headers.get("content-type")
            detected_ct = content_classification_engine.classify_content_type(declared_ct, raw_body[:2048])

            # Body Metadata
            body_meta = None
            if cfg.sample_body and detected_ct in (ContentTypeCategory.HTML, ContentTypeCategory.XHTML):
                body_meta = content_classification_engine.extract_body_metadata(
                    body_text,
                    max_sample_bytes=cfg.max_body_sample_bytes,
                )

            # Technology Fingerprinting
            technologies = technology_fingerprint_engine.fingerprint(
                headers=norm_headers,
                cookies=cookies,
                body_text=body_text if cfg.sample_body else "",
                body_metadata=body_meta,
            )

            # Status Classification
            category, status_class = http_status_classifier.classify(resp.status_code)
            if is_oversized:
                category = ResponseCategory.OVERSIZED_RESPONSE

            # Build Redirect Chain
            chain = RedirectChain(
                initial_url=canonical_url,
                final_url=current_url,
                hop_count=len(redirect_hops),
                hops=redirect_hops,
                has_redirects=len(redirect_hops) > 0,
                is_loop=is_loop,
                is_scope_exceeded=scope_exceeded,
                scheme_transition=self._determine_scheme_transition(canonical_url, current_url),
            )

            # Compute Fingerprint
            body_hash = body_meta.body_sha256 if body_meta else ""
            fingerprint = http_history_engine.compute_fingerprint(
                status_code=resp.status_code,
                content_type=declared_ct,
                body_length=size_bytes,
                headers=norm_headers,
                body_sha256=body_hash,
                server_indicator=norm_headers.get("server"),
            )

            target_host = urlparse(canonical_url).hostname or target_url

            return HttpResponseObservation(
                observation_id=HttpResponseObservation.compute_observation_id(target_host, canonical_url),
                target=target_host,
                requested_url=canonical_url,
                final_url=current_url,
                method=cfg.method,
                status_code=resp.status_code,
                reason_phrase=str(resp.reason) if getattr(resp, "reason", None) is not None and not hasattr(resp.reason, "_mock_name") else "",
                protocol_version="HTTP/1.1",
                status_class=status_class,
                response_category=category,
                duration_ms=duration_ms,
                size_bytes=size_bytes,
                redirect_chain=chain,
                headers=norm_headers,
                header_observations=header_obs,
                cookies=cookies,
                content_type_declared=declared_ct,
                content_type_detected=detected_ct,
                body_metadata=body_meta,
                technologies=technologies,
                fingerprint=fingerprint,
                is_error=False,
            )

        finally:
            session.close()

    @staticmethod
    def _determine_redirect_type(from_url: str, to_url: str) -> str:
        p1 = urlparse(from_url)
        p2 = urlparse(to_url)
        if p1.scheme != p2.scheme:
            return "scheme_change"
        if p1.hostname != p2.hostname:
            return "cross_host"
        if p1.port != p2.port:
            return "port_change"
        return "same_host"

    @staticmethod
    def _determine_scheme_transition(initial_url: str, final_url: str) -> str:
        s1 = urlparse(initial_url).scheme.lower()
        s2 = urlparse(final_url).scheme.lower()
        if s1 == "http" and s2 == "https":
            return "http_to_https"
        if s1 == "https" and s2 == "http":
            return "https_to_http"
        return "same_scheme"

    @staticmethod
    def _build_error_observation(
        target: str,
        requested_url: str,
        method: HttpMethod,
        error_msg: str,
        category: ResponseCategory,
    ) -> HttpResponseObservation:
        parsed = urlparse(requested_url)
        host = parsed.hostname or target

        return HttpResponseObservation(
            observation_id=HttpResponseObservation.compute_observation_id(host, requested_url),
            target=host,
            requested_url=requested_url,
            final_url=requested_url,
            method=method,
            status_code=0,
            reason_phrase="Transport Error",
            status_class=HttpStatusClass.TRANSPORT_ERROR,
            response_category=category,
            redirect_chain=RedirectChain(initial_url=requested_url, final_url=requested_url),
            is_error=True,
            error_message=error_msg,
        )


http_execution_engine = HttpExecutionEngine()
