"""ReconX API — JavaScript Intelligence & Client-Side Application Mapping Router.

Provides RESTful endpoints for initiating client-side application analysis,
inspecting JavaScript assets, extracted API endpoints, client-side SPA routes,
framework fingerprints, web workers, source maps, and longitudinal diffs.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel

from reconx.core.js.models import (
    ClientSideRoute,
    ExtractedEndpoint,
    FrameworkObservation,
    JavaScriptAsset,
    JavaScriptRelationship,
    JsAnalysisSession,
    JsCrawlConfig,
    JsHistoricalDiff,
    SourceMapObservation,
    WorkerObservation,
)
from reconx.core.js.service import js_intelligence_service

router = APIRouter()


class CompareSessionsRequest(BaseModel):
    session_a: str
    session_b: str


@router.get("/profiles", response_model=Dict[str, Any])
async def list_js_profiles() -> Dict[str, Any]:
    """Retrieve pre-configured JavaScript analysis configuration profiles."""
    return js_intelligence_service.get_profiles()


@router.post("/analyze", response_model=JsAnalysisSession)
async def analyze_javascript_target(config: JsCrawlConfig) -> JsAnalysisSession:
    """Execute a controlled client-side JavaScript discovery and mapping sweep."""
    try:
        session = await js_intelligence_service.analyze_target(config)
        return session
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"JavaScript intelligence analysis failed: {str(e)}")


@router.get("/session/{session_id}", response_model=JsAnalysisSession)
async def get_session_status(session_id: str) -> JsAnalysisSession:
    """Retrieve status, statistics, and architecture summary of a JS analysis session."""
    session = js_intelligence_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="JavaScript analysis session not found")
    return session


@router.get("/assets/{session_id}", response_model=List[JavaScriptAsset])
async def get_discovered_assets(session_id: str) -> List[JavaScriptAsset]:
    """Retrieve discovered JavaScript script assets and bundles."""
    session = js_intelligence_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="JavaScript analysis session not found")
    return js_intelligence_service.get_assets(session_id)


@router.get("/endpoints/{session_id}", response_model=List[ExtractedEndpoint])
async def get_extracted_endpoints(session_id: str) -> List[ExtractedEndpoint]:
    """Retrieve static API endpoints and resource paths extracted from JavaScript."""
    session = js_intelligence_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="JavaScript analysis session not found")
    return js_intelligence_service.get_endpoints(session_id)


@router.get("/routes/{session_id}", response_model=List[ClientSideRoute])
async def get_client_side_routes(session_id: str) -> List[ClientSideRoute]:
    """Retrieve discovered client-side SPA routing tables and dynamic segments."""
    session = js_intelligence_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="JavaScript analysis session not found")
    return js_intelligence_service.get_routes(session_id)


@router.get("/frameworks/{session_id}", response_model=List[FrameworkObservation])
async def get_framework_fingerprints(session_id: str) -> List[FrameworkObservation]:
    """Retrieve frontend framework and build tool fingerprints."""
    session = js_intelligence_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="JavaScript analysis session not found")
    return js_intelligence_service.get_frameworks(session_id)


@router.get("/workers/{session_id}", response_model=List[WorkerObservation])
async def get_worker_registrations(session_id: str) -> List[WorkerObservation]:
    """Retrieve discovered Web Worker and Service Worker registrations."""
    session = js_intelligence_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="JavaScript analysis session not found")
    return js_intelligence_service.get_workers(session_id)


@router.get("/sourcemaps/{session_id}", response_model=List[SourceMapObservation])
async def get_sourcemap_observations(session_id: str) -> List[SourceMapObservation]:
    """Retrieve discovered source map references and extracted source file trees."""
    session = js_intelligence_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="JavaScript analysis session not found")
    return js_intelligence_service.get_sourcemaps(session_id)


@router.get("/relationships/{session_id}", response_model=List[JavaScriptRelationship])
async def get_relationship_graph(session_id: str) -> List[JavaScriptRelationship]:
    """Retrieve the bidirectional relationship graph between pages, scripts, and endpoints."""
    session = js_intelligence_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="JavaScript analysis session not found")
    return js_intelligence_service.get_relationships(session_id)


@router.post("/compare", response_model=JsHistoricalDiff)
async def compare_sessions(payload: CompareSessionsRequest) -> JsHistoricalDiff:
    """Compute differential changes between two historical JavaScript analysis sessions."""
    s_a = js_intelligence_service.get_session(payload.session_a)
    s_b = js_intelligence_service.get_session(payload.session_b)
    if not s_a or not s_b:
        raise HTTPException(status_code=404, detail="One or both sessions not found")
    diff = js_intelligence_service.compare_sessions(payload.session_a, payload.session_b)
    return diff


@router.get("/export/{session_id}")
async def export_session_results(
    session_id: str,
    format: str = Query("json", description="Export format: json, jsonl, csv, markdown, html"),
) -> Response:
    """Export JavaScript intelligence findings in specified structured format."""
    content = js_intelligence_service.export_session(session_id, export_format=format)
    if not content:
        raise HTTPException(status_code=404, detail="Session not found or export generated empty result")

    fmt = format.lower().strip()
    media_types = {
        "json": "application/json",
        "jsonl": "application/x-ndjson",
        "csv": "text/csv",
        "markdown": "text/markdown",
        "html": "text/html",
    }
    return Response(content=content, media_type=media_types.get(fmt, "text/plain"))
