"""
ReconX Stage 9 — Centralized Domain Intelligence Service.
Coordinates Public Suffix List normalization, multi-probe validation, wildcard DNS detection,
classification, RDAP/WHOIS registration, passive & active enumeration, and graph persistence.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
from typing import Any, Sequence

from reconx.core.database.session import async_session_factory
from reconx.core.domain.active import active_discovery
from reconx.core.domain.classifier import domain_classifier
from reconx.core.domain.models import (
    DomainClassificationResult,
    DomainInfo,
    DomainIntelligenceSnapshot,
    DomainRelationshipRecord,
    DomainValidationResult,
    RegistrationInfo,
    SourceRecord,
    WildcardDetectionResult,
)
from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.domain.passive import passive_discovery
from reconx.core.domain.registration import registration_intelligence
from reconx.core.domain.validator import domain_validator
from reconx.core.domain.wildcard import wildcard_detector
from reconx.core.intelligence.enums import (
    AssetType,
    ConfidenceLevel,
    ObservationType,
    RelationshipType,
)
from reconx.core.intelligence.pipeline import IngestionRequest, UnifiedIngestionPipeline
from reconx.core.recon.dns_intel import DNSIntelligenceEngine

logger = logging.getLogger("reconx.core.domain.service")


class DomainIntelligenceService:
    """Authoritative domain reconnaissance and intelligence aggregation service."""

    def __init__(self) -> None:
        self.normalizer = domain_normalizer
        self.validator = domain_validator
        self.wildcard_detector = wildcard_detector
        self.classifier = domain_classifier
        self.registration = registration_intelligence
        self.passive = passive_discovery
        self.active = active_discovery

    def normalize(self, domain_str: str) -> DomainInfo:
        """Decompose domain into canonical PSL boundaries and representations."""
        return self.normalizer.normalize(domain_str)

    async def validate(
        self, domain_str: str, check_dns: bool = True, timeout: float = 3.0
    ) -> DomainValidationResult:
        """Validate domain syntax, scope, and DNS resolvability."""
        return await self.validator.validate(domain_str, check_dns=check_dns, timeout=timeout)

    async def detect_wildcard(self, domain_str: str) -> WildcardDetectionResult:
        """Probe domain with non-colliding entropy tokens to detect wildcard DNS."""
        return await self.wildcard_detector.detect(domain_str)

    def classify(
        self,
        domain_str: str,
        dns_records: dict[str, list[str]] | None = None,
        cnames: list[str] | None = None,
        ips: list[str] | None = None,
    ) -> DomainClassificationResult:
        """Classify domain by structural tier, architecture, and cloud/CDN indicators."""
        return self.classifier.classify(
            domain_str, dns_records=dns_records, cnames=cnames, ips=ips
        )

    async def get_registration(
        self, domain_str: str, force_refresh: bool = False
    ) -> RegistrationInfo:
        """Retrieve RDAP / WHOIS registration intelligence with TTL caching."""
        return await self.registration.lookup(domain_str, force_refresh=force_refresh)

    async def gather_intelligence(
        self,
        domain_str: str,
        run_passive: bool = True,
        run_active: bool = False,
        active_limit: int = 50,
        project_id: str | None = None,
    ) -> DomainIntelligenceSnapshot:
        """
        Execute full end-to-end domain intelligence cycle:
        1. Normalization & PSL extraction
        2. DNS resolution and full record harvest
        3. Multi-probe wildcard DNS detection
        4. Evidence-based classification
        5. RDAP/WHOIS registration query
        6. Passive & active subdomain discovery
        7. Relationship and provenance graph linking
        """
        now = datetime.now(timezone.utc)
        norm_info = self.normalize(domain_str)
        canonical = norm_info.normalized_domain or domain_str

        # 1. DNS Resolution and Record Harvest
        dns_task = DNSIntelligenceEngine.resolve_all_records(canonical)
        wc_task = self.detect_wildcard(canonical)
        reg_task = self.get_registration(canonical)

        dns_data, wc_result, reg_info = await asyncio.gather(
            dns_task, wc_task, reg_task, return_exceptions=False
        )

        records = dns_data.get("records", {})
        ips = dns_data.get("ips", [])
        cnames = dns_data.get("cnames", [])
        nameservers = dns_data.get("nameservers", [])
        mail_exchangers = dns_data.get("mail_exchangers", [])

        # 2. Validation
        validation_res = await self.validate(canonical, check_dns=False)
        validation_res.resolvable = bool(ips or cnames)
        validation_res.records = records
        validation_res.ips = ips

        # 3. Classification
        classification_res = self.classify(
            canonical, dns_records=records, cnames=cnames, ips=ips
        )

        # 4. Subdomain Discovery
        subdomains_found: set[str] = set()
        sources_list: set[str] = {"DNS Intelligence Engine"}
        sources_detail: list[SourceRecord] = []

        if run_passive:
            passive_res = await self.passive.discover(
                canonical, project_id=project_id
            )
            for sub, src_records in passive_res.items():
                if sub != canonical:
                    subdomains_found.add(sub)
                for r in src_records:
                    sources_list.add(r.source_name)
                    sources_detail.append(r)

        if run_active and norm_info.is_root:
            active_results, active_src_records = await self.active.discover_candidates(
                canonical, max_candidates=active_limit
            )
            for res in active_results:
                if res.domain != canonical:
                    subdomains_found.add(res.domain)
            for r in active_src_records:
                sources_list.add(r.source_name)
                sources_detail.append(r)

        # 5. Build Graph Relationships
        relationships: list[DomainRelationshipRecord] = []

        # Resolves to IP
        for ip in ips:
            relationships.append(
                DomainRelationshipRecord(
                    source_domain=canonical,
                    target=ip,
                    relationship_type="RESOLVES_TO",
                    target_type="IP",
                    confidence=1.0,
                    evidence=f"DNS A/AAAA record resolution",
                )
            )

        # Uses Nameserver
        for ns in nameservers:
            relationships.append(
                DomainRelationshipRecord(
                    source_domain=canonical,
                    target=ns,
                    relationship_type="USES_NAMESERVER",
                    target_type="NAMESERVER",
                    confidence=1.0,
                    evidence=f"DNS NS record delegation",
                )
            )

        # Uses MX
        for mx in mail_exchangers:
            relationships.append(
                DomainRelationshipRecord(
                    source_domain=canonical,
                    target=mx,
                    relationship_type="USES_MX",
                    target_type="MAIL_SERVER",
                    confidence=1.0,
                    evidence=f"DNS MX record",
                )
            )

        # CNAME Aliases
        for cname in cnames:
            relationships.append(
                DomainRelationshipRecord(
                    source_domain=canonical,
                    target=cname,
                    relationship_type="CNAME_TO",
                    target_type="DOMAIN",
                    confidence=1.0,
                    evidence=f"DNS CNAME alias",
                )
            )

        # Subdomain Hierarchy
        for sub in sorted(list(subdomains_found)):
            relationships.append(
                DomainRelationshipRecord(
                    source_domain=canonical,
                    target=sub,
                    relationship_type="PARENT_DOMAIN_OF",
                    target_type="DOMAIN",
                    confidence=0.95,
                    evidence="Subdomain hierarchy enumeration",
                )
            )

        return DomainIntelligenceSnapshot(
            domain=canonical,
            normalized_info=norm_info,
            validation=validation_res,
            wildcard=wc_result,
            classification=classification_res,
            registration=reg_info,
            dns_records=records,
            subdomains_discovered=sorted(list(subdomains_found)),
            relationships=relationships,
            sources=sorted(list(sources_list)),
            sources_detail=sources_detail,
            first_seen=now,
            last_seen=now,
            observation_count=1 + len(subdomains_found),
        )

    async def persist_snapshot(
        self,
        snapshot: DomainIntelligenceSnapshot,
        project_id: str,
        execution_id: str | None = None,
    ) -> None:
        """
        Persist domain intelligence snapshot into Stage 7 Unified Intelligence Pipeline.
        Creates Assets, UnifiedObservationRecords, UnifiedProvenanceRecords, and Graph Edges.
        """
        try:
            domain_name = snapshot.domain

            async with async_session_factory() as session:
                pipeline = UnifiedIngestionPipeline(session)

                # Ingest primary domain asset
                primary_req = IngestionRequest(
                    project_id=project_id,
                    source_tool_id="domain_intel_engine",
                    raw_value=domain_name,
                    asset_type=AssetType.DOMAIN if snapshot.normalized_info.is_root else AssetType.SUBDOMAIN,
                    observation_type=ObservationType.GENERIC_OBSERVATION,
                    observed_value=domain_name,
                    attributes={
                        "root_domain": snapshot.normalized_info.root_domain,
                        "subdomain": snapshot.normalized_info.subdomain,
                        "punycode": snapshot.normalized_info.punycode,
                        "primary_category": snapshot.classification.primary_category.value,
                        "tags": snapshot.classification.tags,
                        "has_wildcard": snapshot.wildcard.has_wildcard,
                    },
                    confidence=ConfidenceLevel.CONFIRMED,
                    confidence_score=1.0,
                    execution_id=execution_id,
                )
                await pipeline.ingest_single(primary_req)

                # Ingest DNS records observation
                if snapshot.dns_records:
                    dns_req = IngestionRequest(
                        project_id=project_id,
                        source_tool_id="domain_intel_engine",
                        raw_value=domain_name,
                        asset_type=AssetType.DOMAIN,
                        observation_type=ObservationType.DNS_A,
                        observed_value=str(snapshot.validation.ips),
                        attributes={"records": snapshot.dns_records},
                        confidence=ConfidenceLevel.CONFIRMED,
                        confidence_score=1.0,
                        execution_id=execution_id,
                    )
                    await pipeline.ingest_single(dns_req)

                # Ingest discovered subdomains
                for sub in snapshot.subdomains_discovered[:100]:
                    sub_req = IngestionRequest(
                        project_id=project_id,
                        source_tool_id="domain_intel_engine",
                        raw_value=sub,
                        asset_type=AssetType.SUBDOMAIN,
                        observation_type=ObservationType.GENERIC_OBSERVATION,
                        observed_value=sub,
                        confidence=ConfidenceLevel.HIGH,
                        confidence_score=0.9,
                        execution_id=execution_id,
                        related_to=[
                            {
                                "target_type": AssetType.DOMAIN,
                                "target_value": domain_name,
                                "relationship_type": RelationshipType.SUBDOMAIN_OF,
                            }
                        ],
                    )
                    await pipeline.ingest_single(sub_req)

                await session.commit()

        except Exception as exc:
            logger.warning(f"Error persisting domain intelligence snapshot: {exc}")


# Global singleton instance
domain_intel_service = DomainIntelligenceService()
