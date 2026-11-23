"""
ReconX Stage 13 — DNS Resolution & Validation Coordinator.
The authoritative shared engine for hostname verification, independent IPv4/IPv6
validation, response status classification, resolver selection policies,
wildcard suppression, confidence scoring, and multi-resolver comparison.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Sequence

from reconx.core.database.session import async_session_factory
from reconx.core.dns.bulk import BulkResolutionEngine
from reconx.core.dns.classifier import dns_classifier
from reconx.core.dns.cname import cname_analyzer
from reconx.core.dns.comparison import comparison_engine
from reconx.core.dns.confidence import confidence_calculator
from reconx.core.dns.history import dns_history_manager
from reconx.core.dns.hostname import hostname_normalizer
from reconx.core.dns.ip_validator import ip_validator
from reconx.core.dns.models import (
    BulkResolutionConfig,
    BulkResolutionSummary,
    CNAMEChain,
    DNSDiffResult,
    DNSRecordType,
    DNSResolutionStatus,
    DNSResponseCode,
    IPResolutionState,
    IPValidationResult,
    NormalizedDNSRecord,
    ResolutionConfidence,
    ResolutionMode,
    ResolutionResult,
    ResolverComparison,
    ResolverSelectionPolicy,
    ValidatedDNSResponse,
)
from reconx.core.dns.resolver_pool import resolver_selection_manager
from reconx.core.dns.service import dns_service
from reconx.core.domain.wildcard import WildcardDetector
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

logger = logging.getLogger("reconx.core.dns.coordinator")


class DNSResolutionCoordinator:
    """Centralized coordinator for all DNS resolution, validation, and verification workflows."""

    def __init__(self) -> None:
        self.hostname_normalizer = hostname_normalizer
        self.ip_validator = ip_validator
        self.classifier = dns_classifier
        self.pool_manager = resolver_selection_manager
        self.comparison_engine = comparison_engine
        self.confidence_calculator = confidence_calculator
        self.history_manager = dns_history_manager
        self.cname_analyzer = cname_analyzer
        self.dns_service = dns_service
        self.wildcard_detector = WildcardDetector(num_probes=3)
        self.bulk_engine = BulkResolutionEngine(self)

    async def resolve_hostname(
        self,
        hostname: str,
        record_types: Sequence[DNSRecordType] | None = None,
        resolvers: list[str] | None = None,
        policy: ResolverSelectionPolicy = ResolverSelectionPolicy.SYSTEM_DEFAULT,
        timeout: float = 3.0,
        retries: int = 2,
        follow_cnames: bool = True,
        max_cname_depth: int = 10,
        check_wildcard: bool = True,
        authorized_roots: list[str] | None = None,
        project_id: str | None = None,
        scan_id: str | None = None,
    ) -> ResolutionResult:
        """
        Execute comprehensive validation and resolution for a single target hostname.
        """
        start_time = time.perf_counter()

        # 1. Normalize Hostname & Scope Check
        norm_info = self.hostname_normalizer.normalize(hostname, authorized_roots=authorized_roots)
        if not norm_info.is_valid_syntax:
            return ResolutionResult(
                target=hostname,
                hostname_info=norm_info,
                overall_status=DNSResolutionStatus.MALFORMED_RESPONSE,
                confidence=ResolutionConfidence(score=0.0, reasons=[f"Invalid syntax: {norm_info.validation_error}"]),
            )

        if not norm_info.in_scope:
            return ResolutionResult(
                target=hostname,
                hostname_info=norm_info,
                overall_status=DNSResolutionStatus.SCOPE_VIOLATION,
                confidence=ResolutionConfidence(score=0.0, reasons=["Hostname rejected: outside authorized scope"]),
            )

        target = norm_info.punycode

        # Safety Check: Disallow restricted metadata/loopback addresses
        if is_restricted_target_address(target):
            return ResolutionResult(
                target=hostname,
                hostname_info=norm_info,
                overall_status=DNSResolutionStatus.SCOPE_VIOLATION,
                confidence=ResolutionConfidence(score=0.0, reasons=["Target address in restricted/loopback range"]),
            )

        # 2. Select Resolver(s) based on Policy
        selected_resolvers = self.pool_manager.select_resolvers(
            policy=policy,
            user_specified=resolvers,
            max_count=1,
        )
        active_resolver = selected_resolvers[0] if selected_resolvers else "system"

        # 3. Determine record types to query
        types_to_query = list(record_types) if record_types else [
            DNSRecordType.A,
            DNSRecordType.AAAA,
            DNSRecordType.CNAME,
            DNSRecordType.MX,
            DNSRecordType.NS,
            DNSRecordType.TXT,
        ]

        responses: dict[str, ValidatedDNSResponse] = {}
        all_records: list[NormalizedDNSRecord] = []

        # 4. Execute Queries per Record Type
        for rtype in types_to_query:
            query_start = time.perf_counter()
            try:
                recs = await self.dns_service.query_records(
                    domain=target,
                    record_types=[rtype],
                )
                query_duration = (time.perf_counter() - query_start) * 1000

                status = self.classifier.classify(
                    rcode=DNSResponseCode.NOERROR,
                    answer_count=len(recs),
                )
                answers = [r.record_value for r in recs]
                from_cache = any(r.source == "cache" for r in recs)
                is_auth = any(r.is_authoritative for r in recs)

                responses[rtype.value] = ValidatedDNSResponse(
                    hostname=target,
                    record_type=rtype,
                    records=recs,
                    status=status,
                    rcode=DNSResponseCode.NOERROR,
                    resolver=active_resolver,
                    duration_ms=round(query_duration, 2),
                    from_cache=from_cache,
                    is_authoritative=is_auth,
                    answers=answers,
                )
                all_records.extend(recs)

                self.pool_manager.record_query_outcome(
                    resolver=active_resolver,
                    latency_ms=query_duration,
                    success=True,
                )

            except Exception as e:
                query_duration = (time.perf_counter() - query_start) * 1000
                status = self.classifier.classify_exception(e)
                responses[rtype.value] = ValidatedDNSResponse(
                    hostname=target,
                    record_type=rtype,
                    records=[],
                    status=status,
                    rcode=DNSResponseCode.ERROR,
                    resolver=active_resolver,
                    duration_ms=round(query_duration, 2),
                    answers=[],
                )
                self.pool_manager.record_query_outcome(
                    resolver=active_resolver,
                    latency_ms=query_duration,
                    success=False,
                    is_timeout=(status == DNSResolutionStatus.TIMEOUT),
                )

        # 5. Independent IPv4 & IPv6 Evaluation
        ipv4_recs = responses.get(DNSRecordType.A.value, ValidatedDNSResponse(hostname=target, record_type=DNSRecordType.A)).records
        ipv6_recs = responses.get(DNSRecordType.AAAA.value, ValidatedDNSResponse(hostname=target, record_type=DNSRecordType.AAAA)).records
        v4_status = responses.get(DNSRecordType.A.value, ValidatedDNSResponse(hostname=target, record_type=DNSRecordType.A)).status
        v6_status = responses.get(DNSRecordType.AAAA.value, ValidatedDNSResponse(hostname=target, record_type=DNSRecordType.AAAA)).status

        ip_eval = self.ip_validator.validate(
            hostname=target,
            ipv4_records=ipv4_recs,
            ipv6_records=ipv6_recs,
            ipv4_status=v4_status,
            ipv6_status=v6_status,
        )

        # 6. CNAME Chain Resolution
        cname_chain_result: CNAMEChain | None = None
        if follow_cnames and DNSRecordType.CNAME in types_to_query:
            cname_chain_result = await self.cname_analyzer.trace_cname_chain(
                hostname=target,
                max_depth=max_cname_depth,
            )

        # 7. Wildcard DNS Validation & False Positive Suppression
        is_wildcard = False
        is_wildcard_suppressed = False
        if check_wildcard and norm_info.root_domain:
            try:
                wc_result = await self.wildcard_detector.detect(norm_info.root_domain)
                if wc_result.has_wildcard:
                    # Check if target's resolved IPs intersect with wildcard probe IPs
                    probe_ips = set(wc_result.resolved_ips)
                    resolved_target_ips = set(ip_eval.ipv4_addresses + ip_eval.ipv6_addresses)
                    if probe_ips and resolved_target_ips and resolved_target_ips.issubset(probe_ips):
                        is_wildcard = True
                        is_wildcard_suppressed = True
            except Exception as e:
                logger.debug("Wildcard check failed for %s: %s", target, e)

        # 8. Overall Status Derivation
        has_any_answers = len(all_records) > 0
        overall_status = DNSResolutionStatus.NOERROR_WITH_ANSWERS if has_any_answers else DNSResolutionStatus.NODATA
        if is_wildcard_suppressed:
            overall_status = DNSResolutionStatus.WILDCARD_SUPPRESSED

        # 9. Confidence Calculation
        confidence = self.confidence_calculator.calculate(
            has_answers=has_any_answers,
            multi_resolver_agreement=False,
            is_authoritative=any(r.is_authoritative for r in all_records),
            is_wildcard=is_wildcard,
            has_historical_continuity=False,
            is_cached=any(r.source == "cache" for r in all_records),
        )

        total_duration = (time.perf_counter() - start_time) * 1000

        result = ResolutionResult(
            target=hostname,
            hostname_info=norm_info,
            responses=responses,
            ip_validation=ip_eval,
            cname_chain=cname_chain_result,
            is_wildcard=is_wildcard,
            is_wildcard_suppressed=is_wildcard_suppressed,
            confidence=confidence,
            overall_status=overall_status,
            resolvers_used=[active_resolver],
            duration_ms=round(total_duration, 2),
        )

        # 10. Record snapshot for change detection
        self.history_manager.record_snapshot(target, all_records, scan_id=scan_id)

        # 11. Pipeline Ingestion (Stage 7)
        if project_id and has_any_answers:
            asyncio.create_task(self._persist_resolution_to_pipeline(result, project_id, scan_id))

        return result

    async def compare_resolvers_for_target(
        self,
        hostname: str,
        record_type: DNSRecordType = DNSRecordType.A,
        resolvers: list[str] | None = None,
    ) -> ResolverComparison:
        """
        Query multiple resolvers for an identical hostname and record type,
        comparing answer sets and classifying discrepancies.
        """
        res_list = resolvers or ["1.1.1.1", "8.8.8.8", "9.9.9.9", "208.67.222.222"]
        results: dict[str, list[NormalizedDNSRecord]] = {}
        errors: dict[str, str] = {}

        async def _query_res(res_ip: str) -> None:
            try:
                import dns.asyncresolver
                res = dns.asyncresolver.Resolver()
                res.nameservers = [res_ip]
                res.timeout = 2.5
                res.lifetime = 2.5
                ans = await res.resolve(hostname, record_type.value)
                recs: list[NormalizedDNSRecord] = []
                for rdata in ans:
                    rec = self.dns_service.parser.parse_rdata(
                        domain=hostname,
                        record_type=record_type,
                        rdata_obj=rdata,
                        ttl=ans.ttl,
                        resolver=res_ip,
                    )
                    recs.append(rec)
                results[res_ip] = recs
            except Exception as e:
                errors[res_ip] = str(e)
                results[res_ip] = []

        await asyncio.gather(*[_query_res(r) for r in res_list])
        return self.comparison_engine.compare_answers(
            target=hostname,
            record_type=record_type,
            resolver_results=results,
            resolver_errors=errors,
        )

    async def bulk_resolve(
        self,
        config: BulkResolutionConfig,
        progress_callback: Any = None,
        cancel_event: asyncio.Event | None = None,
    ) -> tuple[list[ResolutionResult], BulkResolutionSummary]:
        """Execute bounded bulk resolution using BulkResolutionEngine."""
        return await self.bulk_engine.execute_bulk(
            config=config,
            progress_callback=progress_callback,
            cancel_event=cancel_event,
        )

    async def detect_changes_for_target(
        self,
        hostname: str,
        current_records: list[NormalizedDNSRecord],
    ) -> DNSDiffResult:
        """Evaluate historical differences between current resolution and past observations."""
        return self.history_manager.detect_changes(hostname, current_records)

    async def _persist_resolution_to_pipeline(
        self,
        result: ResolutionResult,
        project_id: str,
        scan_id: str | None,
    ) -> None:
        """Ingest discovered hostnames, IPs, and topological edges into Stage 7 pipeline."""
        try:
            async with async_session_factory() as session:
                pipeline = UnifiedIngestionPipeline(session)
                req = IngestionRequest(
                    project_id=project_id,
                    scan_id=scan_id,
                    source_tool="dns_resolution_coordinator",
                )

                norm = result.hostname_info
                asset_type = AssetType.SUBDOMAIN if norm.subdomain else AssetType.DOMAIN

                # 1. Hostname Asset
                h_item = req.add_asset(
                    asset_type=asset_type,
                    canonical_name=norm.punycode,
                    attributes={
                        "root_domain": norm.root_domain,
                        "subdomain": norm.subdomain,
                        "unicode": norm.unicode,
                        "overall_status": result.overall_status.value,
                        "confidence_score": result.confidence.score,
                    },
                    confidence=result.confidence.score,
                )

                # 2. IP Assets
                if result.ip_validation:
                    for ip in result.ip_validation.ipv4_addresses:
                        ip_item = req.add_asset(
                            asset_type=AssetType.IP_ADDRESS,
                            canonical_name=ip,
                            attributes={"ip_version": 4},
                            confidence=1.0,
                        )
                        req.add_relationship(
                            source_key=h_item.temporary_key,
                            target_key=ip_item.temporary_key,
                            rel_type=RelationshipType.RESOLVES_TO,
                        )

                    for ip in result.ip_validation.ipv6_addresses:
                        ip_item = req.add_asset(
                            asset_type=AssetType.IP_ADDRESS,
                            canonical_name=ip,
                            attributes={"ip_version": 6},
                            confidence=1.0,
                        )
                        req.add_relationship(
                            source_key=h_item.temporary_key,
                            target_key=ip_item.temporary_key,
                            rel_type=RelationshipType.RESOLVES_TO,
                        )

                # 3. CNAME Target Asset
                if result.cname_chain and result.cname_chain.final_target:
                    target_host = result.cname_chain.final_target
                    c_item = req.add_asset(
                        asset_type=AssetType.SUBDOMAIN,
                        canonical_name=target_host,
                        attributes={"is_cname_target": True},
                        confidence=1.0,
                    )
                    req.add_relationship(
                        source_key=h_item.temporary_key,
                        target_key=c_item.temporary_key,
                        rel_type=RelationshipType.REDIRECTS_TO,
                    )

                await pipeline.ingest(req)
                await session.commit()
        except Exception as e:
            logger.error("Failed to ingest DNS resolution into pipeline: %s", e)


dns_coordinator = DNSResolutionCoordinator()
