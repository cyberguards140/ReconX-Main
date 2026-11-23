"""
Unified Workflow Execution Coordinator for Stage 8.
Orchestrates sequential, parallel, dependency-aware, and conditional multi-tool workflows,
integrating Stage 6 execution with Stage 7 unified intelligence ingestion.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
import logging
from typing import Any, Callable, Optional
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.database.models import Project, User, WorkflowExecution, WorkflowRun, WorkflowStep
from reconx.core.database.session import async_session_factory
from reconx.core.execution.models import ExecutionRequest, ExecutionResult, ExecutionState
from reconx.core.execution.service import UniversalExecutionService
from reconx.core.intelligence.canonical import Canonicalizer
from reconx.core.intelligence.enums import AssetType, ObservationType
from reconx.core.intelligence.pipeline import IngestionRequest, UnifiedIngestionPipeline
from reconx.core.scope import normalize_target
from reconx.core.workflow.event_bus import event_bus
from reconx.core.workflow.models import (
    ConditionOperator,
    FailureClass,
    FailurePolicy,
    StepExecutionRecord,
    StepStatus,
    WorkflowCondition,
    WorkflowDefinitionModel,
    WorkflowExecutionPlan,
    WorkflowExecutionRecord,
    WorkflowStatus,
    WorkflowStepDefinition,
)
from reconx.core.workflow.planner import WorkflowPlanner
from reconx.core.workflow.registry import workflow_registry
from reconx.core.workflow.resources import resource_manager
from reconx.core.workflow.retries import FailureClassifier, retry_policy_manager

logger = logging.getLogger("reconx.core.workflow.coordinator")


class WorkflowCoordinator:
    """Authoritative execution coordinator orchestrating multi-step reconnaissance pipelines."""

    def __init__(self):
        self.execution_service = UniversalExecutionService()
        self._active_executions: dict[str, WorkflowExecutionRecord] = {}
        self._execution_locks: dict[str, asyncio.Lock] = {}

    def get_execution_state(self, exec_id: str) -> WorkflowExecutionRecord | None:
        """Retrieve live or memory-cached execution record."""
        return self._active_executions.get(exec_id)

    async def cancel_workflow(self, exec_id: str) -> bool:
        """Request immediate cancellation of a running workflow execution."""
        rec = self._active_executions.get(exec_id)
        if not rec:
            return False

        rec.cancellation_requested = True
        rec.status = WorkflowStatus.CANCELLED
        rec.finished_at = datetime.now(timezone.utc)

        for step in rec.steps.values():
            if step.status in (StepStatus.PENDING, StepStatus.QUEUED, StepStatus.WAITING_FOR_DEPENDENCY):
                step.status = StepStatus.CANCELLED
            elif step.status == StepStatus.RUNNING:
                step.status = StepStatus.CANCELLED
                # Stage 6 process termination happens via execution_service context

        await self._persist_execution_state(rec)
        await event_bus.publish("WorkflowCancelled", {"execution_id": exec_id})
        return True

    async def pause_workflow(self, exec_id: str) -> bool:
        """Pause workflow execution, preventing subsequent waves from starting."""
        rec = self._active_executions.get(exec_id)
        if not rec or rec.status != WorkflowStatus.RUNNING:
            return False

        rec.is_paused = True
        rec.status = WorkflowStatus.PAUSED
        await self._persist_execution_state(rec)
        await event_bus.publish("WorkflowPaused", {"execution_id": exec_id})
        return True

    async def resume_workflow(self, exec_id: str) -> bool:
        """Resume a paused workflow execution."""
        rec = self._active_executions.get(exec_id)
        if not rec or rec.status != WorkflowStatus.PAUSED:
            return False

        rec.is_paused = False
        rec.status = WorkflowStatus.RUNNING
        await self._persist_execution_state(rec)
        await event_bus.publish("WorkflowResumed", {"execution_id": exec_id})
        return True

    # Operational aliases
    cancel_execution = cancel_workflow
    pause_execution = pause_workflow
    resume_execution = resume_workflow
    get_execution_record = get_execution_state

    def _evaluate_conditions(
        self,
        conditions: list[WorkflowCondition],
        accumulated_intelligence: dict[str, Any],
    ) -> bool:
        """Evaluate structured conditions against preceding workflow intelligence."""
        if not conditions:
            return True

        for cond in conditions:
            actual = accumulated_intelligence.get(cond.field)
            op = cond.operator
            expected = cond.value

            if op == ConditionOperator.NOT_EMPTY:
                if not actual:
                    return False
            elif op == ConditionOperator.EQUALS:
                if actual != expected:
                    return False
            elif op == ConditionOperator.NOT_EQUALS:
                if actual == expected:
                    return False
            elif op == ConditionOperator.CONTAINS:
                if not actual or expected not in actual:
                    return False
            elif op == ConditionOperator.GREATER_THAN:
                try:
                    if float(actual or 0) <= float(expected):
                        return False
                except (ValueError, TypeError):
                    return False
        return True

    async def execute_workflow(
        self,
        workflow_id_or_name: str | WorkflowDefinitionModel | None = None,
        target: str = "",
        project_id: str = "default_project",
        user_id: str = "system",
        parameters_override: dict[str, dict[str, Any]] | None = None,
        tool_parameters: dict[str, Any] | None = None,
        definition_or_name: str | WorkflowDefinitionModel | None = None,
    ) -> WorkflowExecutionRecord:
        """Execute a full workflow according to its DAG plan and resource controls."""
        target_wf = definition_or_name if definition_or_name is not None else workflow_id_or_name
        if isinstance(target_wf, WorkflowDefinitionModel):
            wf = target_wf
        elif target_wf:
            wf = workflow_registry.get(str(target_wf))
        else:
            raise ValueError("No workflow definition or name provided.")

        if not wf:
            raise ValueError(f"Workflow '{target_wf}' not found in registry.")

        # 1. Plan and validate workflow
        plan = WorkflowPlanner.plan(wf, target=target, project_id=project_id)
        if not plan.validation_passed:
            err_msg = "; ".join(plan.errors)
            raise ValueError(f"Workflow planning failed: {err_msg}")

        # 2. Initialize execution tracking record
        rec = WorkflowExecutionRecord(
            workflow_id=wf.id,
            workflow_name=wf.name,
            target=target,
            project_id=project_id,
            user_id=user_id,
            status=WorkflowStatus.RUNNING,
            started_at=datetime.now(timezone.utc),
        )
        for s in wf.steps:
            rec.steps[s.id] = StepExecutionRecord(step_id=s.id, tool_id=s.tool_id)

        self._active_executions[rec.id] = rec
        await self._persist_execution_state(rec)
        await event_bus.publish("WorkflowStarted", {"execution_id": rec.id, "workflow": wf.id, "target": target})

        accumulated_intelligence: dict[str, Any] = {
            "subdomains": [],
            "http_endpoints": [],
            "open_ports": [],
            "technologies": [],
            "has_subdomains": False,
            "has_http_endpoints": False,
            "has_open_ports": False,
        }

        step_map = {s.id: s for s in wf.steps}

        try:
            # 3. Execute in planned parallel waves
            for wave_idx, wave_step_ids in enumerate(plan.execution_waves):
                if rec.cancellation_requested:
                    break

                while rec.is_paused:
                    await asyncio.sleep(0.5)
                    if rec.cancellation_requested:
                        break

                # Steps in current wave execute concurrently up to max_concurrent_steps
                wave_tasks = [
                    self._execute_step(
                        rec=rec,
                        step=step_map[sid],
                        target=target,
                        project_id=project_id,
                        accumulated_intelligence=accumulated_intelligence,
                        param_override=(parameters_override or {}).get(sid),
                    )
                    for sid in wave_step_ids
                ]

                # Run wave steps concurrently
                wave_results = await asyncio.gather(*wave_tasks, return_exceptions=True)

                # Check if any step failed and evaluate failure policy
                wave_failed = False
                for r in wave_results:
                    if isinstance(r, Exception) or (isinstance(r, StepExecutionRecord) and r.status == StepStatus.FAILED):
                        wave_failed = True

                if wave_failed and wf.failure_policy == FailurePolicy.STOP_ON_FAILURE:
                    rec.status = WorkflowStatus.FAILED
                    rec.error = f"Workflow halted due to failure in wave {wave_idx + 1}"
                    break

            # 4. Finalize workflow execution
            if not rec.cancellation_requested:
                has_failures = any(s.status == StepStatus.FAILED for s in rec.steps.values())
                all_succeeded = all(s.status in (StepStatus.COMPLETED, StepStatus.SKIPPED) for s in rec.steps.values())

                if all_succeeded:
                    rec.status = WorkflowStatus.COMPLETED
                elif has_failures and wf.failure_policy != FailurePolicy.STOP_ON_FAILURE:
                    rec.status = WorkflowStatus.PARTIALLY_COMPLETED
                else:
                    rec.status = WorkflowStatus.FAILED

            rec.finished_at = datetime.now(timezone.utc)
            rec.summary = {
                "total_steps": len(wf.steps),
                "completed": sum(1 for s in rec.steps.values() if s.status == StepStatus.COMPLETED),
                "failed": sum(1 for s in rec.steps.values() if s.status == StepStatus.FAILED),
                "skipped": sum(1 for s in rec.steps.values() if s.status == StepStatus.SKIPPED),
                "cancelled": sum(1 for s in rec.steps.values() if s.status == StepStatus.CANCELLED),
                "intelligence_collected": {
                    "subdomains_count": len(accumulated_intelligence.get("subdomains", [])),
                    "http_endpoints_count": len(accumulated_intelligence.get("http_endpoints", [])),
                    "open_ports_count": len(accumulated_intelligence.get("open_ports", [])),
                },
            }

            await self._persist_execution_state(rec)
            event_type = "WorkflowCompleted" if rec.status == WorkflowStatus.COMPLETED else "WorkflowFinished"
            await event_bus.publish(event_type, {"execution_id": rec.id, "status": rec.status.value})

        except Exception as e:
            logger.error(f"Workflow execution {rec.id} failed with unhandled exception: {e}", exc_info=True)
            rec.status = WorkflowStatus.FAILED
            rec.error = str(e)
            rec.finished_at = datetime.now(timezone.utc)
            await self._persist_execution_state(rec)

        return rec

    async def _execute_step(
        self,
        rec: WorkflowExecutionRecord,
        step: WorkflowStepDefinition,
        target: str,
        project_id: str,
        accumulated_intelligence: dict[str, Any],
        param_override: dict[str, Any] | None = None,
    ) -> StepExecutionRecord:
        """Execute a single workflow step with condition check, resource quota, and retry policy."""
        step_rec = rec.steps[step.id]

        if rec.cancellation_requested:
            step_rec.status = StepStatus.CANCELLED
            return step_rec

        # 1. Condition check
        if step.conditions and not self._evaluate_conditions(step.conditions, accumulated_intelligence):
            step_rec.status = StepStatus.SKIPPED
            step_rec.output_summary = {"skipped_reason": "Preconditions not satisfied"}
            return step_rec

        # 2. Acquire resource slot
        acquired = await resource_manager.acquire_slot(step.tool_id, target, timeout=15.0)
        if not acquired:
            step_rec.status = StepStatus.FAILED
            step_rec.error = f"Resource slot acquisition timeout for tool '{step.tool_id}'."
            step_rec.failure_class = FailureClass.RESOURCE_EXHAUSTED
            return step_rec

        step_rec.status = StepStatus.RUNNING
        step_rec.started_at = datetime.now(timezone.utc)

        merged_params = dict(step.parameters)
        if param_override:
            merged_params.update(param_override)

        retries_remaining = step.retries
        attempt = 0

        try:
            while attempt <= retries_remaining:
                if rec.cancellation_requested:
                    step_rec.status = StepStatus.CANCELLED
                    break

                try:
                    # Execute via Stage 6 UniversalExecutionService
                    req = ExecutionRequest(
                        tool_id=step.tool_id,
                        target=target,
                        options=merged_params,
                        timeout=float(step.timeout),
                    )
                    exec_result = await self.execution_service.run_tool(req)

                    step_rec.execution_id = getattr(exec_result, "execution_id", f"exec_{uuid.uuid4().hex[:8]}")
                    step_rec.exit_code = getattr(exec_result, "exit_code", 0)
                    step_rec.raw_evidence_path = getattr(exec_result, "evidence_path", getattr(exec_result, "raw_output_path", None))
                    step_rec.raw_evidence_sha256 = getattr(exec_result, "evidence_sha256", getattr(exec_result, "raw_output_sha256", None))
                    
                    state_val = getattr(exec_result, "state", getattr(exec_result, "status", None))
                    state_str = state_val.value if hasattr(state_val, "value") else str(state_val)

                    step_rec.output_summary = {
                        "lines_count": len((getattr(exec_result, "stdout", "") or "").splitlines()),
                        "status": state_str,
                    }

                    is_success = (
                        step_rec.exit_code == 0
                        or state_val in (ExecutionState.COMPLETED, "COMPLETED", "success")
                        or state_str.upper() in ("COMPLETED", "SUCCESS")
                    )

                    if is_success:
                        step_rec.status = StepStatus.COMPLETED
                        step_rec.finished_at = datetime.now(timezone.utc)

                        # Ingest through Stage 7 UnifiedIngestionPipeline
                        await self._ingest_step_results(
                            project_id=project_id,
                            step=step,
                            exec_result=exec_result,
                            accumulated_intelligence=accumulated_intelligence,
                        )
                        break
                    else:
                        failure_class = FailureClassifier.classify(
                            exit_code=exec_result.exit_code,
                            error_msg=exec_result.error_message,
                            stderr=exec_result.stderr,
                        )
                        step_rec.failure_class = failure_class
                        step_rec.error = exec_result.error_message or "Tool execution exited with nonzero status."

                        if FailureClassifier.is_retryable(failure_class) and attempt < retries_remaining:
                            attempt += 1
                            step_rec.retry_count = attempt
                            step_rec.status = StepStatus.RETRYING
                            delay = retry_policy_manager.compute_backoff(attempt)
                            logger.info(f"Retrying step {step.id} (attempt {attempt}) after {delay}s delay...")
                            await asyncio.sleep(delay)
                            continue
                        else:
                            step_rec.status = StepStatus.FAILED
                            step_rec.finished_at = datetime.now(timezone.utc)
                            break

                except asyncio.TimeoutError:
                    step_rec.failure_class = FailureClass.TIMEOUT
                    step_rec.error = f"Step timed out after {step.timeout}s"
                    if attempt < retries_remaining:
                        attempt += 1
                        step_rec.retry_count = attempt
                        await asyncio.sleep(2.0)
                        continue
                    step_rec.status = StepStatus.TIMED_OUT
                    step_rec.finished_at = datetime.now(timezone.utc)
                    break
                except Exception as ex:
                    step_rec.failure_class = FailureClass.PROCESS_FAILED
                    step_rec.error = str(ex)
                    step_rec.status = StepStatus.FAILED
                    step_rec.finished_at = datetime.now(timezone.utc)
                    break

        finally:
            await resource_manager.release_slot(step.tool_id, target)

        return step_rec

    async def _ingest_step_results(
        self,
        project_id: str,
        step: WorkflowStepDefinition,
        exec_result: ExecutionResult,
        accumulated_intelligence: dict[str, Any],
    ) -> None:
        """Stream parsed output through Stage 7 UnifiedIngestionPipeline."""
        stdout = exec_result.stdout or ""
        lines = [line.strip() for line in stdout.splitlines() if line.strip() and not line.startswith("[")]

        if not lines:
            return

        async with async_session_factory() as db:
            pipeline = UnifiedIngestionPipeline(db)
            ingest_requests: list[IngestionRequest] = []

            for line in lines[:100]:  # Bounded ingestion chunk
                # Infer observation type based on tool
                obs_type = ObservationType.GENERIC_OBSERVATION
                atype = AssetType.DOMAIN

                if step.tool_id == "subfinder":
                    obs_type = ObservationType.GENERIC_OBSERVATION
                    atype = AssetType.SUBDOMAIN
                    accumulated_intelligence["subdomains"].append(line)
                    accumulated_intelligence["has_subdomains"] = True
                elif step.tool_id == "dnsx":
                    obs_type = ObservationType.DNS_A
                    atype = AssetType.DOMAIN
                elif step.tool_id == "httpx":
                    obs_type = ObservationType.HTTP_RESPONSE
                    atype = AssetType.URL
                    accumulated_intelligence["http_endpoints"].append(line)
                    accumulated_intelligence["has_http_endpoints"] = True
                elif step.tool_id == "nmap":
                    obs_type = ObservationType.PORT_OPEN
                    atype = AssetType.SERVICE
                    accumulated_intelligence["open_ports"].append(line)
                    accumulated_intelligence["has_open_ports"] = True
                elif step.tool_id in ("katana", "gau"):
                    obs_type = ObservationType.URL_DISCOVERED
                    atype = AssetType.URL
                    accumulated_intelligence["http_endpoints"].append(line)
                    accumulated_intelligence["has_http_endpoints"] = True

                ingest_requests.append(
                    IngestionRequest(
                        project_id=project_id,
                        source_tool_id=step.tool_id,
                        raw_value=line,
                        asset_type=atype,
                        observation_type=obs_type,
                        execution_id=exec_result.execution_id,
                        raw_evidence_path=getattr(exec_result, "evidence_path", getattr(exec_result, "raw_output_path", None)),
                        raw_evidence_sha256=getattr(exec_result, "evidence_sha256", getattr(exec_result, "raw_output_sha256", None)),
                    )
                )

            if ingest_requests:
                try:
                    await pipeline.ingest_batch(ingest_requests)
                except Exception as ex:
                    logger.warning(f"Unified ingestion warning for step {step.id}: {ex}")

    async def _persist_execution_state(self, rec: WorkflowExecutionRecord) -> None:
        """Update relational database records for WorkflowExecution, WorkflowRun, and WorkflowStep."""
        try:
            async with async_session_factory() as db:
                from reconx.core.database.models import Project, User, WorkflowDefinition

                # Ensure valid user_id
                user_row = await db.scalar(select(User).where(User.id == rec.user_id))
                if not user_row:
                    user_row = await db.scalar(select(User).limit(1))
                    if not user_row:
                        user_row = User(id=rec.user_id or "system", username="system", email="system@reconx.local", role="admin")
                        db.add(user_row)
                        await db.flush()
                valid_user_id = user_row.id

                # Ensure valid project_id
                proj_row = await db.scalar(select(Project).where(Project.id == rec.project_id))
                if not proj_row:
                    proj_row = await db.scalar(select(Project).limit(1))
                    if not proj_row:
                        proj_row = Project(id="default_project", name="Default Project", owner_id=valid_user_id)
                        db.add(proj_row)
                        await db.flush()
                valid_proj_id = proj_row.id

                # Ensure valid workflow_id in workflow_definitions
                wf_row = await db.scalar(select(WorkflowDefinition).where(WorkflowDefinition.id == rec.workflow_id))
                if not wf_row:
                    wf_row = WorkflowDefinition(
                        id=rec.workflow_id,
                        project_id=valid_proj_id,
                        name=rec.workflow_name or rec.workflow_id,
                        is_template=True,
                        steps_dag_json="{}",
                        created_by=valid_user_id,
                    )
                    db.add(wf_row)
                    await db.flush()
                valid_wf_id = wf_row.id

                # 1. Update or create WorkflowExecution
                db_exec = await db.scalar(
                    select(WorkflowExecution).where(WorkflowExecution.id == rec.id)
                )
                if not db_exec:
                    db_exec = WorkflowExecution(
                        id=rec.id,
                        workflow_name=rec.workflow_name,
                        target=rec.target,
                        user_id=valid_user_id,
                        status=rec.status.value,
                        started_at=rec.started_at,
                    )
                    db.add(db_exec)
                else:
                    db_exec.status = rec.status.value
                    db_exec.finished_at = rec.finished_at
                    db_exec.result_summary = json.dumps(rec.summary, default=str)

                # 2. Update or create WorkflowRun
                db_run = await db.scalar(
                    select(WorkflowRun).where(WorkflowRun.id == rec.id)
                )
                if not db_run:
                    db_run = WorkflowRun(
                        id=rec.id,
                        project_id=valid_proj_id,
                        workflow_id=valid_wf_id,
                        status=rec.status.value,
                        started_at=rec.started_at,
                    )
                    db.add(db_run)
                else:
                    db_run.status = rec.status.value
                    db_run.completed_at = rec.finished_at
                    db_run.error = rec.error

                # 3. Synchronize WorkflowSteps
                for sid, srec in rec.steps.items():
                    step_key = f"{rec.id}_{sid}"
                    db_step = await db.scalar(
                        select(WorkflowStep).where(WorkflowStep.id == step_key)
                    )
                    if not db_step:
                        db_step = WorkflowStep(
                            id=step_key,
                            workflow_run_id=rec.id,
                            step_name=sid,
                            step_type=srec.tool_id,
                            status=srec.status.value,
                            started_at=srec.started_at,
                        )
                        db.add(db_step)
                    else:
                        db_step.status = srec.status.value
                        db_step.completed_at = srec.finished_at
                        db_step.error = srec.error
                        db_step.output_json = json.dumps(srec.output_summary, default=str)

                await db.commit()
        except Exception as e:
            logger.warning(f"Could not persist workflow execution state to database: {e}")


workflow_coordinator = WorkflowCoordinator()
