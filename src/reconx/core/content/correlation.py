"""ReconX Stage 28 — Cross-Stage Content Correlation Engine.

Performs longitudinal differential analysis between discovered content,
Stage 25 live crawls, Stage 26 client-side JS endpoints, and Stage 27 archive URLs.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional, Set
from urllib.parse import urlsplit

from reconx.core.archive.service import archive_service
from reconx.core.content.models import (
    ContentComparisonReport,
    ContentComparisonResult,
    ContentComparisonStatus,
    ContentObservation,
)
from reconx.core.crawler.service import crawl_service
from reconx.core.js.service import js_intelligence_service

logger = logging.getLogger("reconx.core.content.correlation")


class ContentCorrelationEngine:
    """Correlates content discovery observations with crawl, JS, and archive intelligence."""

    @classmethod
    def compare_observations(
        cls,
        session_id: str,
        target: str,
        observations: List[ContentObservation],
        crawl_session_id: Optional[str] = None,
        archive_session_id: Optional[str] = None,
    ) -> ContentComparisonReport:
        """Execute cross-stage comparative correlation."""
        # 1. Gather crawl URLs from Stage 25
        crawl_paths: Dict[str, int] = {}
        if crawl_session_id:
            crawl_session = crawl_service._sessions.get(crawl_session_id)
            if crawl_session:
                crawl_records = crawl_service._results.get(crawl_session_id, [])
                for rec in crawl_records:
                    p = urlsplit(rec.normalized_url).path or "/"
                    crawl_paths[p] = rec.status_code

        # 2. Gather Archive URLs from Stage 27
        archive_paths: Dict[str, int] = {}
        if archive_session_id:
            archive_summaries = archive_service._summaries.get(archive_session_id, [])
            for sum_rec in archive_summaries:
                p = sum_rec.path or "/"
                last_status = sum_rec.status_sequence[-1] if sum_rec.status_sequence else 200
                archive_paths[p] = last_status

        comparisons: List[ContentComparisonResult] = []
        delta_counts: Dict[str, int] = {}

        def record_result(res: ContentComparisonResult):
            comparisons.append(res)
            st = res.comparison_status.value
            delta_counts[st] = delta_counts.get(st, 0) + 1

        discovered_paths: Set[str] = set()

        for obs in observations:
            p = obs.path
            discovered_paths.add(p)
            c_status = obs.status_code
            crawl_st = crawl_paths.get(p)
            arch_st = archive_paths.get(p)

            if crawl_st is None and arch_st is None:
                record_result(
                    ContentComparisonResult(
                        path=p,
                        canonical_url=obs.normalized_url,
                        comparison_status=ContentComparisonStatus.NEWLY_OBSERVED,
                        current_discovery_status=c_status,
                        explanation="Unlinked path discovered via wordlist/content enumeration; absent from crawls and archives.",
                    )
                )
            elif arch_st is not None and arch_st != c_status:
                record_result(
                    ContentComparisonResult(
                        path=p,
                        canonical_url=obs.normalized_url,
                        comparison_status=ContentComparisonStatus.STATUS_CHANGED,
                        historical_status=arch_st,
                        live_crawl_status=crawl_st,
                        current_discovery_status=c_status,
                        explanation=f"HTTP status drifted from historical {arch_st} to current {c_status}.",
                    )
                )
            else:
                record_result(
                    ContentComparisonResult(
                        path=p,
                        canonical_url=obs.normalized_url,
                        comparison_status=ContentComparisonStatus.PREVIOUSLY_OBSERVED,
                        historical_status=arch_st,
                        live_crawl_status=crawl_st,
                        current_discovery_status=c_status,
                        explanation="Path verified active in current discovery, matching existing crawl or archive intelligence.",
                    )
                )

        # Check for historical paths that were NOT discovered or returned 404
        for ap, a_status in archive_paths.items():
            if ap not in discovered_paths:
                record_result(
                    ContentComparisonResult(
                        path=ap,
                        canonical_url=f"https://{target}{ap}",
                        comparison_status=ContentComparisonStatus.HISTORICAL_ONLY,
                        historical_status=a_status,
                        current_discovery_status=404,
                        explanation="Historical archive path was not observed or confirmed accessible during content discovery.",
                    )
                )

        return ContentComparisonReport(
            session_id=session_id,
            target=target,
            total_historical_urls=len(archive_paths),
            total_live_crawl_urls=len(crawl_paths),
            total_content_discovered=len(observations),
            delta_breakdown=delta_counts,
            comparisons=comparisons,
        )
