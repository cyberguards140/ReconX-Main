"""
ReconX Stage 39 — WAF, CDN, Reverse Proxy & Hosting Infrastructure Intelligence REST API Routes.

Enforces ReconX authentication (`get_current_user` for reads, `require_operator` for
analysis runs, rule mutations, analyst overrides, and cancellations), preserves existing
`/api/v1/cloud`, `/api/v1/network`, `/api/v1/dns`, `/api/v1/tech-intel`, and
`/api/v1/intelligence/technologies` routes cleanly without path collisions, and serves
redacted multi-format exports with `X-Content-Type-Options: nosniff`.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.infra_intel.catalogue import STAGE39_PROFILES, get_stage39_parameter_schema
from reconx.core.infra_intel.models import (
    InfraCategory,
    InfraIntelSession,
    OverrideAction,
    WafDetectionState,
)
from reconx.core.infra_intel.service import infra_intel_service


router = APIRouter(prefix="", tags=["infra-intel"])


class InfraAnalyzeRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=512)
    profile: str = Field(default="passive_standard")
    raw_dns_records: List[Dict[str, Any]] = Field(default_factory=list, max_length=1000)
    raw_ip_asn_records: List[Dict[str, Any]] = Field(default_factory=list, max_length=1000)
    raw_http_responses: List[Dict[str, Any]] = Field(default_factory=list, max_length=1000)
    known_origin_ips: List[str] = Field(default_factory=list, max_length=200)
    stage38_session_id: Optional[str] = None
    explicit_options: Dict[str, Any] = Field(default_factory=dict)


class InfraOverrideRequest(BaseModel):
    classification_id: Optional[str] = None
    provider_id: Optional[str] = None
    action: OverrideAction = OverrideAction.REJECT_CLASSIFICATION
    corrected_provider: Optional[str] = Field(default=None, max_length=256)
    corrected_role: Optional[InfraCategory] = None
    adjusted_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    reason: str = Field(default="Analyst review override", min_length=1, max_length=512)
    reviewer_note: Optional[str] = Field(default=None, max_length=512)


class InfraDiffRequest(BaseModel):
    baseline_id: str = Field(..., min_length=1)
    current_id: str = Field(..., min_length=1)
    by_sessions: bool = False


class InfraRuleImportRequest(BaseModel):
    raw_json: str = Field(..., min_length=2, max_length=500_000)
    strict: bool = True


class InfraRuleToggleRequest(BaseModel):
    enabled: bool = True


class InfraRuleTestRequest(BaseModel):
    sample_text: str = Field(..., max_length=32768)


def _require_session(session_id: str) -> InfraIntelSession:
    sess = infra_intel_service.get_session(session_id)
    if not sess:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Infrastructure intelligence session not found")
    return sess


@router.get("/profiles")
async def get_infra_profiles(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    """Return Stage 39 execution profiles and full 63-parameter schema."""
    schema = get_stage39_parameter_schema()
    return {
        "profiles": STAGE39_PROFILES,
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


@router.post("/analyze")
async def run_infra_analysis(
    req: InfraAnalyzeRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Run Stage 39 WAF, CDN, reverse proxy & hosting correlation cleanly."""
    try:
        session = infra_intel_service.analyze_infrastructure(
            target=req.target,
            profile=req.profile,
            explicit_overrides=req.explicit_options,
            raw_dns_records=req.raw_dns_records or None,
            raw_ip_asn_records=req.raw_ip_asn_records or None,
            raw_http_responses=req.raw_http_responses or None,
            known_origin_ips=req.known_origin_ips or None,
            stage38_session_id=req.stage38_session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return {
        "session_id": session.session_id,
        "target": session.target,
        "profile": session.profile,
        "status": session.status,
        "ruleset_version": session.ruleset_version,
        "summary_counts": session.summary_counts,
        "warnings": session.warnings,
        "graph_metrics": session.graph_metrics,
        "snapshot_ids": [s.snapshot_id for s in session.snapshots],
        "resolved_flags": {k: v.model_dump(mode="json") for k, v in session.config.resolved_flags.items()},
    }


@router.get("/sessions")
async def list_infra_sessions(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    rows = infra_intel_service.list_sessions(limit=limit, offset=offset)
    return {"sessions": rows, "limit": limit, "offset": offset}


@router.get("/sessions/{session_id}")
async def get_infra_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    return {
        "session_id": sess.session_id,
        "target": sess.target,
        "profile": sess.profile,
        "status": sess.status,
        "cancelled": sess.cancelled,
        "ruleset_version": sess.ruleset_version,
        "summary_counts": sess.summary_counts,
        "warnings": sess.warnings,
        "graph_metrics": sess.graph_metrics,
        "snapshot_ids": [s.snapshot_id for s in sess.snapshots],
        "created_at": sess.created_at.isoformat(),
        "completed_at": sess.completed_at.isoformat() if sess.completed_at else None,
        "config": sess.config.model_dump(mode="json"),
    }


@router.post("/sessions/{session_id}/cancel")
async def cancel_infra_session(
    session_id: str,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    if not infra_intel_service.cancel_session(session_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Infrastructure intelligence session not found")
    return {"session_id": session_id, "cancelled": True}


@router.get("/sessions/{session_id}/classifications")
async def list_session_classifications(
    session_id: str,
    domain: Optional[str] = Query(None),
    application: Optional[str] = Query(None),
    provider: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    waf_state: Optional[str] = Query(None),
    origin_edge_state: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    evidence_source: Optional[str] = Query(None),
    has_conflict: Optional[bool] = Query(None),
    include_false_positives: bool = Query(False),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    _require_session(session_id)
    rows = infra_intel_service.query_classifications(
        session_id,
        domain=domain,
        application=application,
        provider=provider,
        category=category,
        waf_state=waf_state,
        origin_edge_state=origin_edge_state,
        min_confidence=min_confidence,
        evidence_source=evidence_source,
        has_conflict=has_conflict,
        include_false_positives=include_false_positives,
        limit=limit,
        offset=offset,
    )
    return {
        "session_id": session_id,
        "total_returned": len(rows),
        "classifications": [r.model_dump(mode="json") for r in rows],
    }


@router.get("/sessions/{session_id}/classifications/{classification_id}")
async def get_classification_detail(
    session_id: str,
    classification_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    for c in sess.classifications:
        if c.classification_id == classification_id:
            return c.model_dump(mode="json")
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Classification record not found")


@router.get("/sessions/{session_id}/cdns")
async def list_session_cdns(
    session_id: str,
    domain: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    _require_session(session_id)
    rows = infra_intel_service.query_classifications(
        session_id,
        domain=domain,
        category=InfraCategory.CDN.value,
        min_confidence=min_confidence,
        limit=limit,
        offset=offset,
    )
    return {"session_id": session_id, "total_returned": len(rows), "cdns": [r.model_dump(mode="json") for r in rows]}


@router.get("/sessions/{session_id}/wafs")
async def list_session_wafs(
    session_id: str,
    domain: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    limit: int = Query(200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    rows = [
        c.model_dump(mode="json")
        for c in sess.classifications
        if not c.is_false_positive
        and (c.infra_role == InfraCategory.WAF or c.waf_state != WafDetectionState.NO_WAF_EVIDENCE)
        and (not domain or domain.lower() in c.domain.lower())
        and (min_confidence is None or c.confidence >= min_confidence)
    ][:limit]
    return {"session_id": session_id, "total_returned": len(rows), "wafs": rows}


@router.get("/sessions/{session_id}/hosting")
async def list_session_hosting(
    session_id: str,
    domain: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    limit: int = Query(200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    roles = {InfraCategory.HOSTING_PROVIDER, InfraCategory.CLOUD_PROVIDER, InfraCategory.MANAGED_PLATFORM}
    rows = [
        c.model_dump(mode="json")
        for c in sess.classifications
        if not c.is_false_positive
        and c.infra_role in roles
        and (not domain or domain.lower() in c.domain.lower())
        and (min_confidence is None or c.confidence >= min_confidence)
    ][:limit]
    return {"session_id": session_id, "total_returned": len(rows), "hosting": rows}


@router.get("/sessions/{session_id}/proxies")
async def list_session_proxies(
    session_id: str,
    domain: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    _require_session(session_id)
    rows = infra_intel_service.query_classifications(
        session_id,
        domain=domain,
        category=InfraCategory.REVERSE_PROXY.value,
        min_confidence=min_confidence,
        limit=limit,
        offset=offset,
    )
    return {"session_id": session_id, "total_returned": len(rows), "proxies": [r.model_dump(mode="json") for r in rows]}


@router.get("/sessions/{session_id}/load-balancers")
async def list_session_load_balancers(
    session_id: str,
    domain: Optional[str] = Query(None),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    _require_session(session_id)
    rows = infra_intel_service.query_classifications(
        session_id,
        domain=domain,
        category=InfraCategory.LOAD_BALANCER.value,
        min_confidence=min_confidence,
        limit=limit,
        offset=offset,
    )
    return {
        "session_id": session_id,
        "total_returned": len(rows),
        "load_balancers": [r.model_dump(mode="json") for r in rows],
    }


@router.get("/sessions/{session_id}/dns-chains")
async def list_session_dns_chains(
    session_id: str,
    domain: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    rows = [d.model_dump(mode="json") for d in sess.dns_chains if not domain or domain.lower() in d.domain.lower()][:limit]
    return {"session_id": session_id, "total_returned": len(rows), "dns_chains": rows}


@router.get("/sessions/{session_id}/asn-ips")
async def list_session_asn_ips(
    session_id: str,
    domain: Optional[str] = Query(None),
    origin_edge_state: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    rows = [
        a.model_dump(mode="json")
        for a in sess.asn_ip_records
        if (not domain or domain.lower() in a.domain.lower())
        and (not origin_edge_state or a.origin_edge_state.value.lower() == origin_edge_state.lower())
    ][:limit]
    return {"session_id": session_id, "total_returned": len(rows), "asn_ips": rows}


@router.get("/sessions/{session_id}/tls")
async def list_session_tls(
    session_id: str,
    domain: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    rows = [t.model_dump(mode="json") for t in sess.tls_correlations if not domain or domain.lower() in t.domain.lower()][:limit]
    return {"session_id": session_id, "total_returned": len(rows), "tls_correlations": rows}


@router.get("/sessions/{session_id}/origin-edge")
async def list_session_origin_edge(
    session_id: str,
    state: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    _require_session(session_id)
    rows = infra_intel_service.query_classifications(session_id, origin_edge_state=state, limit=limit)
    return {
        "session_id": session_id,
        "total_returned": len(rows),
        "origin_edge": [r.model_dump(mode="json") for r in rows],
    }


@router.get("/sessions/{session_id}/subdomains")
async def get_session_subdomains(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    _require_session(session_id)
    rows = infra_intel_service.get_subdomain_comparison(session_id)
    return {"session_id": session_id, "subdomains": rows}


@router.get("/sessions/{session_id}/evidence")
async def list_session_evidence(
    session_id: str,
    classification_id: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    evs: List[Dict[str, Any]] = []
    for c in sess.classifications:
        if classification_id and c.classification_id != classification_id:
            continue
        for ev in c.evidence_records:
            if source and ev.evidence_source.value.lower() != source.lower():
                continue
            evs.append(ev.model_dump(mode="json"))
    return {"session_id": session_id, "total_returned": len(evs[:limit]), "evidence": evs[:limit]}


@router.get("/sessions/{session_id}/conflicts")
async def list_session_conflicts(
    session_id: str,
    domain: Optional[str] = Query(None),
    kind: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    rows = [
        cf.model_dump(mode="json")
        for cf in sess.conflicts
        if (not domain or domain.lower() in cf.domain.lower())
        and (not kind or cf.conflict_kind.value.lower() == kind.lower())
    ][:limit]
    return {"session_id": session_id, "total_returned": len(rows), "conflicts": rows}


@router.get("/sessions/{session_id}/overrides")
async def list_session_overrides(
    session_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = _require_session(session_id)
    return {"session_id": session_id, "overrides": [o.model_dump(mode="json") for o in sess.overrides]}


@router.post("/sessions/{session_id}/overrides")
async def create_session_override(
    session_id: str,
    req: InfraOverrideRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    _require_session(session_id)
    ov = infra_intel_service.add_override(
        session_id=session_id,
        classification_id=req.classification_id,
        provider_id=req.provider_id,
        action=req.action,
        corrected_provider=req.corrected_provider,
        corrected_role=req.corrected_role,
        adjusted_confidence=req.adjusted_confidence,
        reason=req.reason,
        reviewer_note=req.reviewer_note,
        created_by=getattr(current_user, "username", "operator"),
    )
    return ov.model_dump(mode="json")


@router.get("/sessions/{session_id}/graph")
async def get_session_graph(
    session_id: str,
    seed_id: Optional[str] = Query(None),
    max_nodes: Optional[int] = Query(None, ge=1, le=1000),
    max_edges: Optional[int] = Query(None, ge=1, le=2500),
    max_depth: Optional[int] = Query(None, ge=1, le=8),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    _require_session(session_id)
    return infra_intel_service.get_graph_view(
        session_id,
        seed_id=seed_id,
        max_nodes=max_nodes,
        max_edges=max_edges,
        max_depth=max_depth,
    )


@router.post("/diff")
async def diff_infra_snapshots(
    req: InfraDiffRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        rep = (
            infra_intel_service.compare_sessions(req.baseline_id, req.current_id)
            if req.by_sessions
            else infra_intel_service.compare_snapshots(req.baseline_id, req.current_id)
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return rep.model_dump(mode="json")


@router.get("/providers")
async def list_infra_providers(
    category: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=500),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    rows = infra_intel_service.rules.list_providers(category=category, limit=limit)
    return {"total_returned": len(rows), "providers": [p.model_dump(mode="json") for p in rows]}


@router.get("/rules")
async def list_infra_rules(
    category: Optional[str] = Query(None),
    enabled_only: bool = Query(False),
    limit: int = Query(500, ge=1, le=1000),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    rows = infra_intel_service.rules.list_rules(category=category, enabled_only=enabled_only, limit=limit)
    return {
        "rule_catalogue_version": infra_intel_service.rules.version,
        "total_returned": len(rows),
        "rules": [r.model_dump(mode="json") for r in rows],
    }


@router.post("/rules/import")
async def import_infra_rules(
    req: InfraRuleImportRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    """Validate and import local JSON infrastructure detection rules (ReDoS-safe, declarative only)."""
    try:
        imported, errs = infra_intel_service.import_rules(req.raw_json, strict=req.strict)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {
        "imported_count": len(imported),
        "error_count": len(errs),
        "rule_catalogue_version": infra_intel_service.rules.version,
        "imported_rule_ids": [r.rule_id for r in imported],
        "errors": errs,
    }


@router.post("/rules/{rule_id}/toggle")
async def toggle_infra_rule(
    rule_id: str,
    req: InfraRuleToggleRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    if not infra_intel_service.rules.set_rule_enabled(rule_id, req.enabled):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")
    return {"rule_id": rule_id, "enabled": req.enabled}


@router.post("/rules/{rule_id}/test")
async def test_infra_rule(
    rule_id: str,
    req: InfraRuleTestRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return infra_intel_service.rules.test_rule_against_sample(rule_id, req.sample_text)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/sessions/{session_id}/export")
async def export_infra_session(
    session_id: str,
    fmt: str = Query("json", pattern="^(json|markdown|html|csv)$"),
    current_user: User = Depends(get_current_user),
) -> Response:
    """Export Stage 39 infrastructure inventory with mandatory header/cookie/secret redaction."""
    _require_session(session_id)
    try:
        content = infra_intel_service.export_session(session_id, fmt=fmt)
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
            "Content-Disposition": f'attachment; filename="infra_intel_{safe_id}.{ext}"',
        },
    )
