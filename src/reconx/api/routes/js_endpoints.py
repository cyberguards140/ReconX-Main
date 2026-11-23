"""ReconX Stage 33 — JavaScript Endpoint & Reference Extraction API Routes.

Provides RESTful endpoints for initiating AST reference extraction, listing extracted
endpoints, filtering by category/client, inspecting parameters, GraphQL, WebSockets, and exports.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, Field

from reconx.core.js_endpoints.models import (
    JsEndpointReference,
    JsExtractionConfig,
    JsExtractionSession,
    JsGraphQLReference,
    JsHostReference,
    JsParameterReference,
    JsWebSocketReference,
)
from reconx.core.js_endpoints.service import js_endpoint_service

router = APIRouter()


class ExtractEndpointsRequest(BaseModel):
    """Payload to initiate an endpoint extraction session."""
    target: str
    profile: str = "comprehensive_endpoint_extraction"
    max_scripts: int = 500
    max_script_size_bytes: int = 5_000_000
    ast_max_depth: int = 50
    ast_max_nodes: int = 50_000
    enable_constant_propagation: bool = True
    include_fetch_xhr: bool = True
    include_axios_clients: bool = True
    include_graphql: bool = True
    include_websockets: bool = True
    include_parameters: bool = True
    include_hosts: bool = True
    include_documentation_refs: bool = True
    include_dynamic_unresolved: bool = True
    include_historical: bool = True
    verify_ssl: bool = False
    allow_private_ips: bool = False
    timeout: float = 10.0
    rate_limit: int = 15
    stage32_session_id: Optional[str] = None
    scripts: Optional[List[Dict[str, Any]]] = None
    historical_urls: Optional[List[str]] = None


@router.get("/profiles")
async def get_profiles():
    """Retrieve available operational configuration profiles."""
    return js_endpoint_service.get_profiles()


@router.post("/extract", response_model=JsExtractionSession)
async def extract_endpoints(request: ExtractEndpointsRequest):
    """Initiate AST-based JavaScript endpoint and reference extraction."""
    config = JsExtractionConfig(
        target=request.target,
        profile=request.profile,
        max_scripts=request.max_scripts,
        max_script_size_bytes=request.max_script_size_bytes,
        ast_max_depth=request.ast_max_depth,
        ast_max_nodes=request.ast_max_nodes,
        enable_constant_propagation=request.enable_constant_propagation,
        include_fetch_xhr=request.include_fetch_xhr,
        include_axios_clients=request.include_axios_clients,
        include_graphql=request.include_graphql,
        include_websockets=request.include_websockets,
        include_parameters=request.include_parameters,
        include_hosts=request.include_hosts,
        include_documentation_refs=request.include_documentation_refs,
        include_dynamic_unresolved=request.include_dynamic_unresolved,
        include_historical=request.include_historical,
        verify_ssl=request.verify_ssl,
        allow_private_ips=request.allow_private_ips,
        timeout=request.timeout,
        rate_limit=request.rate_limit,
    )

    try:
        session = await js_endpoint_service.extract_endpoints(
            config=config,
            cross_stage_scripts=request.scripts,
            cross_stage_historical=request.historical_urls,
            stage32_session_id=request.stage32_session_id,
        )
        return session
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal extraction error: {e}")


@router.get("/sessions")
async def list_sessions():
    """List summary of recorded endpoint extraction sessions."""
    return js_endpoint_service.list_sessions()


@router.get("/sessions/{session_id}", response_model=JsExtractionSession)
async def get_session(session_id: str):
    """Retrieve full details of an endpoint extraction session."""
    session = js_endpoint_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session


@router.get("/sessions/{session_id}/endpoints", response_model=List[JsEndpointReference])
async def get_endpoints(
    session_id: str,
    category: Optional[str] = Query(None, description="Filter by category (rest_api, graphql, auth_route, etc.)"),
    client: Optional[str] = Query(None, description="Filter by HTTP client (fetch, axios, xmlhttprequest, etc.)"),
    resolved_only: bool = Query(False, description="Filter to fully resolved endpoints only"),
    limit: int = Query(200, ge=1, le=2000),
):
    """Query extracted endpoints with optional category and client filters."""
    session = js_endpoint_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    res = session.endpoints
    if category:
        res = [e for e in res if e.category.value.lower() == category.lower()]
    if client:
        res = [e for e in res if e.http_client.value.lower() == client.lower()]
    if resolved_only:
        res = [e for e in res if e.resolution_status.value == "resolved"]

    return res[:limit]


@router.get("/sessions/{session_id}/parameters", response_model=List[JsParameterReference])
async def get_parameters(
    session_id: str,
    param_type: Optional[str] = Query(None, description="Filter by parameter type (query, path_placeholder)"),
    limit: int = Query(200, ge=1, le=2000),
):
    """Query extracted query parameter names and path placeholders."""
    session = js_endpoint_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    params = session.parameters
    if param_type:
        params = [p for p in params if p.param_type.value.lower() == param_type.lower()]
    return params[:limit]


@router.get("/sessions/{session_id}/graphql", response_model=List[JsGraphQLReference])
async def get_graphql_references(session_id: str):
    """Query statically identified GraphQL endpoints and operations."""
    session = js_endpoint_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session.graphql_refs


@router.get("/sessions/{session_id}/websockets", response_model=List[JsWebSocketReference])
async def get_websocket_references(session_id: str):
    """Query real-time WebSocket and EventSource stream endpoints."""
    session = js_endpoint_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session.websocket_refs


@router.get("/sessions/{session_id}/hosts", response_model=List[JsHostReference])
async def get_host_references(session_id: str):
    """Query external hostnames, SaaS services, and CDNs referenced in JS."""
    session = js_endpoint_service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return session.host_refs


@router.get("/sessions/{session_id}/export")
async def export_session(
    session_id: str,
    fmt: str = Query("json", description="Output format: json, jsonl, csv, markdown, html"),
):
    """Export JavaScript endpoint intelligence in the specified format."""
    try:
        content = js_endpoint_service.export_session(session_id, fmt)
        media_type = "application/json"
        if fmt == "csv":
            media_type = "text/csv"
        elif fmt == "markdown":
            media_type = "text/markdown"
        elif fmt == "html":
            media_type = "text/html"
        elif fmt == "jsonl":
            media_type = "application/x-ndjson"

        return Response(content=content, media_type=media_type)
    except KeyError as ke:
        raise HTTPException(status_code=404, detail=str(ke))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
