"""
ReconX Stage 47 — Repository Intelligence, Exposed Metadata & Package Dependency REST API.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.repo_intel import (
    MANDATORY_REPO_GUARDS,
    REPO_INTEL_PROFILES,
    REPO_INTEL_VERSION,
    SUPPORTED_MANIFEST_FORMATS,
    RepoIntelService,
    ensure_stage47_providers_registered,
    get_stage47_parameter_schema,
    normalize_repository_reference,
)

router = APIRouter(tags=["repo-intel"])


def _service() -> RepoIntelService:
    from reconx.core.database.session import sync_engine

    return RepoIntelService(sync_engine)


class RepoAnalyzeRequest(BaseModel):
    workspace_id: str = Field(default="default", max_length=64)
    target_scope: str = Field(default="default", max_length=256)
    profile: str = Field(default="passive_safe_baseline")
    texts: List[Dict[str, Any]] = Field(default_factory=list)
    manifests: List[Dict[str, str]] = Field(default_factory=list)
    headers_observations: List[Dict[str, Any]] = Field(default_factory=list)
    sourcemap_payloads: List[Dict[str, Any]] = Field(default_factory=list)
    explicit_options: Dict[str, Any] = Field(default_factory=dict)
    include_db_passive: bool = True


class NormalizeRequest(BaseModel):
    reference: str = Field(..., min_length=3, max_length=2048)
    custom_git_hosts: List[str] = Field(default_factory=list)


@router.get("/profiles")
def get_profiles(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    sch = get_stage47_parameter_schema()
    provs = ensure_stage47_providers_registered(register_globally=False)
    return {
        "version": REPO_INTEL_VERSION,
        "profiles": REPO_INTEL_PROFILES,
        "mandatory_guards": sorted(MANDATORY_REPO_GUARDS),
        "supported_manifest_formats": list(SUPPORTED_MANIFEST_FORMATS),
        "providers": {k: v.model_dump(mode="json") for k, v in provs.items()},
        "schema": sch.model_dump(mode="json"),
    }


@router.get("/overview")
def get_overview(
    workspace_id: str = Query(default="default"),
    target_scope: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return _service().get_overview(workspace_id=workspace_id, target_scope=target_scope)


@router.get("/repositories")
def list_repositories(
    workspace_id: str = Query(default="default"),
    platform: Optional[str] = Query(default=None),
    visibility: Optional[str] = Query(default=None),
    target_scope: Optional[str] = Query(default=None),
    limit: int = Query(default=200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    rows = _service()._ensure_store().list_repositories(
        workspace_id=workspace_id,
        platform=platform,
        visibility=visibility,
        target_scope=target_scope,
        limit=limit,
    )
    return {"repositories": rows, "total": len(rows)}


@router.get("/repositories/{repo_id}")
def get_repository_detail(
    repo_id: str,
    workspace_id: str = Query(default="default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    store = _service()._ensure_store()
    repos = [r for r in store.list_repositories(workspace_id=workspace_id, limit=1000) if r["repo_id"] == repo_id]
    if not repos:
        raise HTTPException(status_code=404, detail="Repository record not found in workspace.")
    return {
        "repository": repos[0],
        "references": store.list_table("repo_references", workspace_id=workspace_id, repo_id=repo_id),
        "manifests": store.list_table("repo_manifests", workspace_id=workspace_id, repo_id=repo_id),
        "dependencies": store.list_table("repo_dependencies", workspace_id=workspace_id, repo_id=repo_id),
        "build_artifacts": store.list_table("repo_build_artifacts", workspace_id=workspace_id, repo_id=repo_id),
        "exposures": store.list_table("repo_exposure_assessments", workspace_id=workspace_id, repo_id=repo_id),
        "correlations": store.list_table("repo_correlations", workspace_id=workspace_id, repo_id=repo_id),
        "history_events": store.list_table("repo_history_events", workspace_id=workspace_id, repo_id=repo_id),
    }


@router.get("/dependencies")
def list_dependencies(
    workspace_id: str = Query(default="default"),
    ecosystem: Optional[str] = Query(default=None),
    dependency_state: Optional[str] = Query(default=None),
    repo_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    rows = _service()._ensure_store().list_table("repo_dependencies", workspace_id=workspace_id, repo_id=repo_id, limit=1000)
    if ecosystem:
        rows = [r for r in rows if str(r.get("ecosystem")).lower() == ecosystem.lower()]
    if dependency_state:
        rows = [r for r in rows if str(r.get("dependency_state")).lower() == dependency_state.lower()]
    return {"dependencies": rows, "total": len(rows)}


@router.get("/exposures")
def list_exposures(
    workspace_id: str = Query(default="default"),
    exposure_classification: Optional[str] = Query(default=None),
    repo_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    rows = _service()._ensure_store().list_table("repo_exposure_assessments", workspace_id=workspace_id, repo_id=repo_id, limit=500)
    if exposure_classification:
        rows = [r for r in rows if str(r.get("exposure_classification")).lower() == exposure_classification.lower()]
    return {"exposures": rows, "total": len(rows)}


@router.get("/artifacts")
def list_artifacts(
    workspace_id: str = Query(default="default"),
    repo_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    rows = _service()._ensure_store().list_table("repo_build_artifacts", workspace_id=workspace_id, repo_id=repo_id, limit=500)
    return {"build_artifacts": rows, "total": len(rows)}


@router.get("/history")
def list_history(
    workspace_id: str = Query(default="default"),
    repo_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    rows = _service()._ensure_store().list_table("repo_history_events", workspace_id=workspace_id, repo_id=repo_id, limit=500)
    return {"history_events": rows, "total": len(rows)}


@router.post("/analyze")
def run_analysis(
    req: RepoAnalyzeRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        return _service().run_analysis(
            workspace_id=req.workspace_id,
            target_scope=req.target_scope,
            profile=req.profile,
            overrides=req.explicit_options,
            texts=req.texts,
            manifests=req.manifests,
            headers_observations=req.headers_observations,
            sourcemap_payloads=req.sourcemap_payloads,
            include_db_passive=req.include_db_passive,
            actor=str(getattr(current_user, "username", "operator")),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/normalize")
def normalize_ref(
    req: NormalizeRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    res = normalize_repository_reference(req.reference, custom_git_hosts=req.custom_git_hosts)
    if res is None:
        return {"recognized": False, "original_reference": req.reference}
    return {"recognized": True, **res.model_dump(mode="json")}


@router.get("/export")
def export_report(
    workspace_id: str = Query(default="default"),
    target_scope: Optional[str] = Query(default=None),
    fmt: str = Query(default="json", pattern="^(json|csv|markdown|md|html)$"),
    current_user: User = Depends(get_current_user),
) -> Response:
    blob = _service().export_workspace_report(
        workspace_id=workspace_id,
        fmt=fmt,
        target_scope=target_scope,
        actor=str(getattr(current_user, "username", "user")),
    )
    media = {
        "json": "application/json",
        "csv": "text/csv",
        "markdown": "text/markdown",
        "md": "text/markdown",
        "html": "text/html",
    }[fmt]
    return Response(content=blob, media_type=media)
