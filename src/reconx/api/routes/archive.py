"""ReconX API — Historical URL Discovery & Web Archive Intelligence Router.

Provides authenticated RESTful endpoints for discovering historical URLs, querying
public web archives (Wayback Machine, Common Crawl, urlscan.io, AlienVault OTX),
inspecting query parameters, comparing historical against live crawls, and exporting findings.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel

from reconx.core.archive.models import (
    ArchiveDiscoveryConfig,
    ArchiveDiscoverySession,
    ArchiveSourceMetadata,
    HistoricalComparisonResult,
    HistoricalQueryParameter,
    HistoricalRecord,
    HistoricalUrlSummary,
    SourceHealthStatus,
    TemporalComparisonReport,
)
from reconx.core.archive.service import archive_service

router = APIRouter()


class CompareRequest(BaseModel):
    session_id: str
    live_crawl_session_id: Optional[str] = None
    live_urls: Optional[List[Dict[str, Any]]] = None


@router.get("/profiles", response_model=Dict[str, Any])
async def list_archive_profiles() -> Dict[str, Any]:
    """Retrieve pre-configured historical discovery configuration profiles."""
    return archive_service.get_profiles()


@router.get("/sources", response_model=List[ArchiveSourceMetadata])
async def list_archive_sources() -> List[ArchiveSourceMetadata]:
    """Retrieve operational metadata and rate limit policies for public archive sources."""
    return archive_service.get_sources_metadata()


@router.get("/health", response_model=Dict[str, SourceHealthStatus])
async def check_sources_health() -> Dict[str, SourceHealthStatus]:
    """Verify live endpoint reachability of all registered archive sources."""
    return await archive_service.check_sources_health()


@router.post("/discover", response_model=ArchiveDiscoverySession)
async def start_historical_discovery(config: ArchiveDiscoveryConfig) -> ArchiveDiscoverySession:
    """Execute historical URL discovery across configured public web archives."""
    try:
        session = await archive_service.discover_urls(config)
        return session
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Historical discovery failed: {str(e)}")


@router.get("/session/{session_id}", response_model=ArchiveDiscoverySession)
async def get_session_details(session_id: str) -> ArchiveDiscoverySession:
    """Retrieve status and metadata for a historical discovery session."""
    session = archive_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Historical discovery session not found")
    return session


@router.get("/urls/{session_id}", response_model=List[HistoricalUrlSummary])
async def get_discovered_urls(session_id: str) -> List[HistoricalUrlSummary]:
    """Retrieve distinct normalized URLs and chronological capture observations."""
    session = archive_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Historical discovery session not found")
    return archive_service.get_summaries(session_id)


@router.get("/records/{session_id}", response_model=List[HistoricalRecord])
async def get_raw_records(session_id: str) -> List[HistoricalRecord]:
    """Retrieve raw historical archive capture records."""
    session = archive_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Historical discovery session not found")
    return archive_service.get_records(session_id)


@router.get("/parameters/{session_id}", response_model=List[HistoricalQueryParameter])
async def get_query_parameters(session_id: str) -> List[HistoricalQueryParameter]:
    """Retrieve aggregated and sanitized query string parameters."""
    session = archive_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Historical discovery session not found")
    return archive_service.get_parameters(session_id)


@router.post("/compare", response_model=TemporalComparisonReport)
async def compare_historical_with_live(payload: CompareRequest) -> TemporalComparisonReport:
    """Compare historical archive findings against active live crawl observations."""
    session = archive_service.get_session(payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Historical discovery session not found")

    live_records: List[Dict[str, Any]] = payload.live_urls or []

    # If live_crawl_session_id provided, fetch from crawl_service
    if payload.live_crawl_session_id and not live_records:
        from reconx.core.crawler.service import crawl_service
        live_session = crawl_service.get_session(payload.live_crawl_session_id)
        if live_session:
            discovered = crawl_service.get_discovered_resources(payload.live_crawl_session_id)
            live_records = [
                {
                    "url": r.url,
                    "normalized_url": r.normalized_url,
                    "status_code": r.status_code,
                    "content_type": r.content_type,
                    "content_hash": r.content_hash,
                }
                for r in discovered
            ]

    report = archive_service.compare_with_live(payload.session_id, live_records)
    if not report:
        raise HTTPException(status_code=500, detail="Comparison execution failed")
    return report


@router.get("/comparison/{session_id}", response_model=TemporalComparisonReport)
async def get_comparison_report(session_id: str) -> TemporalComparisonReport:
    """Retrieve existing historical-vs-live comparison report."""
    report = archive_service.get_comparison(session_id)
    if not report:
        raise HTTPException(status_code=404, detail="Comparison report not found for this session")
    return report


@router.get("/export/{session_id}")
async def export_historical_findings(
    session_id: str,
    format: str = Query("json", description="Export format: json, jsonl, csv, markdown, html"),
) -> Response:
    """Export historical intelligence findings in specified structured format."""
    content = archive_service.export_session(session_id, export_format=format)
    if not content:
        raise HTTPException(status_code=404, detail="Session not found or export resulted in empty output")

    fmt = format.lower().strip()
    media_types = {
        "json": "application/json",
        "jsonl": "application/x-ndjson",
        "csv": "text/csv",
        "markdown": "text/markdown",
        "html": "text/html",
    }
    return Response(content=content, media_type=media_types.get(fmt, "text/plain"))
