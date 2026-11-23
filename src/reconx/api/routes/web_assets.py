"""ReconX Stage 31 — Web Asset Intelligence API Routes.

Provides RESTful endpoints for discovering web assets, querying asset inventories,
retrieving library fingerprints, dependency relationships, duplicate assets, and exports.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field

from reconx.core.assets.models import (
    AssetCategory,
    AssetDependency,
    AssetDiscoveryConfig,
    AssetIntelligenceSession,
    AssetLibraryIdentification,
    WebAsset,
)
from reconx.core.assets.service import asset_intelligence_service

router = APIRouter()


class DiscoverAssetsRequest(BaseModel):
    """Payload to initiate a web asset discovery session."""
    target: str
    profile: str = "comprehensive_asset_intelligence"
    max_assets: int = 1000
    include_js_analysis: bool = True
    include_css_analysis: bool = True
    include_metadata: bool = True
    include_libraries: bool = True
    include_fingerprints: bool = True
    include_duplicates: bool = True
    include_cdn_correlation: bool = True
    include_historical: bool = True
    verify_ssl: bool = False
    allow_private_ips: bool = False
    timeout: float = 10.0
    rate_limit: int = 15


@router.get("/profiles", response_model=List[str])
async def get_profiles():
    """Retrieve available operational web asset intelligence profiles."""
    return asset_intelligence_service.get_supported_profiles()


@router.post("/discover", response_model=AssetIntelligenceSession)
async def discover_assets(request: DiscoverAssetsRequest):
    """Initiate web asset discovery, classification, and dependency mapping."""
    config = AssetDiscoveryConfig(
        target=request.target,
        profile=request.profile,
        max_assets=request.max_assets,
        include_js_analysis=request.include_js_analysis,
        include_css_analysis=request.include_css_analysis,
        include_metadata=request.include_metadata,
        include_libraries=request.include_libraries,
        include_fingerprints=request.include_fingerprints,
        include_duplicates=request.include_duplicates,
        include_cdn_correlation=request.include_cdn_correlation,
        include_historical=request.include_historical,
        verify_ssl=request.verify_ssl,
        allow_private_ips=request.allow_private_ips,
        timeout=request.timeout,
        rate_limit=request.rate_limit,
    )
    try:
        session = await asset_intelligence_service.discover_assets(config)
        return session
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Asset discovery failed: {str(e)}")


@router.get("/sessions", response_model=List[Dict[str, Any]])
async def list_sessions():
    """List summary of recorded asset intelligence sessions."""
    return asset_intelligence_service.list_sessions()


@router.get("/sessions/{session_id}", response_model=AssetIntelligenceSession)
async def get_session(session_id: str):
    """Retrieve full details of an asset intelligence session."""
    session = asset_intelligence_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session


@router.get("/sessions/{session_id}/assets", response_model=List[WebAsset])
async def get_session_assets(
    session_id: str,
    category: Optional[str] = Query(None, description="Filter by asset category"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    """Query paginated asset inventory for a session with optional category filtering."""
    session = asset_intelligence_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    filtered = session.assets
    if category:
        filtered = [a for a in filtered if a.category.value == category.lower()]

    return filtered[offset : offset + limit]


@router.get("/sessions/{session_id}/libraries", response_model=List[AssetLibraryIdentification])
async def get_session_libraries(session_id: str):
    """Retrieve third-party frameworks and client libraries identified in a session."""
    session = asset_intelligence_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session.libraries


@router.get("/sessions/{session_id}/dependencies", response_model=List[AssetDependency])
async def get_session_dependencies(session_id: str):
    """Retrieve mapped resource dependencies for a session."""
    session = asset_intelligence_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session.dependencies


@router.get("/sessions/{session_id}/duplicates", response_model=Dict[str, Any])
async def get_session_duplicates(session_id: str):
    """Retrieve exact duplicates and shared assets for a session."""
    session = asset_intelligence_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return {
        "exact_duplicates": session.duplicates,
        "shared_assets": session.shared_assets,
    }


@router.get("/sessions/{session_id}/export")
async def export_session(
    session_id: str,
    format: str = Query("json", pattern="^(json|jsonl|csv|markdown|html)$"),
):
    """Export asset discovery session in json, jsonl, csv, markdown, or html format."""
    try:
        content = asset_intelligence_service.export_session(session_id, format)
        media_types = {
            "json": "application/json",
            "jsonl": "application/x-ndjson",
            "csv": "text/csv",
            "markdown": "text/markdown",
            "html": "text/html",
        }
        return Response(content=content, media_type=media_types.get(format, "text/plain"))
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
