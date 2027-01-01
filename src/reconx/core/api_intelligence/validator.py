"""ReconX Stage 34 — Safe Read-Only Endpoint Validator with Anti-SSRF Gates.

Executes optional, strictly safe read-only (GET/HEAD) endpoint reachability verification
guarded by pre-request DNS resolution checks, RFC1918/loopback/cloud-metadata blocking,
and strict pure-reconnaissance safety policies.
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import socket
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlsplit

import httpx
from reconx.core.api_intelligence.models import (
    ApiEndpoint,
    ValidationStatus,
)

logger = logging.getLogger("reconx.core.api_intelligence.validator")

# Metadata and internal blocked destinations
BLOCKED_HOSTNAMES = {
    "localhost", "127.0.0.1", "::1", "0.0.0.0",
    "metadata.google.internal", "instance-data",
}


def is_ip_blocked(ip_str: str) -> bool:
    """Evaluate whether an IP address violates Anti-SSRF boundaries."""
    try:
        ip = ipaddress.ip_address(ip_str)
        if ip.is_loopback or ip.is_private or ip.is_link_local or ip.is_multicast or ip.is_reserved:
            return True
        if str(ip) == "169.254.169.254":  # Cloud metadata
            return True
        return False
    except ValueError:
        return True


class SafeEndpointValidator:
    """Strictly safe read-only endpoint validator."""

    def __init__(
        self,
        timeout: float = 3.0,
        concurrency: int = 5,
        allowed_methods: Optional[List[str]] = None,
        allow_private_ips: bool = False,
        verify_tls: bool = True,
    ):
        self.timeout = timeout
        self.semaphore = asyncio.Semaphore(max(1, concurrency))
        self.allowed_methods = set(m.upper() for m in (allowed_methods or ["GET", "HEAD"]))
        self.allow_private_ips = allow_private_ips
        self.verify_tls = verify_tls

    def check_anti_ssrf(self, url: str) -> Tuple[bool, Optional[str]]:
        """Verify URL destination against Anti-SSRF scope gates.

        Returns (is_allowed, resolved_ip).
        """
        parsed = urlsplit(url)
        host = parsed.hostname
        if not host:
            return False, None

        low_host = host.lower()
        if low_host in BLOCKED_HOSTNAMES or low_host.endswith(".internal") or low_host.endswith(".local"):
            if not self.allow_private_ips:
                return False, None

        # Resolve hostname to verify IP
        try:
            resolved_ip = socket.gethostbyname(host)
            if not self.allow_private_ips and is_ip_blocked(resolved_ip):
                return False, resolved_ip
            return True, resolved_ip
        except Exception:
            return False, None

    async def validate_endpoint(self, endpoint: ApiEndpoint) -> ApiEndpoint:
        """Validate a single endpoint if safe method and permitted by Anti-SSRF gate."""
        # Check if URL is fully resolved
        if "{" in endpoint.canonical_url or "}" in endpoint.canonical_url:
            # Cannot safely validate parameterized URL without payload/values
            endpoint.validation_status = ValidationStatus.UNVALIDATED
            endpoint.confidence_reason = "Parameterized endpoint — skipped network probe"
            return endpoint

        # Anti-SSRF check
        allowed, resolved_ip = self.check_anti_ssrf(endpoint.canonical_url)
        if not allowed:
            endpoint.validation_status = ValidationStatus.SCOPE_BLOCKED
            endpoint.confidence_reason = f"Anti-SSRF gate blocked target IP {resolved_ip or 'unresolved'}"
            return endpoint

        # Method restriction: strictly GET or HEAD
        probe_method = endpoint.http_method.upper()
        if probe_method not in self.allowed_methods:
            # Default to safe GET
            probe_method = "GET"

        async with self.semaphore:
            headers = {
                "User-Agent": "ReconX-Research/3.0 (+https://reconx.local)",
                "Accept": "*/*",
            }
            start_time = time.monotonic()
            try:
                async with httpx.AsyncClient(
                    verify=self.verify_tls,
                    timeout=self.timeout,
                    follow_redirects=True,
                ) as client:
                    if probe_method == "HEAD":
                        response = await client.head(endpoint.canonical_url, headers=headers)
                    else:
                        response = await client.get(endpoint.canonical_url, headers=headers)

                    duration_ms = (time.monotonic() - start_time) * 1000.0
                    endpoint.http_status_code = response.status_code
                    endpoint.response_time_ms = round(duration_ms, 2)

                    # Extract detected headers
                    for h_name in ("content-type", "server", "x-powered-by", "allow"):
                        if h_name in response.headers:
                            endpoint.headers_detected[h_name] = response.headers[h_name]

                    # Classify status
                    if response.status_code in (401, 403):
                        endpoint.validation_status = ValidationStatus.PROTECTED_AUTH
                        endpoint.auth_required = True
                    elif response.status_code == 405:
                        endpoint.validation_status = ValidationStatus.METHOD_NOT_ALLOWED
                    elif response.status_code == 429:
                        endpoint.validation_status = ValidationStatus.RATE_LIMITED
                    elif 200 <= response.status_code < 400:
                        endpoint.validation_status = ValidationStatus.REACHABLE
                    else:
                        endpoint.validation_status = ValidationStatus.UNREACHABLE

            except httpx.TimeoutException:
                endpoint.validation_status = ValidationStatus.UNREACHABLE
                endpoint.confidence_reason = f"Request timed out after {self.timeout}s"
            except httpx.RequestError as exc:
                endpoint.validation_status = ValidationStatus.UNREACHABLE
                endpoint.confidence_reason = f"Network connection failed: {exc}"
            except Exception as exc:
                endpoint.validation_status = ValidationStatus.ERROR
                endpoint.confidence_reason = f"Validation error: {exc}"

        return endpoint

    async def validate_batch(self, endpoints: List[ApiEndpoint]) -> List[ApiEndpoint]:
        """Validate a list of endpoints concurrently with safety throttling."""
        tasks = [self.validate_endpoint(ep) for ep in endpoints]
        return await asyncio.gather(*tasks)
