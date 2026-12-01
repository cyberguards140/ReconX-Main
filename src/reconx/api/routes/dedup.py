"""
ReconX Stage 43 — Universal Deduplication & Intelligence Identity Management REST API.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.deduplication import (
    DEDUP_PROFILES,
    MANDATORY_DEDUP_GUARDS,
    dedup_service,
    get_stage43_parameter_schema,
)
from reconx.core.deduplication.security import redact_secrets_from_text

router = APIRouter(tags=["deduplication"])


class NormalizeRequest(BaseModel):
    entity_type: str
    raw_value: str
    attributes: Dict[str, Any] = Field(default_factory=dict)


class IngestRequest(BaseModel):
    workspace_id: str = Field(default="default")
    target_scope: str = Field(default="default")
    source_stage: str = Field(default="api")
    source_tool: str = Field(default="api")
    source_record_id: Optional[str] = None
    entity_type: str
    raw_value: str
    attributes: Dict[str, Any] = Field(default_factory=dict)
    evidence_ref: Optional[str] = None
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)


class MergePreviewRequest(BaseModel):
    workspace_id: str = Field(default="default")
    left_canonical_id: str
    right_canonical_id: str
    policy: str = Field(default="highest_confidence_then_oldest")


class MergeConfirmRequest(BaseModel):
    workspace_id: str = Field(default="default")
    left_canonical_id: str
    right_canonical_id: str
    confirm: bool = False
    reason: str = Field(default="Operator-confirmed merge")
    policy: str = Field(default="highest_confidence_then_oldest")
    candidate_id: Optional[str] = None


class RollbackRequest(BaseModel):
    workspace_id: str = Field(default="default")
    reason: str = Field(default="Operator rollback")


class ReconcileRequest(BaseModel):
    workspace_id: str = Field(default="default")
    profile: str = Field(default="incremental_strict")
    dry_run: bool = False
    resume_job_id: Optional[str] = None
    explicit_options: Dict[str, Any] = Field(default_factory=dict)


@router.get("/profiles")
def get_profiles(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    schema = get_stage43_parameter_schema()
    return {
        "profiles": DEDUP_PROFILES,
        "schema": schema.model_dump(mode="json"),
        "mandatory_guards": sorted(MANDATORY_DEDUP_GUARDS),
    }


@router.get("/overview")
def get_overview(
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return dedup_service.get_overview(workspace_id=workspace_id)


@router.get("/entities")
def list_or_search_entities(
    workspace_id: str = Query("default"),
    query: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    source_tool: Optional[str] = Query(None),
    duplicate_only: bool = Query(False),
    unresolved_only: bool = Query(False),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return dedup_service.search(
        workspace_id=workspace_id,
        query=query,
        entity_type=entity_type,
        source_tool=source_tool,
        duplicate_only=duplicate_only,
        unresolved_only=unresolved_only,
        min_confidence=min_confidence,
        limit=limit,
        offset=offset,
    )


@router.get("/entities/{canonical_id}")
def get_entity_detail(
    canonical_id: str,
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    bundle = dedup_service.get_entity(canonical_id, workspace_id=workspace_id)
    if not bundle:
        raise HTTPException(status_code=404, detail=f"Entity '{canonical_id}' not found.")
    return bundle.model_dump(mode="json")


@router.get("/entities/{canonical_id}/observations")
def get_entity_observations(
    canonical_id: str,
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    return [o.model_dump(mode="json") for o in dedup_service.repository.get_observations_for_entity(canonical_id, workspace_id=workspace_id)]


@router.get("/entities/{canonical_id}/aliases")
def get_entity_aliases(
    canonical_id: str,
    workspace_id: str = Query("default"),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    bundle = dedup_service.get_entity(canonical_id, workspace_id=workspace_id)
    if not bundle:
        raise HTTPException(status_code=404, detail=f"Entity '{canonical_id}' not found.")
    return [a.model_dump(mode="json") for a in bundle.aliases]


@router.post("/normalize")
def normalize_preview(
    body: NormalizeRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return dedup_service.inspect_normalization(body.entity_type, body.raw_value, body.attributes).model_dump(mode="json")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/ingest")
def ingest_observation(
    body: IngestRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        return dedup_service.ingest_observation(body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/candidates")
def list_candidates(
    workspace_id: str = Query("default"),
    status: Optional[str] = Query("pending"),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    return [c.model_dump(mode="json") for c in dedup_service.list_candidates(workspace_id=workspace_id, status=status, limit=limit)]


@router.post("/candidates/{candidate_id}/reject")
def reject_candidate(
    candidate_id: str,
    workspace_id: str = Query("default"),
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    dedup_service.reject_candidate(candidate_id, workspace_id=workspace_id, actor=current_user.username)
    return {"candidate_id": candidate_id, "review_status": "rejected_distinct"}


@router.post("/merge/preview")
def preview_merge(
    body: MergePreviewRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return dedup_service.preview_manual_merge(
            body.left_canonical_id, body.right_canonical_id, workspace_id=body.workspace_id, policy=body.policy
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/merge/confirm")
def confirm_merge(
    body: MergeConfirmRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        return dedup_service.confirm_manual_merge(
            body.left_canonical_id,
            body.right_canonical_id,
            workspace_id=body.workspace_id,
            confirm=body.confirm,
            actor=current_user.username,
            reason=body.reason,
            policy=body.policy,
            candidate_id=body.candidate_id,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/decisions/{decision_id}/rollback")
def rollback_decision(
    decision_id: str,
    body: RollbackRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        return dedup_service.rollback_decision(
            decision_id, workspace_id=body.workspace_id, actor=current_user.username, reason=body.reason
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/reconcile")
async def run_reconcile(
    body: ReconcileRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    ov = dict(body.explicit_options)
    ov["workspace_id"] = body.workspace_id
    job = await dedup_service.run_reconciliation_async(
        profile=body.profile, explicit_overrides=ov, dry_run=body.dry_run, resume_job_id=body.resume_job_id
    )
    return job.model_dump(mode="json")


@router.post("/reconcile/preview")
async def preview_reconcile(
    body: ReconcileRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    ov = dict(body.explicit_options)
    ov["workspace_id"] = body.workspace_id
    job = await dedup_service.run_reconciliation_async(profile=body.profile, explicit_overrides=ov, dry_run=True)
    return job.model_dump(mode="json")


@router.get("/jobs")
def list_jobs(
    workspace_id: str = Query("default"),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    return [j.model_dump(mode="json") for j in dedup_service.list_jobs(workspace_id=workspace_id, limit=limit)]


@router.get("/jobs/{job_id}")
def get_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    j = dedup_service.repository.get_job(job_id)
    if not j:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return j.model_dump(mode="json")


@router.post("/jobs/{job_id}/cancel")
def cancel_job(
    job_id: str,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    if not dedup_service.cancel_job(job_id):
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return {"job_id": job_id, "cancelled": True}


@router.get("/unresolved")
def list_unresolved(
    workspace_id: str = Query("default"),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    return dedup_service.list_unresolved(workspace_id=workspace_id, limit=limit)


@router.get("/conflicts")
def list_conflicts(
    workspace_id: str = Query("default"),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    return [c.model_dump(mode="json") for c in dedup_service.list_conflicts(workspace_id=workspace_id, limit=limit)]


@router.get("/export")
def export_report(
    workspace_id: str = Query("default"),
    fmt: str = Query("json"),
    current_user: User = Depends(get_current_user),
) -> Response:
    raw = dedup_service.export_report(workspace_id=workspace_id, fmt=fmt)
    f = fmt.strip().lower()
    ctype = (
        "application/json" if f == "json" else
        "text/markdown" if f in ("md", "markdown") else
        "text/html" if f in ("html", "htm") else
        "text/csv"
    )
    ext = "md" if f in ("md", "markdown") else f
    return Response(
        content=redact_secrets_from_text(raw),
        media_type=ctype,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": f'attachment; filename="stage43_dedup_{workspace_id}.{ext}"',
        },
    )
