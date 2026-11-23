"""
ReconX Stage 13 — Bounded Bulk Resolution Engine.
Executes controlled parallel resolution across hostname lists, enforcing
concurrency limits, rate limiting, cancellation, progress streaming, and failure isolation.
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from typing import Any, Callable, Coroutine, Optional

from reconx.core.dns.models import (
    BulkResolutionConfig,
    BulkResolutionSummary,
    DNSResolutionStatus,
    IPResolutionState,
    ResolutionResult,
)

logger = logging.getLogger("reconx.core.dns.bulk")


class BulkResolutionEngine:
    """Manages parallel, rate-controlled bulk resolution jobs."""

    def __init__(self, coordinator: Any) -> None:
        self.coordinator = coordinator

    async def execute_bulk(
        self,
        config: BulkResolutionConfig,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
        cancel_event: Optional[asyncio.Event] = None,
    ) -> tuple[list[ResolutionResult], BulkResolutionSummary]:
        """
        Execute bounded bulk resolution across configured targets.
        """
        job_id = str(uuid.uuid4())[:8]
        start_time = time.perf_counter()

        targets = config.targets
        total_targets = len(targets)

        results: list[ResolutionResult] = []
        semaphore = asyncio.Semaphore(config.concurrency)
        rate_delay = 1.0 / max(1.0, config.rate_limit_qps)

        completed_count = 0
        successful_count = 0
        failed_count = 0
        dual_stack_count = 0
        ipv4_only_count = 0
        ipv6_only_count = 0
        no_records_count = 0
        nxdomain_count = 0
        wildcard_suppressed_count = 0

        async def _resolve_worker(target: str) -> Optional[ResolutionResult]:
            nonlocal completed_count, successful_count, failed_count
            nonlocal dual_stack_count, ipv4_only_count, ipv6_only_count
            nonlocal no_records_count, nxdomain_count, wildcard_suppressed_count

            if cancel_event and cancel_event.is_set():
                return None

            async with semaphore:
                try:
                    # Enforce rate limit delay
                    if rate_delay > 0:
                        await asyncio.sleep(rate_delay)

                    res = await self.coordinator.resolve_hostname(
                        hostname=target,
                        record_types=config.record_types,
                        resolvers=config.resolvers,
                        policy=config.policy,
                        timeout=config.timeout,
                        retries=config.retries,
                        follow_cnames=config.follow_cnames,
                        max_cname_depth=config.max_cname_depth,
                        check_wildcard=config.check_wildcards,
                        authorized_roots=config.authorized_roots,
                        project_id=config.project_id,
                        scan_id=config.scan_id,
                    )

                    completed_count += 1
                    if res.overall_status in (
                        DNSResolutionStatus.NOERROR_WITH_ANSWERS,
                        DNSResolutionStatus.NODATA,
                    ):
                        successful_count += 1
                    else:
                        failed_count += 1

                    if res.overall_status == DNSResolutionStatus.NXDOMAIN:
                        nxdomain_count += 1

                    if res.is_wildcard_suppressed:
                        wildcard_suppressed_count += 1

                    if res.ip_validation:
                        st = res.ip_validation.state
                        if st == IPResolutionState.DUAL_STACK:
                            dual_stack_count += 1
                        elif st in (IPResolutionState.IPV4_ONLY, IPResolutionState.IPV4_RESOLVED_IPV6_FAILED):
                            ipv4_only_count += 1
                        elif st in (IPResolutionState.IPV6_ONLY, IPResolutionState.IPV6_RESOLVED_IPV4_FAILED):
                            ipv6_only_count += 1
                        elif st == IPResolutionState.NEITHER_RESOLVED:
                            no_records_count += 1

                    if progress_callback:
                        progress_callback(completed_count, total_targets, target)

                    return res

                except Exception as e:
                    completed_count += 1
                    failed_count += 1
                    logger.error("Bulk worker error resolving %s: %s", target, e)
                    return None

        # Execute all tasks
        tasks = [_resolve_worker(t) for t in targets]
        raw_results = await asyncio.gather(*tasks, return_exceptions=False)

        for r in raw_results:
            if r is not None:
                results.append(r)

        elapsed = time.perf_counter() - start_time
        summary = BulkResolutionSummary(
            job_id=job_id,
            total_targets=total_targets,
            completed_targets=completed_count,
            successful_targets=successful_count,
            failed_targets=failed_count,
            dual_stack_count=dual_stack_count,
            ipv4_only_count=ipv4_only_count,
            ipv6_only_count=ipv6_only_count,
            no_records_count=no_records_count,
            nxdomain_count=nxdomain_count,
            wildcard_suppressed_count=wildcard_suppressed_count,
            duration_seconds=round(elapsed, 2),
            status="cancelled" if (cancel_event and cancel_event.is_set()) else "completed",
        )

        return results, summary
