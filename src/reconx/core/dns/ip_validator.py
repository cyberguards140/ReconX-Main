"""
ReconX Stage 13 — Independent IPv4 and IPv6 Resolution & Validation Engine.
Provides dual-stack evaluation, address normalization, syntax verification,
and deduplication without conflating resolution with service reachability.
"""

from __future__ import annotations

import ipaddress
import logging
from typing import Optional

from reconx.core.dns.models import (
    DNSResolutionStatus,
    IPResolutionState,
    IPValidationResult,
    NormalizedDNSRecord,
)

logger = logging.getLogger("reconx.core.dns.ip_validator")


class IPResolutionValidator:
    """Evaluates and validates IPv4 and IPv6 addresses returned for a hostname."""

    @staticmethod
    def validate(
        hostname: str,
        ipv4_records: list[NormalizedDNSRecord],
        ipv6_records: list[NormalizedDNSRecord],
        ipv4_status: DNSResolutionStatus = DNSResolutionStatus.NODATA,
        ipv6_status: DNSResolutionStatus = DNSResolutionStatus.NODATA,
    ) -> IPValidationResult:
        """
        Evaluate address records for both IP families independently.
        """
        valid_ipv4: list[str] = []
        ipv4_ttls: dict[str, int] = {}
        valid_ipv6: list[str] = []
        ipv6_ttls: dict[str, int] = {}

        # 1. Process IPv4 (A records)
        for rec in ipv4_records:
            val = (rec.record_value or "").strip()
            try:
                ip_obj = ipaddress.IPv4Address(val)
                canon_ip = str(ip_obj)
                if canon_ip not in valid_ipv4:
                    valid_ipv4.append(canon_ip)
                    ipv4_ttls[canon_ip] = rec.ttl
            except ValueError:
                logger.warning("Invalid IPv4 address syntax: %s for %s", val, hostname)

        # 2. Process IPv6 (AAAA records)
        for rec in ipv6_records:
            val = (rec.record_value or "").strip()
            try:
                ip_obj = ipaddress.IPv6Address(val)
                # Canonical compressed representation (RFC 5952)
                canon_ip = ip_obj.compressed
                if canon_ip not in valid_ipv6:
                    valid_ipv6.append(canon_ip)
                    ipv6_ttls[canon_ip] = rec.ttl
            except ValueError:
                logger.warning("Invalid IPv6 address syntax: %s for %s", val, hostname)

        # 3. Determine Dual-Stack State
        has_v4 = len(valid_ipv4) > 0
        has_v6 = len(valid_ipv6) > 0

        v4_failed = ipv4_status in (
            DNSResolutionStatus.SERVFAIL,
            DNSResolutionStatus.TIMEOUT,
            DNSResolutionStatus.CONNECTION_FAILURE,
            DNSResolutionStatus.REFUSED,
        )
        v6_failed = ipv6_status in (
            DNSResolutionStatus.SERVFAIL,
            DNSResolutionStatus.TIMEOUT,
            DNSResolutionStatus.CONNECTION_FAILURE,
            DNSResolutionStatus.REFUSED,
        )

        if has_v4 and has_v6:
            state = IPResolutionState.DUAL_STACK
            details = f"Dual-stack verified: {len(valid_ipv4)} IPv4 and {len(valid_ipv6)} IPv6 address(es)"
        elif has_v4 and not has_v6:
            if v6_failed:
                state = IPResolutionState.IPV4_RESOLVED_IPV6_FAILED
                details = f"IPv4 resolved ({len(valid_ipv4)} address(es)), IPv6 query failed ({ipv6_status.value})"
            else:
                state = IPResolutionState.IPV4_ONLY
                details = f"IPv4-only: {len(valid_ipv4)} address(es) (no IPv6 records)"
        elif has_v6 and not has_v4:
            if v4_failed:
                state = IPResolutionState.IPV6_RESOLVED_IPV4_FAILED
                details = f"IPv6 resolved ({len(valid_ipv6)} address(es)), IPv4 query failed ({ipv4_status.value})"
            else:
                state = IPResolutionState.IPV6_ONLY
                details = f"IPv6-only: {len(valid_ipv6)} address(es) (no IPv4 records)"
        else:
            if v4_failed and v6_failed:
                state = IPResolutionState.RESOLUTION_FAILED
                details = f"Both address queries failed (IPv4: {ipv4_status.value}, IPv6: {ipv6_status.value})"
            else:
                state = IPResolutionState.NEITHER_RESOLVED
                details = "Neither IPv4 nor IPv6 address records returned (NODATA or NXDOMAIN)"

        return IPValidationResult(
            hostname=hostname,
            ipv4_addresses=valid_ipv4,
            ipv6_addresses=valid_ipv6,
            ipv4_ttls=ipv4_ttls,
            ipv6_ttls=ipv6_ttls,
            state=state,
            is_dual_stack=(has_v4 and has_v6),
            ipv4_status=ipv4_status,
            ipv6_status=ipv6_status,
            details=details,
        )


ip_validator = IPResolutionValidator()
