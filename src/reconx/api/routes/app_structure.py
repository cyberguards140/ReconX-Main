"""ReconX Stage 30 — Web Application Structure API Routes.

Provides RESTful endpoints for application structure mapping orchestration,
page inventory querying, client-side route review, API reference inspection,
hierarchy retrieval, snapshot comparison, and multi-format exports.
"""

from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field

from reconx.core.app_structure.models import (
    ApplicationApiReference,
    ApplicationForm,
    ApplicationPage,
    ApplicationResource,
    ApplicationRoute,
    ApplicationStructureComparison,
    ApplicationStructureConfig,
    ApplicationStructureSnapshot,
)
from reconx.core.app_structure.service import application_structure_service

router = APIRouter()


class MapRequest(BaseModel):
    """Payload to initiate a web application structure mapping sweep."""
    target: str
    profile: Optional[str] = None
    depth: Optional[int] = None
    max_pages: Optional[int] = None
    max_resources: Optional[int] = None
    include_js_analysis: bool = True
    include_routes: bool = True
    include_apis: bool = True
    include_forms: bool = True
    include_historical: bool = True
    compare_with_snapshot_id: Optional[str] = None
    rate_limit: Optional[int] = None
    timeout: Optional[float] = None
    verify_ssl: bool = False
    allow_private_ips: bool = False


class CompareRequest(BaseModel):
    """Payload to compare two application structure snapshots."""
    base_snapshot_id: str
    target_snapshot_id: str


@router.get("/profiles", response_model=Dict[str, Any])
async def get_profiles():
    """Retrieve operational application structure mapping profiles."""
    return application_structure_service.get_profiles()


@router.post("/map")
async def map_application(req: MapRequest):
    """Initiate a web application structure mapping job."""
    cfg = ApplicationStructureConfig(
        target=req.target,
        include_js_analysis=req.include_js_analysis,
        include_routes=req.include_routes,
        include_apis=req.include_apis,
        include_forms=req.include_forms,
        include_historical=req.include_historical,
        compare_with_snapshot_id=req.compare_with_snapshot_id,
        verify_ssl=req.verify_ssl,
        allow_private_ips=req.allow_private_ips,
    )

    if req.profile and req.profile in application_structure_service.PROFILES:
        prof = application_structure_service.PROFILES[req.profile]
        cfg.depth = prof.get("depth", 3)
        cfg.max_pages = prof.get("max_pages", 200)
        cfg.max_resources = prof.get("max_resources", 500)
        cfg.include_js_analysis = prof.get("include_js_analysis", True)
        cfg.include_routes = prof.get("include_routes", True)
        cfg.include_apis = prof.get("include_apis", True)
        cfg.include_forms = prof.get("include_forms", True)
        cfg.include_historical = prof.get("include_historical", True)
        cfg.rate_limit = prof.get("rate_limit", 10)
        cfg.timeout = prof.get("timeout", 10.0)

    if req.depth:
        cfg.depth = req.depth
    if req.max_pages:
        cfg.max_pages = req.max_pages
    if req.max_resources:
        cfg.max_resources = req.max_resources
    if req.rate_limit:
        cfg.rate_limit = req.rate_limit
    if req.timeout:
        cfg.timeout = req.timeout

    try:
        snapshot = await application_structure_service.map_application_structure(cfg)
    except Exception as err:
        raise HTTPException(status_code=500, detail=f"Structure mapping failed: {str(err)}")

    return snapshot.model_dump()


@router.get("/snapshots", response_model=List[ApplicationStructureSnapshot])
async def list_snapshots():
    """List all tracked application structure snapshots."""
    return application_structure_service.list_snapshots()


@router.get("/snapshots/{snapshot_id}", response_model=ApplicationStructureSnapshot)
async def get_snapshot(snapshot_id: str):
    """Retrieve details for a specific application structure snapshot."""
    s = application_structure_service.get_snapshot(snapshot_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Snapshot {snapshot_id} not found")
    return s


@router.get("/snapshots/{snapshot_id}/pages", response_model=List[ApplicationPage])
async def get_pages(
    snapshot_id: str,
    category: Optional[str] = Query(None, description="Filter by component category"),
):
    """Retrieve pages indexed in an application snapshot."""
    s = application_structure_service.get_snapshot(snapshot_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Snapshot {snapshot_id} not found")
    pages = application_structure_service.get_pages(snapshot_id)
    if category:
        return [p for p in pages if p.component_category.value == category.lower()]
    return pages


@router.get("/snapshots/{snapshot_id}/routes", response_model=List[ApplicationRoute])
async def get_routes(snapshot_id: str):
    """Retrieve client-side routes discovered for an application snapshot."""
    s = application_structure_service.get_snapshot(snapshot_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Snapshot {snapshot_id} not found")
    return application_structure_service.get_routes(snapshot_id)


@router.get("/snapshots/{snapshot_id}/resources", response_model=List[ApplicationResource])
async def get_resources(snapshot_id: str):
    """Retrieve static resources cataloged in an application snapshot."""
    s = application_structure_service.get_snapshot(snapshot_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Snapshot {snapshot_id} not found")
    return application_structure_service.get_resources(snapshot_id)


@router.get("/snapshots/{snapshot_id}/apis", response_model=List[ApplicationApiReference])
async def get_apis(snapshot_id: str):
    """Retrieve API endpoint references cataloged in an application snapshot."""
    s = application_structure_service.get_snapshot(snapshot_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Snapshot {snapshot_id} not found")
    return application_structure_service.get_apis(snapshot_id)


@router.get("/snapshots/{snapshot_id}/forms", response_model=List[ApplicationForm])
async def get_forms(snapshot_id: str):
    """Retrieve HTML form metadata cataloged in an application snapshot."""
    s = application_structure_service.get_snapshot(snapshot_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Snapshot {snapshot_id} not found")
    return application_structure_service.get_forms(snapshot_id)


@router.get("/snapshots/{snapshot_id}/tree")
async def get_tree(snapshot_id: str):
    """Retrieve URL path hierarchy tree summary for an application snapshot."""
    s = application_structure_service.get_snapshot(snapshot_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Snapshot {snapshot_id} not found")
    return application_structure_service.get_hierarchy(snapshot_id)


@router.get("/snapshots/{snapshot_id}/export")
async def export_snapshot(
    snapshot_id: str,
    format: str = Query("json", description="Export format: json, jsonl, csv, markdown, html"),
):
    """Export application structure snapshot data in the requested format."""
    s = application_structure_service.get_snapshot(snapshot_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Snapshot {snapshot_id} not found")

    fmt = format.lower()
    if fmt == "json":
        data = application_structure_service.export_json(snapshot_id)
        return Response(content=data, media_type="application/json")
    elif fmt == "jsonl":
        data = application_structure_service.export_jsonl(snapshot_id)
        return Response(content=data, media_type="application/x-ndjson")
    elif fmt == "csv":
        data = application_structure_service.export_csv(snapshot_id)
        return Response(content=data, media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=app_{snapshot_id}.csv"})
    elif fmt == "html":
        data = application_structure_service.export_html(snapshot_id)
        return Response(content=data, media_type="text/html")
    else:
        data = application_structure_service.export_markdown(snapshot_id)
        return Response(content=data, media_type="text/markdown")
