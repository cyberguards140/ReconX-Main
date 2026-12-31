import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import Project, Target, User
from reconx.core.database.session import get_db
from reconx.core.scope import (
    NormalizedTarget,
    TargetValidationError,
    normalize_target,
    scope_allows,
)
from reconx.core.tools.registry import tool_registry
from reconx.core.tools.wordlist_manager import STANDARD_WORDLIST_CANDIDATES, wordlist_manager
from reconx.core.utils.http_client import is_private_ip

router = APIRouter(prefix="/tools", tags=["tools"])


class ToolRunRequest(BaseModel):
    target: str = Field(..., min_length=1, max_length=2048)
    project_id: str | None = Field(default=None, max_length=128)
    options: dict[str, Any] | None = None
    timeout: int | None = Field(default=None, ge=1, le=3600)


@router.get("")
async def list_tools(current_user: User = Depends(get_current_user)):
    """Return all reconnaissance tools with their installation and health status."""
    return tool_registry.list_tools()


@router.get("/capabilities")
async def get_capabilities(current_user: User = Depends(get_current_user)):
    """Return machine-readable capability matrix (native vs fallback, capability levels)."""
    return tool_registry.get_capability_matrix()


@router.get("/inventory/export")
async def export_tool_inventory(current_user: User = Depends(get_current_user)):
    """Export complete machine-readable tool registry inventory."""
    return tool_registry.export_inventory()


@router.get("/gobuster/wordlists")
async def get_gobuster_wordlists_status(current_user: User = Depends(get_current_user)):
    """Return status of discovered, standard, and fallback wordlists."""
    fb_path, fb_meta = wordlist_manager.resolve_wordlist()
    candidates_meta = [
        wordlist_manager.validate_wordlist(p).__dict__ for p in STANDARD_WORDLIST_CANDIDATES
    ]
    return {
        "active_wordlist": fb_path,
        "active_wordlist_valid": fb_meta.is_valid,
        "active_wordlist_lines": fb_meta.line_count,
        "active_wordlist_bytes": fb_meta.file_size_bytes,
        "system_candidates": candidates_meta,
    }


@router.get("/{tool_id}/health")
async def get_tool_health(tool_id: str, current_user: User = Depends(get_current_user)):
    """Return comprehensive 8-point health check report for a specific tool."""
    report = tool_registry.check_health(tool_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_id}' not found in registry",
        )
    return report.model_dump()


@router.post("/{tool_id}/health/check")
async def refresh_tool_health(tool_id: str, current_user: User = Depends(require_operator)):
    """Trigger an on-demand health check evaluation for a specific tool."""
    report = tool_registry.check_health(tool_id, refresh=True)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_id}' not found in registry",
        )
    return report.model_dump()


@router.get("/{tool_id}/parameters/summary")
async def get_tool_parameter_summary(tool_id: str, current_user: User = Depends(get_current_user)):
    """Return parameter registry metadata reference (preparing for Stage 5)."""
    defn = tool_registry.get_tool_definition(tool_id)
    if not defn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_id}' not found in registry",
        )
    return {
        "tool_id": tool_id,
        "parameter_registry_id": defn.parameter_ref.registry_id,
        "version": defn.parameter_ref.version,
        "total_parameters": defn.parameter_ref.total_parameters,
        "required_parameters": defn.parameter_ref.required_parameters,
        "optional_parameters": defn.parameter_ref.optional_parameters,
        "supported_flags": defn.parameter_ref.supported_flags,
        "prohibited_flags": defn.parameter_ref.prohibited_flags,
    }


@router.get("/{tool_id}")
async def get_tool(tool_id: str, current_user: User = Depends(get_current_user)):
    """Get metadata and health status for a specific tool."""
    adapter = tool_registry.get_adapter(tool_id)
    health = tool_registry.check_health(tool_id)
    defn = tool_registry.get_tool_definition(tool_id)

    if adapter:
        installed, path, version = adapter.refresh_installation_status()
        return {
            "id": adapter.id,
            "name": adapter.name,
            "category": adapter.category,
            "description": adapter.metadata.description,
            "binary": adapter.metadata.binary,
            "installed": installed,
            "executable_path": path,
            "version": version,
            "install_command": adapter.metadata.install_command,
            "documentation_url": adapter.metadata.documentation_url,
            "risk_level": adapter.metadata.risk_level,
            "default_timeout": adapter.default_timeout,
            "status": "INSTALLED" if installed else "MISSING",
            "adapter_registered": True,
            "integration_level": "level_5_adapter",
            "execution_capability": "executable",
            # Stage 4 Health & Status Fields
            "health_status": health.overall_health.value if health else "unknown",
            "version_status": health.version_status.value if health else ("compatible" if version else "unknown"),
            "installation_status": health.installation_status.value if health else ("installed" if installed else "missing"),
            "execution_readiness": health.execution_readiness.value if health else ("ready" if installed else "blocked"),
            "parameter_registry_id": defn.parameter_ref.registry_id if defn else f"{tool_id}_parameters",
            "total_parameters": defn.parameter_ref.total_parameters if defn else 0,
            "last_checked": health.last_checked if health else None,
        }

    full_catalog = tool_registry.get_full_catalog()
    if tool_id in full_catalog:
        import shutil
        cat = full_catalog[tool_id]
        bin_path = shutil.which(cat["binary"])
        return {
            "id": cat["id"],
            "name": cat["name"],
            "category": cat["category"],
            "description": cat["description"],
            "binary": cat["binary"],
            "installed": bin_path is not None,
            "executable_path": bin_path,
            "version": health.detected_version if health else None,
            "install_command": cat["install_command"],
            "documentation_url": cat["documentation_url"],
            "risk_level": cat["risk_level"],
            "default_timeout": 300,
            "status": "INSTALLED" if bin_path else "MISSING",
            "adapter_registered": False,
            "integration_level": "level_1_preview",
            "execution_capability": "preview",
            # Stage 4 Health & Status Fields
            "health_status": health.overall_health.value if health else ("warning" if bin_path else "unhealthy"),
            "version_status": health.version_status.value if health else "missing",
            "installation_status": health.installation_status.value if health else ("installed" if bin_path else "missing"),
            "execution_readiness": "requires_configuration" if bin_path else "blocked",
            "parameter_registry_id": defn.parameter_ref.registry_id if defn else f"{tool_id}_parameters",
            "total_parameters": defn.parameter_ref.total_parameters if defn else 0,
            "last_checked": health.last_checked if health else None,
        }

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Tool '{tool_id}' not found in registry",
    )


@router.post("/{tool_id}/run")
async def run_tool_manually(
    tool_id: str,
    payload: ToolRunRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    """Manually run an individual tool against an authorized target with live event streaming."""
    adapter = tool_registry.get_adapter(tool_id)
    if not adapter:
        full_catalog = tool_registry.get_full_catalog()
        if tool_id in full_catalog:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Tool '{tool_id}' is a Level 1 roadmap preview and does not currently have "
                    f"an executable backend adapter. Registered executable adapters: "
                    f"{', '.join(sorted(tool_registry._adapters.keys()))}"
                ),
            )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool '{tool_id}' not found in registry",
        )

    if getattr(adapter, "is_retired", False):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tool '{tool_id}' has been retired from active execution: vulnerability scanning is excluded from the pure reconnaissance platform.",
        )

    # Immediate validation of explicit tool options before any DB project/scope side effects (EXT-003 / EXT-013)
    raw_options = dict(payload.options or {})
    job_id_opt = raw_options.pop("job_id", None)
    if hasattr(adapter, "validate"):
        opt_ok, opt_err = adapter.validate(payload.target, raw_options)
        if not opt_ok:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Invalid tool parameters for '{tool_id}': {opt_err}",
            )

    # Immediate pre-flight loopback/metadata SSRF check before any DB project creation
    from urllib.parse import urlsplit

    raw_host = payload.target.strip()
    if "://" in raw_host:
        raw_host = urlsplit(raw_host).hostname or raw_host
    elif "/" in raw_host:
        raw_host = raw_host.split("/")[0]
    if raw_host.startswith("[") and "]" in raw_host:
        raw_host = raw_host[1:raw_host.index("]")]
    elif raw_host.count(":") == 1:
        raw_host = raw_host.split(":")[0]
    raw_host = raw_host.strip().lower()
    if (
        raw_host in ("localhost", "0.0.0.0", "127.0.0.1", "169.254.169.254", "::1", "::")
        or raw_host.startswith("127.")
        or raw_host.endswith(".localhost")
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Target address '{payload.target}' is restricted (loopback/internal/metadata)",
        )

    # 1. Project boundary resolution and authorization
    project_id = payload.project_id
    if not project_id:
        # Auto-resolve only to projects owned by this user
        user_proj = await db.scalar(
            select(Project).where(Project.owner_id == user.id).order_by(Project.created_at.desc())
        )
        if not user_proj and user.role == "admin":
            user_proj = await db.scalar(select(Project).order_by(Project.created_at.desc()))
        if user_proj:
            project_id = user_proj.id
        else:
            import uuid
            new_proj = Project(
                id=f"prj_{uuid.uuid4().hex[:12]}",
                name=f"{user.username}'s Workspace",
                slug=f"workspace-{uuid.uuid4().hex[:6]}",
                owner_id=user.id,
            )
            db.add(new_proj)
            await db.commit()
            await db.refresh(new_proj)
            project_id = new_proj.id

    proj = await db.scalar(select(Project).where(Project.id == project_id))
    if not proj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    if user.role != "admin" and proj.owner_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access to project denied",
        )

    # 2. Scope boundary evaluation & internal lab permissions
    target_rows = (
        await db.scalars(select(Target).where(Target.project_id == project_id))
    ).all()
    scope_rules = [t for t in target_rows if t.is_scope_rule or t.in_scope]
    includes: list[NormalizedTarget] = []
    excludes: list[NormalizedTarget] = []
    has_internal_scope = False

    for rule in target_rows:
        normalized = NormalizedTarget(
            rule.normalized_value or rule.target or "", rule.target_type
        )
        if rule.in_scope or rule.is_scope_rule:
            includes.append(normalized)
            if normalized.target_type in ("ip", "cidr") and is_private_ip(normalized.value.split("/")[0]):
                has_internal_scope = True
        else:
            excludes.append(normalized)

    # Target normalization
    try:
        norm = normalize_target(payload.target, allow_internal=has_internal_scope)
    except TargetValidationError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid target: {e}",
        ) from e

    from urllib.parse import urlsplit

    clean_host = norm.value
    if norm.target_type == "url":
        clean_host = urlsplit(norm.value).hostname or ""
    elif "/" in norm.value:
        clean_host = norm.value.split("/")[0]
    else:
        if norm.value.startswith("[") and "]" in norm.value:
            clean_host = norm.value[1:norm.value.index("]")]
        elif ":" in norm.value and norm.value.count(":") == 1:
            clean_host = norm.value.split(":")[0]
        else:
            clean_host = norm.value

    clean_host = clean_host.strip("[]").strip().lower()

    # Loopback & Cloud Metadata Check: Disallow under all circumstances
    if (
        clean_host in ("localhost", "0.0.0.0", "127.0.0.1", "169.254.169.254", "::1", "::")
        or clean_host.startswith("127.")
        or clean_host.endswith(".localhost")
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Target address '{payload.target}' is restricted (loopback/internal/metadata)",
        )

    # DNS resolution and TOCTOU rebinding check: inspect all addresses returned by DNS
    import socket
    from reconx.core.utils.http_client import set_dns_pin
    resolved_ips = []
    try:
        addr_infos = socket.getaddrinfo(clean_host, None)
        for _, _, _, _, sockaddr in addr_infos:
            resolved_ips.append(sockaddr[0])
    except (socket.gaierror, socket.herror):
        pass

    for ip_cand in resolved_ips:
        clean_ip = ip_cand.strip("[]")
        # Check loopback, metadata, or unspecified
        if clean_ip in ("127.0.0.1", "::1", "0.0.0.0", "169.254.169.254") or clean_ip.startswith("127."):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Target address '{payload.target}' resolves to restricted address '{ip_cand}'",
            )
        # Check private IP when not authorized by explicit internal scope rule
        if is_private_ip(clean_ip) and not has_internal_scope:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Target address '{payload.target}' resolves to private address '{ip_cand}' not permitted by scope",
            )

    # Pin the first verified safe IP for socket operations
    if resolved_ips:
        set_dns_pin(clean_host, resolved_ips[0])

    # Enforce scope rules if defined
    if includes or excludes:
        if not scope_allows(norm, includes, excludes):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Target '{payload.target}' is outside project scope boundary",
            )
    elif is_private_ip(clean_host) and not has_internal_scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Private target '{payload.target}' requires explicit project scope authorization",
        )

    # 3. Live Streaming Execution & Progress Callbacks
    import uuid
    from datetime import datetime, timezone
    from reconx.core.jobs.queue import job_queue

    job_id = job_id_opt or f"tool_{tool_id}_{uuid.uuid4().hex[:8]}"

    await job_queue.emit_event(
        "job.status",
        {
            "job_id": job_id,
            "tool_id": tool_id,
            "target": payload.target,
            "status": "RUNNING",
            "started_at": datetime.now(timezone.utc).isoformat(),
        },
    )

    async def on_stdout(line: str):
        await job_queue.emit_event(
            "job.output",
            {
                "job_id": job_id,
                "tool_id": tool_id,
                "target": payload.target,
                "stream": "stdout",
                "line": line.rstrip("\r\n"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )

    async def on_stderr(line: str):
        await job_queue.emit_event(
            "job.output",
            {
                "job_id": job_id,
                "tool_id": tool_id,
                "target": payload.target,
                "stream": "stderr",
                "line": line.rstrip("\r\n"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
        )

    res = await adapter.run(
        target=payload.target,
        options=raw_options,
        timeout=payload.timeout or adapter.default_timeout,
        on_stdout=on_stdout,
        on_stderr=on_stderr,
    )

    parsed_assets = adapter.normalize_assets(res.stdout, payload.target)
    parsed_findings = adapter.normalize_findings(res.stdout, payload.target)

    # Ingest and correlate observations into the attack-surface graph
    correlation_stats = {}
    try:
        from reconx.core.intelligence.correlator import ReconCorrelator
        correlator = ReconCorrelator(db)
        correlation_stats = await correlator.ingest_tool_execution(
            project_id=project_id,
            tool_id=tool_id,
            target=payload.target,
            stdout=res.stdout,
            job_id=job_id,
            raw_evidence_ref=f"output_{job_id}",
        )
    except Exception as _corr_err:
        logger.warning(f"Error during correlation ingestion: {_corr_err}")

    await job_queue.emit_event(
        "job.completed",
        {
            "job_id": job_id,
            "tool_id": tool_id,
            "target": payload.target,
            "exit_code": res.exit_code,
            "duration_seconds": res.duration_seconds,
            "assets_count": len(parsed_assets),
            "findings_count": len(parsed_findings),
            "correlation_stats": correlation_stats,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        },
    )

    return {
        "job_id": job_id,
        "tool_id": tool_id,
        "target": payload.target,
        "exit_code": res.exit_code,
        "duration_seconds": res.duration_seconds,
        "execution_mode": getattr(res, "execution_mode", "native"),
        "capability_level": getattr(res, "capability_level", "full"),
        "fallback_reason": getattr(res, "fallback_reason", None),
        "stdout": res.stdout,
        "stderr": res.stderr,
        "assets": parsed_assets,
        "findings": parsed_findings,
        "correlation": correlation_stats,
    }
