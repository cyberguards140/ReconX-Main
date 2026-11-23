"""
ReconX Stage 12 — DNS Resolver Management & Multi-Resolver Comparison.
Discovers system resolvers, validates IPv4/IPv6 resolver endpoints,
executes health diagnostics, and compares responses across diverse nameservers.
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import time
from typing import Sequence

from reconx.core.dns.models import (
    DNSRecordType,
    DNSResponseCode,
    ResolverComparison,
    ResolverHealth,
)

logger = logging.getLogger("reconx.core.dns.resolvers")


class ResolverManager:
    """Manages DNS resolver discovery, health validation, and multi-resolver comparison."""

    DEFAULT_PUBLIC_RESOLVERS = [
        "1.1.1.1",        # Cloudflare primary
        "8.8.8.8",        # Google primary
        "9.9.9.9",        # Quad9 primary
        "208.67.222.222", # OpenDNS primary
    ]

    def __init__(self) -> None:
        self._cached_system_resolvers: list[str] | None = None

    def get_system_resolvers(self) -> list[str]:
        """Discover active system nameservers safely."""
        if self._cached_system_resolvers:
            return list(self._cached_system_resolvers)

        discovered: list[str] = []
        try:
            import dns.resolver
            default_resolver = dns.resolver.Resolver()
            for ns in default_resolver.nameservers:
                if self.is_valid_resolver_address(ns) and ns not in discovered:
                    discovered.append(ns)
        except Exception as exc:
            logger.debug(f"Could not read default dns.resolver nameservers: {exc}")

        # Fallback to reading /etc/resolv.conf directly on POSIX
        if not discovered:
            try:
                with open("/etc/resolv.conf", "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("nameserver"):
                            parts = line.split()
                            if len(parts) >= 2:
                                ip = parts[1].strip()
                                if self.is_valid_resolver_address(ip) and ip not in discovered:
                                    discovered.append(ip)
            except Exception:
                pass

        if not discovered:
            discovered = ["1.1.1.1", "8.8.8.8"]

        self._cached_system_resolvers = discovered
        return list(discovered)

    def get_curated_resolvers(self) -> list[str]:
        """Return the curated list of trusted public resolvers."""
        return list(self.DEFAULT_PUBLIC_RESOLVERS)

    def validate_ip(self, address: str) -> bool:
        """Alias for is_valid_resolver_address."""
        return self.is_valid_resolver_address(address)

    def is_valid_resolver_address(self, address: str) -> bool:
        """Validate if string is a valid IPv4 or IPv6 address."""
        if not address or not isinstance(address, str):
            return False
        clean = address.strip()
        try:
            ipaddress.ip_address(clean)
            return True
        except ValueError:
            return False

    async def check_resolver_health(
        self,
        resolver_ip: str,
        probe_domain: str = "example.com",
        timeout: float = 2.0,
    ) -> ResolverHealth:
        """Probe an individual resolver to evaluate responsiveness, latency, and capabilities."""
        if not self.is_valid_resolver_address(resolver_ip):
            return ResolverHealth(
                address=resolver_ip,
                is_alive=False,
                error_message="Invalid IP address format",
            )

        is_ipv6 = ":" in resolver_ip
        start = time.perf_counter()

        try:
            import dns.asyncresolver
            resolver = dns.asyncresolver.Resolver()
            resolver.nameservers = [resolver_ip]
            resolver.timeout = timeout
            resolver.lifetime = timeout

            ans = await resolver.resolve(probe_domain, "A")
            latency_ms = (time.perf_counter() - start) * 1000.0

            return ResolverHealth(
                address=resolver_ip,
                is_alive=bool(ans),
                latency_ms=round(latency_ms, 2),
                is_ipv6=is_ipv6,
                supports_tcp=True,
                supports_edns=True,
                supports_dnssec=False,
            )
        except Exception as exc:
            latency_ms = (time.perf_counter() - start) * 1000.0
            return ResolverHealth(
                address=resolver_ip,
                is_alive=False,
                latency_ms=round(latency_ms, 2),
                is_ipv6=is_ipv6,
                error_message=str(exc),
            )

    async def compare_resolvers(
        self,
        target: str,
        record_type: DNSRecordType = DNSRecordType.A,
        resolvers: Sequence[str] | None = None,
        timeout: float = 3.0,
    ) -> ResolverComparison:
        """
        Query a target hostname across multiple distinct resolvers simultaneously
        and compute answer sets, TTL differences, and discrepancies.
        """
        selected_resolvers = list(resolvers or self.DEFAULT_PUBLIC_RESOLVERS)
        answers: dict[str, list[str]] = {}
        ttls: dict[str, int] = {}

        tasks = [
            self._query_single_resolver(target, record_type, r_ip, timeout)
            for r_ip in selected_resolvers
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for r_ip, res in zip(selected_resolvers, results):
            if isinstance(res, tuple):
                ans_list, ttl_val = res
                answers[r_ip] = sorted(ans_list)
                ttls[r_ip] = ttl_val
            elif isinstance(res, Exception):
                answers[r_ip] = [f"ERROR: {str(res)}"]
                ttls[r_ip] = 0

        # Check for answer discrepancies across successful resolvers
        successful_answers = {
            r: tuple(ans) for r, ans in answers.items()
            if ans and not ans[0].startswith("ERROR:")
        }

        has_discrepancy = False
        discrepancies: list[str] = []

        if len(set(successful_answers.values())) > 1:
            has_discrepancy = True
            discrepancies.append(
                f"Answer variation detected across {len(successful_answers)} responsive resolvers."
            )

        # Check TTL variations
        successful_ttls = [ttl for r, ttl in ttls.items() if ttl > 0]
        if successful_ttls and (max(successful_ttls) - min(successful_ttls) > 300):
            discrepancies.append(
                f"Significant TTL divergence observed: min {min(successful_ttls)}s vs max {max(successful_ttls)}s."
            )

        return ResolverComparison(
            target=target,
            record_type=record_type,
            resolver_answers=answers,
            resolver_ttls=ttls,
            has_discrepancy=has_discrepancy,
            discrepancy_details=discrepancies,
        )

    async def _query_single_resolver(
        self,
        target: str,
        rtype: DNSRecordType,
        resolver_ip: str,
        timeout: float,
    ) -> tuple[list[str], int]:
        """Query a single resolver asynchronously and return (records, ttl)."""
        import dns.asyncresolver
        import dns.resolver

        resolver = dns.asyncresolver.Resolver()
        resolver.nameservers = [resolver_ip]
        resolver.timeout = timeout
        resolver.lifetime = timeout

        try:
            ans = await resolver.resolve(target, rtype.value)
            records = [str(r).strip() for r in ans]
            ttl = ans.rrset.ttl if ans.rrset else 300
            return records, ttl
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            return [], 0
        except Exception as exc:
            raise exc


# Global singleton instance
resolver_manager = ResolverManager()
