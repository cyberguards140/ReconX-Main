"""
ReconX Stage 41 — Technology Lifecycle, Version Intelligence & Support Status REST API Routes.

Follows ReconX authentication conventions (`get_current_user` on reads, `require_operator`
on evaluations, dataset imports, external refreshes, and cancellations), enforces SSRF & secret
redaction, and serves exports with `X-Content-Type-Options: nosniff`.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.tech_lifecycle.catalogue import STAGE41_PROFILES, get_stage41_parameter_schema
from reconx.core.tech_lifecycle.models import TechLifecycleSession
from reconx.core.tech_lifecycle.service import tech_lifecycle_service
from reconx.core.tech_lifecycle.version_engine import LifecycleVersionEngine


router = APIRouter(prefix="", tags=["tech-lifecycle"])


class LifecycleEvaluateRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=512)
    profile: str = Field(default="passive_local_only")
    stage38_session_id: Optional[str] = None
    stage39_session_id: Optional[str] = None
    stage37_session_id: Optional[str] = None
    raw_detections: List[Dict[str, Any]] = Field(default_factory=list, max_length=1000)
    explicit_options: Dict[str, Any] = Field(default_factory=dict)
    dry_run: bool = False


class DatasetImportRequest(BaseModel):
    raw_json: str = Field(..., min_length=2, max_length=5_000_000)
    source_label: str = Field(default="api_dataset_import", max_length=256)


class ExternalRefreshRequest(BaseModel):
    product_ids: List[str] = Field(default_factory=list)
    source_ids: List[str] = Field(default_factory=list)
    confirm_external_disclosure: bool = False


class VersionCompareRequest(BaseModel):
    detected: str = Field(..., min_length=1, max_length=256)
    latest: str = Field(..., min_length=1, max_length=256)
    scheme: Optional[str] = None


class LifecycleDiffRequest(BaseModel):
    baseline_session_id: str = Field(..., min_length=1)
    current_session_id: str = Field(..., min_length=1)


def _require_session(session_id: str) -> TechLifecycleSession:
    sess = tech_lifecycle_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lifecycle evaluation session not found")
    return sess


@router.get("/profiles")
async def get_lifecycle_profiles(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    """Return Stage 41 profiles and complete 52-parameter schema."""
    schema = get_stage41_parameter_schema()
    return {
        "profiles": STAGE41_PROFILES,
        "schema_summary": {
            "tool_id": schema.tool_id,
            "version": schema.version,
            "total_parameters": schema.total_parameters,
            "boolean_count": schema.boolean_count,
            "non_boolean_count": schema.non_boolean_count,
            "supported_count": schema.supported_count,
            "groups": schema.groups,
        },
        "parameters": {k: v.model_dump(mode="json") for k, v in schema.parameters.items()},
    }


@router.get("/catalogue")
async def list_vendor_product_catalogue(
    category: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    prods = tech_lifecycle_service.list_products(category=category, search=search)
    return {"total": len(prods), "products": [p.model_dump(mode="json") for p in prods]}


@router.get("/catalogue/{product_id}")
async def get_product_lifecycle_detail(
    product_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    det = tech_lifecycle_service.get_product_detail(product_id)
    if not det:
        raise HTTPException(status_code=404, detail="Product not found in lifecycle catalogue")
    return det


@router.get("/providers")
async def list_lifecycle_providers(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    return {"providers": tech_lifecycle_service.list_lifecycle_providers()}


@router.get("/refresh-history")
async def get_refresh_history(
    limit: int = Query(default=30, ge=1, le=200),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return {"refreshes": tech_lifecycle_service.list_refresh_history(limit=limit)}


@router.post("/import-dataset")
async def import_lifecycle_dataset(
    body: DatasetImportRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        return tech_lifecycle_service.import_local_dataset(body.raw_json, source_label=body.source_label)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/refresh")
async def refresh_lifecycle_sources(
    body: ExternalRefreshRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    recs = await tech_lifecycle_service.refresh_external_sources_async(
        product_ids=body.product_ids or None,
        source_ids=body.source_ids or None,
        confirm_external_disclosure=body.confirm_external_disclosure,
    )
    return {"refreshes": [r.model_dump(mode="json") for r in recs]}


@router.post("/compare-versions")
async def compare_versions_endpoint(
    body: VersionCompareRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    det = LifecycleVersionEngine.parse_version(body.detected, version_scheme_hint=body.scheme)
    outcome, expl = LifecycleVersionEngine.compare_versions(det, body.latest)
    return {
        "detected_parsed": det.model_dump(mode="json"),
        "latest": body.latest,
        "outcome": outcome.value,
        "explanation": expl,
    }


@router.post("/dry-run")
async def dry_run_lifecycle_plan(
    body: LifecycleEvaluateRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = await tech_lifecycle_service.evaluate_target_async(
        body.target,
        profile=body.profile,
        stage38_session_id=body.stage38_session_id,
        stage39_session_id=body.stage39_session_id,
        stage37_session_id=body.stage37_session_id,
        raw_detections=body.raw_detections,
        explicit_overrides=body.explicit_options,
        dry_run=True,
    )
    return sess.model_dump(mode="json")


@router.post("/evaluate")
async def evaluate_lifecycle(
    body: LifecycleEvaluateRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        sess = await tech_lifecycle_service.evaluate_target_async(
            body.target,
            profile=body.profile,
            stage38_session_id=body.stage38_session_id,
            stage39_session_id=body.stage39_session_id,
            stage37_session_id=body.stage37_session_id,
            raw_detections=body.raw_detections,
            explicit_overrides=body.explicit_options,
            dry_run=body.dry_run,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return sess.model_dump(mode="json")


@router.get("/sessions")
async def list_lifecycle_sessions(
    target: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return {"sessions": tech_lifecycle_service.list_sessions(target=target, limit=limit)}


@router.get("/sessions/{session_id}")
async def get_lifecycle_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return _require_session(session_id).model_dump(mode="json")


@router.post("/sessions/{session_id}/cancel")
async def cancel_lifecycle_session(
    session_id: str,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    ok = tech_lifecycle_service.cancel_session(session_id)
    return {"session_id": session_id, "cancelled": ok}


@router.get("/sessions/{session_id}/evaluations")
async def get_session_evaluations(
    session_id: str,
    category: Optional[str] = Query(default=None),
    vendor: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    min_confidence: Optional[float] = Query(default=None, ge=0.0, le=1.0),
    has_conflict: Optional[bool] = Query(default=None),
    only_unknown: bool = Query(default=False),
    limit: int = Query(default=200, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    _require_session(session_id)
    rows = tech_lifecycle_service.query_evaluations(
        session_id,
        category=category,
        vendor=vendor,
        status=status_filter,
        search=search,
        min_confidence=min_confidence,
        has_conflict=has_conflict,
        only_unknown=only_unknown,
    )
    sliced = rows[offset : offset + limit]
    return {"session_id": session_id, "total": len(rows), "evaluations": [e.model_dump(mode="json") for e in sliced]}


@router.get("/sessions/{session_id}/timeline")
async def get_session_timeline(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    events = [
        {
            "product_name": e.product_name,
            "version": e.normalized_version,
            "lifecycle_status": e.lifecycle_status.value,
            "initial_release_date": e.initial_release_date,
            "standard_support_end": e.standard_support_end,
            "maintenance_support_end": e.maintenance_support_end,
            "security_support_end": e.security_support_end,
            "extended_support_end": e.extended_support_end,
            "eol_announced_date": e.eol_announced_date,
            "eol_date": e.eol_date,
            "date_confidence": e.date_confidence.value,
        }
        for e in sess.evaluations
    ]
    return {"session_id": session_id, "timeline": events}


@router.get("/sessions/{session_id}/conflicts")
async def get_session_conflicts(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    return {"session_id": session_id, "conflicts": [c.model_dump(mode="json") for c in sess.conflicts]}


@router.get("/sessions/{session_id}/unknowns")
async def get_session_unknowns(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    rows = tech_lifecycle_service.query_evaluations(session_id, only_unknown=True)
    return {"session_id": session_id, "unknowns": [e.model_dump(mode="json") for e in rows]}


@router.get("/sessions/{session_id}/provenance")
async def get_session_provenance(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    return {"session_id": session_id, "provenance": [p.model_dump(mode="json") for p in sess.provenance]}


@router.post("/diff")
async def diff_lifecycle_sessions(
    body: LifecycleDiffRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        rep = tech_lifecycle_service.diff_sessions(body.baseline_session_id, body.current_session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return rep.model_dump(mode="json")


@router.get("/sessions/{session_id}/export")
async def export_lifecycle_session(
    session_id: str,
    report_kind: str = Query(default="all"),
    fmt: str = Query(default="json"),
    current_user: User = Depends(get_current_user),
) -> Response:
    try:
        rendered = tech_lifecycle_service.export_session(session_id, fmt=fmt, report_kind=report_kind)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    mt = {
        "json": "application/json",
        "markdown": "text/markdown",
        "md": "text/markdown",
        "html": "text/html",
        "csv": "text/csv",
    }.get(fmt.lower(), "text/plain")
    return Response(content=rendered, media_type=mt, headers={"X-Content-Type-Options": "nosniff"})
