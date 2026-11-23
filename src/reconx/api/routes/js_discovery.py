"""ReconX Stage 32 — JavaScript Asset Discovery & Deep Script Inventory API Routes.

Provides RESTful endpoints for discovering scripts, querying script inventories,
inspecting inline blocks, build manifests, dependency edges, and multi-format exports.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field

from reconx.core.js_discovery.models import (
    InlineScriptBlock,
    JsAssetInventoryItem,
    JsDependencyEdge,
    JsDiscoveryConfig,
    JsDiscoverySession,
    ManifestAssetReference,
)
from reconx.core.js_discovery.service import js_discovery_service

router = APIRouter()


class DiscoverScriptsRequest(BaseModel):
    """Payload to initiate a JavaScript discovery session."""
    target: str
    profile: str = "comprehensive_js_intelligence"
    max_scripts: int = 500
    max_individual_size_bytes: int = 5_000_000
    max_total_collection_bytes: int = 25_000_000
    include_inline: bool = True
    include_modules: bool = True
    include_manifests: bool = True
    include_workers: bool = True
    include_sourcemaps: bool = True
    include_libraries: bool = True
    include_cdn_correlation: bool = True
    include_historical: bool = True
    verify_ssl: bool = False
    allow_private_ips: bool = False
    timeout: float = 10.0
    rate_limit: int = 15
    concurrency: int = 5


@router.get("/profiles", response_model=List[str])
async def get_profiles():
    """Retrieve available operational JavaScript discovery profiles."""
    return js_discovery_service.get_supported_profiles()


@router.post("/discover", response_model=JsDiscoverySession)
async def discover_scripts(request: DiscoverScriptsRequest):
    """Initiate deep JavaScript asset discovery, classification, and inventory gathering."""
    config = JsDiscoveryConfig(
        target=request.target,
        profile=request.profile,
        max_scripts=request.max_scripts,
        max_individual_size_bytes=request.max_individual_size_bytes,
        max_total_collection_bytes=request.max_total_collection_bytes,
        include_inline=request.include_inline,
        include_modules=request.include_modules,
        include_manifests=request.include_manifests,
        include_workers=request.include_workers,
        include_sourcemaps=request.include_sourcemaps,
        include_libraries=request.include_libraries,
        include_cdn_correlation=request.include_cdn_correlation,
        include_historical=request.include_historical,
        verify_ssl=request.verify_ssl,
        allow_private_ips=request.allow_private_ips,
        timeout=request.timeout,
        rate_limit=request.rate_limit,
        concurrency=request.concurrency,
    )
    try:
        session = await js_discovery_service.discover_javascript_assets(config)
        return session
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"JavaScript discovery failed: {str(e)}")


@router.get("/sessions", response_model=List[Dict[str, Any]])
async def list_sessions():
    """List summary of recorded JavaScript discovery sessions."""
    return js_discovery_service.list_sessions()


@router.get("/sessions/{session_id}", response_model=JsDiscoverySession)
async def get_session(session_id: str):
    """Retrieve full details of a JavaScript discovery session."""
    session = js_discovery_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session


@router.get("/sessions/{session_id}/scripts", response_model=List[JsAssetInventoryItem])
async def get_session_scripts(
    session_id: str,
    category: Optional[str] = Query(None, description="Filter by script category"),
    hosting: Optional[str] = Query(None, description="Filter by hosting classification"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    """Query paginated script inventory for a session with optional category/hosting filtering."""
    session = js_discovery_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    filtered = session.items
    if category:
        filtered = [s for s in filtered if s.script_category.value == category.lower()]
    if hosting:
        filtered = [s for s in filtered if s.hosting_classification.value == hosting.lower()]

    return filtered[offset : offset + limit]


@router.get("/sessions/{session_id}/inline", response_model=List[InlineScriptBlock])
async def get_session_inline_scripts(session_id: str):
    """Retrieve audited inline script blocks for a session."""
    session = js_discovery_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session.inline_scripts


@router.get("/sessions/{session_id}/manifests", response_model=List[ManifestAssetReference])
async def get_session_manifests(session_id: str):
    """Retrieve identified framework build manifests for a session."""
    session = js_discovery_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session.manifests


@router.get("/sessions/{session_id}/dependencies", response_model=List[JsDependencyEdge])
async def get_session_dependencies(session_id: str):
    """Retrieve mapped JavaScript dependency relationships for a session."""
    session = js_discovery_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session.dependencies


@router.get("/sessions/{session_id}/export")
async def export_session(
    session_id: str,
    format: str = Query("json", pattern="^(json|jsonl|csv|markdown|html)$"),
):
    """Export JavaScript discovery session in json, jsonl, csv, markdown, or html format."""
    try:
        content = js_discovery_service.export_session(session_id, format)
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
