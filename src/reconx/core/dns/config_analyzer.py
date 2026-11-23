"""
ReconX Stage 12 — DNS Configuration Observation Engine.
Derives evidence-based configuration observations from DNS records,
identifying structural inconsistencies, single points of failure, and operational patterns.
"""

from __future__ import annotations

import logging
from typing import Sequence

from reconx.core.dns.models import (
    CAAIntel,
    CNAMEChain,
    DNSRecordType,
    DNSSECIntel,
    EmailInfrastructureIntel,
    NormalizedDNSRecord,
)

logger = logging.getLogger("reconx.core.dns.config_analyzer")


class DNSConfigurationAnalyzer:
    """Evaluates DNS architecture and synthesizes evidence-based configuration observations."""

    def analyze_configuration(
        self,
        domain: str,
        records: Sequence[NormalizedDNSRecord],
        cname_chain: CNAMEChain | None = None,
        email_intel: EmailInfrastructureIntel | None = None,
        dnssec_intel: DNSSECIntel | None = None,
        caa_intel: CAAIntel | None = None,
    ) -> list[str]:
        """
        Generate factual observations regarding DNS infrastructure configuration.
        """
        observations: list[str] = []
        clean_d = domain.strip().lower().rstrip(".")

        # Group records by type
        by_type: dict[DNSRecordType, list[NormalizedDNSRecord]] = {}
        for r in records:
            by_type.setdefault(r.record_type, []).append(r)

        # 1. Nameserver resilience
        ns_records = by_type.get(DNSRecordType.NS, [])
        if len(ns_records) == 1:
            observations.append(
                f"Single nameserver configured ({ns_records[0].record_value}); lacks zone redundancy."
            )
        elif len(ns_records) >= 2:
            observations.append(
                f"Multi-nameserver redundancy observed across {len(ns_records)} NS records."
            )

        # 2. Apex CNAME check
        cname_records = by_type.get(DNSRecordType.CNAME, [])
        for c in cname_records:
            if c.query_name == clean_d:
                observations.append(
                    "CNAME record configured at zone apex/root domain; may conflict with SOA/NS records."
                )

        # 3. CNAME Chain length
        if cname_chain:
            if cname_chain.has_loop:
                observations.append(
                    f"Circular CNAME reference loop detected starting at {cname_chain.initial_hostname}."
                )
            elif cname_chain.depth > 3:
                observations.append(
                    f"Extended CNAME redirection chain ({cname_chain.depth} hops) observed; may increase DNS lookup latency."
                )

        # 4. TTL Patterns
        ttls = [r.ttl for r in records if r.ttl > 0]
        if ttls:
            min_ttl = min(ttls)
            max_ttl = max(ttls)
            if min_ttl < 60:
                observations.append(
                    f"Very low TTL ({min_ttl}s) observed; indicative of active migration, dynamic DNS, or traffic management."
                )
            if max_ttl > 86400:
                observations.append(
                    f"High TTL ({max_ttl}s) observed; updates to these records will propagate slowly across caching resolvers."
                )

        # 5. IPv6 readiness
        has_a = bool(by_type.get(DNSRecordType.A))
        has_aaaa = bool(by_type.get(DNSRecordType.AAAA))
        if has_a and not has_aaaa:
            observations.append("Domain provides IPv4 (A) resolution but lacks dual-stack IPv6 (AAAA) records.")
        elif has_a and has_aaaa:
            observations.append("Dual-stack IPv4 (A) and IPv6 (AAAA) resolution configured.")

        # 6. Email Infrastructure posture
        if email_intel:
            for obs in email_intel.configuration_observations:
                if obs not in observations:
                    observations.append(obs)

        # 7. DNSSEC observations
        if dnssec_intel:
            for obs in dnssec_intel.observations:
                if obs not in observations:
                    observations.append(obs)

        # 8. CAA observations
        if caa_intel:
            for obs in caa_intel.observations:
                if obs not in observations:
                    observations.append(obs)

        return observations


# Global singleton instance
dns_configuration_analyzer = DNSConfigurationAnalyzer()
