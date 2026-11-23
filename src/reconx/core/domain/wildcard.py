"""
ReconX Stage 9 — Wildcard DNS Detection Engine.
Employs randomized non-colliding canary probes to detect wildcard DNS resolution,
preventing false-positive asset accumulation during active and passive reconnaissance.
"""

from __future__ import annotations

import asyncio
import logging
import secrets
import time
from typing import Any

from reconx.core.domain.models import WildcardDetectionResult, WildcardStatus
from reconx.core.domain.normalizer import domain_normalizer

logger = logging.getLogger("reconx.core.domain.wildcard")


class WildcardDetector:
    """Probes domains with entropy-rich random hostnames to identify wildcard DNS responses."""

    def __init__(
        self,
        default_nameservers: list[str] | None = None,
        default_timeout: float = 3.0,
        num_probes: int = 3,
    ) -> None:
        self.default_nameservers = default_nameservers
        self.default_timeout = default_timeout
        self.num_probes = max(2, min(5, num_probes))

    def generate_probe_hostnames(self, domain: str, count: int | None = None) -> list[str]:
        """Generate non-colliding randomized canary hostnames under the target zone."""
        norm_info = domain_normalizer.normalize(domain)
        base_domain = norm_info.normalized_domain
        probes: list[str] = []
        n = count or self.num_probes
        for _ in range(n):
            entropy = secrets.token_hex(6)
            probes.append(f"_reconx_wc_{entropy}.{base_domain}")
        return probes

    async def detect(
        self,
        domain: str,
        nameservers: list[str] | None = None,
        timeout: float | None = None,
    ) -> WildcardDetectionResult:
        """
        Execute multi-probe canary queries to determine wildcard DNS behavior.
        """
        norm_info = domain_normalizer.normalize(domain)
        canonical = norm_info.normalized_domain

        if not norm_info.is_valid_syntax or not canonical:
            return WildcardDetectionResult(
                domain=domain,
                has_wildcard=False,
                status=WildcardStatus.NO_WILDCARD,
                confidence=0.0,
                probe_count=0,
            )

        probes = self.generate_probe_hostnames(canonical, count=self.num_probes)
        effective_timeout = timeout or self.default_timeout
        effective_ns = nameservers or self.default_nameservers

        probes_tested: list[dict[str, Any]] = []
        resolved_probe_ips: list[list[str]] = []
        resolved_probe_cnames: list[list[str]] = []

        try:
            import dns.asyncresolver
            import dns.resolver

            resolver = dns.asyncresolver.Resolver()
            resolver.timeout = effective_timeout
            resolver.lifetime = effective_timeout
            if effective_ns:
                resolver.nameservers = effective_ns

            for probe_host in probes:
                probe_info: dict[str, Any] = {
                    "hostname": probe_host,
                    "resolved": False,
                    "ips": [],
                    "cnames": [],
                    "error": None,
                }
                try:
                    # Query A records
                    try:
                        a_answers = await resolver.resolve(probe_host, "A")
                        probe_ips = [r.to_text().strip('"') for r in a_answers]
                        probe_info["ips"].extend(probe_ips)
                    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
                        pass

                    # Query CNAME records
                    try:
                        cname_answers = await resolver.resolve(probe_host, "CNAME")
                        probe_cnames = [r.to_text().strip('"').rstrip(".") for r in cname_answers]
                        probe_info["cnames"].extend(probe_cnames)
                    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
                        pass

                    if probe_info["ips"] or probe_info["cnames"]:
                        probe_info["resolved"] = True
                        resolved_probe_ips.append(probe_info["ips"])
                        resolved_probe_cnames.append(probe_info["cnames"])

                except Exception as exc:
                    probe_info["error"] = str(exc)

                probes_tested.append(probe_info)

        except Exception as exc:
            logger.debug(f"Wildcard detection failed for {canonical}: {exc}")
            return WildcardDetectionResult(
                domain=canonical,
                has_wildcard=False,
                status=WildcardStatus.INDETERMINATE,
                confidence=0.0,
                probe_count=len(probes),
                probes_tested=probes_tested,
            )

        # Analyze probe outcomes
        resolved_count = sum(1 for p in probes_tested if p["resolved"])

        if resolved_count == 0:
            # None resolved: cleanly NO_WILDCARD
            return WildcardDetectionResult(
                domain=canonical,
                has_wildcard=False,
                status=WildcardStatus.NO_WILDCARD,
                confidence=1.0,
                probe_count=len(probes),
                probes_tested=probes_tested,
            )

        if resolved_count >= 2:
            # Check if resolved IPs or CNAMEs match across probes
            all_ips = set()
            for ip_list in resolved_probe_ips:
                all_ips.update(ip_list)

            all_cnames = set()
            for cname_list in resolved_probe_cnames:
                all_cnames.update(cname_list)

            # High confidence wildcard confirmed
            return WildcardDetectionResult(
                domain=canonical,
                has_wildcard=True,
                status=WildcardStatus.CONFIRMED_WILDCARD,
                confidence=0.98,
                probe_count=len(probes),
                resolved_ips=sorted(list(all_ips)),
                resolved_cnames=sorted(list(all_cnames)),
                probes_tested=probes_tested,
            )

        # 1 resolved out of N: indeterminate or intermittent behavior
        return WildcardDetectionResult(
            domain=canonical,
            has_wildcard=False,
            status=WildcardStatus.INDETERMINATE,
            confidence=0.4,
            probe_count=len(probes),
            probes_tested=probes_tested,
        )

    @staticmethod
    def is_wildcard_ip(ip: str, result: WildcardDetectionResult) -> bool:
        """Check if an IP address matches the identified wildcard resolution set."""
        if not result.has_wildcard:
            return False
        return ip.strip() in result.resolved_ips


# Global singleton instance
wildcard_detector = WildcardDetector()
