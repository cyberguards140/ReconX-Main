"""
ReconX Stage 36 — API Parameter & Query-String Intelligence REST API Routes.

All endpoints enforce ReconX authentication & authorization dependencies
(`get_current_user` for reads, `require_operator` for build & cancellation) and
guarantee secret redaction and safe export headers (`X-Content-Type-Options: nosniff`).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.api_parameters.catalogue import (
    STAGE36_PROFILES,
    get_stage36_parameter_schema,
)
from reconx.core.api_parameters.service import api_param_service
from reconx.core.database.models import User


router = APIRouter(prefix="", tags=["api-parameters"])


class ApiParamJsInput(BaseModel):
    source_url: str = Field(default="inline.js", max_length=512)
    content: str = Field(..., max_length=2_000_000)


class ApiParamBodyInput(BaseModel):
    endpoint_path: str = Field(default="/", max_length=512)
    http_method: str = Field(default="POST", max_length=16)
    raw_json: str = Field(..., max_length=1_000_000)


class ApiParamBuildRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=512)
    profile: str = Field(default="passive_standard")
    stage34_session_id: Optional[str] = None
    stage35_session_id: Optional[str] = None
    stage33_session_id: Optional[str] = None
    raw_urls: List[str] = Field(default_factory=list, max_length=2000)
    raw_js_sources: List[ApiParamJsInput] = Field(default_factory=list, max_length=200)
    raw_json_bodies: List[ApiParamBodyInput] = Field(default_factory=list, max_length=200)
    explicit_options: Dict[str, Any] = Field(default_factory=dict)


class ApiParamDiffRequest(BaseModel):
    baseline_id: str = Field(..., min_length=1)
    current_id: str = Field(..., min_length=1)
    by_sessions: bool = False


@router.get("/profiles")
async def list_parameter_profiles(
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Return Stage 36 operating profiles and full tri-state parameter catalogue."""
    return {
        "profiles": STAGE36_PROFILES,
        "parameter_schema": get_stage36_parameter_schema().model_dump(mode="json"),
    }


@router.post("/build")
async def build_parameter_inventory(
    req: ApiParamBuildRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Execute Stage 36 passive API parameter & query-string intelligence build."""
    try:
        js_tuples: Optional[List[Tuple[str, str]]] = (
            [(j.source_url, j.content) for j in req.raw_js_sources] if req.raw_js_sources else None
        )
        body_tuples: Optional[List[Tuple[str, str, str]]] = (
            [(b.endpoint_path, b.http_method, b.raw_json) for b in req.raw_json_bodies]
            if req.raw_json_bodies
            else None
        )
        sess = api_param_service.build_inventory(
            target=req.target,
            profile=req.profile,
            explicit_overrides=req.explicit_options,
            stage34_session_id=req.stage34_session_id,
            stage35_session_id=req.stage35_session_id,
            stage33_session_id=req.stage33_session_id,
            raw_urls=req.raw_urls or None,
            raw_js_sources=js_tuples,
            raw_json_bodies=body_tuples,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return {
        "session_id": sess.session_id,
        "target": sess.target,
        "profile": sess.profile,
        "status": sess.status,
        **sess.summary_counts,
        "snapshots": [s.snapshot_id for s in sess.snapshots],
        "resolved_flags": {k: v.model_dump(mode="json") for k, v in sess.config.resolved_flags.items()},
        "warnings": sess.warnings,
    }


@router.get("/sessions")
async def list_parameter_sessions(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """List Stage 36 parameter intelligence sessions (paginated)."""
    return api_param_service.list_sessions(limit=limit, offset=offset)


@router.get("/sessions/{session_id}")
async def get_parameter_session_detail(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Retrieve complete Stage 36 session summary, distributions, snapshots, and provenance metadata."""
    sess = api_param_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parameter intelligence session not found")

    loc_dist: Dict[str, int] = {}
    type_dist: Dict[str, int] = {}
    sens_dist: Dict[str, int] = {}
    for p in sess.parameters:
        loc_dist[p.location.value] = loc_dist.get(p.location.value, 0) + 1
        type_dist[p.structural_type.value] = type_dist.get(p.structural_type.value, 0) + 1
        sens_dist[p.sensitivity_label.value] = sens_dist.get(p.sensitivity_label.value, 0) + 1

    return {
        "session_id": sess.session_id,
        "target": sess.target,
        "profile": sess.profile,
        "status": sess.status,
        "summary": sess.summary_counts,
        "distributions": {
            "location": loc_dist,
            "structural_type": type_dist,
            "sensitivity": sens_dist,
        },
        "sources": [s.model_dump(mode="json") for s in sess.sources],
        "snapshots": [sn.model_dump(mode="json") for sn in sess.snapshots],
        "resolved_flags": {k: v.model_dump(mode="json") for k, v in sess.config.resolved_flags.items()},
        "warnings": sess.warnings,
        "created_at": sess.created_at.isoformat(),
    }


@router.post("/sessions/{session_id}/cancel")
async def cancel_parameter_session(
    session_id: str,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Cancel an active or recorded Stage 36 parameter session."""
    ok = api_param_service.cancel_session(session_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parameter session not found or already inactive")
    return {"session_id": session_id, "status": "cancelled"}


@router.get("/sessions/{session_id}/parameters")
async def list_session_parameters(
    session_id: str,
    application: Optional[str] = Query(None),
    host: Optional[str] = Query(None),
    endpoint: Optional[str] = Query(None),
    method: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    structural_type: Optional[str] = Query(None),
    source_stage: Optional[str] = Query(None),
    sensitivity: Optional[str] = Query(None),
    requiredness: Optional[str] = Query(None),
    semantic_category: Optional[str] = Query(None),
    name_contains: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """Query normalized parameters in a Stage 36 session across rich faceted filters."""
    sess = api_param_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parameter intelligence session not found")
    items = api_param_service.query_parameters(
        session_id,
        application=application,
        host=host,
        endpoint=endpoint,
        method=method,
        location=location,
        structural_type=structural_type,
        source_stage=source_stage,
        sensitivity=sensitivity,
        requiredness=requiredness,
        semantic_category=semantic_category,
        name_contains=name_contains,
        limit=limit,
        offset=offset,
    )
    return [p.model_dump(mode="json") for p in items]


@router.get("/sessions/{session_id}/parameters/{param_key_id}")
async def get_parameter_detail(
    session_id: str,
    param_key_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Retrieve complete provenance and occurrences for a single canonical parameter."""
    p = api_param_service.get_parameter_detail(session_id, param_key_id)
    if not p:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parameter record not found")
    return p.model_dump(mode="json")


@router.get("/sessions/{session_id}/query-strings")
async def list_query_strings(
    session_id: str,
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    sess = api_param_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parameter intelligence session not found")
    return [q.model_dump(mode="json") for q in api_param_service.get_query_structures(session_id, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/body-properties")
async def list_body_properties(
    session_id: str,
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    sess = api_param_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parameter intelligence session not found")
    return [b.model_dump(mode="json") for b in api_param_service.get_body_properties(session_id, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/headers-cookies")
async def list_headers_and_cookies(
    session_id: str,
    kind: Optional[str] = Query(None, description="Filter by header | cookie"),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    sess = api_param_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parameter intelligence session not found")
    return [h.model_dump(mode="json") for h in api_param_service.get_header_cookies(session_id, kind=kind, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/graphql")
async def list_graphql_params(
    session_id: str,
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    sess = api_param_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parameter intelligence session not found")
    return [g.model_dump(mode="json") for g in api_param_service.get_graphql_params(session_id, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/correlations")
async def list_correlations(
    session_id: str,
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    sess = api_param_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parameter intelligence session not found")
    return [c.model_dump(mode="json") for c in api_param_service.get_correlations(session_id, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/conflicts")
async def list_conflicts(
    session_id: str,
    kind: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    sess = api_param_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parameter intelligence session not found")
    return [c.model_dump(mode="json") for c in api_param_service.get_conflicts(session_id, kind=kind, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/shared")
async def list_shared_groups(
    session_id: str,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    sess = api_param_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parameter intelligence session not found")
    return [g.model_dump(mode="json") for g in api_param_service.get_shared_groups(session_id, limit=limit, offset=offset)]


@router.post("/diff")
async def diff_parameter_snapshots(
    req: ApiParamDiffRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Compare two Stage 36 parameter snapshots or sessions deterministically."""
    try:
        report = (
            api_param_service.compare_sessions(req.baseline_id, req.current_id)
            if req.by_sessions
            else api_param_service.compare_snapshots(req.baseline_id, req.current_id)
        )
        return report.model_dump(mode="json")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/sessions/{session_id}/export")
async def export_parameter_session(
    session_id: str,
    fmt: str = Query("json", description="Export format: json, markdown, html, csv"),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Export Stage 36 dossier safely with X-Content-Type-Options: nosniff."""
    try:
        rendered = api_param_service.export_session(session_id, fmt=fmt)
    except ValueError as exc:
        msg = str(exc)
        code = status.HTTP_400_BAD_REQUEST if "Unsupported export format" in msg else status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=code, detail=msg) from exc

    media_map = {
        "json": "application/json",
        "md": "text/markdown; charset=utf-8",
        "markdown": "text/markdown; charset=utf-8",
        "html": "text/html; charset=utf-8",
        "csv": "text/csv; charset=utf-8",
    }
    return Response(
        content=rendered,
        media_type=media_map.get(fmt.lower(), "application/octet-stream"),
        headers={"X-Content-Type-Options": "nosniff"},
    )
