"""
ReconX Stage 12 — Shared Master DNS Intelligence Service.
Coordinates asynchronous record querying, caching, resolver selection,
deep sub-analyzers (CNAME, Email, DNSSEC, CAA, Reverse DNS), relationship extraction,
configuration auditing, and Stage 7 unified intelligence graph persistence.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Sequence

from reconx.core.database.session import async_session_factory
from reconx.core.dns.caa import caa_analyzer
from reconx.core.dns.cache import dns_cache
from reconx.core.dns.cname import cname_analyzer
from reconx.core.dns.config_analyzer import dns_configuration_analyzer
from reconx.core.dns.dnssec import dnssec_analyzer
from reconx.core.dns.email_intel import email_infrastructure_analyzer
from reconx.core.dns.models import (
    DNSDossier,
    DNSQueryConfig,
    DNSRecordType,
    DNSResponseCode,
    NormalizedDNSRecord,
    ReverseDNSIntel,
)
from reconx.core.dns.parsers import dns_parser
from reconx.core.dns.relationships import dns_relationship_analyzer
from reconx.core.dns.resolvers import resolver_manager
from reconx.core.dns.reverse import reverse_dns_analyzer
from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.intelligence.enums import (
    AssetType,
    ConfidenceLevel,
    ObservationType,
    RelationshipType,
)
from reconx.core.intelligence.pipeline import (
    IngestionRequest,
    UnifiedIngestionPipeline,
)
from reconx.core.scope import is_restricted_target_address

logger = logging.getLogger("reconx.core.dns.service")


class DNSIntelligenceService:
    """Authoritative master service for comprehensive DNS reconnaissance & analysis."""

    STANDARD_TYPES = [
        DNSRecordType.A,
        DNSRecordType.AAAA,
        DNSRecordType.CNAME,
        DNSRecordType.MX,
        DNSRecordType.NS,
        DNSRecordType.TXT,
        DNSRecordType.SOA,
        DNSRecordType.CAA,
    ]

    EXTENDED_TYPES = [
        DNSRecordType.SRV,
        DNSRecordType.TLSA,
        DNSRecordType.SSHFP,
        DNSRecordType.DS,
        DNSRecordType.DNSKEY,
        DNSRecordType.RRSIG,
        DNSRecordType.NSEC,
        DNSRecordType.HTTPS,
    ]

    def __init__(self) -> None:
        self.resolvers = resolver_manager
        self.cache = dns_cache
        self.parser = dns_parser
        self.cname_analyzer = cname_analyzer
        self.email_analyzer = email_infrastructure_analyzer
        self.dnssec_analyzer = dnssec_analyzer
        self.caa_analyzer = caa_analyzer
        self.reverse_analyzer = reverse_dns_analyzer
        self.relationship_analyzer = dns_relationship_analyzer
        self.config_analyzer = dns_configuration_analyzer

    async def query_records(
        self,
        domain: str,
        record_types: Sequence[DNSRecordType] | None = None,
        config: DNSQueryConfig | None = None,
    ) -> list[NormalizedDNSRecord]:
        """
        Query specified DNS record types for a domain with caching and resolver configuration.
        """
        clean_d = domain.strip().lower().rstrip(".")
        if is_restricted_target_address(clean_d):
            logger.warning(f"Rejecting DNS query for restricted target: {clean_d}")
            return []

        norm = domain_normalizer.normalize(clean_d)
        root = norm.root_domain or norm.normalized_domain or clean_d

        cfg = config or DNSQueryConfig()
        types_to_query = list(record_types or self.STANDARD_TYPES)
        nameservers = cfg.resolvers if cfg.resolvers else self.resolvers.get_system_resolvers()

        records: list[NormalizedDNSRecord] = []

        import dns.asyncresolver
        import dns.resolver

        resolver = dns.asyncresolver.Resolver()
        resolver.timeout = cfg.timeout
        resolver.lifetime = cfg.timeout
        if nameservers:
            resolver.nameservers = nameservers

        for rtype in types_to_query:
            # Check cache first
            if cfg.use_cache:
                cached = self.cache.get(clean_d, rtype, resolver.nameservers[0] if resolver.nameservers else "system")
                if cached is not None:
                    records.extend(cached)
                    continue

            # Live query
            start = time.perf_counter()
            type_records: list[NormalizedDNSRecord] = []
            try:
                ans = await resolver.resolve(clean_d, rtype.value)
                duration_ms = (time.perf_counter() - start) * 1000.0
                ttl = ans.rrset.ttl if ans.rrset else 300
                is_auth = bool(ans.response.flags & 4) if getattr(ans, "response", None) else False

                for r in ans:
                    rec = self.parser.parse_rdata(
                        query_name=clean_d,
                        normalized_domain=root,
                        rtype=rtype,
                        rdata_obj=r,
                        ttl=ttl,
                        resolver=resolver.nameservers[0] if resolver.nameservers else "system",
                        duration_ms=round(duration_ms, 2),
                        is_authoritative=is_auth,
                    )
                    type_records.append(rec)

                # Store in cache
                if cfg.use_cache and type_records:
                    self.cache.put(clean_d, rtype, type_records, resolver.nameservers[0] if resolver.nameservers else "system")

                records.extend(type_records)

            except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
                pass
            except Exception as exc:
                logger.debug(f"DNS query error for {clean_d} ({rtype.value}): {exc}")

        return records

    async def get_dns_dossier(
        self,
        domain: str,
        config: DNSQueryConfig | None = None,
        persist: bool = False,
        project_id: str = "default-project",
    ) -> DNSDossier:
        """
        Execute full-scope DNS intelligence gathering and synthesis:
        queries standard/extended records, traces CNAME chains, inspects email,
        DNSSEC, CAA, performs scoped reverse DNS, and derives topological relationships.
        """
        start_time = time.perf_counter()
        clean_d = domain.strip().lower().rstrip(".")
        norm = domain_normalizer.normalize(clean_d)
        root = norm.root_domain or norm.normalized_domain or clean_d

        cfg = config or DNSQueryConfig()
        nameservers = cfg.resolvers if cfg.resolvers else self.resolvers.get_system_resolvers()

        # 1. Query all standard and extended record types
        all_types = list(self.STANDARD_TYPES) + list(self.EXTENDED_TYPES)
        records = await self.query_records(clean_d, all_types, cfg)

        records_by_type: dict[str, list[NormalizedDNSRecord]] = {}
        for r in records:
            records_by_type.setdefault(r.record_type.value, []).append(r)

        # 2. CNAME Chain Analysis
        cname_chain = None
        if DNSRecordType.CNAME.value in records_by_type or bool(norm.subdomain):
            cname_chain = await self.cname_analyzer.trace_chain(
                clean_d, nameservers=nameservers, timeout=cfg.timeout
            )

        # 3. Email Infrastructure Analysis
        email_intel = await self.email_analyzer.analyze(
            clean_d, nameservers=nameservers, timeout=cfg.timeout
        )

        # 4. DNSSEC Analysis
        dnssec_intel = await self.dnssec_analyzer.analyze(
            clean_d, nameservers=nameservers, timeout=cfg.timeout
        )

        # 5. CAA Policy Analysis
        caa_intel = await self.caa_analyzer.analyze(
            clean_d, nameservers=nameservers, timeout=cfg.timeout
        )

        # 6. Scoped Reverse DNS lookups for discovered IPs
        discovered_ips = [r.record_value for r in records if r.record_type in (DNSRecordType.A, DNSRecordType.AAAA)]
        reverse_records: list[ReverseDNSIntel] = []
        for ip in discovered_ips[:10]:  # Bounded lookups
            rev_res = await self.reverse_analyzer.lookup(
                ip, nameservers=nameservers, timeout=cfg.timeout, verify_forward=True
            )
            reverse_records.append(rev_res)

        # 7. Extract Topological Relationships
        relationships = self.relationship_analyzer.extract_relationships(
            domain=clean_d,
            records=records,
            cname_chain=cname_chain,
            email_intel=email_intel,
            reverse_records=reverse_records,
        )

        # 8. Configuration Observations
        observations = self.config_analyzer.analyze_configuration(
            domain=clean_d,
            records=records,
            cname_chain=cname_chain,
            email_intel=email_intel,
            dnssec_intel=dnssec_intel,
            caa_intel=caa_intel,
        )

        # 9. Database Persistence via Stage 7 UnifiedIngestionPipeline
        if persist:
            await self._persist_dossier(
                domain=clean_d,
                root_domain=root,
                records=records,
                relationships=relationships,
                project_id=project_id,
            )

        duration_ms = (time.perf_counter() - start_time) * 1000.0

        return DNSDossier(
            target=clean_d,
            root_domain=root,
            execution_duration_ms=round(duration_ms, 2),
            records_by_type=records_by_type,
            total_records_count=len(records),
            cname_chain=cname_chain,
            email_intel=email_intel,
            dnssec_intel=dnssec_intel,
            caa_intel=caa_intel,
            reverse_dns=reverse_records,
            relationships=relationships,
            configuration_observations=observations,
            resolvers_used=nameservers,
            cache_hits=self.cache.get_stats()["hits"],
        )

    async def _persist_dossier(
        self,
        domain: str,
        root_domain: str,
        records: Sequence[NormalizedDNSRecord],
        relationships: Sequence[dict[str, Any]],
        project_id: str,
    ) -> None:
        """Persist DNS intelligence into Stage 7 UnifiedIngestionPipeline."""
        try:
            async with async_session_factory() as session:
                pipeline = UnifiedIngestionPipeline(session)

                # Ingest domain asset
                asset_type = AssetType.SUBDOMAIN if domain != root_domain else AssetType.DOMAIN
                for r in records:
                    obs_type = ObservationType.GENERIC_OBSERVATION
                    if r.record_type == DNSRecordType.A:
                        obs_type = ObservationType.DNS_A
                    elif r.record_type == DNSRecordType.AAAA:
                        obs_type = ObservationType.DNS_AAAA
                    elif r.record_type == DNSRecordType.CNAME:
                        obs_type = ObservationType.DNS_CNAME
                    elif r.record_type == DNSRecordType.MX:
                        obs_type = ObservationType.DNS_MX
                    elif r.record_type == DNSRecordType.NS:
                        obs_type = ObservationType.DNS_NS
                    elif r.record_type == DNSRecordType.TXT:
                        obs_type = ObservationType.DNS_TXT
                    elif r.record_type == DNSRecordType.SOA:
                        obs_type = ObservationType.DNS_SOA

                    req = IngestionRequest(
                        project_id=project_id,
                        source_tool_id="dns_intelligence_engine",
                        raw_value=domain,
                        asset_type=asset_type,
                        observation_type=obs_type,
                        observed_value=r.record_value,
                        attributes={
                            "record_type": r.record_type.value,
                            "ttl": r.ttl,
                            "resolver": r.resolver,
                            "duration_ms": r.duration_ms,
                            "parsed_fields": r.parsed_fields,
                        },
                        confidence=ConfidenceLevel.CONFIRMED,
                        confidence_score=0.95,
                    )
                    await pipeline.ingest_single(req)

                await session.commit()
                logger.info(f"Persisted {len(records)} DNS records for '{domain}' to Stage 7 intelligence graph.")
        except Exception as exc:
            logger.warning(f"Error persisting DNS records for '{domain}': {exc}")


# Global singleton instance
dns_intelligence_service = DNSIntelligenceService()
dns_service = dns_intelligence_service

