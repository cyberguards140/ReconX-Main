"""
ReconX Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution REST API.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.evolution import (
    DEFAULT_COMPARISON_RULES,
    EVOLUTION_PROFILES,
    MANDATORY_EVOLUTION_GUARDS,
    SnapshotCompleteness,
    evolution_service,
    get_stage45_parameter_schema,
)
from reconx.core.evolution.security import redact_secrets_from_text, validate_snapshot_id

router = APIRouter(tags=["evolution"])


class SnapshotCreateRequest(BaseModel):
    workspace_id: str = Field(default="default")
    target_scope: str = Field(default="default")
    scope_definition_ref: str = Field(default="default")
    collection_status: str = Field(default="completed")
    completeness_override: Optional[str] = None
    execution_id: Optional[str] = None
    collection_id: Optional[str] = None
    entities: Optional[List[Dict[str, Any]]] = None
    relationships: Optional[List[Dict[str, Any]]] = None
    source_statuses: Optional[List[Dict[str, Any]]] = None
    source_tools: Optional[List[str]] = None
    external_providers: Optional[List[str]] = None
    enabled_stages: Optional[List[str]] = None
    unavailable_tools: Optional[List[str]] = None
    rate_limited_providers: Optional[List[str]] = None
    timed_out_sources: Optional[List[str]] = None
    disabled_stages: Optional[List[str]] = None
    errors: Optional[List[str]] = None
    collection_started_at: Optional[datetime] = None
    collection_ended_at: Optional[datetime] = None


class SnapshotCompareRequest(BaseModel):
    workspace_id: str = Field(default="default")
    baseline_snapshot_id: Optional[str] = None
    current_snapshot_id: Optional[str] = None
    profile: str = Field(default="latest_compatible_diff")
    dry_run: bool = False
    entity_focus: Optional[str] = None
    app_focus: Optional[str] = None
    explicit_options: Dict[str, Any] = Field(default_factory=dict)


class ChangeReverseRequest(BaseModel):
    workspace_id: str = Field(default="default")
    new_status: str = Field(..., pattern="^(active|superseded|reversed)$")
    rationale: str = Field(default="Operator assessment update")


class BackfillRunRequest(BaseModel):
    workspace_id: str = Field(default="default")
    target_scope: str = Field(default="default")
    profile: str = Field(default="dry_run_backfill")
    dry_run: bool = True
    resume_job_id: Optional[str] = None
    explicit_options: Dict[str, Any] = Field(default_factory=dict)


@router.get("/profiles")
def get_profiles(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    schema = get_stage45_parameter_schema()
    return {
        "profiles": EVOLUTION_PROFILES,
        "schema": schema.model_dump(mode="json"),
        "mandatory_guards": sorted(MANDATORY_EVOLUTION_GUARDS),
    }


@router.get("/overview")
def get_overview(
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return evolution_service.get_overview(workspace_id=workspace_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/rules")
def list_rules(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    return {"total": len(DEFAULT_COMPARISON_RULES), "items": DEFAULT_COMPARISON_RULES}


@router.get("/snapshots")
def list_snapshots(
    workspace_id: str = Query("default"),
    target_scope: Optional[str] = Query(None),
    completeness_state: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        snaps = evolution_service.list_snapshots(
            workspace_id=workspace_id,
            target_scope=target_scope,
            completeness_state=completeness_state,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"total": len(snaps), "items": [s.model_dump(mode="json") for s in snaps]}


@router.get("/snapshots/{snapshot_id}")
def get_snapshot_detail(
    snapshot_id: str,
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        validate_snapshot_id(snapshot_id)
        detail = evolution_service.get_snapshot_detail(snapshot_id, workspace_id=workspace_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not detail:
        raise HTTPException(status_code=404, detail="Snapshot not found in workspace")
    return detail


@router.post("/snapshots")
def create_snapshot(
    req: SnapshotCreateRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    override_enum: Optional[SnapshotCompleteness] = None
    if req.completeness_override:
        try:
            override_enum = SnapshotCompleteness(req.completeness_override.strip().lower())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid completeness_override: {exc}")
    try:
        snap = evolution_service.create_snapshot(
            workspace_id=req.workspace_id,
            target_scope=req.target_scope,
            entities=req.entities,
            relationships=req.relationships,
            source_statuses=req.source_statuses,
            collection_status=req.collection_status,
            completeness_override=override_enum,
            scope_definition_ref=req.scope_definition_ref,
            collection_id=req.collection_id,
            execution_id=req.execution_id,
            source_tools=req.source_tools,
            external_providers=req.external_providers,
            enabled_stages=req.enabled_stages,
            unavailable_tools=req.unavailable_tools,
            rate_limited_providers=req.rate_limited_providers,
            timed_out_sources=req.timed_out_sources,
            disabled_stages=req.disabled_stages,
            errors=req.errors,
            collection_started_at=req.collection_started_at,
            collection_ended_at=req.collection_ended_at,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"snapshot": snap.model_dump(mode="json")}


@router.post("/compare")
def compare_snapshots(
    req: SnapshotCompareRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        return evolution_service.compare_snapshots(
            workspace_id=req.workspace_id,
            baseline_snapshot_id=req.baseline_snapshot_id,
            current_snapshot_id=req.current_snapshot_id,
            profile=req.profile,
            explicit_overrides=req.explicit_options,
            dry_run=req.dry_run,
            entity_focus=req.entity_focus,
            app_focus=req.app_focus,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/comparisons")
def list_comparisons(
    workspace_id: str = Query("default"),
    limit: int = Query(50, ge=1, le=500),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        items = evolution_service.list_comparisons(workspace_id=workspace_id, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"total": len(items), "items": [c.model_dump(mode="json") for c in items]}


@router.get("/comparisons/{comparison_id}/graph-delta")
def get_graph_delta(
    comparison_id: str,
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        validate_snapshot_id(comparison_id)
        gd = evolution_service.get_graph_delta(comparison_id, workspace_id=workspace_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not gd:
        raise HTTPException(status_code=404, detail="Graph delta not found for comparison")
    return gd


@router.get("/changes")
def list_changes(
    workspace_id: str = Query("default"),
    comparison_id: Optional[str] = Query(None),
    change_family: Optional[str] = Query(None),
    change_type: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    priority_class: Optional[str] = Query(None),
    query: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        res = evolution_service.query_changes(
            workspace_id=workspace_id,
            comparison_id=comparison_id,
            change_family=change_family,
            change_type=change_type,
            entity_type=entity_type,
            priority_class=priority_class,
            query=query,
            min_confidence=min_confidence,
            limit=limit,
            offset=offset,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "workspace_id": res["workspace_id"],
        "total": res["total"],
        "limit": res["limit"],
        "offset": res["offset"],
        "items": [c.model_dump(mode="json") for c in res["items"]],
    }


@router.get("/changes/{change_id}")
def get_change_detail(
    change_id: str,
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        validate_snapshot_id(change_id)
        detail = evolution_service.get_change_detail(change_id, workspace_id=workspace_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not detail:
        raise HTTPException(status_code=404, detail="Change event not found in workspace")
    return detail


@router.post("/changes/{change_id}/reverse")
def reverse_change_assessment(
    change_id: str,
    req: ChangeReverseRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        validate_snapshot_id(change_id)
        return evolution_service.reverse_assessment(
            change_id,
            workspace_id=req.workspace_id,
            new_status=req.new_status,
            actor=getattr(current_user, "username", "operator"),
            rationale=req.rationale,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/timeline")
def get_entity_timeline(
    entity: str = Query(..., min_length=1, max_length=256),
    workspace_id: str = Query("default"),
    limit: int = Query(200, ge=1, le=500),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return evolution_service.get_entity_timeline(entity, workspace_id=workspace_id, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/backfill")
def trigger_backfill(
    req: BackfillRunRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        job = evolution_service.run_backfill(
            workspace_id=req.workspace_id,
            target_scope=req.target_scope,
            profile=req.profile,
            dry_run=req.dry_run,
            explicit_overrides=req.explicit_options,
            resume_job_id=req.resume_job_id,
        )
        return {"job": job.model_dump(mode="json")}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/jobs")
def list_jobs(
    workspace_id: str = Query("default"),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        jobs = evolution_service.list_jobs(workspace_id=workspace_id, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"total": len(jobs), "items": [j.model_dump(mode="json") for j in jobs]}


@router.post("/jobs/{job_id}/cancel")
def cancel_job(
    job_id: str,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    if not evolution_service.cancel_job(job_id):
        raise HTTPException(status_code=404, detail="Evolution job not found")
    return {"job_id": job_id, "cancelled": True}


@router.get("/export")
def export_report(
    workspace_id: str = Query("default"),
    fmt: str = Query("json", pattern="^(json|markdown|md|html|csv)$"),
    current_user: User = Depends(get_current_user),
) -> Response:
    try:
        txt = redact_secrets_from_text(evolution_service.export_report(workspace_id=workspace_id, fmt=fmt))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    media = {
        "json": "application/json",
        "markdown": "text/markdown",
        "md": "text/markdown",
        "html": "text/html",
        "csv": "text/csv",
    }.get(fmt.lower(), "text/plain")
    return Response(content=txt, media_type=media)
