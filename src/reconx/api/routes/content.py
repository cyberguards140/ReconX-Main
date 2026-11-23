"""ReconX Stage 28 — Content & Directory Discovery API Routes.

Provides RESTful endpoints for profile retrieval, wordlist enumeration,
discovery sweep orchestration, hierarchy navigation, and comparative correlation.
"""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field

from reconx.core.content.models import (
    ContentComparisonReport,
    ContentDiscoveryConfig,
    ContentDiscoveryMode,
    ContentDiscoverySession,
    ContentObservation,
    ContentResource,
    DirectoryHierarchyNode,
    WordlistMetadataRecord,
)
from reconx.core.content.service import content_discovery_service

router = APIRouter()


class DiscoverRequest(BaseModel):
    """Payload to initiate a content discovery session."""
    target: str
    profile: str = "standard_discovery"
    discovery_mode: Optional[ContentDiscoveryMode] = None
    wordlists: Optional[List[str]] = None
    custom_paths: Optional[List[str]] = None
    custom_extensions: Optional[List[str]] = None
    concurrency: Optional[int] = None
    max_candidates: Optional[int] = None
    timeout: Optional[float] = None
    allow_private: bool = False


class CompareRequest(BaseModel):
    """Payload to compare content discovery with crawl and archive sessions."""
    session_id: str
    crawl_session_id: Optional[str] = None
    archive_session_id: Optional[str] = None


@router.get("/profiles", response_model=Dict[str, Any])
async def get_profiles():
    """Retrieve operational content discovery profiles."""
    return content_discovery_service.get_profiles()


@router.get("/wordlists", response_model=List[WordlistMetadataRecord])
async def list_wordlists():
    """List available built-in and registered custom wordlists."""
    return content_discovery_service.wordlist_manager.list_wordlists()


@router.post("/discover", response_model=ContentDiscoverySession)
async def start_discovery(req: DiscoverRequest):
    """Initiate a content & directory discovery sweep."""
    overrides = {}
    if req.discovery_mode:
        overrides["discovery_mode"] = req.discovery_mode
    if req.wordlists:
        overrides["wordlists"] = req.wordlists
    if req.custom_paths:
        overrides["custom_paths"] = req.custom_paths
    if req.custom_extensions:
        overrides["custom_extensions"] = req.custom_extensions
    if req.concurrency:
        overrides["concurrency"] = req.concurrency
    if req.max_candidates:
        overrides["max_candidates"] = req.max_candidates
    if req.timeout:
        overrides["timeout"] = req.timeout
    if req.allow_private:
        overrides["allow_private"] = req.allow_private

    cfg = content_discovery_service.create_config_from_profile(req.target, req.profile, **overrides)
    session = await content_discovery_service.discover_content(cfg)
    return session


@router.get("/sessions/{session_id}", response_model=ContentDiscoverySession)
async def get_session(session_id: str):
    """Retrieve content discovery session details."""
    session = content_discovery_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Content session {session_id} not found.")
    return session


@router.get("/sessions/{session_id}/resources", response_model=List[ContentResource])
async def get_resources(session_id: str, limit: int = Query(100, ge=1, le=1000)):
    """Retrieve confirmed web resources discovered in session."""
    resources = content_discovery_service.get_resources(session_id)
    return resources[:limit]


@router.get("/sessions/{session_id}/hierarchy", response_model=Optional[DirectoryHierarchyNode])
async def get_hierarchy(session_id: str):
    """Retrieve reconstructed directory tree hierarchy."""
    hierarchy = content_discovery_service.get_hierarchy(session_id)
    if not hierarchy:
        raise HTTPException(status_code=404, detail=f"Hierarchy for session {session_id} not found.")
    return hierarchy


@router.get("/sessions/{session_id}/observations", response_model=List[ContentObservation])
async def get_observations(session_id: str, limit: int = Query(100, ge=1, le=1000)):
    """Retrieve raw HTTP probe observations."""
    obs = content_discovery_service.get_observations(session_id)
    return obs[:limit]


@router.post("/compare", response_model=ContentComparisonReport)
async def compare_content(req: CompareRequest):
    """Compare content discovery against live crawl and archive intelligence."""
    report = content_discovery_service.compare_content(
        session_id=req.session_id,
        crawl_session_id=req.crawl_session_id,
        archive_session_id=req.archive_session_id,
    )
    return report


@router.get("/sessions/{session_id}/export")
async def export_session(session_id: str, format: str = Query("json", pattern="^(json|jsonl|csv|markdown|html)$")):
    """Export session discoveries in structured format."""
    data = content_discovery_service.export_results(session_id, format)
    if not data:
        raise HTTPException(status_code=404, detail=f"No export data found for session {session_id}.")

    media_types = {
        "json": "application/json",
        "jsonl": "application/x-ndjson",
        "csv": "text/csv",
        "markdown": "text/markdown",
        "html": "text/html",
    }
    return Response(content=data, media_type=media_types.get(format, "text/plain"))
