"""ReconX API — Advanced Web Crawling & Resource Discovery Router.

Provides RESTful endpoints for initiating, monitoring, cancelling, and querying
web crawls, inspecting harvested forms, assets, robots.txt, sitemaps, and deltas.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from reconx.core.crawler.models import (
    CrawlComparison,
    CrawlConfig,
    CrawlSession,
    DiscoveredResource,
    FormMetadata,
    LinkObservation,
    RobotsTxtObservation,
    SitemapObservation,
)
from reconx.core.crawler.service import crawl_service

router = APIRouter()


class CompareRequest(BaseModel):
    session_a: str
    session_b: str


@router.get("/profiles", response_model=Dict[str, Any])
async def list_crawl_profiles() -> Dict[str, Any]:
    """Retrieve pre-configured crawl configuration profiles."""
    return crawl_service.get_profiles()


@router.post("/start", response_model=CrawlSession)
async def start_crawl(config: CrawlConfig) -> CrawlSession:
    """Initiate a bounded, asynchronous web crawl on an authorized target."""
    try:
        session = await crawl_service.execute_crawl(config)
        return session
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Crawl execution failed: {str(e)}")


@router.get("/status/{session_id}", response_model=CrawlSession)
async def get_crawl_status(session_id: str) -> CrawlSession:
    """Retrieve the status and statistics of a crawl session."""
    session = crawl_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Crawl session not found")
    return session


@router.post("/cancel/{session_id}")
async def cancel_crawl(session_id: str) -> Dict[str, Any]:
    """Request graceful cancellation of an active crawl session."""
    success = crawl_service.cancel_crawl(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="Active crawl session not found or already stopped")
    return {"status": "cancellation_requested", "session_id": session_id}


@router.get("/urls/{session_id}", response_model=List[DiscoveredResource])
async def get_discovered_urls(session_id: str) -> List[DiscoveredResource]:
    """Retrieve all discovered resource nodes for a crawl session."""
    session = crawl_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Crawl session not found")
    return crawl_service.get_resources(session_id)


@router.get("/forms/{session_id}", response_model=List[FormMetadata])
async def get_discovered_forms(session_id: str) -> List[FormMetadata]:
    """Retrieve all harvested form schemas without submitting values."""
    session = crawl_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Crawl session not found")
    return crawl_service.get_forms(session_id)


@router.get("/resources/{session_id}", response_model=List[DiscoveredResource])
async def get_discovered_resources(
    session_id: str,
    category: Optional[str] = Query(None, description="Filter resources by category"),
) -> List[DiscoveredResource]:
    """Retrieve static assets and media discovered during crawl."""
    session = crawl_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Crawl session not found")

    resources = crawl_service.get_resources(session_id)
    if category:
        resources = [r for r in resources if r.category.value == category]
    return resources


@router.get("/links/{session_id}", response_model=List[LinkObservation])
async def get_discovered_links(session_id: str) -> List[LinkObservation]:
    """Retrieve directional link observations recorded during crawl."""
    session = crawl_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Crawl session not found")
    return crawl_service.get_links(session_id)


@router.get("/robots", response_model=Optional[RobotsTxtObservation])
async def inspect_robots(target: str = Query(..., description="Target hostname or URL")) -> Optional[RobotsTxtObservation]:
    """Fetch and parse robots.txt for a target."""
    config = CrawlConfig(target=target, max_depth=0, max_urls=1, parse_robots=True, parse_sitemaps=False)
    session = await crawl_service.execute_crawl(config)
    return crawl_service.get_robots(session.session_id)


@router.get("/sitemap", response_model=List[SitemapObservation])
async def inspect_sitemap(target: str = Query(..., description="Target hostname or sitemap URL")) -> List[SitemapObservation]:
    """Fetch and parse XML sitemaps for a target."""
    config = CrawlConfig(target=target, max_depth=0, max_urls=1, parse_robots=False, parse_sitemaps=True)
    session = await crawl_service.execute_crawl(config)
    return crawl_service.get_sitemaps(session.session_id)


@router.post("/compare", response_model=CrawlComparison)
async def compare_crawls(req: CompareRequest) -> CrawlComparison:
    """Compare two crawl sessions and compute endpoint deltas."""
    session_a = crawl_service.get_session(req.session_a)
    session_b = crawl_service.get_session(req.session_b)

    if not session_a or not session_b:
        raise HTTPException(status_code=404, detail="One or both crawl sessions not found")

    return crawl_service.compare_sessions(req.session_a, req.session_b)


@router.get("/export/{session_id}")
async def export_crawl(
    session_id: str,
    format: str = Query("json", description="Export format: json, jsonl, csv, markdown, html"),
) -> Any:
    """Export crawl session data in the specified format."""
    session = crawl_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Crawl session not found")

    res = crawl_service.export_session(session_id, format)
    return res
