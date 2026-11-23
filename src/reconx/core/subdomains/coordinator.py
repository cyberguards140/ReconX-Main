"""
ReconX Stage 10 — Central Subdomain Enumeration Coordinator.
Orchestrates multi-source passive harvesting, controlled active probing,
DNS validation, wildcard correlation, confidence scoring, and graph persistence.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
import time
from typing import Any, Sequence

from sqlalchemy import select

from reconx.core.database.models import Asset
from reconx.core.database.session import async_session_factory
from reconx.core.domain.models import WildcardDetectionResult, WildcardStatus
from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.domain.wildcard import wildcard_detector
from reconx.core.intelligence.enums import (
    AssetType,
    ConfidenceLevel,
    ObservationType,
    RelationshipType,
)
from reconx.core.intelligence.pipeline import IngestionRequest, UnifiedIngestionPipeline
from reconx.core.scope import is_restricted_target_address
from reconx.core.subdomains.aggregator import subdomain_aggregator
from reconx.core.subdomains.collectors.active_collector import ActiveWordlistCollector
from reconx.core.subdomains.collectors.base import BaseSubdomainCollector
from reconx.core.subdomains.collectors.ct import CertificateTransparencyCollector
from reconx.core.subdomains.collectors.historical_collector import (
    HistoricalAssetCollector,
)
from reconx.core.subdomains.collectors.passive_dns import PassiveDNSCollector
from reconx.core.subdomains.collectors.tool_collector import (
    UniversalToolSubdomainCollector,
)
from reconx.core.subdomains.confidence import confidence_scorer
from reconx.core.subdomains.dns_validator import subdomain_dns_validator
from reconx.core.subdomains.models import (
    DiscoveredSubdomainRecord,
    EnumerationPlan,
    EnumerationStatistics,
    RawSubdomainFinding,
    SubdomainEnumerationResult,
)
from reconx.core.subdomains.source_registry import subdomain_source_registry

logger = logging.getLogger("reconx.core.subdomains.coordinator")


class SubdomainEnumerationCoordinator:
    """Coordinates the entire multi-source subdomain discovery and intelligence lifecycle."""

    def __init__(self) -> None:
        self.registry = subdomain_source_registry
        self.aggregator = subdomain_aggregator
        self.dns_validator = subdomain_dns_validator
        self.confidence = confidence_scorer
        self._collector_instances: dict[str, BaseSubdomainCollector] = {
            "crtsh": CertificateTransparencyCollector(),
            "otx": PassiveDNSCollector("otx"),
            "hackertarget": PassiveDNSCollector("hackertarget"),
            "threatminer": PassiveDNSCollector("threatminer"),
            "historical_db": HistoricalAssetCollector(),
            "active_wordlist": ActiveWordlistCollector(),
            "subfinder": UniversalToolSubdomainCollector("subfinder"),
            "assetfinder": UniversalToolSubdomainCollector("assetfinder"),
            "waybackurls": UniversalToolSubdomainCollector("waybackurls"),
        }

    async def enumerate(self, plan: EnumerationPlan) -> SubdomainEnumerationResult:
        """Execute full end-to-end multi-source subdomain discovery based on EnumerationPlan."""
        start_time = time.perf_counter()
        started_at = datetime.now(timezone.utc)

        # 1. Target Normalization and Scope Verification
        norm_info = domain_normalizer.normalize(plan.target)
        root_domain = norm_info.root_domain or norm_info.normalized_domain
        plan.root_domain = root_domain

        if not norm_info.is_valid_syntax or not root_domain:
            raise ValueError(f"Invalid target domain: '{plan.target}'")

        if is_restricted_target_address(root_domain):
            raise ValueError(f"Target '{root_domain}' is within restricted address scope")

        # 2. Determine Sources to Execute
        selected_sources: list[str] = []
        if plan.enabled_sources:
            selected_sources = [s.lower().strip() for s in plan.enabled_sources]
        else:
            # Default sources: passive OSINT + local DB
            selected_sources = ["crtsh", "otx", "hackertarget", "historical_db"]
            if self.registry.is_available("subfinder"):
                selected_sources.append("subfinder")
            if plan.run_active:
                selected_sources.append("active_wordlist")

        # 3. Detect Wildcard DNS Behavior on Parent Zone
        wildcard_res: WildcardDetectionResult | None = None
        if plan.filter_wildcards:
            wildcard_res = await wildcard_detector.detect(root_domain)

        # 4. Dispatch Collectors Concurrently
        collector_tasks = []
        executed_source_meta: list[dict[str, Any]] = []

        for src_id in selected_sources:
            collector = self._collector_instances.get(src_id)
            if not collector:
                logger.debug(f"Source '{src_id}' has no registered collector implementation")
                continue

            collector_tasks.append(
                self._run_collector_safe(
                    collector,
                    plan.target,
                    root_domain,
                    plan=plan,
                )
            )

        collector_outcomes = await asyncio.gather(*collector_tasks, return_exceptions=True)

        all_raw_findings: list[RawSubdomainFinding] = []
        sources_successful = 0
        sources_failed = 0
        source_breakdown: dict[str, int] = {}

        for src_id, outcome in zip(selected_sources, collector_outcomes):
            if isinstance(outcome, list):
                sources_successful += 1
                all_raw_findings.extend(outcome)
                source_breakdown[src_id] = len(outcome)
                executed_source_meta.append(
                    {
                        "source_id": src_id,
                        "status": "SUCCESS",
                        "records_collected": len(outcome),
                    }
                )
            else:
                sources_failed += 1
                source_breakdown[src_id] = 0
                executed_source_meta.append(
                    {
                        "source_id": src_id,
                        "status": "FAILED",
                        "error": str(outcome),
                    }
                )

        # 5. Aggregate and Deduplicate Findings
        records_dict, invalid_count, out_of_scope_count = self.aggregator.aggregate(
            all_raw_findings, root_domain=root_domain
        )
        unique_records = list(records_dict.values())

        # 6. Historical Comparison
        historical_matches = 0
        newly_discovered = 0
        await self._correlate_history(unique_records, plan.project_id)

        for r in unique_records:
            if r.historical_match:
                historical_matches += 1
            else:
                newly_discovered += 1

        # 7. DNS Validation & Wildcard Association
        resolvable_count = 0
        unresolved_count = 0
        wildcard_count = 0

        if plan.validate_dns and unique_records:
            await self.dns_validator.validate_records(
                unique_records,
                wildcard_result=wildcard_res,
                nameservers=None,
            )

            for r in unique_records:
                if r.dns_validation_status == "RESOLVABLE":
                    resolvable_count += 1
                else:
                    unresolved_count += 1

                if r.is_wildcard_associated:
                    wildcard_count += 1

        # 8. Score Confidence
        self.confidence.score_records(unique_records)

        # 9. Filter Wildcard Records from Primary View if Requested
        visible_subdomains: list[DiscoveredSubdomainRecord] = []
        if plan.filter_wildcards and wildcard_res and wildcard_res.has_wildcard:
            for r in unique_records:
                # Retain non-wildcard hostnames in primary view
                if not r.is_wildcard_associated:
                    visible_subdomains.append(r)
        else:
            visible_subdomains = list(unique_records)

        # 10. Persist Results to Stage 7 Unified Pipeline if Requested
        if plan.persist_results:
            await self._persist_records(visible_subdomains, plan.project_id)

        # 11. Compile Telemetry & Statistics
        duration_ms = (time.perf_counter() - start_time) * 1000.0
        completed_at = datetime.now(timezone.utc)

        stats = EnumerationStatistics(
            target=plan.target,
            root_domain=root_domain,
            total_sources_selected=len(selected_sources),
            sources_successful=sources_successful,
            sources_failed=sources_failed,
            sources_unavailable=len(self.registry.list_sources()) - len(self.registry.get_available_sources()),
            raw_records_collected=len(all_raw_findings),
            unique_subdomains_count=len(unique_records),
            duplicate_records_count=max(0, len(all_raw_findings) - len(unique_records)),
            invalid_domains_filtered=invalid_count,
            out_of_scope_filtered=out_of_scope_count,
            wildcard_associated_count=wildcard_count,
            dns_resolvable_count=resolvable_count,
            dns_unresolved_count=unresolved_count,
            newly_discovered_count=newly_discovered,
            historical_matches_count=historical_matches,
            execution_duration_ms=round(duration_ms, 2),
            source_breakdown=source_breakdown,
            started_at=started_at,
            completed_at=completed_at,
        )

        return SubdomainEnumerationResult(
            target=plan.target,
            root_domain=root_domain,
            stats=stats,
            subdomains=sorted(visible_subdomains, key=lambda x: x.canonical_domain),
            wildcard_status=wildcard_res.model_dump() if wildcard_res else {},
            sources_executed=executed_source_meta,
        )

    async def _run_collector_safe(
        self,
        collector: BaseSubdomainCollector,
        target: str,
        root_domain: str,
        plan: EnumerationPlan,
    ) -> list[RawSubdomainFinding]:
        """Safely execute a single collector with bounded timeout."""
        try:
            return await collector.collect(
                target=target,
                root_domain=root_domain,
                timeout=min(plan.timeout_seconds, 30.0),
                wordlist_path=plan.active_wordlist,
                max_candidates=plan.active_limit,
                concurrency=plan.concurrency_limit,
                project_id=plan.project_id,
            )
        except Exception as exc:
            logger.warning(f"Collector '{collector.source_id}' failed: {exc}")
            raise exc

    async def _correlate_history(
        self,
        records: Sequence[DiscoveredSubdomainRecord],
        project_id: str,
    ) -> None:
        """Check discovered domains against existing assets in the local database."""
        if not records:
            return
        try:
            domains_set = {r.canonical_domain for r in records}
            async with async_session_factory() as session:
                stmt = select(Asset.value).where(
                    Asset.value.in_(domains_set),
                    Asset.project_id == project_id,
                )
                res = await session.execute(stmt)
                existing_values = set(res.scalars().all())

                for r in records:
                    if r.canonical_domain in existing_values:
                        r.historical_match = True
                        r.is_new_discovery = False
                    else:
                        r.historical_match = False
                        r.is_new_discovery = True

        except Exception as exc:
            logger.debug(f"History correlation error: {exc}")

    async def _persist_records(
        self,
        records: Sequence[DiscoveredSubdomainRecord],
        project_id: str,
    ) -> None:
        """Persist verified subdomain records through Stage 7 Ingestion Pipeline."""
        try:
            async with async_session_factory() as session:
                pipeline = UnifiedIngestionPipeline(session)
                for r in records[:200]:  # Cap batch persistence safely
                    req = IngestionRequest(
                        project_id=project_id,
                        source_tool_id="subdomain_enum_engine",
                        raw_value=r.canonical_domain,
                        asset_type=AssetType.SUBDOMAIN,
                        observation_type=ObservationType.GENERIC_OBSERVATION,
                        observed_value=r.canonical_domain,
                        attributes={
                            "subdomain_label": r.subdomain_label,
                            "root_domain": r.root_domain,
                            "sources": r.sources,
                            "ips": r.resolved_ips,
                            "cnames": r.resolved_cnames,
                            "dns_status": r.dns_validation_status,
                            "is_wildcard": r.is_wildcard_associated,
                            "confidence_score": r.confidence_score,
                            "confidence_level": r.confidence_level,
                        },
                        confidence=ConfidenceLevel.CONFIRMED if r.confidence_score >= 0.90 else ConfidenceLevel.HIGH,
                        confidence_score=r.confidence_score,
                        related_to=[
                            {
                                "target_type": AssetType.DOMAIN,
                                "target_value": r.root_domain,
                                "relationship_type": RelationshipType.SUBDOMAIN_OF,
                            }
                        ],
                    )
                    await pipeline.ingest_single(req)
                await session.commit()
        except Exception as exc:
            logger.warning(f"Error persisting subdomain enumeration records: {exc}")


# Global singleton instance
subdomain_coordinator = SubdomainEnumerationCoordinator()
