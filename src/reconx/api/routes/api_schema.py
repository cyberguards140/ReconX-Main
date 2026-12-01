"""
ReconX Stage 35 — OpenAPI / Swagger / API Schema Intelligence REST API Routes.

All endpoints enforce ReconX authentication/authorization dependencies
(`get_current_user` for reads, `require_operator` for execution/import/mutations)
and respect `RECONX_DEV_AUTO_LOGIN` conventions consistently across the application.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.api_schema.catalogue import (
    STAGE35_PROFILES,
    get_stage35_parameter_schema,
)
from reconx.core.api_schema.models import (
    ApiSchemaConfig,
    SourceKind,
)
from reconx.core.api_schema.security import BoundedParseError
from reconx.core.api_schema.service import api_schema_service
from reconx.core.database.models import User


router = APIRouter(prefix="", tags=["api-schema"])


class ApiSchemaDiscoverRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=512)
    profile: str = Field(default="passive_local")
    spec_urls: List[str] = Field(default_factory=list, max_length=100)
    local_files: List[str] = Field(default_factory=list, max_length=50)
    stage34_session_id: Optional[str] = None
    explicit_options: Dict[str, Any] = Field(default_factory=dict)


class ApiSchemaImportRequest(BaseModel):
    target: str = Field(default="inline", max_length=512)
    profile: str = Field(default="passive_local")
    source_label: str = Field(default="inline-spec.json", max_length=512)
    raw_content: Optional[str] = None
    file_path: Optional[str] = None
    base_import_dir: Optional[str] = None
    stage34_session_id: Optional[str] = None
    explicit_options: Dict[str, Any] = Field(default_factory=dict)


class ApiSchemaDiffRequest(BaseModel):
    baseline_id: str = Field(..., min_length=1)
    current_id: str = Field(..., min_length=1)
    by_sessions: bool = False


@router.get("/profiles")
async def list_schema_profiles(
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Return Stage 35 configuration profiles and authoritative tri-state parameter catalogue."""
    return {
        "profiles": STAGE35_PROFILES,
        "parameter_schema": get_stage35_parameter_schema().model_dump(mode="json"),
    }


@router.post("/discover")
async def discover_schemas(
    req: ApiSchemaDiscoverRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Execute Stage 35 passive-first or authorized API schema discovery and correlation."""
    try:
        sess = await api_schema_service.discover_and_analyze(
            target=req.target,
            local_files=req.local_files,
            spec_urls=req.spec_urls,
            profile=req.profile,
            explicit_overrides=req.explicit_options,
            stage34_session_id=req.stage34_session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return {
        "session_id": sess.session_id,
        "target": sess.target,
        "profile": sess.profile,
        "status": sess.status,
        **sess.summary_counts,
        "coverage": sess.coverage.model_dump(mode="json"),
        "snapshots": [s.snapshot_id for s in sess.snapshots],
        "resolved_flags": {k: v.model_dump(mode="json") for k, v in sess.config.resolved_flags.items()},
    }


@router.post("/import")
async def import_schema(
    req: ApiSchemaImportRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Import an inline JSON/YAML specification or safe local file path."""
    opts = dict(req.explicit_options)
    if req.base_import_dir is not None:
        opts["base_import_dir"] = req.base_import_dir

    try:
        if req.raw_content is not None:
            sess = api_schema_service.import_raw_specs(
                target=req.target,
                raw_specs=[(req.source_label, req.raw_content, SourceKind.INLINE)],
                profile=req.profile,
                explicit_overrides=opts,
                stage34_session_id=req.stage34_session_id,
            )
        elif req.file_path is not None:
            sess = api_schema_service.import_local_file(
                req.file_path,
                target=req.target,
                profile=req.profile,
                explicit_overrides=opts,
                stage34_session_id=req.stage34_session_id,
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide either 'raw_content' or 'file_path'.",
            )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except (FileNotFoundError, BoundedParseError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return {
        "session_id": sess.session_id,
        "target": sess.target,
        "profile": sess.profile,
        "status": sess.status,
        **sess.summary_counts,
        "coverage": sess.coverage.model_dump(mode="json"),
        "specs": [s.model_dump(mode="json", exclude={"raw_redacted_text"}) for s in sess.specs],
        "snapshots": [s.snapshot_id for s in sess.snapshots],
    }


@router.get("/sessions")
async def list_sessions(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """List Stage 35 schema intelligence sessions (paginated)."""
    return api_schema_service.list_sessions(limit=limit, offset=offset)


@router.get("/sessions/{session_id}")
async def get_session_detail(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Retrieve complete Stage 35 session inventory and validation diagnostics (secret-redacted)."""
    sess = api_schema_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schema session not found")
    return {
        "session_id": sess.session_id,
        "target": sess.target,
        "profile": sess.profile,
        "status": sess.status,
        "summary": sess.summary_counts,
        "coverage": sess.coverage.model_dump(mode="json"),
        "specs": [s.model_dump(mode="json", exclude={"raw_redacted_text"}) for s in sess.specs],
        "sources": [src.model_dump(mode="json") for src in sess.sources],
        "snapshots": [sn.model_dump(mode="json", exclude={"raw_redacted_text"}) for sn in sess.snapshots],
        "resolved_flags": {k: v.model_dump(mode="json") for k, v in sess.config.resolved_flags.items()},
        "warnings": sess.warnings,
        "created_at": sess.created_at.isoformat(),
    }


@router.post("/sessions/{session_id}/cancel")
async def cancel_session(
    session_id: str,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    ok = api_schema_service.cancel_session(session_id)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return {"session_id": session_id, "status": "cancelled"}


@router.get("/sessions/{session_id}/operations")
async def list_session_operations(
    session_id: str,
    method: Optional[str] = Query(None),
    path: Optional[str] = Query(None),
    tag: Optional[str] = Query(None),
    deprecated: Optional[bool] = Query(None),
    correlation_status: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    sess = api_schema_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schema session not found")
    ops = api_schema_service.get_operations(
        session_id,
        method=method,
        path_contains=path,
        tag=tag,
        deprecated=deprecated,
        correlation_status=correlation_status,
        limit=limit,
        offset=offset,
    )
    return [o.model_dump(mode="json") for o in ops]


@router.get("/sessions/{session_id}/components")
async def list_session_components(
    session_id: str,
    kind: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    sess = api_schema_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schema session not found")
    comps = api_schema_service.get_components(session_id, kind=kind, limit=limit, offset=offset)
    return [c.model_dump(mode="json") for c in comps]


@router.get("/sessions/{session_id}/security-schemes")
async def list_session_security_schemes(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    sess = api_schema_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schema session not found")
    return [s.model_dump(mode="json") for s in api_schema_service.get_security_schemes(session_id)]


@router.get("/sessions/{session_id}/references")
async def list_session_references(
    session_id: str,
    unresolved_only: bool = Query(False),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    sess = api_schema_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schema session not found")
    refs = api_schema_service.get_references(session_id, unresolved_only=unresolved_only, limit=limit, offset=offset)
    return [r.model_dump(mode="json") for r in refs]


@router.get("/sessions/{session_id}/coverage")
async def get_session_coverage(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = api_schema_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schema session not found")
    return {
        "session_id": sess.session_id,
        "coverage": sess.coverage.model_dump(mode="json"),
        "correlations": [c.model_dump(mode="json") for c in sess.correlations],
    }


@router.post("/diff")
async def compare_snapshots_endpoint(
    req: ApiSchemaDiffRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        report = (
            api_schema_service.compare_sessions(req.baseline_id, req.current_id)
            if req.by_sessions
            else api_schema_service.compare_snapshots(req.baseline_id, req.current_id)
        )
        return report.model_dump(mode="json")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/sessions/{session_id}/export")
async def export_session_endpoint(
    session_id: str,
    fmt: str = Query("json", description="Export format: json, markdown, html, csv"),
    current_user: User = Depends(get_current_user),
) -> Response:
    try:
        rendered = api_schema_service.export_session(session_id, fmt=fmt)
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
