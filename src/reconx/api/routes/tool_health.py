"""
ReconX Stage 42 — External Tool Health, Compatibility, Version & Update Intelligence REST API.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.tool_health import (
    MultiPathExecutableDiscovery,
    STAGE42_PROFILES,
    get_stage42_parameter_schema,
    tool_health_service,
)
from reconx.core.tool_health.security import redact_secrets_from_text

router = APIRouter(tags=["tool-health"])


class ToolHealthCheckRequest(BaseModel):
    profile: str = Field(default="quick_local_health")
    explicit_options: Dict[str, Any] = Field(default_factory=dict)
    dry_run: bool = False


class ToolConfigureRequest(BaseModel):
    selected_executable_path: Optional[str] = None
    user_enabled: bool = True
    custom_search_paths: Optional[List[str]] = None
    check_interval_seconds: int = Field(default=3600, ge=60, le=604800)
    policy_notes: Optional[str] = None


class ParameterCompatRequest(BaseModel):
    options: Dict[str, Any] = Field(default_factory=dict)
    installed_version: Optional[str] = None


class ToolHealthDiffRequest(BaseModel):
    baseline_session_id: str
    current_session_id: str


def _require_sess(session_id: str):
    s = tool_health_service.get_session(session_id)
    if not s:
        raise HTTPException(status_code=404, detail=f"Tool health session '{session_id}' not found.")
    return s


async def _latest_or_run():
    sessions = tool_health_service.list_sessions(limit=1)
    if sessions:
        s = tool_health_service.get_session(sessions[0]["session_id"])
        if s:
            return s
    return await tool_health_service.run_health_audit_async(profile="quick_local_health")


@router.get("/profiles")
async def get_profiles(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    schema = get_stage42_parameter_schema()
    return {
        "profiles": {k: {"description": v["description"], "overrides": v["overrides"]} for k, v in STAGE42_PROFILES.items()},
        "schema_summary": {
            "tool_id": schema.tool_id,
            "version": schema.version,
            "total_parameters": schema.total_parameters,
            "boolean_count": schema.boolean_count,
            "non_boolean_count": schema.non_boolean_count,
            "groups": schema.groups,
        },
        "parameters": {k: p.model_dump(mode="json") for k, p in schema.parameters.items()},
    }


@router.get("/overview")
async def get_overview(current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    return tool_health_service.dashboard_overview_summary()


@router.get("/inventory")
async def list_inventory(
    category: Optional[str] = Query(default=None),
    tool_type: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    items = tool_health_service.list_catalog(category=category, tool_type=tool_type, search=search)
    sliced = items[offset : offset + limit]
    return {"total": len(items), "limit": limit, "offset": offset, "tools": [i.model_dump(mode="json") for i in sliced]}


@router.get("/tools/{tool_id}")
async def get_tool_detail(tool_id: str, current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    entry = tool_health_service.get_catalog_entry(tool_id)
    if not entry:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_id}' not found.")
    sess = await _latest_or_run()
    summ = next((t for t in sess.tools if t.tool_id == entry.tool_id), None)
    return {
        "catalog": entry.model_dump(mode="json"),
        "setting": tool_health_service.get_tool_setting(entry.tool_id),
        "latest_summary": summ.model_dump(mode="json") if summ else None,
        "dimensions": [d.model_dump(mode="json") for d in sess.dimensions if d.tool_id == entry.tool_id],
        "candidates": [c.model_dump(mode="json") for c in sess.candidates if c.tool_id == entry.tool_id],
        "compatibility": next((r.model_dump(mode="json") for r in sess.compatibility_reports if r.tool_id == entry.tool_id), None),
        "capabilities": [c.model_dump(mode="json") for c in sess.capabilities if c.tool_id == entry.tool_id],
        "checks": [k.model_dump(mode="json") for k in sess.checks if k.tool_id == entry.tool_id],
        "update_advisory": next((u.model_dump(mode="json") for u in sess.updates if u.tool_id == entry.tool_id), None),
        "evidence": [e.model_dump(mode="json") for e in sess.evidence if e.tool_id == entry.tool_id],
    }


@router.get("/tools/{tool_id}/discover")
async def discover_tool_paths(tool_id: str, current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    entry = tool_health_service.get_catalog_entry(tool_id)
    if not entry:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_id}' not found.")
    cfg = tool_health_service.get_tool_setting(entry.tool_id)
    cands, warns = MultiPathExecutableDiscovery.discover_candidates(
        entry, configured_path=cfg.get("selected_executable_path"), find_all=True
    )
    sel = MultiPathExecutableDiscovery.select_candidate(cands)
    return {
        "tool_id": entry.tool_id,
        "selected": sel.model_dump(mode="json") if sel else None,
        "candidates": [c.model_dump(mode="json") for c in cands],
        "warnings": warns,
    }


@router.post("/tools/{tool_id}/configure")
async def configure_tool(
    tool_id: str,
    body: ToolConfigureRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        return tool_health_service.configure_tool_setting(
            tool_id,
            selected_executable_path=body.selected_executable_path,
            user_enabled=body.user_enabled,
            custom_search_paths=body.custom_search_paths,
            check_interval_seconds=body.check_interval_seconds,
            policy_notes=body.policy_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=redact_secrets_from_text(str(exc)))


@router.post("/tools/{tool_id}/check-parameters")
async def check_tool_parameters(
    tool_id: str,
    body: ParameterCompatRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    try:
        return tool_health_service.check_parameter_compatibility(
            tool_id, options=body.options, installed_version=body.installed_version
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/dry-run")
async def dry_run_health_plan(
    body: ToolHealthCheckRequest,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    sess = await tool_health_service.run_health_audit_async(
        profile=body.profile, explicit_overrides=body.explicit_options, dry_run=True
    )
    return sess.model_dump(mode="json")


@router.post("/check")
async def run_health_check(
    body: ToolHealthCheckRequest,
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        sess = await tool_health_service.run_health_audit_async(
            profile=body.profile, explicit_overrides=body.explicit_options, dry_run=body.dry_run
        )
        return sess.model_dump(mode="json")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=redact_secrets_from_text(str(exc)))


@router.post("/auto-update")
async def blocked_auto_update(
    tool_id: str = Query(default="all"),
    current_user: User = Depends(require_operator),
) -> Dict[str, Any]:
    try:
        tool_health_service.attempt_auto_update(tool_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    return {"blocked": True}


@router.get("/versions")
async def list_versions(session_id: Optional[str] = Query(default=None), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    s = _require_sess(session_id) if session_id else await _latest_or_run()
    return {"session_id": s.session_id, "versions": [v.model_dump(mode="json") for v in s.versions]}


@router.get("/compatibility")
async def list_compatibility(session_id: Optional[str] = Query(default=None), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    s = _require_sess(session_id) if session_id else await _latest_or_run()
    return {"session_id": s.session_id, "compatibility": [r.model_dump(mode="json") for r in s.compatibility_reports]}


@router.get("/capabilities")
async def list_capabilities(tool_id: Optional[str] = Query(default=None), session_id: Optional[str] = Query(default=None), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    s = _require_sess(session_id) if session_id else await _latest_or_run()
    caps = [c for c in s.capabilities if not tool_id or c.tool_id == tool_id]
    return {"session_id": s.session_id, "capabilities": [c.model_dump(mode="json") for c in caps]}


@router.get("/dependencies")
async def list_dependencies(session_id: Optional[str] = Query(default=None), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    s = _require_sess(session_id) if session_id else await _latest_or_run()
    return {"session_id": s.session_id, "dependencies": [d.model_dump(mode="json") for d in s.dependencies]}


@router.get("/updates")
async def list_updates(session_id: Optional[str] = Query(default=None), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    s = _require_sess(session_id) if session_id else await _latest_or_run()
    return {"session_id": s.session_id, "updates": [u.model_dump(mode="json") for u in s.updates]}


@router.get("/releases/{tool_id}")
async def get_release_info(tool_id: str, current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    entry = tool_health_service.get_catalog_entry(tool_id)
    if not entry:
        raise HTTPException(status_code=404, detail=f"Tool '{tool_id}' not found.")
    return {
        "tool_id": entry.tool_id,
        "release_source_type": entry.release_source_type,
        "release_identifier": entry.release_identifier,
        "source_repo": entry.source_repo,
        "documentation_url": entry.documentation_url,
        "install_guidance": entry.install_guidance,
    }


@router.get("/providers")
async def list_provider_health(session_id: Optional[str] = Query(default=None), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    s = _require_sess(session_id) if session_id else await _latest_or_run()
    return {"session_id": s.session_id, "providers": [p.model_dump(mode="json") for p in s.providers]}


@router.get("/unsupported")
async def list_unsupported(session_id: Optional[str] = Query(default=None), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    s = _require_sess(session_id) if session_id else await _latest_or_run()
    bad = [t for t in s.tools if t.overall_health.value in ("incompatible_version", "unsupported_version", "disabled_by_policy")]
    return {"session_id": s.session_id, "tools": [t.model_dump(mode="json") for t in bad]}


@router.get("/sessions")
async def list_sessions(limit: int = Query(default=50, ge=1, le=500), current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    return {"sessions": tool_health_service.list_sessions(limit=limit)}


@router.get("/sessions/{session_id}")
async def get_session(session_id: str, current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    return _require_sess(session_id).model_dump(mode="json")


@router.post("/sessions/{session_id}/cancel")
async def cancel_session(session_id: str, current_user: User = Depends(require_operator)) -> Dict[str, Any]:
    return {"session_id": session_id, "cancelled": tool_health_service.cancel_session(session_id)}


@router.post("/diff")
async def diff_sessions(body: ToolHealthDiffRequest, current_user: User = Depends(get_current_user)) -> Dict[str, Any]:
    try:
        return tool_health_service.diff_sessions(body.baseline_session_id, body.current_session_id).model_dump(mode="json")
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/sessions/{session_id}/export")
async def export_session(
    session_id: str,
    fmt: str = Query(default="json"),
    report_kind: str = Query(default="inventory"),
    current_user: User = Depends(get_current_user),
) -> Response:
    _require_sess(session_id)
    content = tool_health_service.export_session(session_id, fmt=fmt, report_kind=report_kind)
    f_l = fmt.strip().lower()
    ctype = (
        "text/html; charset=utf-8"
        if f_l in ("html", "htm")
        else ("text/markdown; charset=utf-8" if f_l in ("md", "markdown") else ("text/csv; charset=utf-8" if f_l == "csv" else "application/json"))
    )
    return Response(content=content, media_type=ctype, headers={"X-Content-Type-Options": "nosniff"})
