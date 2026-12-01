"""
ReconX Stage 44 — Cross-Source Intelligence Correlation & Unified Relationship Analysis REST API.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.correlation import (
    CORRELATION_PROFILES,
    GraphQueryParams,
    MANDATORY_CORRELATION_GUARDS,
    correlation_service,
    get_stage44_parameter_schema,
)
from reconx.core.correlation.security import redact_secrets_from_text
from reconx.core.database.models import User

router = APIRouter(tags=["correlation"])


class CorrelationRunRequest(BaseModel):
    workspace_id: str = Field(default="default")
    profile: str = Field(default="incremental_strict")
    target_scope: Optional[str] = None
    dry_run: bool = False
    entity_focus: Optional[str] = None
    app_focus: Optional[str] = None
    resume_job_id: Optional[str] = None
    explicit_options: Dict[str, Any] = Field(default_factory=dict)


class GraphExpandRequest(BaseModel):
    workspace_id: str = Field(default="default")
    seed_canonical_id: Optional[str] = None
    max_depth: int = Field(default=2, ge=1, le=5)
    max_nodes: int = Field(default=150, ge=1, le=500)
    max_edges: int = Field(default=300, ge=1, le=1500)
    relationship_types: list[str] = Field(default_factory=list)
    epistemic_classes: list[str] = Field(default_factory=list)
    min_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    source_tool: Optional[str] = None
    time_window_days: Optional[int] = Field(default=None, ge=1, le=3650)
    include_tool_ecosystem: bool = False


class RuleConfigureRequest(BaseModel):
    enabled: bool


class ConflictResolveRequest(BaseModel):
    workspace_id: str = Field(default="default")
    new_state: str = Field(...)
    rationale: str = Field(default="Operator resolution")


@router.get("/profiles")
def get_profiles(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    schema = get_stage44_parameter_schema()
    return {
        "profiles": CORRELATION_PROFILES,
        "schema": schema.model_dump(mode="json"),
        "mandatory_guards": sorted(MANDATORY_CORRELATION_GUARDS),
    }


@router.get("/overview")
def get_overview(
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return correlation_service.get_overview(workspace_id=workspace_id)


@router.get("/relationships")
def list_relationships(
    workspace_id: str = Query("default"),
    query: Optional[str] = Query(None),
    relationship_type: Optional[str] = Query(None),
    epistemic_class: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    source_tool: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    max_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    min_independent_sources: Optional[int] = Query(None, ge=1),
    has_conflicts: Optional[bool] = Query(None),
    include_tool_ecosystem: bool = Query(True),
    since_days: Optional[int] = Query(None, ge=1, le=3650),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    res = correlation_service.search(
        workspace_id=workspace_id,
        query=query,
        relationship_type=relationship_type,
        epistemic_class=epistemic_class,
        entity_type=entity_type,
        source_tool=source_tool,
        min_confidence=min_confidence,
        max_confidence=max_confidence,
        min_independent_sources=min_independent_sources,
        has_conflicts=has_conflicts,
        include_tool_ecosystem=include_tool_ecosystem,
        since_days=since_days,
        limit=limit,
        offset=offset,
    )
    return {
        "workspace_id": res["workspace_id"],
        "total": res["total"],
        "limit": res["limit"],
        "offset": res["offset"],
        "items": [r.model_dump(mode="json") for r in res["items"]],
    }


@router.get("/relationships/{relationship_id}")
def get_relationship_detail(
    relationship_id: str,
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    detail = correlation_service.get_relationship(relationship_id, workspace_id=workspace_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Relationship not found in workspace")
    return detail


@router.get("/relationships/{relationship_id}/evidence")
def get_relationship_evidence(
    relationship_id: str,
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    detail = correlation_service.get_relationship(relationship_id, workspace_id=workspace_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Relationship not found in workspace")
    return {
        "relationship_id": relationship_id,
        "evidence": detail["evidence"],
        "assessments": detail["assessments"],
        "related_conflicts": detail["related_conflicts"],
    }


@router.get("/graph")
def get_relationship_graph(
    workspace_id: str = Query("default"),
    seed: Optional[str] = Query(None),
    max_depth: int = Query(2, ge=1, le=5),
    max_nodes: int = Query(150, ge=1, le=500),
    max_edges: int = Query(300, ge=1, le=1500),
    relationship_type: Optional[str] = Query(None),
    epistemic_class: Optional[str] = Query(None),
    min_confidence: float = Query(0.0, ge=0.0, le=1.0),
    source_tool: Optional[str] = Query(None),
    time_window_days: Optional[int] = Query(None, ge=1, le=3650),
    include_tool_ecosystem: bool = Query(False),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return correlation_service.query_graph(
        GraphQueryParams(
            workspace_id=workspace_id,
            seed_canonical_id=seed,
            max_depth=max_depth,
            max_nodes=max_nodes,
            max_edges=max_edges,
            relationship_types=[x for x in (relationship_type or "").split(",") if x],
            epistemic_classes=[x for x in (epistemic_class or "").split(",") if x],
            min_confidence=min_confidence,
            source_tool=source_tool,
            time_window_days=time_window_days,
            include_tool_ecosystem=include_tool_ecosystem,
        )
    )


@router.post("/graph/expand")
def expand_relationship_graph(
    req: GraphExpandRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return correlation_service.query_graph(GraphQueryParams(**req.model_dump()))


@router.get("/views/application")
def get_application_view(
    workspace_id: str = Query("default"),
    app: str = Query(""),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return correlation_service.get_application_view(workspace_id=workspace_id, app_query=app)


@router.get("/views/infrastructure")
def get_infrastructure_view(
    workspace_id: str = Query("default"),
    subject: str = Query(""),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return correlation_service.get_infrastructure_view(workspace_id=workspace_id, subject_query=subject)


@router.get("/views/cross-application")
def get_cross_application_view(
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return correlation_service.get_cross_application_view(workspace_id=workspace_id)


@router.get("/rules")
def list_rules(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    rules = correlation_service.list_rules()
    return {"total": len(rules), "rules": [r.model_dump(mode="json") for r in rules]}


@router.post("/rules/{rule_id}/configure")
def configure_rule(
    rule_id: str,
    req: RuleConfigureRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    if not correlation_service.set_rule_enabled(rule_id, req.enabled):
        raise HTTPException(status_code=404, detail="Correlation rule not found")
    return {"rule_id": rule_id, "enabled": req.enabled, "actor": getattr(current_user, "username", "operator")}


@router.post("/run")
def run_correlation(
    req: CorrelationRunRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        job = correlation_service.run_correlation(
            workspace_id=req.workspace_id,
            profile=req.profile,
            target_scope=req.target_scope,
            dry_run=req.dry_run,
            entity_focus=req.entity_focus,
            app_focus=req.app_focus,
            resume_job_id=req.resume_job_id,
            explicit_overrides=req.explicit_options,
        )
        return job.model_dump(mode="json")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/jobs")
def list_jobs(
    workspace_id: str = Query("default"),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    jobs = correlation_service.list_jobs(workspace_id=workspace_id, limit=limit)
    return {"total": len(jobs), "items": [j.model_dump(mode="json") for j in jobs]}


@router.get("/jobs/{job_id}")
def get_job_status(
    job_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    job = correlation_service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Correlation job not found")
    return job.model_dump(mode="json")


@router.post("/jobs/{job_id}/cancel")
def cancel_job(
    job_id: str,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    if not correlation_service.cancel_job(job_id):
        raise HTTPException(status_code=404, detail="Correlation job not found")
    return {"job_id": job_id, "cancelled": True}


@router.get("/conflicts")
def list_conflicts(
    workspace_id: str = Query("default"),
    resolution_state: Optional[str] = Query(None),
    conflict_kind: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    items = correlation_service.list_conflicts(
        workspace_id=workspace_id,
        resolution_state=resolution_state,
        conflict_kind=conflict_kind,
        limit=limit,
    )
    return {"total": len(items), "items": [c.model_dump(mode="json") for c in items]}


@router.get("/conflicts/{conflict_id}")
def get_conflict_detail(
    conflict_id: str,
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    items = correlation_service.list_conflicts(workspace_id=workspace_id, limit=500)
    for c in items:
        if c.conflict_id == conflict_id:
            return c.model_dump(mode="json")
    raise HTTPException(status_code=404, detail="Conflict not found in workspace")


@router.post("/conflicts/{conflict_id}/resolve")
def resolve_conflict(
    conflict_id: str,
    req: ConflictResolveRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        rec = correlation_service.resolve_conflict(
            conflict_id,
            workspace_id=req.workspace_id,
            new_state=req.new_state,
            actor=getattr(current_user, "username", "operator"),
            rationale=req.rationale,
        )
        return rec.model_dump(mode="json")
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/history")
def list_history(
    workspace_id: str = Query("default"),
    relationship_id: Optional[str] = Query(None),
    event_type: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    evs = correlation_service.list_history(
        workspace_id=workspace_id,
        relationship_id=relationship_id,
        event_type=event_type,
        limit=limit,
    )
    return {"total": len(evs), "items": [e.model_dump(mode="json") for e in evs]}


@router.get("/history/compare")
def compare_history_snapshots(
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return correlation_service.compare_snapshots(workspace_id=workspace_id)


@router.get("/export")
def export_report(
    workspace_id: str = Query("default"),
    fmt: str = Query("json", pattern="^(json|markdown|md|html|csv)$"),
    current_user: User = Depends(get_current_user),
) -> Response:
    txt = redact_secrets_from_text(correlation_service.export_report(workspace_id=workspace_id, fmt=fmt))
    media = {
        "json": "application/json",
        "markdown": "text/markdown",
        "md": "text/markdown",
        "html": "text/html",
        "csv": "text/csv",
    }.get(fmt.lower(), "text/plain")
    return Response(content=txt, media_type=media)
