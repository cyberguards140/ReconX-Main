"""
ReconX Stage 37 — Frontend <-> Backend Application Communication REST API Routes.

All endpoints enforce ReconX authentication & authorization dependencies
(`get_current_user` for reads, `require_operator` for build & cancellation) and
guarantee secret redaction, bounded graph serialization, and safe export headers.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.app_communication.catalogue import (
    STAGE37_PROFILES,
    get_stage37_parameter_schema,
)
from reconx.core.app_communication.models import UnmatchedKind
from reconx.core.app_communication.service import app_comm_service
from reconx.core.database.models import User


router = APIRouter(prefix="", tags=["app-communication"])


class AppCommJsInput(BaseModel):
    source_url: str = Field(default="https://example.invalid/inline.js", max_length=512)
    content: str = Field(..., max_length=2_000_000)


class AppCommPageInput(BaseModel):
    url: str = Field(..., min_length=1, max_length=512)
    title: Optional[str] = Field(default=None, max_length=256)
    classification: str = Field(default="content_page", max_length=64)
    assets: List[str] = Field(default_factory=list, max_length=200)


class AppCommBuildRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=512)
    profile: str = Field(default="passive_standard")
    stage30_snapshot_id: Optional[str] = None
    stage31_session_id: Optional[str] = None
    stage32_session_id: Optional[str] = None
    stage33_session_id: Optional[str] = None
    stage34_session_id: Optional[str] = None
    stage35_session_id: Optional[str] = None
    stage36_session_id: Optional[str] = None
    raw_js_sources: List[AppCommJsInput] = Field(default_factory=list, max_length=200)
    raw_pages: List[AppCommPageInput] = Field(default_factory=list, max_length=500)
    explicit_options: Dict[str, Any] = Field(default_factory=dict)


class AppCommDiffRequest(BaseModel):
    baseline_id: str = Field(..., min_length=1)
    current_id: str = Field(..., min_length=1)
    by_sessions: bool = False


def _require_session(session_id: str):
    sess = app_comm_service.get_session(session_id)
    if not sess:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application communication mapping session not found",
        )
    return sess


@router.get("/profiles")
async def list_comm_profiles(
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Return Stage 37 operating profiles and complete tri-state parameter schema."""
    return {
        "profiles": STAGE37_PROFILES,
        "parameter_schema": get_stage37_parameter_schema().model_dump(mode="json"),
    }


@router.post("/build")
async def build_comm_map(
    req: AppCommBuildRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Execute Stage 37 passive application communication mapping."""
    try:
        js_tuples: Optional[List[Tuple[str, str]]] = (
            [(j.source_url, j.content) for j in req.raw_js_sources] if req.raw_js_sources else None
        )
        page_dicts = [p.model_dump() for p in req.raw_pages] if req.raw_pages else None
        sess = app_comm_service.build_communication_map(
            target=req.target,
            profile=req.profile,
            explicit_overrides=req.explicit_options,
            stage30_snapshot_id=req.stage30_snapshot_id,
            stage31_session_id=req.stage31_session_id,
            stage32_session_id=req.stage32_session_id,
            stage33_session_id=req.stage33_session_id,
            stage34_session_id=req.stage34_session_id,
            stage35_session_id=req.stage35_session_id,
            stage36_session_id=req.stage36_session_id,
            raw_js_sources=js_tuples,
            raw_pages=page_dicts,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return {
        "session_id": sess.session_id,
        "target": sess.target,
        "profile": sess.profile,
        "status": sess.status,
        **sess.summary_counts,
        "graph_metrics": sess.graph_metrics,
        "snapshots": [s.snapshot_id for s in sess.snapshots],
        "resolved_flags": {k: v.model_dump(mode="json") for k, v in sess.config.resolved_flags.items()},
        "warnings": sess.warnings,
    }


@router.get("/sessions")
async def list_comm_sessions(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """List Stage 37 communication mapping sessions (paginated)."""
    return app_comm_service.list_sessions(limit=limit, offset=offset)


@router.get("/sessions/{session_id}")
async def get_comm_session_detail(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Retrieve complete Stage 37 session summary, distributions, snapshots, and provenance."""
    sess = _require_session(session_id)
    cls_dist: Dict[str, int] = {}
    cat_dist: Dict[str, int] = {}
    ev_dist: Dict[str, int] = {}
    for r in sess.relationships:
        cls_dist[r.classification.value] = cls_dist.get(r.classification.value, 0) + 1
        cat_dist[r.service_category.value] = cat_dist.get(r.service_category.value, 0) + 1
        ev_dist[r.evidence_state.value] = ev_dist.get(r.evidence_state.value, 0) + 1

    return {
        "session_id": sess.session_id,
        "target": sess.target,
        "profile": sess.profile,
        "status": sess.status,
        "summary": sess.summary_counts,
        "distributions": {
            "classification": cls_dist,
            "service_category": cat_dist,
            "evidence_state": ev_dist,
        },
        "graph_metrics": sess.graph_metrics,
        "snapshots": [sn.model_dump(mode="json") for sn in sess.snapshots],
        "resolved_flags": {k: v.model_dump(mode="json") for k, v in sess.config.resolved_flags.items()},
        "warnings": sess.warnings,
        "created_at": sess.created_at.isoformat(),
    }


@router.post("/sessions/{session_id}/cancel")
async def cancel_comm_session(
    session_id: str,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Cancel an active or recorded Stage 37 communication mapping session."""
    ok = app_comm_service.cancel_session(session_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found or inactive")
    return {"session_id": session_id, "status": "cancelled"}


@router.get("/sessions/{session_id}/applications")
async def list_comm_applications(
    session_id: str,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    return [a.model_dump(mode="json") for a in app_comm_service.get_applications(session_id, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/pages")
async def list_comm_pages(
    session_id: str,
    app_id: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    return [p.model_dump(mode="json") for p in app_comm_service.get_pages(session_id, app_id=app_id, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/assets")
async def list_comm_assets(
    session_id: str,
    app_id: Optional[str] = Query(None),
    third_party_only: Optional[bool] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    return [a.model_dump(mode="json") for a in app_comm_service.get_assets(session_id, app_id=app_id, third_party_only=third_party_only, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/clients")
async def list_comm_clients(
    session_id: str,
    app_id: Optional[str] = Query(None),
    library: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    return [c.model_dump(mode="json") for c in app_comm_service.get_clients(session_id, app_id=app_id, library=library, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/call-sites")
async def list_comm_call_sites(
    session_id: str,
    app_id: Optional[str] = Query(None),
    asset_id: Optional[str] = Query(None),
    library: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    return [cs.model_dump(mode="json") for cs in app_comm_service.get_call_sites(session_id, app_id=app_id, asset_id=asset_id, library=library, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/relationships")
async def list_comm_relationships(
    session_id: str,
    app: Optional[str] = Query(None),
    page: Optional[str] = Query(None),
    asset: Optional[str] = Query(None),
    endpoint_host: Optional[str] = Query(None),
    api_group: Optional[str] = Query(None),
    endpoint: Optional[str] = Query(None),
    method: Optional[str] = Query(None),
    library: Optional[str] = Query(None),
    protocol: Optional[str] = Query(None),
    classification: Optional[str] = Query(None),
    service_category: Optional[str] = Query(None),
    evidence_state: Optional[str] = Query(None),
    relationship_state: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    is_third_party: Optional[bool] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """Query Stage 37 frontend <-> backend relationships across multi-faceted filters."""
    _require_session(session_id)
    rows = app_comm_service.query_relationships(
        session_id,
        app=app,
        page=page,
        asset=asset,
        endpoint_host=endpoint_host,
        api_group=api_group,
        endpoint=endpoint,
        method=method,
        library=library,
        protocol=protocol,
        classification=classification,
        service_category=service_category,
        evidence_state=evidence_state,
        relationship_state=relationship_state,
        min_confidence=min_confidence,
        is_third_party=is_third_party,
        limit=limit,
        offset=offset,
    )
    return [r.model_dump(mode="json") for r in rows]


@router.get("/sessions/{session_id}/endpoints/{endpoint_key:path}/applications")
async def reverse_endpoint_applications(
    session_id: str,
    endpoint_key: str,
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """Reverse relationship view: apps, assets & call sites calling a specific backend endpoint."""
    _require_session(session_id)
    rows = app_comm_service.get_relationships_for_endpoint(session_id, endpoint_key, limit=limit, offset=offset)
    return [r.model_dump(mode="json") for r in rows]


@router.get("/sessions/{session_id}/groups")
async def list_comm_groups(
    session_id: str,
    app_id: Optional[str] = Query(None),
    third_party_only: Optional[bool] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    return [g.model_dump(mode="json") for g in app_comm_service.get_group_associations(session_id, app_id=app_id, third_party_only=third_party_only, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/third-party")
async def list_comm_third_party(
    session_id: str,
    service_category: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    return [r.model_dump(mode="json") for r in app_comm_service.get_third_party_relationships(session_id, service_category=service_category, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/flows")
async def list_comm_param_flows(
    session_id: str,
    app_id: Optional[str] = Query(None),
    endpoint: Optional[str] = Query(None),
    param_name: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    sensitivity: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    return [f.model_dump(mode="json") for f in app_comm_service.get_parameter_flows(session_id, app_id=app_id, endpoint=endpoint, param_name=param_name, location=location, sensitivity=sensitivity, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/unmatched")
async def list_comm_unmatched(
    session_id: str,
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    items = app_comm_service.get_unmatched_orphans(session_id, kind=UnmatchedKind.UNMATCHED_FRONTEND_REF.value, limit=limit, offset=offset)
    return [u.model_dump(mode="json") for u in items]


@router.get("/sessions/{session_id}/orphans")
async def list_comm_orphans(
    session_id: str,
    kind: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    target_kind = kind or UnmatchedKind.ORPHANED_BACKEND_ENDPOINT.value
    items = app_comm_service.get_unmatched_orphans(session_id, kind=target_kind, limit=limit, offset=offset)
    return [u.model_dump(mode="json") for u in items]


@router.get("/sessions/{session_id}/graph")
async def get_comm_bounded_graph(
    session_id: str,
    seed_id: Optional[str] = Query(None),
    max_nodes: int = Query(250, ge=10, le=1000),
    max_edges: int = Query(500, ge=10, le=2500),
    max_depth: int = Query(4, ge=1, le=8),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Return bounded Stage 37 subgraph projected via Stage 22 topology_service."""
    try:
        return app_comm_service.get_graph_view(
            session_id,
            seed_id=seed_id,
            max_nodes=max_nodes,
            max_edges=max_edges,
            max_depth=max_depth,
            min_confidence=min_confidence,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/diff")
async def diff_comm_snapshots(
    req: AppCommDiffRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Compare two Stage 37 communication snapshots or sessions deterministically."""
    try:
        rep = (
            app_comm_service.compare_sessions(req.baseline_id, req.current_id)
            if req.by_sessions
            else app_comm_service.compare_snapshots(req.baseline_id, req.current_id)
        )
        return rep.model_dump(mode="json")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/sessions/{session_id}/export")
async def export_comm_session(
    session_id: str,
    fmt: str = Query("json", description="Export format: json, markdown, html, csv"),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Export Stage 37 dossier safely with X-Content-Type-Options: nosniff."""
    try:
        rendered = app_comm_service.export_session(session_id, fmt=fmt)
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
