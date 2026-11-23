"""
ReconX Stage 14 — Master Network Intelligence Service.
Coordinates IP normalization, ASN intelligence, CIDR prefix evaluation, RDAP registration,
routing observations, provider attribution, geolocation, and Stage 7 pipeline graph persistence.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Sequence

from reconx.core.database.session import async_session_factory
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
from reconx.core.network.asn import asn_service
from reconx.core.network.cidr import cidr_service
from reconx.core.network.geo import geo_service
from reconx.core.network.history import network_history_manager
from reconx.core.network.models import (
    ASNInfo,
    CIDRInfo,
    IPNetworkDossier,
    NetworkProviderInfo,
    NetworkQueryConfig,
    NormalizedIPAddress,
    RDAPNetworkInfo,
    RoutingIntelligence,
)
from reconx.core.network.normalizer import ip_normalizer
from reconx.core.network.provider import provider_resolver
from reconx.core.network.rdap import rdap_client
from reconx.core.network.relationships import network_relationship_analyzer
from reconx.core.network.routing import routing_collector

logger = logging.getLogger("reconx.core.network.service")


class NetworkIntelligenceService:
    """Master orchestrator for IP, ASN, CIDR, and network ownership intelligence."""

    def __init__(self) -> None:
        self.normalizer = ip_normalizer
        self.asn_service = asn_service
        self.cidr_service = cidr_service
        self.rdap_client = rdap_client
        self.routing_collector = routing_collector
        self.provider_resolver = provider_resolver
        self.geo_service = geo_service
        self.relationship_analyzer = network_relationship_analyzer
        self.history_manager = network_history_manager

    async def inspect_ip(
        self,
        ip_str: str,
        config: NetworkQueryConfig | None = None,
        associated_domains: list[str] | None = None,
    ) -> IPNetworkDossier:
        """
        Execute comprehensive multi-vector intelligence collection for an IP address.
        """
        start_time = time.perf_counter()
        cfg = config or NetworkQueryConfig()

        # 1. Normalize IP address
        ip_info = self.normalizer.normalize(ip_str)
        if not ip_info.is_valid:
            duration = (time.perf_counter() - start_time) * 1000
            return IPNetworkDossier(
                ip_info=ip_info,
                confidence_score=0.0,
                confidence_reasons=[f"Invalid IP syntax: {ip_info.validation_error}"],
                duration_ms=round(duration, 2),
            )

        canonical_ip = ip_info.canonical_ip

        # 2. Concurrently query ASN, RDAP, and Geolocation
        asn_task = self.asn_service.lookup_ip_asn(canonical_ip)
        rdap_task = self.rdap_client.lookup_ip_rdap(canonical_ip) if cfg.enable_rdap else None
        geo_task = self.geo_service.get_geolocation(canonical_ip) if cfg.enable_geo else None

        tasks = [asn_task]
        if rdap_task:
            tasks.append(rdap_task)
        if geo_task:
            tasks.append(geo_task)

        completed = await asyncio.gather(*tasks, return_exceptions=True)

        asn_info: ASNInfo | None = completed[0] if isinstance(completed[0], ASNInfo) else None
        idx = 1
        rdap_info: RDAPNetworkInfo | None = None
        if rdap_task:
            if isinstance(completed[idx], RDAPNetworkInfo):
                rdap_info = completed[idx]
            idx += 1

        geo_info = None
        if geo_task:
            if idx < len(completed) and hasattr(completed[idx], "country_code"):
                geo_info = completed[idx]

        # 3. CIDR Prefix Intelligence
        cidr_str = None
        if asn_info and asn_info.announced_prefixes:
            cidr_str = asn_info.announced_prefixes[0]
        elif rdap_info and rdap_info.cidr_ranges:
            cidr_str = rdap_info.cidr_ranges[0]
        else:
            cidr_str = f"{canonical_ip}/32" if ip_info.version == 4 else f"{canonical_ip}/128"

        cidr_info = self.cidr_service.parse_cidr(cidr_str)

        # 4. Routing Intelligence
        routing_info: RoutingIntelligence | None = None
        if cfg.enable_routing:
            origin_asn = asn_info.asn if asn_info else None
            routing_info = await self.routing_collector.get_routing_intel(
                ip_or_prefix=cidr_str,
                origin_asn=origin_asn,
            )

        # 5. Network Organization & Provider Classification
        provider_info = self.provider_resolver.resolve_provider(
            asn_info=asn_info,
            rdap_info=rdap_info,
        )

        # 6. Topological Relationships
        relationships = self.relationship_analyzer.extract_relationships(
            ip_info=ip_info,
            asn_info=asn_info,
            cidr_info=cidr_info,
            rdap_info=rdap_info,
            associated_domains=associated_domains,
        )

        # 7. Historical Drift & Snapshots
        changes = self.history_manager.record_snapshot(
            ip=canonical_ip,
            asn_info=asn_info,
            cidr_info=cidr_info,
            rdap_info=rdap_info,
        )

        # 8. Confidence Scoring & Explanation
        score = 0.5
        reasons = [f"Valid {ip_info.version.name} address ({ip_info.classification.value})"]
        if asn_info:
            score += 0.25
            reasons.append(f"Origin ASN {asn_info.asn} verified via {asn_info.source}")
        if rdap_info:
            score += 0.15
            reasons.append(f"RIR registration handle {rdap_info.handle} authenticated")
        if provider_info and provider_info.cloud_platform:
            score += 0.10
            reasons.append(f"Cloud/CDN provider classified: {provider_info.cloud_platform}")

        final_score = min(1.0, round(score, 2))
        duration = (time.perf_counter() - start_time) * 1000

        dossier = IPNetworkDossier(
            ip_info=ip_info,
            asn_info=asn_info,
            cidr_info=cidr_info,
            rdap_info=rdap_info,
            routing_info=routing_info,
            provider_info=provider_info,
            geo_info=geo_info,
            associated_domains=associated_domains or [],
            confidence_score=final_score,
            confidence_reasons=reasons,
            relationships=relationships,
            changes=changes,
            duration_ms=round(duration, 2),
        )

        # 9. Ingest into Stage 7 pipeline if project_id is provided
        if cfg.project_id:
            asyncio.create_task(self._persist_network_dossier(dossier, cfg.project_id, cfg.scan_id))

        return dossier

    async def bulk_inspect_ips(
        self,
        ips: Sequence[str],
        config: NetworkQueryConfig | None = None,
        concurrency: int = 20,
    ) -> list[IPNetworkDossier]:
        """Inspect a list of IP addresses concurrently with bounded worker pool."""
        sem = asyncio.Semaphore(concurrency)
        cfg = config or NetworkQueryConfig()

        async def _worker(ip: str) -> IPNetworkDossier:
            async with sem:
                return await self.inspect_ip(ip, config=cfg)

        tasks = [_worker(ip) for ip in ips]
        return await asyncio.gather(*tasks)

    async def inspect_asn(self, asn: int) -> Optional[ASNInfo]:
        """Retrieve autonomous system details by ASN."""
        return await self.asn_service.lookup_asn_details(asn)

    def inspect_cidr(self, cidr_str: str) -> Optional[CIDRInfo]:
        """Normalize and analyze a CIDR prefix block."""
        return self.cidr_service.parse_cidr(cidr_str)

    async def lookup_rdap(self, ip_str: str) -> Optional[RDAPNetworkInfo]:
        """Query RDAP registration metadata for an IP."""
        return await self.rdap_client.lookup_ip_rdap(ip_str)

    async def _persist_network_dossier(
        self,
        dossier: IPNetworkDossier,
        project_id: str,
        scan_id: str | None,
    ) -> None:
        """Ingest IP, ASN, CIDR, and relationships into Stage 7 UnifiedIngestionPipeline."""
        try:
            async with async_session_factory() as session:
                pipeline = UnifiedIngestionPipeline(session)
                req = IngestionRequest(
                    project_id=project_id,
                    scan_id=scan_id,
                    source_tool="network_intelligence_service",
                )

                ip_info = dossier.ip_info
                asset_type = AssetType.IPV4 if ip_info.version == 4 else AssetType.IPV6

                # 1. IP Asset
                ip_item = req.add_asset(
                    asset_type=asset_type,
                    canonical_name=ip_info.canonical_ip,
                    attributes={
                        "classification": ip_info.classification.value,
                        "is_public": ip_info.is_public,
                        "is_private": ip_info.is_private,
                        "compressed": ip_info.compressed,
                    },
                    confidence=dossier.confidence_score,
                )

                # 2. ASN Asset
                if dossier.asn_info:
                    asn_label = f"AS{dossier.asn_info.asn}"
                    asn_item = req.add_asset(
                        asset_type=AssetType.ASN,
                        canonical_name=asn_label,
                        attributes={
                            "as_number": dossier.asn_info.asn,
                            "as_name": dossier.asn_info.as_name,
                            "org_name": dossier.asn_info.org_name,
                            "registry": dossier.asn_info.registry,
                        },
                        confidence=1.0,
                    )
                    req.add_relationship(
                        source_key=ip_item.temporary_key,
                        target_key=asn_item.temporary_key,
                        rel_type=RelationshipType.PART_OF_ASN,
                    )

                # 3. CIDR Asset
                if dossier.cidr_info:
                    cidr_item = req.add_asset(
                        asset_type=AssetType.CIDR,
                        canonical_name=dossier.cidr_info.cidr,
                        attributes={
                            "prefix_length": dossier.cidr_info.prefix_length,
                            "total_addresses": dossier.cidr_info.total_addresses,
                        },
                        confidence=1.0,
                    )
                    req.add_relationship(
                        source_key=ip_item.temporary_key,
                        target_key=cidr_item.temporary_key,
                        rel_type=RelationshipType.PART_OF_CIDR,
                    )

                await pipeline.ingest(req)
                await session.commit()
        except Exception as e:
            logger.error("Failed to ingest network dossier into pipeline: %s", e)


network_service = NetworkIntelligenceService()
