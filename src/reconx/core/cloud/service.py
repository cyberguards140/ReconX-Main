"""
ReconX Stage 15 — Master Cloud Intelligence Service.
Coordinates cloud provider identification, official dataset management, DNS pattern matching,
multi-role infrastructure classification, temporal drift tracking, and Stage 7 pipeline graph persistence.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
import time
from typing import Any, Optional, Sequence

from reconx.core.cloud.catalogue import cloud_catalogue
from reconx.core.cloud.classifier import cloud_classifier
from reconx.core.cloud.datasets import cloud_dataset_manager
from reconx.core.cloud.history import cloud_history_manager
from reconx.core.cloud.models import (
    CloudAssetClassification,
    CloudDatasetMetadata,
    CloudProviderCategory,
    CloudProviderDefinition,
    CloudQueryConfig,
)
from reconx.core.cloud.relationships import cloud_relationship_builder
from reconx.core.database.session import async_session_factory
from reconx.core.intelligence.enums import (
    AssetType,
    ObservationType,
    RelationshipType,
)
from reconx.core.intelligence.pipeline import (
    IngestionRequest,
    UnifiedIngestionPipeline,
)

logger = logging.getLogger("reconx.core.cloud.service")


class CloudIntelligenceService:
    """Master orchestrator for cloud asset, hosting provider, and CDN discovery."""

    def __init__(self) -> None:
        self.catalogue = cloud_catalogue
        self.dataset_manager = cloud_dataset_manager
        self.classifier = cloud_classifier
        self.relationship_builder = cloud_relationship_builder
        self.history_manager = cloud_history_manager

    async def classify_target(
        self,
        target: str,
        config: CloudQueryConfig | None = None,
        ips: list[str] | None = None,
        cnames: list[str] | None = None,
        ns_records: list[str] | None = None,
        asns: list[int] | None = None,
        http_headers: dict[str, str] | None = None,
    ) -> CloudAssetClassification:
        """
        Execute comprehensive cloud and hosting classification for a domain or IP target.
        """
        start_time = time.perf_counter()
        cfg = config or CloudQueryConfig()
        clean_target = (target or "").strip().lower()

        # If IPs or ASNs not supplied, attempt non-blocking resolution via existing network/DNS engines
        effective_ips = list(ips or [])
        effective_cnames = list(cnames or [])
        effective_asns = list(asns or [])

        # Auto-resolve if empty and target appears to be a domain
        if not effective_ips and "." in clean_target:
            import ipaddress
            try:
                ipaddress.ip_address(clean_target)
                effective_ips.append(clean_target)
            except ValueError:
                # Perform quick DNS resolution using socket/dnspython if available
                try:
                    import dns.asyncresolver
                    resolver = dns.asyncresolver.Resolver()
                    resolver.timeout = 2.0
                    resolver.lifetime = 2.0
                    answers = await resolver.resolve(clean_target, "A")
                    for rdata in answers:
                        effective_ips.append(str(rdata))
                except Exception:
                    pass

        # Perform Classification
        classification = self.classifier.classify(
            target=clean_target,
            ips=effective_ips,
            cnames=effective_cnames,
            ns_records=ns_records,
            asns=effective_asns,
            http_headers=http_headers,
        )

        # Record Historical Drift Snapshot
        drift_records = self.history_manager.record_snapshot(classification)

        # Extract Graph Relationships
        relationships = self.relationship_builder.extract_relationships(classification)

        duration = (time.perf_counter() - start_time) * 1000
        classification.duration_ms = round(duration, 2)

        # Ingest into Stage 7 Unified Ingestion Pipeline if project_id is specified
        if cfg.project_id:
            asyncio.create_task(self._persist_classification(classification, relationships, cfg.project_id, cfg.scan_id))

        return classification

    async def bulk_classify_targets(
        self,
        targets: Sequence[str],
        config: CloudQueryConfig | None = None,
        concurrency: int = 20,
    ) -> list[CloudAssetClassification]:
        """Classify a list of target domains or IPs concurrently with bounded concurrency."""
        sem = asyncio.Semaphore(concurrency)
        cfg = config or CloudQueryConfig()

        async def _worker(t: str) -> CloudAssetClassification:
            async with sem:
                return await self.classify_target(t, config=cfg)

        tasks = [_worker(t) for t in targets]
        return await asyncio.gather(*tasks)

    def list_providers(self, category: Optional[CloudProviderCategory] = None) -> list[CloudProviderDefinition]:
        """List recognized cloud, hosting, CDN, and application platform providers."""
        return self.catalogue.list_providers(category=category)

    def get_provider(self, provider_id: str) -> Optional[CloudProviderDefinition]:
        """Retrieve provider metadata by canonical provider ID."""
        return self.catalogue.get_provider(provider_id)

    def list_datasets(self) -> list[CloudDatasetMetadata]:
        """List active cloud provider IP datasets."""
        return self.dataset_manager.list_datasets()

    def get_dataset_status(self, provider_id: str) -> Optional[CloudDatasetMetadata]:
        """Retrieve dataset status for a provider."""
        return self.dataset_manager.get_dataset_metadata(provider_id)

    async def update_dataset(self, provider_id: str, custom_url: Optional[str] = None) -> CloudDatasetMetadata:
        """Fetch, validate, and update IP ranges for a cloud provider."""
        return await self.dataset_manager.update_dataset(provider_id, custom_url)

    def compare_datasets(self, provider_id: str) -> dict[str, Any]:
        """Compare current dataset version against previous version."""
        return self.dataset_manager.compare_datasets(provider_id)

    def rollback_dataset(self, provider_id: str) -> bool:
        """Rollback provider IP ranges to previous version."""
        return self.dataset_manager.rollback_dataset(provider_id)

    def get_target_history(self, target: str) -> list[dict[str, Any]]:
        """Retrieve infrastructure history timeline for an investigated target."""
        return self.history_manager.get_history(target)

    async def _persist_classification(
        self,
        classification: CloudAssetClassification,
        relationships: list[dict[str, Any]],
        project_id: str,
        scan_id: str | None,
    ) -> None:
        """Ingest cloud assets, providers, and relationships into Stage 7 pipeline."""
        try:
            async with async_session_factory() as session:
                pipeline = UnifiedIngestionPipeline(session)
                req = IngestionRequest(
                    project_id=project_id,
                    scan_id=scan_id,
                    source_tool="cloud_intelligence_service",
                )

                target_type = AssetType.DOMAIN if classification.target_type == "domain" else AssetType.IPV4

                # 1. Target Asset
                target_item = req.add_asset(
                    asset_type=target_type,
                    canonical_name=classification.target,
                    attributes={
                        "primary_cloud_provider": classification.primary_provider,
                        "provider_category": classification.provider_category.value,
                        "confidence_band": classification.confidence_band.value,
                        "confidence_score": classification.confidence_score,
                    },
                    confidence=classification.confidence_score,
                )

                # 2. Cloud Resource / Provider Asset
                if classification.primary_provider:
                    prov_item = req.add_asset(
                        asset_type=AssetType.CLOUD_RESOURCE,
                        canonical_name=classification.provider_name,
                        attributes={
                            "provider_id": classification.primary_provider,
                            "category": classification.provider_category.value,
                            "services": [s.value for s in classification.service_categories],
                        },
                        confidence=1.0,
                    )
                    req.add_relationship(
                        source_key=prov_item.temporary_key,
                        target_key=target_item.temporary_key,
                        rel_type=RelationshipType.HOSTS,
                    )

                # 3. Cloud Observation
                req.add_observation(
                    asset_key=target_item.temporary_key,
                    obs_type=ObservationType.CLOUD_PROVIDER,
                    data={
                        "primary_provider": classification.primary_provider,
                        "confidence_explanation": classification.confidence_explanation,
                        "evidence_count": len(classification.supporting_evidence),
                    },
                    confidence=classification.confidence_score,
                )

                await pipeline.ingest(req)
                await session.commit()
        except Exception as e:
            logger.error("Failed to persist cloud classification to Stage 7 pipeline: %s", e)


cloud_service = CloudIntelligenceService()
