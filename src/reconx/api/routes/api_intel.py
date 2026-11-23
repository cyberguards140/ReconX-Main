"""ReconX Stage 34 — API Endpoint Intelligence REST API Routes.

Provides RESTful endpoints for initiating API endpoint discovery, listing discovered
endpoints, inspecting service groups and version prefixes, temporal diffing, and OpenAPI/dossier export.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field

from reconx.core.api_intelligence.models import (
    ApiEndpoint,
    ApiEndpointDiff,
    ApiEndpointGroup,
    ApiIntelligenceConfig,
    ApiIntelligenceSession,
)
from reconx.core.api_intelligence.service import api_intel_service

router = APIRouter()


class DiscoverApiEndpointsRequest(BaseModel):
    """Payload to initiate API endpoint intelligence discovery."""
    target: str
    profile: str = "comprehensive_api_intelligence"
    max_endpoints: int = 2000
    enable_method_inference: bool = True
    enable_grouping: bool = True
    enable_validation: bool = False
    validation_timeout: float = 3.0
    include_js_endpoints: bool = True
    include_crawl_urls: bool = True
    include_historical_urls: bool = True
    include_http_intel: bool = True
    allow_private_ips: bool = False
    stage33_session_id: Optional[str] = None
    raw_urls: Optional[List[str]] = None


@router.get("/profiles")
async def get_profiles():
    """Retrieve available operational execution profiles for API intelligence."""
    return api_intel_service.get_profiles()


@router.post("/discover", response_model=ApiIntelligenceSession)
async def discover_endpoints(request: DiscoverApiEndpointsRequest):
    """Initiate API endpoint intelligence discovery, normalization, inference, and grouping."""
    config = ApiIntelligenceConfig(
        target=request.target,
        profile=request.profile,
        max_endpoints=request.max_endpoints,
        enable_method_inference=request.enable_method_inference,
        enable_grouping=request.enable_grouping,
        enable_validation=request.enable_validation,
        validation_timeout=request.validation_timeout,
        include_js_endpoints=request.include_js_endpoints,
        include_crawl_urls=request.include_crawl_urls,
        include_historical_urls=request.include_historical_urls,
        include_http_intel=request.include_http_intel,
        allow_private_ips=request.allow_private_ips,
    )

    try:
        session = await api_intel_service.discover_endpoints(
            config=config,
            stage33_session_id=request.stage33_session_id,
            raw_urls=request.raw_urls,
        )
        return session
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"API discovery failed: {e}")


@router.get("/sessions")
async def list_sessions():
    """List summary of recorded API intelligence sessions."""
    return api_intel_service.list_sessions()


@router.get("/sessions/{session_id}", response_model=ApiIntelligenceSession)
async def get_session(session_id: str):
    """Retrieve full details of an API intelligence session."""
    session = api_intel_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session


@router.get("/sessions/{session_id}/endpoints", response_model=List[ApiEndpoint])
async def get_endpoints(
    session_id: str,
    method: Optional[str] = Query(None, description="Filter by HTTP method (GET, POST, PUT, DELETE, etc.)"),
    category: Optional[str] = Query(None, description="Filter by category (rest_api, graphql, auth_route, etc.)"),
    version: Optional[str] = Query(None, description="Filter by API version prefix (v1, v2, etc.)"),
    group_id: Optional[str] = Query(None, description="Filter by endpoint group ID"),
    auth_only: bool = Query(False, description="Filter to endpoints requiring authentication"),
    limit: int = Query(200, ge=1, le=2000),
):
    """Query discovered endpoints with method, category, version, and group filters."""
    session = api_intel_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    res = session.endpoints
    if method:
        res = [e for e in res if e.http_method.upper() == method.upper()]
    if category:
        res = [e for e in res if e.category.value.lower() == category.lower() or str(e.category).lower() == category.lower()]
    if version:
        res = [e for e in res if e.api_version and e.api_version.lower() == version.lower()]
    if group_id:
        group = next((g for g in session.groups if g.group_id == group_id), None)
        if group:
            target_ids = set(group.endpoint_ids)
            res = [e for e in res if e.endpoint_id in target_ids]
    if auth_only:
        res = [e for e in res if e.auth_required]

    return res[:limit]


@router.get("/sessions/{session_id}/groups", response_model=List[ApiEndpointGroup])
async def get_groups(session_id: str):
    """Retrieve clustered API service groups and version controllers."""
    session = api_intel_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session.groups


@router.get("/sessions/{session_id}/diff", response_model=ApiEndpointDiff)
async def diff_sessions(
    session_id: str,
    compare_to: str = Query(..., description="Target session ID to compare against"),
):
    """Compute differential delta between session_id and compare_to."""
    try:
        return api_intel_service.diff_sessions(session_id, compare_to)
    except KeyError as ke:
        raise HTTPException(status_code=404, detail=str(ke))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/sessions/{session_id}/export")
async def export_session(
    session_id: str,
    fmt: str = Query("json", description="Output format: json, jsonl, csv, markdown, html, openapi"),
):
    """Export API endpoint intelligence dossier or OpenAPI 3.0 draft specification."""
    try:
        content = api_intel_service.export_session(session_id, fmt)
        media_type = "application/json"
        if fmt == "csv":
            media_type = "text/csv"
        elif fmt == "markdown":
            media_type = "text/markdown"
        elif fmt == "html":
            media_type = "text/html"
        elif fmt == "jsonl":
            media_type = "application/x-ndjson"
        elif fmt == "openapi":
            media_type = "application/json"

        return Response(content=content, media_type=media_type)
    except KeyError as ke:
        raise HTTPException(status_code=404, detail=str(ke))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
