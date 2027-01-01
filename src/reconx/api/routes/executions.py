"""
REST API endpoints for Stage 6 Universal Process Executions.
Provides execution launch, status monitoring, cooperative cancellation,
raw output streaming, and cryptographic manifest retrieval.
"""

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.execution.models import ExecutionRequest, ExecutionResult, ExecutionState
from reconx.core.execution.service import execution_service

logger = logging.getLogger("reconx.api.routes.executions")

router = APIRouter(prefix="/executions", tags=["executions"])


class LaunchExecutionRequest(BaseModel):
    tool_id: str = Field(..., min_length=1, max_length=64, description="Registered tool identifier")
    target: str = Field(..., min_length=1, max_length=2048, description="Target domain, URL, or IP")
    options: dict[str, Any] = Field(default_factory=dict, description="Dictionary of tool arguments")
    timeout: float | None = Field(default=300.0, ge=1.0, le=3600.0, description="Execution timeout in seconds")
    project_id: str | None = Field(default=None, description="Optional associated project ID")
    scan_id: str | None = Field(default=None, description="Optional associated scan ID")


@router.post("/run", response_model=ExecutionResult)
async def run_execution(
    payload: LaunchExecutionRequest,
    current_user: User = Depends(require_operator),
):
    """Launch an asynchronous tool execution through the Universal Execution Framework."""
    req = ExecutionRequest(
        tool_id=payload.tool_id,
        target=payload.target,
        options=payload.options,
        timeout=payload.timeout,
        project_id=payload.project_id,
        scan_id=payload.scan_id,
        user_id=getattr(current_user, "id", None),
    )
    result = await execution_service.run_tool(req)
    err_low = (result.error_message or "").lower()
    if result.state == ExecutionState.FAILED and (
        "retired" in err_low or "is restricted" in err_low or "resolves to restricted" in err_low or "invalid target:" in err_low
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.error_message,
        )
    return result


@router.get("")
async def list_executions(
    active_only: bool = Query(False, description="Filter only currently running executions"),
    limit: int = Query(50, ge=1, le=200, description="Maximum executions to return"),
    current_user: User = Depends(get_current_user),
):
    """List running and recently concluded executions."""
    if active_only:
        return {"executions": execution_service.list_active_executions()}
    return {
        "active": execution_service.list_active_executions(),
        "recent": execution_service.list_recent_executions(limit=limit),
    }


@router.get("/{execution_id}")
async def get_execution_status(
    execution_id: str,
    current_user: User = Depends(get_current_user),
):
    """Retrieve execution status and metadata."""
    ctx = execution_service.get_context(execution_id)
    if ctx:
        return {
            "execution_id": ctx.execution_id,
            "tool_id": ctx.tool_id,
            "target": ctx.target,
            "state": ctx.state.value,
            "exit_code": ctx.exit_code,
            "execution_mode": ctx.execution_mode,
            "capability_level": ctx.capability_level,
            "fallback_reason": ctx.fallback_reason,
            "started_at": ctx.started_at.isoformat() if ctx.started_at else None,
            "completed_at": ctx.completed_at.isoformat() if ctx.completed_at else None,
            "timeout": ctx.timeout,
            "truncated": ctx.truncated,
        }

    res = execution_service._completed_results.get(execution_id)
    if res:
        return res.model_dump()

    manifest = execution_service.evidence.get_manifest(execution_id)
    if manifest:
        return {
            "execution_id": manifest.execution_id,
            "tool_id": manifest.tool_id,
            "target": manifest.target,
            "state": manifest.status,
            "exit_code": manifest.exit_code,
            "duration_seconds": manifest.duration_seconds,
            "started_at": manifest.started_at.isoformat(),
            "completed_at": manifest.completed_at.isoformat(),
            "assets_count": manifest.assets_extracted,
            "findings_count": manifest.findings_extracted,
            "execution_mode": manifest.metadata.get("execution_mode", "native"),
            "capability_level": manifest.metadata.get("capability_level", "full"),
            "fallback_reason": manifest.metadata.get("fallback_reason"),
        }

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Execution '{execution_id}' not found",
    )


@router.post("/{execution_id}/cancel")
async def cancel_execution(
    execution_id: str,
    current_user: User = Depends(require_operator),
):
    """Request cooperative or tree-aware process group cancellation."""
    success = await execution_service.cancel_execution(execution_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution '{execution_id}' is not active or could not be cancelled",
        )
    return {
        "execution_id": execution_id,
        "status": "CANCELLED",
        "message": f"Execution '{execution_id}' successfully cancelled and process group terminated",
    }


@router.get("/{execution_id}/output")
async def get_execution_output(
    execution_id: str,
    current_user: User = Depends(get_current_user),
):
    """Retrieve raw captured stdout/stderr output."""
    output = execution_service.get_output(execution_id)
    if output is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Output for execution '{execution_id}' not found",
        )
    return {"execution_id": execution_id, "output": output}


@router.get("/{execution_id}/results")
async def get_execution_results(
    execution_id: str,
    current_user: User = Depends(get_current_user),
):
    """Retrieve structured normalized assets and findings."""
    results = execution_service.get_results(execution_id)
    if not results:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Results for execution '{execution_id}' not found",
        )
    return results


@router.get("/{execution_id}/manifest")
async def get_execution_manifest(
    execution_id: str,
    current_user: User = Depends(get_current_user),
):
    """Retrieve cryptographic reproducibility manifest."""
    manifest = execution_service.evidence.get_manifest(execution_id)
    if not manifest:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Manifest for execution '{execution_id}' not found",
        )
    return manifest.model_dump()
