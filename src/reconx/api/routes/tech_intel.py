"""
ReconX Stage 38 — Technology Fingerprinting & Web Application Intelligence REST API Routes.

Enforces ReconX authentication (`get_current_user` for reads, `require_operator` for
scans, rule mutations, false-positive overrides, and cancellations), preserves existing
`/api/v1/intelligence/technologies` and `/api/v1/http/technologies` routes intact,
and serves redacted multi-format exports with `X-Content-Type-Options: nosniff`.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.tech_intel.catalogue import STAGE38_PROFILES, get_stage38_parameter_schema
from reconx.core.tech_intel.models import (
    FalsePositiveAction,
    ImportedRulePolicy,
    RuleValidationMode,
    TechCategory,
)
from reconx.core.tech_intel.service import tech_intel_service


router = APIRouter(prefix="", tags=["tech-intel"])


class TechHtmlInput(BaseModel):
    url: str = Field(default="https://example.invalid/", max_length=512)
    content: str = Field(..., max_length=2_000_000)


class TechAssetInput(BaseModel):
    url: str = Field(..., min_length=1, max_length=512)
    content: str = Field(..., max_length=2_000_000)


class TechScanRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=512)
    profile: str = Field(default="passive_standard")
    stage30_snapshot_id: Optional[str] = None
    stage31_session_id: Optional[str] = None
    stage32_session_id: Optional[str] = None
    stage33_session_id: Optional[str] = None
    stage34_session_id: Optional[str] = None
    stage35_session_id: Optional[str] = None
    stage36_session_id: Optional[str] = None
    stage37_session_id: Optional[str] = None
    raw_http_responses: List[Dict[str, Any]] = Field(default_factory=list, max_length=500)
    raw_html_pages: List[TechHtmlInput] = Field(default_factory=list, max_length=200)
    raw_js_assets: List[TechAssetInput] = Field(default_factory=list, max_length=300)
    raw_css_assets: List[TechAssetInput] = Field(default_factory=list, max_length=200)
    external_tech_signals: List[Dict[str, Any]] = Field(default_factory=list, max_length=500)
    explicit_options: Dict[str, Any] = Field(default_factory=dict)


class TechFalsePositiveRequest(BaseModel):
    detection_id: Optional[str] = None
    rule_id: Optional[str] = None
    tech_id: Optional[str] = None
    action: FalsePositiveAction = FalsePositiveAction.REJECT_DETECTION
    corrected_tech_name: Optional[str] = Field(default=None, max_length=256)
    corrected_category: Optional[TechCategory] = None
    adjusted_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    reason: str = Field(default="False positive marked by researcher", min_length=1, max_length=512)
    reviewer_note: Optional[str] = Field(default=None, max_length=512)


class TechDiffRequest(BaseModel):
    baseline_id: str = Field(..., min_length=1)
    current_id: str = Field(..., min_length=1)
    by_sessions: bool = False


class TechRuleImportRequest(BaseModel):
    raw_json: str = Field(..., min_length=2, max_length=1_000_000)
    policy: ImportedRulePolicy = ImportedRulePolicy.VALIDATE_SANDBOX_ONLY


class TechRuleToggleRequest(BaseModel):
    enabled: bool


class TechRuleTestRequest(BaseModel):
    sample_text: str = Field(..., max_length=100_000)


def _require_session(session_id: str):
    sess = tech_intel_service.get_session(session_id)
    if not sess:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technology fingerprinting session not found",
        )
    return sess


@router.get("/profiles")
async def list_tech_profiles(
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Return Stage 38 profiles and complete tri-state `tech_intel` parameter schema."""
    return {
        "profiles": STAGE38_PROFILES,
        "parameter_schema": get_stage38_parameter_schema().model_dump(mode="json"),
    }


@router.post("/scan")
async def run_tech_scan(
    req: TechScanRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Execute Stage 38 passive technology fingerprinting across Stage 17-37 evidence & inputs."""
    try:
        html_pairs: Optional[List[Tuple[str, str]]] = (
            [(p.url, p.content) for p in req.raw_html_pages] if req.raw_html_pages else None
        )
        js_pairs: Optional[List[Tuple[str, str]]] = (
            [(j.url, j.content) for j in req.raw_js_assets] if req.raw_js_assets else None
        )
        css_pairs: Optional[List[Tuple[str, str]]] = (
            [(c.url, c.content) for c in req.raw_css_assets] if req.raw_css_assets else None
        )
        sess = tech_intel_service.build_technology_inventory(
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
            stage37_session_id=req.stage37_session_id,
            raw_http_responses=req.raw_http_responses or None,
            raw_html_pages=html_pairs,
            raw_js_assets=js_pairs,
            raw_css_assets=css_pairs,
            external_tech_signals=req.external_tech_signals or None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return {
        "session_id": sess.session_id,
        "target": sess.target,
        "profile": sess.profile,
        "status": sess.status,
        "rule_catalogue_version": sess.rule_catalogue_version,
        **sess.summary_counts,
        "graph_metrics": sess.graph_metrics,
        "snapshots": [s.snapshot_id for s in sess.snapshots],
        "resolved_flags": {k: v.model_dump(mode="json") for k, v in sess.config.resolved_flags.items()},
        "warnings": sess.warnings,
    }


@router.get("/sessions")
async def list_tech_sessions(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """List Stage 38 sessions."""
    return tech_intel_service.list_sessions(limit=limit, offset=offset)


@router.get("/sessions/{session_id}")
async def get_tech_session_detail(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Retrieve complete session metadata, distributions, snapshots, and resolved config."""
    sess = _require_session(session_id)
    cat_dist: Dict[str, int] = {}
    state_dist: Dict[str, int] = {}
    for d in sess.detections:
        if d.is_false_positive:
            continue
        cat_dist[d.category.value] = cat_dist.get(d.category.value, 0) + 1
        state_dist[d.detection_state.value] = state_dist.get(d.detection_state.value, 0) + 1

    return {
        "session_id": sess.session_id,
        "target": sess.target,
        "profile": sess.profile,
        "status": sess.status,
        "rule_catalogue_version": sess.rule_catalogue_version,
        "summary": sess.summary_counts,
        "distributions": {
            "category": cat_dist,
            "detection_state": state_dist,
        },
        "graph_metrics": sess.graph_metrics,
        "snapshots": [sn.model_dump(mode="json") for sn in sess.snapshots],
        "resolved_flags": {k: v.model_dump(mode="json") for k, v in sess.config.resolved_flags.items()},
        "warnings": sess.warnings,
        "created_at": sess.created_at.isoformat(),
    }


@router.post("/sessions/{session_id}/cancel")
async def cancel_tech_session(
    session_id: str,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Cancel a Stage 38 technology fingerprinting session."""
    if not tech_intel_service.cancel_session(session_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return {"session_id": session_id, "status": "cancelled"}


@router.get("/sessions/{session_id}/detections")
async def list_tech_detections(
    session_id: str,
    application: Optional[str] = Query(None),
    page: Optional[str] = Query(None),
    asset: Optional[str] = Query(None),
    endpoint: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    vendor: Optional[str] = Query(None),
    technology: Optional[str] = Query(None),
    version: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    detection_state: Optional[str] = Query(None),
    evidence_source: Optional[str] = Query(None),
    has_conflict: Optional[bool] = Query(None),
    third_party_only: Optional[bool] = Query(None),
    include_false_positives: bool = Query(False),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """Query correlated technology detections across all Stage 38 filter facets."""
    _require_session(session_id)
    rows = tech_intel_service.query_detections(
        session_id,
        application=application,
        page=page,
        asset=asset,
        endpoint=endpoint,
        category=category,
        vendor=vendor,
        technology=technology,
        version=version,
        min_confidence=min_confidence,
        detection_state=detection_state,
        evidence_source=evidence_source,
        has_conflict=has_conflict,
        third_party_only=third_party_only,
        include_false_positives=include_false_positives,
        limit=limit,
        offset=offset,
    )
    return [d.model_dump(mode="json") for d in rows]


@router.get("/sessions/{session_id}/detections/{detection_id}")
async def get_tech_detection_detail(
    session_id: str,
    detection_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Retrieve complete evidence, versions, scope associations, and conflicts for one detection."""
    _require_session(session_id)
    det = tech_intel_service.get_detection_detail(session_id, detection_id)
    if not det:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Detection not found")
    return det.model_dump(mode="json")


@router.get("/sessions/{session_id}/applications")
async def list_tech_applications(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    return tech_intel_service.get_applications_summary(session_id)


@router.get("/sessions/{session_id}/versions")
async def list_tech_versions(
    session_id: str,
    precision: Optional[str] = Query(None),
    limit: int = Query(300, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    return tech_intel_service.get_versions(session_id, precision=precision, limit=limit, offset=offset)


@router.get("/sessions/{session_id}/conflicts")
async def list_tech_conflicts(
    session_id: str,
    kind: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    return [c.model_dump(mode="json") for c in tech_intel_service.get_conflicts(session_id, kind=kind, limit=limit, offset=offset)]


@router.get("/sessions/{session_id}/false-positives")
async def list_tech_false_positives(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    _require_session(session_id)
    return [fp.model_dump(mode="json") for fp in tech_intel_service.list_false_positives(session_id)]


@router.post("/sessions/{session_id}/false-positives")
async def create_tech_false_positive_override(
    session_id: str,
    req: TechFalsePositiveRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Record a false-positive rejection or category/alias correction override."""
    _require_session(session_id)
    if not req.detection_id and not req.tech_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Specify detection_id or tech_id")
    ov = tech_intel_service.add_false_positive_override(
        session_id=session_id,
        detection_id=req.detection_id,
        rule_id=req.rule_id,
        tech_id=req.tech_id,
        action=req.action,
        corrected_tech_name=req.corrected_tech_name,
        corrected_category=req.corrected_category,
        adjusted_confidence=req.adjusted_confidence,
        reason=req.reason,
        reviewer_note=req.reviewer_note,
        created_by=getattr(current_user, "username", "operator"),
    )
    return ov.model_dump(mode="json")


@router.get("/sessions/{session_id}/graph")
async def get_tech_graph(
    session_id: str,
    seed_id: Optional[str] = Query(None),
    max_nodes: Optional[int] = Query(None, ge=1, le=1000),
    max_edges: Optional[int] = Query(None, ge=1, le=2500),
    max_depth: Optional[int] = Query(None, ge=1, le=8),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    _require_session(session_id)
    try:
        return tech_intel_service.get_graph_view(
            session_id,
            seed_id=seed_id,
            max_nodes=max_nodes,
            max_edges=max_edges,
            max_depth=max_depth,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/diff")
async def diff_tech_stacks(
    req: TechDiffRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Compare two Stage 38 snapshots or sessions."""
    try:
        rep = (
            tech_intel_service.compare_sessions(req.baseline_id, req.current_id)
            if req.by_sessions
            else tech_intel_service.compare_snapshots(req.baseline_id, req.current_id)
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return rep.model_dump(mode="json")


@router.get("/catalogue")
async def list_tech_catalogue(
    category: Optional[str] = Query(None),
    limit: int = Query(300, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    return [c.model_dump(mode="json") for c in tech_intel_service.rules.list_catalogue(category=category, limit=limit, offset=offset)]


@router.get("/rules")
async def list_tech_rules(
    category: Optional[str] = Query(None),
    enabled_only: bool = Query(False),
    limit: int = Query(300, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    rows = tech_intel_service.rules.list_rules(category=category, enabled_only=enabled_only, limit=limit, offset=offset)
    return {
        "rule_catalogue_version": tech_intel_service.rules.version,
        "total_returned": len(rows),
        "rules": [r.model_dump(mode="json") for r in rows],
    }


@router.post("/rules/import")
async def import_tech_rules(
    req: TechRuleImportRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Validate and import local JSON fingerprint rules (ReDoS & script-injection safe)."""
    try:
        imported, errs = tech_intel_service.import_rules(req.raw_json, policy=req.policy)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {
        "imported_count": len(imported),
        "error_count": len(errs),
        "rule_catalogue_version": tech_intel_service.rules.version,
        "imported_rule_ids": [r.rule_id for r in imported],
        "errors": errs,
    }


@router.post("/rules/{rule_id}/toggle")
async def toggle_tech_rule(
    rule_id: str,
    req: TechRuleToggleRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    if not tech_intel_service.rules.set_rule_enabled(rule_id, req.enabled):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    return {"rule_id": rule_id, "enabled": req.enabled}


@router.post("/rules/{rule_id}/test")
async def test_tech_rule(
    rule_id: str,
    req: TechRuleTestRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return tech_intel_service.rules.test_rule_against_sample(rule_id, req.sample_text)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/rules/export")
async def export_tech_rules(
    builtin_included: bool = Query(True),
    current_user: User = Depends(get_current_user),
) -> Response:
    payload = tech_intel_service.rules.export_rules_json(builtin_included=builtin_included)
    return Response(
        content=payload,
        media_type="application/json",
        headers={
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": 'attachment; filename="reconx_tech_rules.json"',
        },
    )


@router.get("/sessions/{session_id}/export")
async def export_tech_session(
    session_id: str,
    fmt: str = Query("json", pattern="^(json|markdown|html|csv)$"),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Export Stage 38 technology inventory with mandatory secret & cookie-value redaction."""
    _require_session(session_id)
    try:
        content = tech_intel_service.export_session(session_id, fmt=fmt)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    media_map = {
        "json": ("application/json", "json"),
        "markdown": ("text/markdown", "md"),
        "html": ("text/html", "html"),
        "csv": ("text/csv", "csv"),
    }
    media_type, ext = media_map[fmt]
    safe_id = re.sub(r"[^A-Za-z0-9_.-]+", "_", session_id)
    return Response(
        content=content,
        media_type=media_type,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": f'attachment; filename="tech_intel_{safe_id}.{ext}"',
        },
    )
