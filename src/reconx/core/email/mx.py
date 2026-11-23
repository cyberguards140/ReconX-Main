"""
ReconX Stage 16 — MX Record Intelligence & Mail Routing Topology Analyzer.
Resolves and correlates MX records, RFC 7505 Null MX indicators, IPv4/IPv6 endpoints,
CNAME aliases, and mail service provider attribution.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Sequence

import dns.asyncresolver
import dns.resolver

from reconx.core.email.models import MXHostInfo
from reconx.core.email.providers import mail_provider_catalogue

logger = logging.getLogger("reconx.core.email.mx")


class MXIntelligenceAnalyzer:
    """Discovers and validates mail exchange routing records and server topology."""

    def __init__(self, timeout: float = 3.0, nameservers: Sequence[str] | None = None) -> None:
        self.timeout = timeout
        self.nameservers = list(nameservers) if nameservers else None

    def _get_resolver(self) -> dns.asyncresolver.Resolver:
        resolver = dns.asyncresolver.Resolver()
        resolver.timeout = self.timeout
        resolver.lifetime = self.timeout
        if self.nameservers:
            resolver.nameservers = list(self.nameservers)
        return resolver

    async def analyze(self, domain: str) -> list[MXHostInfo]:
        """
        Analyze MX routing records for the specified domain.
        Returns sorted list of MXHostInfo instances by preference.
        """
        clean_domain = domain.strip().lower().rstrip(".")
        resolver = self._get_resolver()
        mx_hosts: list[MXHostInfo] = []

        try:
            answers = await resolver.resolve(clean_domain, "MX")
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers, Exception) as exc:
            logger.debug(f"MX resolution failed for {clean_domain}: {exc}")
            return []

        # Check for RFC 7505 Null MX: single MX record pointing to "." with preference 0
        for rdata in answers:
            exchange_str = str(rdata.exchange).rstrip(".")
            pref = int(rdata.preference)

            if exchange_str in ("", ".") and pref == 0:
                null_mx = MXHostInfo(
                    hostname=".",
                    preference=0,
                    is_null_mx=True,
                    is_resolvable=False,
                    provider_name="RFC 7505 Null MX (No Email Accepted)",
                )
                return [null_mx]

            mx_hosts.append(
                MXHostInfo(
                    hostname=exchange_str,
                    preference=pref,
                    is_null_mx=False,
                )
            )

        # Sort by preference ascending
        mx_hosts.sort(key=lambda m: m.preference)

        # Concurrently resolve A, AAAA, and CNAME for each unique hostname
        resolution_tasks = [self._enrich_mx_host(host, resolver) for host in mx_hosts]
        enriched_hosts = await asyncio.gather(*resolution_tasks, return_exceptions=True)

        results: list[MXHostInfo] = []
        for orig, res in zip(mx_hosts, enriched_hosts):
            if isinstance(res, MXHostInfo):
                results.append(res)
            else:
                results.append(orig)

        return results

    async def _enrich_mx_host(self, host: MXHostInfo, resolver: dns.asyncresolver.Resolver) -> MXHostInfo:
        """Resolve IP addresses, provider signature, and CNAME target for a single MX host."""
        clean_host = host.hostname.strip().rstrip(".")
        if not clean_host or host.is_null_mx:
            return host

        # 1. Attribute provider
        sig = mail_provider_catalogue.identify_by_mx(clean_host)
        if sig:
            host.provider_id = sig.provider_id
            host.provider_name = sig.name

        # 2. Resolve IPv4 (A)
        ipv4_list: list[str] = []
        try:
            a_ans = await resolver.resolve(clean_host, "A")
            for r in a_ans:
                ip_str = str(r).strip()
                if ip_str and ip_str not in ipv4_list:
                    ipv4_list.append(ip_str)
        except Exception:
            pass
        host.ipv4_addresses = ipv4_list

        # 3. Resolve IPv6 (AAAA)
        ipv6_list: list[str] = []
        try:
            aaaa_ans = await resolver.resolve(clean_host, "AAAA")
            for r in aaaa_ans:
                ip_str = str(r).strip()
                if ip_str and ip_str not in ipv6_list:
                    ipv6_list.append(ip_str)
        except Exception:
            pass
        host.ipv6_addresses = ipv6_list

        # 4. Check for CNAME
        try:
            cname_ans = await resolver.resolve(clean_host, "CNAME")
            for r in cname_ans:
                host.cname_target = str(r.target).rstrip(".")
                break
        except Exception:
            pass

        # Mark resolvable status
        host.is_resolvable = bool(host.ipv4_addresses or host.ipv6_addresses)
        return host


# Global singleton instance
mx_intelligence_analyzer = MXIntelligenceAnalyzer()
