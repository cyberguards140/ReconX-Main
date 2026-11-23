"""ReconX Stage 27 — Historical vs Live Reconnaissance Comparison Engine.

Performs rigorous differential analysis comparing historical web archive records
against active crawler observations (Stage 25) and client-side endpoints (Stage 26),
identifying temporal drift, changed statuses, and historical-only resources.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional, Set

from reconx.core.archive.models import (
    HistoricalComparisonResult,
    HistoricalUrlSummary,
    TemporalComparisonReport,
    TemporalComparisonStatus,
)

logger = logging.getLogger("reconx.core.archive.comparison")


class HistoricalComparisonEngine:
    """Compares historical archive discoveries against active live observations."""

    @classmethod
    def compare_observations(
        cls,
        session_id: str,
        target: str,
        historical_summaries: List[HistoricalUrlSummary],
        current_live_urls: List[Dict[str, Any]],  # e.g., [{"url": "...", "status": 200, "mime": "..."}]
    ) -> TemporalComparisonReport:
        """Execute differential comparison between historical summaries and current URLs.
        
        Args:
            session_id: Target session ID.
            target: Target domain or root URL.
            historical_summaries: Aggregated historical URL summaries.
            current_live_urls: Active URLs discovered by Stage 25 crawler / Stage 26 JS.
            
        Returns:
            TemporalComparisonReport containing itemized comparisons.
        """
        comparisons: List[HistoricalComparisonResult] = []

        # Index live observations by normalized URL
        live_index: Dict[str, Dict[str, Any]] = {}
        for item in current_live_urls:
            url_norm = item.get("normalized_url") or item.get("url")
            if url_norm:
                live_index[url_norm.strip()] = item

        hist_seen: Set[str] = set()
        hist_only_cnt = 0
        live_only_cnt = 0
        both_cnt = 0
        drift_cnt = 0

        # 1. Compare Historical Records against Live
        for h in historical_summaries:
            norm_u = h.normalized_url.strip()
            hist_seen.add(norm_u)

            hist_status = h.status_sequence[-1] if h.status_sequence else None
            hist_mime = h.mime_sequence[-1] if h.mime_sequence else None
            hist_digest = h.digest_sequence[-1] if h.digest_sequence else None

            if norm_u in live_index:
                live_item = live_index[norm_u]
                live_status = live_item.get("status_code") or live_item.get("status")
                live_mime = live_item.get("content_type") or live_item.get("mime_type")
                live_digest = live_item.get("content_hash") or live_item.get("digest")

                status_decision = TemporalComparisonStatus.OBSERVED_BOTH
                notes = "Observed both historically and in current reconnaissance."

                # Detect status code drift
                if hist_status and live_status and hist_status != live_status:
                    status_decision = TemporalComparisonStatus.STATUS_DIFFERS
                    notes = f"HTTP status changed from historical {hist_status} to live {live_status}."
                    drift_cnt += 1
                elif hist_mime and live_mime and hist_mime.lower() != live_mime.lower():
                    status_decision = TemporalComparisonStatus.MIME_DIFFERS
                    notes = f"MIME type drifted from {hist_mime} to {live_mime}."
                    drift_cnt += 1
                elif hist_digest and live_digest and hist_digest != live_digest:
                    status_decision = TemporalComparisonStatus.DIGEST_DIFFERS
                    notes = "Content digest modified between historical capture and current sweep."
                    drift_cnt += 1
                else:
                    both_cnt += 1

                comparisons.append(HistoricalComparisonResult(
                    normalized_url=norm_u,
                    comparison_status=status_decision,
                    historical_status=hist_status,
                    current_status=live_status,
                    historical_mime=hist_mime,
                    current_mime=live_mime,
                    historical_digest=hist_digest,
                    current_digest=live_digest,
                    first_seen_historical=h.first_observed,
                    last_seen_historical=h.last_observed,
                    observation_notes=notes,
                ))

            else:
                # Historical only
                hist_only_cnt += 1
                comparisons.append(HistoricalComparisonResult(
                    normalized_url=norm_u,
                    comparison_status=TemporalComparisonStatus.HISTORICAL_ONLY,
                    historical_status=hist_status,
                    current_status=None,
                    historical_mime=hist_mime,
                    current_mime=None,
                    historical_digest=hist_digest,
                    current_digest=None,
                    first_seen_historical=h.first_observed,
                    last_seen_historical=h.last_observed,
                    observation_notes="Present in historical public archives; not observed in current live crawl.",
                ))

        # 2. Check for Live-Only URLs
        for norm_u, live_item in live_index.items():
            if norm_u not in hist_seen:
                live_only_cnt += 1
                live_status = live_item.get("status_code") or live_item.get("status")
                live_mime = live_item.get("content_type") or live_item.get("mime_type")

                comparisons.append(HistoricalComparisonResult(
                    normalized_url=norm_u,
                    comparison_status=TemporalComparisonStatus.CURRENTLY_OBSERVED_ONLY,
                    historical_status=None,
                    current_status=live_status,
                    historical_mime=None,
                    current_mime=live_mime,
                    historical_digest=None,
                    current_digest=live_item.get("content_hash"),
                    observation_notes="Observed in active live crawl; no prior public archive index record found.",
                ))

        return TemporalComparisonReport(
            session_id=session_id,
            target=target,
            historical_total=len(historical_summaries),
            current_total=len(current_live_urls),
            historical_only_count=hist_only_cnt,
            currently_observed_only_count=live_only_cnt,
            observed_both_count=both_cnt,
            drift_count=drift_cnt,
            comparisons=comparisons,
        )
