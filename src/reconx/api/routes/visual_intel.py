"""
ReconX Stage 48 — Visual Intelligence, Screenshot Analysis, Brand & Content REST API.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import text

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.visual_intel import (
    MANDATORY_VISUAL_GUARDS,
    SUPPORTED_CHROMIUM_FLAGS,
    VISUAL_INTEL_PROFILES,
    VISUAL_INTEL_VERSION,
    VisualIntelService,
    check_local_ai_availability,
    detect_chromium_binary,
    detect_ocr_binary,
    get_stage48_parameter_schema,
)
from reconx.core.visual_intel.security import VisualPathSafetyError

router = APIRouter(tags=["visual-intel"])


def _service() -> VisualIntelService:
    from reconx.core.database.session import sync_engine

    return VisualIntelService(sync_engine)


class VisualAnalyzeRequest(BaseModel):
    workspace_id: str = Field(default="default", max_length=64)
    target_scope: str = Field(default="default", max_length=256)
    profile: str = Field(default="safe_headless_baseline")
    urls: List[str] = Field(default_factory=list)
    offline_fixtures: List[Dict[str, Any]] = Field(default_factory=list)
    snapshot_id: Optional[str] = None
    explicit_options: Dict[str, Any] = Field(default_factory=dict)


class VisualCompareRequest(BaseModel):
    workspace_id: str = Field(default="default", max_length=64)
    baseline_capture_id: str = Field(..., min_length=3, max_length=64)
    current_capture_id: str = Field(..., min_length=3, max_length=64)


class ReviewUpdateRequest(BaseModel):
    workspace_id: str = Field(default="default", max_length=64)
    review_state: str = Field(..., pattern="^(confirmed|false_positive|unreviewed)$")


@router.get("/profiles")
def get_profiles(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    sch = get_stage48_parameter_schema()
    c_bin, c_ver = detect_chromium_binary()
    o_bin, o_ver = detect_ocr_binary()
    return {
        "version": VISUAL_INTEL_VERSION,
        "profiles": VISUAL_INTEL_PROFILES,
        "mandatory_guards": sorted(MANDATORY_VISUAL_GUARDS),
        "capabilities": {
            "chromium": {"available": bool(c_bin), "version": c_ver, "supported_flags": list(SUPPORTED_CHROMIUM_FLAGS)},
            "ocr": {"available": bool(o_bin), "version": o_ver},
            "local_ai": check_local_ai_availability(),
        },
        "schema": sch.model_dump(mode="json"),
    }


@router.get("/overview")
def get_overview(
    workspace_id: str = Query(default="default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return _service().get_overview(workspace_id=workspace_id)


@router.get("/captures")
def list_captures(
    workspace_id: str = Query(default="default"),
    status: Optional[str] = Query(default=None),
    limit: int = Query(default=200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    rows = _service()._ensure_store().list_table("vis_captures", workspace_id=workspace_id, limit=limit)
    if status:
        rows = [r for r in rows if str(r.get("capture_status")).lower() == status.lower()]
    return {"captures": rows, "total": len(rows)}


@router.get("/captures/{capture_id}")
def get_capture_detail(
    capture_id: str,
    workspace_id: str = Query(default="default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    db = _service()._ensure_store()
    caps = [c for c in db.list_table("vis_captures", workspace_id=workspace_id, limit=500) if c["capture_id"] == capture_id]
    if not caps:
        raise HTTPException(status_code=404, detail="Capture not found in workspace.")
    return {
        "capture": caps[0],
        "fingerprints": db.list_table("vis_fingerprints", workspace_id=workspace_id, capture_id=capture_id),
        "classifications": db.list_table("vis_classifications", workspace_id=workspace_id, capture_id=capture_id),
        "ocr_results": db.list_table("vis_ocr_results", workspace_id=workspace_id, capture_id=capture_id),
        "brands": db.list_table("vis_brand_indicators", workspace_id=workspace_id, capture_id=capture_id),
        "correlations_ai": db.list_table("vis_correlations_ai", workspace_id=workspace_id, capture_id=capture_id),
    }


@router.get("/artifacts/{artifact_id}/image")
def get_artifact_image(
    artifact_id: str,
    workspace_id: str = Query(default="default"),
    thumb: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
) -> Response:
    svc = _service()
    db = svc._ensure_store()
    arts = [a for a in db.list_table("vis_artifacts", workspace_id=workspace_id, limit=1000) if a["artifact_id"] == artifact_id]
    if not arts:
        raise HTTPException(status_code=404, detail="Visual artifact not found in workspace.")
    art = arts[0]
    rel = (art.get("thumb_rel_path") if thumb and art.get("thumb_rel_path") else art["storage_rel_path"])
    try:
        raw = svc.artifact_store.read_artifact_bytes(rel)
    except (FileNotFoundError, VisualPathSafetyError) as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    fmt = "png" if (thumb and art.get("thumb_rel_path")) else art.get("image_format", "png")
    media = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}.get(fmt, "application/octet-stream")
    db.log_audit_or_job(
        workspace_id=workspace_id, target_scope="artifact", record_kind="audit", status="served",
        actor=str(getattr(current_user, "username", "user")), target_ref=artifact_id, detail=f"thumb={thumb}",
    )
    return Response(content=raw, media_type=media, headers={"X-Content-Type-Options": "nosniff"})


@router.get("/clusters")
def list_clusters(
    workspace_id: str = Query(default="default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    rows = _service()._ensure_store().list_table("vis_similarity_clusters", workspace_id=workspace_id, limit=250)
    return {"clusters": rows, "total": len(rows)}


@router.get("/comparisons")
def list_comparisons(
    workspace_id: str = Query(default="default"),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    rows = _service()._ensure_store().list_table("vis_comparisons", workspace_id=workspace_id, limit=250)
    return {"comparisons": rows, "total": len(rows)}


@router.get("/comparisons/{cmp_id}/diff")
def get_comparison_diff_image(
    cmp_id: str,
    workspace_id: str = Query(default="default"),
    current_user: User = Depends(get_current_user),
) -> Response:
    svc = _service()
    rows = [c for c in svc._ensure_store().list_table("vis_comparisons", workspace_id=workspace_id, limit=500) if c["cmp_id"] == cmp_id]
    if not rows or not rows[0].get("diff_rel_path"):
        raise HTTPException(status_code=404, detail="Diff image not found.")
    try:
        raw = svc.artifact_store.read_artifact_bytes(rows[0]["diff_rel_path"])
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(content=raw, media_type="image/png", headers={"X-Content-Type-Options": "nosniff"})


@router.post("/analyze")
def run_analysis(
    req: VisualAnalyzeRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        return _service().run_visual_analysis(
            workspace_id=req.workspace_id,
            target_scope=req.target_scope,
            profile=req.profile,
            overrides=req.explicit_options,
            urls=req.urls,
            offline_fixtures=req.offline_fixtures,
            snapshot_id=req.snapshot_id,
            actor=str(getattr(current_user, "username", "operator")),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/compare")
def compare_captures(
    req: VisualCompareRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    return _service().compare_two_captures(
        baseline_capture_id=req.baseline_capture_id,
        current_capture_id=req.current_capture_id,
        workspace_id=req.workspace_id,
    ).model_dump(mode="json")


@router.post("/review/{kind}/{item_id}")
def review_item(
    kind: str,
    item_id: str,
    req: ReviewUpdateRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    db = _service()._ensure_store()
    table_map = {
        "classification": ("vis_classifications", "cls_id", "review_state"),
        "cluster": ("vis_similarity_clusters", "cluster_id", "review_state"),
        "ai": ("vis_correlations_ai", "vc_id", "reviewed_state"),
    }
    if kind not in table_map:
        raise HTTPException(status_code=400, detail=f"Unsupported review kind '{kind}'.")
    tbl, pk_col, col = table_map[kind]
    with db.engine.begin() as conn:
        res = conn.execute(
            text(f"UPDATE {tbl} SET {col}=:st WHERE {pk_col}=:id AND workspace_id=:ws"),
            {"st": req.review_state, "id": item_id, "ws": req.workspace_id},
        )
        if res.rowcount == 0:
            raise HTTPException(status_code=404, detail="Record not found.")
    return {"updated": True, "kind": kind, "item_id": item_id, "review_state": req.review_state}


@router.get("/export")
def export_report(
    workspace_id: str = Query(default="default"),
    fmt: str = Query(default="json", pattern="^(json|csv|markdown|md|html)$"),
    current_user: User = Depends(get_current_user),
) -> Response:
    blob = _service().export_report(
        workspace_id=workspace_id,
        fmt=fmt,
        actor=str(getattr(current_user, "username", "user")),
    )
    media = {"json": "application/json", "csv": "text/csv", "markdown": "text/markdown", "md": "text/markdown", "html": "text/html"}[fmt]
    return Response(content=blob, media_type=media)
