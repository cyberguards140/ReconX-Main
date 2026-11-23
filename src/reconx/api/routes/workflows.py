"""Workflow Orchestration & Scheduling REST API Routes for Stage 8."""

from __future__ import annotations

import logging
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.database.session import get_db
from reconx.core.workflow.coordinator import workflow_coordinator
from reconx.core.workflow.models import WorkflowDefinitionModel
from reconx.core.workflow.planner import workflow_planner
from reconx.core.workflow.registry import workflow_registry
from reconx.core.workflow.scheduler_service import scheduler_service
from reconx.core.workflow.state_manager import StateManager
from reconx.core.workflow.workflow_engine import workflow_engine

logger = logging.getLogger("reconx.api.routes.workflows")

router = APIRouter(prefix="/workflows", tags=["workflows"])


# --- Request & Response Models ---

class WorkflowRunRequest(BaseModel):
    target: str = Field(..., description="Target domain, URL, or host")
    project_id: Optional[str] = Field(None, description="Project scope association")
    parameters: Optional[dict[str, Any]] = Field(default_factory=dict, description="Step parameter overrides")


class WorkflowValidateRequest(BaseModel):
    workflow_id: Optional[str] = Field(None, description="Registered workflow ID")
    definition: Optional[dict[str, Any]] = Field(None, description="Inline workflow YAML/JSON definition")


class WorkflowPlanRequest(BaseModel):
    workflow_id: str = Field(..., description="Workflow template or registered ID")
    target: str = Field(..., description="Target domain or host")
    project_id: Optional[str] = None
    dry_run: bool = True


class ScheduleCreateRequest(BaseModel):
    name: str = Field(..., description="Descriptive schedule name")
    cron_expression: str = Field(..., description="Cron expression or interval:30m / @daily")
    workflow_name: str = Field(..., description="Registered workflow ID")
    target: str = Field(..., description="Target domain or host")
    project_id: Optional[str] = None
    priority: str = "normal"
    resource_class: str = "standard"
    parameters: Optional[dict[str, Any]] = None


# --- Workflow Catalog Endpoints ---

@router.get("")
async def list_workflows(
    detail: bool = Query(False, description="Return detailed workflow definitions if true"),
    current_user: User = Depends(get_current_user),
):
    """List available automated workflows (backward compatible with simple name lists)."""
    registered = workflow_registry.list_all()

    if not detail:
        # Backward-compatible list of strings
        names = [w.id for w in registered]
        return names

    return [w.model_dump() for w in registered]


@router.get("/templates")
async def list_templates(current_user: User = Depends(get_current_user)):
    """List all registered Stage 8 reconnaissance workflow templates with full metadata."""
    templates = workflow_registry.list_all()
    return [
        {
            "id": t.id,
            "name": t.name,
            "category": t.category,
            "description": t.description,
            "version": t.version,
            "steps_count": len(t.steps),
            "target_types": t.supported_target_types,
            "failure_policy": t.failure_policy.value if hasattr(t.failure_policy, "value") else str(t.failure_policy),
        }
        for t in templates
    ]


@router.get("/templates/{workflow_id}")
async def get_template(
    workflow_id: str,
    current_user: User = Depends(get_current_user),
):
    """Retrieve full definition for a specific workflow template."""
    wf = workflow_registry.get(workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail=f"Workflow template '{workflow_id}' not found")
    return wf.model_dump()


# --- Validation and Planning Endpoints ---

@router.post("/validate")
async def validate_workflow_dag(
    req: WorkflowValidateRequest,
    current_user: User = Depends(require_operator),
):
    """Validate workflow DAG structure, cycles, tool existence, and parameters."""
    if req.workflow_id:
        wf = workflow_registry.get(req.workflow_id)
        if not wf:
            raise HTTPException(status_code=404, detail=f"Workflow '{req.workflow_id}' not found")
        plan = workflow_planner.create_plan(wf, target="example.com", dry_run=True)
        return {
            "valid": plan.validation_passed,
            "workflow_id": wf.id,
            "total_steps": plan.total_steps,
            "execution_waves": plan.execution_waves,
            "errors": plan.errors,
        }

    if req.definition:
        try:
            model = WorkflowDefinitionModel(**req.definition)
            plan = workflow_planner.create_plan(model, target="example.com", dry_run=True)
            return {
                "valid": plan.validation_passed,
                "workflow_id": model.id,
                "total_steps": plan.total_steps,
                "execution_waves": plan.execution_waves,
                "errors": plan.errors,
            }
        except Exception as e:
            return {"valid": False, "errors": [str(e)]}

    raise HTTPException(status_code=400, detail="Must provide workflow_id or definition")


@router.post("/plan")
async def plan_workflow_execution(
    req: WorkflowPlanRequest,
    current_user: User = Depends(require_operator),
):
    """Generate dry-run execution plan with topological parallel waves and resolved arguments."""
    wf = workflow_registry.get(req.workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail=f"Workflow '{req.workflow_id}' not found")

    try:
        plan = workflow_planner.create_plan(
            workflow=wf,
            target=req.target,
            project_id=req.project_id,
            dry_run=req.dry_run,
        )
        return plan.model_dump()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


# --- Workflow Execution Endpoints ---

@router.post("/{name}/run")
async def run_workflow(
    name: str,
    req: WorkflowRunRequest,
    current_user: User = Depends(require_operator),
):
    """Execute a workflow against an authorized target."""
    try:
        result = await workflow_engine.execute_workflow(
            name=name,
            target=req.target,
            user_id=current_user.id,
            project_id=req.project_id,
        )
        return result
    except Exception as e:
        logger.error(f"Failed to execute workflow '{name}': {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/executions/{id}")
async def get_execution(
    id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve real-time execution status and step breakdown."""
    # 1. Check live memory in coordinator
    record = workflow_coordinator.get_execution_record(id)
    if record:
        return record.model_dump()

    # 2. Fallback to database
    state_manager = StateManager(db)
    db_record = await state_manager.get_execution(id)
    if not db_record:
        raise HTTPException(status_code=404, detail=f"Execution '{id}' not found")
    return db_record


@router.post("/executions/{id}/cancel")
async def cancel_execution(
    id: str,
    current_user: User = Depends(require_operator),
    db: AsyncSession = Depends(get_db),
):
    """Cancel an active workflow execution and its child tool processes."""
    # Try coordinator first
    cancelled = await workflow_coordinator.cancel_execution(id)
    if cancelled:
        return {"message": f"Workflow execution '{id}' cancelled via coordinator", "status": "CANCELLED"}

    # Fallback to database
    state_manager = StateManager(db)
    record = await state_manager.get_execution(id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Execution '{id}' not found")
    if record.status in ["SUCCESS", "FAILED", "CANCELLED"]:
        raise HTTPException(status_code=400, detail="Cannot cancel an already finished workflow")

    await state_manager.update_status(id, "CANCELLED")
    return {"message": "Workflow cancelled in database", "status": "CANCELLED"}


@router.post("/executions/{id}/pause")
async def pause_execution(
    id: str,
    current_user: User = Depends(require_operator),
):
    """Pause an active workflow execution."""
    paused = workflow_coordinator.pause_execution(id)
    if not paused:
        raise HTTPException(status_code=400, detail="Cannot pause execution (not running in coordinator)")
    return {"message": f"Workflow execution '{id}' paused", "status": "PAUSED"}


@router.post("/executions/{id}/resume")
async def resume_execution(
    id: str,
    current_user: User = Depends(require_operator),
):
    """Resume a paused workflow execution."""
    resumed = workflow_coordinator.resume_execution(id)
    if not resumed:
        raise HTTPException(status_code=400, detail="Cannot resume execution (not paused in coordinator)")
    return {"message": f"Workflow execution '{id}' resumed", "status": "RUNNING"}


# --- Schedule Management Endpoints ---

@router.get("/schedules")
async def list_schedules(
    is_active: Optional[bool] = None,
    current_user: User = Depends(get_current_user),
):
    """List persisted reconnaissance execution schedules."""
    return await scheduler_service.list_schedules(is_active=is_active)


@router.post("/schedules", status_code=status.HTTP_201_CREATED)
async def create_schedule(
    req: ScheduleCreateRequest,
    current_user: User = Depends(require_operator),
):
    """Create a new recurring or one-shot execution schedule."""
    try:
        sched = await scheduler_service.create_schedule(
            name=req.name,
            cron_expression=req.cron_expression,
            workflow_name=req.workflow_name,
            target=req.target,
            project_id=req.project_id,
            priority=req.priority,
            resource_class=req.resource_class,
            parameters=req.parameters,
        )
        return {
            "id": sched.id,
            "name": sched.name,
            "cron_expression": sched.cron_expression,
            "next_run_at": sched.next_run_at.isoformat() if sched.next_run_at else None,
            "is_active": sched.is_active,
        }
    except Exception as e:
        logger.error(f"Failed to create schedule: {e}", exc_info=True)
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.delete("/schedules/{schedule_id}")
async def delete_schedule(
    schedule_id: str,
    current_user: User = Depends(require_operator),
):
    """Delete an execution schedule."""
    deleted = await scheduler_service.delete_schedule(schedule_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Schedule '{schedule_id}' not found")
    return {"message": f"Schedule '{schedule_id}' deleted successfully"}
