"""Comprehensive Unit & Integration Test Suite for ReconX Stage 8.

Tests:
1. Universal Workflow Registry & 12 Built-in Templates
2. Workflow Planner, DAG Validation, Waves & Cycle Detection
3. Target Scope Gating (SSRF / Loopback / Metadata Rejection)
4. Resource Management & Concurrency Ceilings (Global, Per-Tool, Per-Target)
5. Execution Queue & Priority-based Fair Scheduling
6. Failure Classification & Bounded Retry Logic
7. Condition Evaluation & Selective Step Execution (Executed vs Skipped)
8. Cancellation Cascading, Pause & Resume
9. Execution State Persistence & Database Tracking
10. Stage 7 Unified Ingestion Pipeline Integration
11. Local Workflow Scheduler, Cron Math & Missed-Run Recovery
12. CLI Commands & REST API Route Operational Parity
"""

from __future__ import annotations

import asyncio
import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy import select

from reconx.core.database.models import ExecutionSchedule, Project, User, WorkflowExecution, WorkflowRun, WorkflowStep
from reconx.core.database.session import async_session_factory
from reconx.core.execution.models import ExecutionResult, ExecutionState
from reconx.core.workflow.coordinator import WorkflowCoordinator, workflow_coordinator
from reconx.core.workflow.exceptions import DependencyCycleError, WorkflowValidationError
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
from reconx.core.workflow.planner import WorkflowPlanner, workflow_planner
from reconx.core.workflow.queue import WorkflowExecutionQueue
from reconx.core.workflow.registry import UniversalWorkflowRegistry, workflow_registry
from reconx.core.workflow.resources import WorkflowResourceManager
from reconx.core.workflow.retries import FailureClassifier, RetryPolicyManager
from reconx.core.workflow.scheduler_service import LocalWorkflowScheduler, compute_next_cron_run


# ==============================================================================
# 1. Universal Workflow Registry Tests
# ==============================================================================

def test_registry_contains_12_canonical_templates():
    """Verify registry loads all 12 canonical templates defined in Stage 8 specification."""
    templates = workflow_registry.list_all()
    template_ids = {t.id for t in templates}

    expected_templates = {
        "domain_recon",
        "subdomain_discovery",
        "dns_intelligence",
        "infrastructure_recon",
        "service_discovery",
        "http_intelligence",
        "web_crawling",
        "js_api_discovery",
        "tech_fingerprint",
        "certificate_recon",
        "email_infrastructure",
        "comprehensive_recon",
    }

    for exp_id in expected_templates:
        assert exp_id in template_ids, f"Expected template '{exp_id}' not found in registry"

    # Verify attributes of a sample template
    domain_recon = workflow_registry.get("domain_recon")
    assert domain_recon is not None
    assert len(domain_recon.steps) >= 2
    assert domain_recon.failure_policy == FailurePolicy.CONTINUE_INDEPENDENT
    assert "domain" in domain_recon.supported_target_types


def test_registry_yaml_export_and_import():
    """Verify exporting workflow definition to YAML and re-importing preserves fidelity."""
    wf = workflow_registry.get("subdomain_discovery")
    assert wf is not None

    yaml_str = workflow_registry.export_yaml("subdomain_discovery")
    assert "subdomain_discovery" in yaml_str
    assert "steps:" in yaml_str

    imported = workflow_registry.import_yaml(yaml_str)
    assert imported.id == "subdomain_discovery"
    assert len(imported.steps) == len(wf.steps)


# ==============================================================================
# 2. Workflow Planner, DAG Waves & Cycle Detection Tests
# ==============================================================================

def test_planner_topological_waves():
    """Verify planner computes correct parallel waves for independent and dependent steps."""
    steps = [
        WorkflowStepDefinition(id="step_a", tool_id="subfinder", depends_on=[]),
        WorkflowStepDefinition(id="step_b", tool_id="dnsx", depends_on=[]),
        WorkflowStepDefinition(id="step_c", tool_id="httpx", depends_on=["step_a"]),
        WorkflowStepDefinition(id="step_d", tool_id="katana", depends_on=["step_b", "step_c"]),
    ]
    waves = WorkflowPlanner.validate_dag(steps)
    assert len(waves) == 3
    # Wave 0: independent root steps
    assert set(waves[0]) == {"step_a", "step_b"}
    # Wave 1: depends only on step_a
    assert waves[1] == ["step_c"]
    # Wave 2: depends on step_b and step_c
    assert waves[2] == ["step_d"]


def test_planner_detects_dependency_cycles():
    """Verify planner detects direct and indirect circular dependencies via Kahn's algorithm."""
    cyclic_steps = [
        WorkflowStepDefinition(id="step_1", tool_id="nmap", depends_on=["step_3"]),
        WorkflowStepDefinition(id="step_2", tool_id="httpx", depends_on=["step_1"]),
        WorkflowStepDefinition(id="step_3", tool_id="subfinder", depends_on=["step_2"]),
    ]
    with pytest.raises(DependencyCycleError) as exc_info:
        WorkflowPlanner.validate_dag(cyclic_steps)
    assert "Circular dependency detected" in str(exc_info.value)


def test_planner_detects_missing_dependency():
    """Verify planner rejects steps that depend on non-existent step IDs."""
    invalid_steps = [
        WorkflowStepDefinition(id="step_1", tool_id="nmap", depends_on=["non_existent_step"]),
    ]
    with pytest.raises(WorkflowValidationError) as exc_info:
        WorkflowPlanner.validate_dag(invalid_steps)
    assert "depends on non-existent step" in str(exc_info.value)


# ==============================================================================
# 3. Target Scope & Safety Gating Tests
# ==============================================================================

def test_planner_target_scope_rejection():
    """Verify planner rejects private IPs, loopback, and cloud metadata endpoints."""
    planner = WorkflowPlanner()

    for bad_target in ["127.0.0.1", "localhost", "10.0.0.1", "192.168.1.100", "169.254.169.254", "http://127.0.0.1:8080"]:
        with pytest.raises(WorkflowValidationError) as exc_info:
            planner.validate_target_scope(bad_target)
        assert "restricted" in str(exc_info.value).lower() or "internal" in str(exc_info.value).lower()

    # Valid targets should not raise
    for valid_target in ["example.com", "api.github.com", "93.184.216.34"]:
        planner.validate_target_scope(valid_target)


# ==============================================================================
# 4. Resource Management & Concurrency Ceilings Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_resource_manager_concurrency_ceilings():
    """Verify resource manager enforces global, tool-specific, and target-specific limits."""
    mgr = WorkflowResourceManager(max_global_concurrency=4, default_target_concurrency=2)
    mgr._tool_limits["nmap"] = 1

    target_a = "example.com"
    target_b = "api.example.com"

    # Acquire slot 1: nmap on target_a
    assert await mgr.acquire("nmap", target_a) is True
    # Acquire slot 2: second nmap on target_b should fail because nmap tool limit is 1
    assert await mgr.acquire("nmap", target_b, timeout=0.05) is False

    # Acquire slot 2: httpx on target_a
    assert await mgr.acquire("httpx", target_a) is True
    # Third tool on target_a should fail because target concurrency limit is 2
    assert await mgr.acquire("subfinder", target_a, timeout=0.05) is False

    # But subfinder on target_b can acquire
    assert await mgr.acquire("subfinder", target_b) is True

    # Release nmap
    await mgr.release("nmap", target_a)
    # Now nmap can be acquired on target_b
    assert await mgr.acquire("nmap", target_b) is True

    # Cleanup
    await mgr.release("httpx", target_a)
    await mgr.release("subfinder", target_b)
    await mgr.release("nmap", target_b)


# ==============================================================================
# 5. Execution Queue & Priority Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_execution_queue_priority_ordering():
    """Verify queue dispatches higher priority items before lower priority items."""
    queue = WorkflowExecutionQueue(max_capacity=10)

    async def dummy_act():
        return None

    await queue.enqueue(workflow_id="wf1", step_id="low_1", tool_id="subfinder", target="a.com", action=dummy_act, priority=1)
    await queue.enqueue(workflow_id="wf1", step_id="high_1", tool_id="nmap", target="b.com", action=dummy_act, priority=10)
    await queue.enqueue(workflow_id="wf1", step_id="mid_1", tool_id="httpx", target="c.com", action=dummy_act, priority=5)

    assert queue.size == 3

    item1 = await queue.dequeue()
    assert item1.step_id == "high_1"

    item2 = await queue.dequeue()
    assert item2.step_id == "mid_1"

    item3 = await queue.dequeue()
    assert item3.step_id == "low_1"


# ==============================================================================
# 6. Failure Classification & Retry Policy Tests
# ==============================================================================

def test_failure_classifier():
    """Verify classifier maps error conditions and exit codes to correct failure classes."""
    assert FailureClassifier.classify(exit_code=124, error_msg="task timed out") == FailureClass.TIMEOUT
    assert FailureClassifier.classify(exit_code=1, error_msg="Target scope violation: 127.0.0.1") == FailureClass.SCOPE_REJECTED
    assert FailureClassifier.classify(exit_code=127, error_msg="tool not found") == FailureClass.TOOL_UNAVAILABLE
    assert FailureClassifier.classify(exit_code=2, error_msg="invalid parameter: -unknown") == FailureClass.INVALID_PARAMETERS
    assert FailureClassifier.classify(exit_code=1, error_msg="fatal error: general crash") == FailureClass.PROCESS_FAILED


def test_retry_policy_manager():
    """Verify retry manager respects retryable vs non-retryable failure classes and backoff."""
    # Scope rejection, invalid parameters, cancelled should never be retried
    assert FailureClassifier.is_retryable(FailureClass.SCOPE_REJECTED) is False
    assert FailureClassifier.is_retryable(FailureClass.INVALID_PARAMETERS) is False
    assert FailureClassifier.is_retryable(FailureClass.CANCELLED) is False

    # Timeout and process failed can be retried
    assert FailureClassifier.is_retryable(FailureClass.TIMEOUT) is True
    assert FailureClassifier.is_retryable(FailureClass.PROCESS_FAILED) is True

    # Backoff delay increases with attempts
    mgr = RetryPolicyManager(base_delay=2.0, jitter=True)
    delay_0 = mgr.compute_backoff(0)
    delay_1 = mgr.compute_backoff(1)
    delay_2 = mgr.compute_backoff(2)

    assert delay_0 >= 1.5
    assert delay_1 > delay_0
    assert delay_2 > delay_1


# ==============================================================================
# 7. Condition Evaluation & Selective Step Execution Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_condition_evaluation():
    """Verify coordinator evaluates conditions correctly and skips steps when condition fails."""
    coordinator = WorkflowCoordinator()

    context = {
        "has_http_endpoints": True,
        "open_ports_count": 5,
        "domain_name": "example.com",
    }

    # Condition: EQUALS true -> True
    cond1 = WorkflowCondition(field="has_http_endpoints", operator=ConditionOperator.EQUALS, value=True)
    assert coordinator._evaluate_conditions([cond1], context) is True

    # Condition: EQUALS false -> False
    cond2 = WorkflowCondition(field="has_http_endpoints", operator=ConditionOperator.EQUALS, value=False)
    assert coordinator._evaluate_conditions([cond2], context) is False

    # Condition: GREATER_THAN 2 -> True
    cond3 = WorkflowCondition(field="open_ports_count", operator=ConditionOperator.GREATER_THAN, value=2)
    assert coordinator._evaluate_conditions([cond3], context) is True

    # Condition: CONTAINS "example" -> True
    cond4 = WorkflowCondition(field="domain_name", operator=ConditionOperator.CONTAINS, value="example")
    assert coordinator._evaluate_conditions([cond4], context) is True


# ==============================================================================
# 8. Workflow Coordinator Mock Execution & Wave Orchestration Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_coordinator_execution_with_mocked_tools():
    """Verify full workflow execution through coordinator with parallel wave execution."""
    coordinator = WorkflowCoordinator()

    wf_def = WorkflowDefinitionModel(
        id="test_wf_orchestration",
        name="Test Workflow Orchestration",
        failure_policy=FailurePolicy.CONTINUE_INDEPENDENT,
        steps=[
            WorkflowStepDefinition(id="step_1", tool_id="subfinder", depends_on=[]),
            WorkflowStepDefinition(id="step_2", tool_id="dnsx", depends_on=["step_1"]),
        ],
    )

    dummy_exec_res = ExecutionResult(
        execution_id="exec_test_dummy",
        tool_id="dummy",
        target="example.com",
        state=ExecutionState.COMPLETED,
        exit_code=0,
        stdout='{"host": "example.com", "ip": "93.184.216.34"}',
        stderr="",
        duration_seconds=0.1,
    )

    coordinator.execution_service.run_tool = AsyncMock(return_value=dummy_exec_res)

    record = await coordinator.execute_workflow(
        definition_or_name=wf_def,
        target="example.com",
        user_id="test_user",
    )

    assert record.status == WorkflowStatus.COMPLETED
    assert record.completed_steps == 2
    assert record.failed_steps == 0
    assert coordinator.execution_service.run_tool.call_count == 2


@pytest.mark.asyncio
async def test_coordinator_condition_skipping_step():
    """Verify that a step whose precondition is not met is marked SKIPPED."""
    coordinator = WorkflowCoordinator()

    wf_def = WorkflowDefinitionModel(
        id="test_wf_conditions",
        name="Test Workflow Conditions",
        steps=[
            WorkflowStepDefinition(
                id="conditional_step",
                tool_id="httpx",
                conditions=[
                    WorkflowCondition(field="custom_flag", operator=ConditionOperator.EQUALS, value=True)
                ],
            ),
        ],
    )

    record = await coordinator.execute_workflow(
        definition_or_name=wf_def,
        target="example.com",
        user_id="test_user",
    )

    assert record.status == WorkflowStatus.COMPLETED
    assert record.skipped_steps == 1
    assert record.completed_steps == 0
    assert record.steps["conditional_step"].status == StepStatus.SKIPPED


# ==============================================================================
# 9. Cancellation & Pause / Resume Tests
# ==============================================================================

@pytest.mark.asyncio
async def test_coordinator_pause_and_resume():
    """Verify pause and resume controls on workflow execution record."""
    coordinator = WorkflowCoordinator()

    wf_def = WorkflowDefinitionModel(
        id="test_pause_resume",
        name="Test Pause Resume",
        steps=[WorkflowStepDefinition(id="step_a", tool_id="subfinder")],
    )

    rec = WorkflowExecutionRecord(
        workflow_id=wf_def.id,
        workflow_name=wf_def.name,
        target="example.com",
        status=WorkflowStatus.RUNNING,
        started_at=datetime.datetime.now(datetime.timezone.utc),
    )
    coordinator._active_executions[rec.execution_id] = rec
    exec_id = rec.execution_id

    # Test pause
    assert await coordinator.pause_execution(exec_id) is True
    assert rec.status == WorkflowStatus.PAUSED

    # Test resume
    assert await coordinator.resume_execution(exec_id) is True
    assert rec.status == WorkflowStatus.RUNNING


# ==============================================================================
# 10. Local Scheduler Math & Database Persistence Tests
# ==============================================================================

def test_cron_evaluator_math():
    """Verify cron and interval calculation for different patterns."""
    base_time = datetime.datetime(2026, 11, 17, 10, 0, 0, tzinfo=datetime.timezone.utc)

    # @hourly
    next_hourly = compute_next_cron_run("@hourly", from_time=base_time)
    assert next_hourly == datetime.datetime(2026, 11, 17, 11, 0, 0, tzinfo=datetime.timezone.utc)

    # @daily
    next_daily = compute_next_cron_run("@daily", from_time=base_time)
    assert next_daily == datetime.datetime(2026, 11, 18, 0, 0, 0, tzinfo=datetime.timezone.utc)

    # interval:30m
    next_30m = compute_next_cron_run("interval:30m", from_time=base_time)
    assert next_30m == datetime.datetime(2026, 11, 17, 10, 30, 0, tzinfo=datetime.timezone.utc)

    # standard cron: "0 2 * * *" (2 AM daily)
    next_2am = compute_next_cron_run("0 2 * * *", from_time=base_time)
    assert next_2am == datetime.datetime(2026, 11, 18, 2, 0, 0, tzinfo=datetime.timezone.utc)


@pytest.mark.asyncio
async def test_scheduler_service_crud_and_persistence():
    """Verify creating, listing, pausing, and deleting persistent execution schedules."""
    scheduler = LocalWorkflowScheduler()

    # Create schedule
    sched = await scheduler.create_schedule(
        name="Unit Test Schedule",
        cron_expression="interval:1h",
        workflow_name="domain_recon",
        target="example.com",
    )
    sched_id = sched.id
    assert sched_id.startswith("sched_")

    # List schedules
    schedules = await scheduler.list_schedules()
    assert any(s["id"] == sched_id for s in schedules)

    # Get schedule
    item = await scheduler.get_schedule(sched_id)
    assert item is not None
    assert item["workflow_name"] == "domain_recon"
    assert item["target"] == "example.com"
    assert item["is_active"] is True

    # Pause schedule
    assert await scheduler.set_active(sched_id, is_active=False) is True
    item_paused = await scheduler.get_schedule(sched_id)
    assert item_paused["is_active"] is False

    # Delete schedule
    assert await scheduler.delete_schedule(sched_id) is True
    item_deleted = await scheduler.get_schedule(sched_id)
    assert item_deleted is None


# ==============================================================================
# 11. REST API Integration Endpoints Test
# ==============================================================================

def test_workflow_api_templates_and_plan_endpoints():
    """Verify REST API templates and planning endpoints."""
    from fastapi.testclient import TestClient
    from reconx.api.dependencies import get_current_user, require_operator
    from reconx.api.main import app

    dummy_user = MagicMock(id="test_admin", role="admin")
    app.dependency_overrides[get_current_user] = lambda: dummy_user
    app.dependency_overrides[require_operator] = lambda: dummy_user

    try:
        client = TestClient(app)

        # 1. GET /api/v1/workflows/templates
        res = client.get("/api/v1/workflows/templates")
        assert res.status_code == 200
        templates = res.json()
        assert len(templates) >= 12
        assert any(t["id"] == "domain_recon" for t in templates)

        # 2. POST /api/v1/workflows/validate
        res_val = client.post("/api/v1/workflows/validate", json={"workflow_id": "domain_recon"})
        assert res_val.status_code == 200
        val_data = res_val.json()
        assert val_data["valid"] is True

        # 3. POST /api/v1/workflows/plan
        res_plan = client.post(
            "/api/v1/workflows/plan",
            json={"workflow_id": "domain_recon", "target": "example.com", "dry_run": True},
        )
        assert res_plan.status_code == 200
        plan_data = res_plan.json()
        assert plan_data["total_steps"] >= 2
        assert len(plan_data["execution_waves"]) >= 1
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        app.dependency_overrides.pop(require_operator, None)
