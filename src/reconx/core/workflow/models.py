"""
Authoritative Workflow Definition, Planning, and Execution State Models for Stage 8.
Enforces rigorous validation, dependency specification, and structured state tracking.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
import uuid

from pydantic import BaseModel, Field, field_validator


class WorkflowStatus(str, Enum):
    """Lifecycle status of a multi-step workflow execution."""
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    PARTIALLY_COMPLETED = "PARTIALLY_COMPLETED"


class StepStatus(str, Enum):
    """Lifecycle status of an individual step within a workflow."""
    PENDING = "PENDING"
    QUEUED = "QUEUED"
    WAITING_FOR_DEPENDENCY = "WAITING_FOR_DEPENDENCY"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    CANCELLED = "CANCELLED"
    RETRYING = "RETRYING"
    TIMED_OUT = "TIMED_OUT"


class FailurePolicy(str, Enum):
    """Workflow-level reaction when a step encounters failure."""
    STOP_ON_FAILURE = "STOP_ON_FAILURE"
    CONTINUE_INDEPENDENT = "CONTINUE_INDEPENDENT"
    SKIP_DEPENDENT = "SKIP_DEPENDENT"


class FailureClass(str, Enum):
    """Detailed error classification for failure handling and retries."""
    TOOL_UNAVAILABLE = "TOOL_UNAVAILABLE"
    UNSUPPORTED_VERSION = "UNSUPPORTED_VERSION"
    INVALID_PARAMETERS = "INVALID_PARAMETERS"
    SCOPE_REJECTED = "SCOPE_REJECTED"
    PROCESS_FAILED = "PROCESS_FAILED"
    TIMEOUT = "TIMEOUT"
    CANCELLED = "CANCELLED"
    RESOURCE_EXHAUSTED = "RESOURCE_EXHAUSTED"
    PARSER_FAILED = "PARSER_FAILED"
    INGESTION_FAILED = "INGESTION_FAILED"
    DEPENDENCY_FAILED = "DEPENDENCY_FAILED"
    UNKNOWN = "UNKNOWN"


class ConditionOperator(str, Enum):
    """Comparison operators for structured workflow conditions."""
    EQUALS = "EQUALS"
    NOT_EQUALS = "NOT_EQUALS"
    CONTAINS = "CONTAINS"
    NOT_EMPTY = "NOT_EMPTY"
    GREATER_THAN = "GREATER_THAN"


class WorkflowCondition(BaseModel):
    """Structured conditional rule governing whether a step is executed."""
    field: str = Field(..., description="Target property or predecessor step output field")
    operator: ConditionOperator = Field(default=ConditionOperator.NOT_EMPTY)
    value: Any = Field(default=None, description="Expected value for comparison")


class DynamicExpansionConfig(BaseModel):
    """Bounded dynamic task creation rules for discovered reconnaissance assets."""
    enabled: bool = False
    source_step_id: str | None = None
    asset_type: str = "SUBDOMAIN"
    max_items: int = Field(default=50, ge=1, le=200)
    max_depth: int = Field(default=2, ge=1, le=5)
    target_template: str | None = None


class WorkflowStepDefinition(BaseModel):
    """Authoritative declaration of a single reconnaissance task in a workflow."""
    id: str = Field(..., description="Unique step identifier within the workflow")
    name: str = Field(default="", description="Human-readable step title")
    tool_id: str = Field(..., description="Registered external tool or internal service ID")
    parameters: dict[str, Any] = Field(default_factory=dict, description="Tool execution parameters")
    depends_on: list[str] = Field(default_factory=list, description="IDs of prerequisite steps")
    conditions: list[WorkflowCondition] = Field(default_factory=list, description="Pre-execution conditions")
    timeout: int = Field(default=300, ge=1, le=86400, description="Step timeout in seconds")
    retries: int = Field(default=1, ge=0, le=5, description="Max retry attempts on transient failure")
    priority: int = Field(default=5, ge=1, le=10, description="Execution priority (10 is highest)")
    dynamic_expansion: Optional[DynamicExpansionConfig] = None
    failure_behavior: str = Field(default="STOP", description="STOP, CONTINUE, or OPTIONAL")

    @field_validator("id")
    @classmethod
    def validate_step_id(cls, v: str) -> str:
        clean = v.strip()
        if not clean or any(c in clean for c in " \t\n\r/\\:"):
            raise ValueError(f"Step id '{v}' must be non-empty and alphanumeric/hyphen/underscore only.")
        return clean


class WorkflowDefinitionModel(BaseModel):
    """Authoritative declarative workflow specification."""
    id: str = Field(..., description="Unique workflow identifier")
    name: str = Field(..., description="Workflow title")
    description: str = Field(default="", description="Workflow mission and capabilities")
    category: str = Field(default="reconnaissance", description="Workflow classification category")
    supported_target_types: list[str] = Field(default_factory=lambda: ["domain", "ip", "url"], description="Supported target formats")
    version: str = Field(default="1.0.0", description="Semantic version string")
    enabled: bool = Field(default=True)
    target_scope: str = Field(default="IN_SCOPE", description="Target authorization scope constraint")
    steps: list[WorkflowStepDefinition] = Field(default_factory=list, description="Ordered step definitions")
    failure_policy: FailurePolicy = Field(default=FailurePolicy.STOP_ON_FAILURE)
    max_concurrent_steps: int = Field(default=4, ge=1, le=16)
    total_timeout: int = Field(default=1800, ge=30, le=86400)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WorkflowExecutionPlan(BaseModel):
    """Calculated execution strategy produced by WorkflowPlanner."""
    workflow_id: str
    workflow_name: str
    target: str
    project_id: str | None = None
    total_steps: int
    execution_waves: list[list[str]] = Field(default_factory=list, description="Topological parallel batches")
    step_details: list[dict[str, Any]] = Field(default_factory=list)
    estimated_duration_seconds: int = 0
    dry_run: bool = False
    validation_passed: bool = True
    errors: list[str] = Field(default_factory=list)


class StepExecutionRecord(BaseModel):
    """Live state record for an executing or completed step."""
    step_id: str
    tool_id: str
    status: StepStatus = StepStatus.PENDING
    execution_id: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    duration_seconds: float | None = None
    exit_code: int | None = None
    output_summary: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    failure_class: FailureClass | None = None
    retry_count: int = 0
    raw_evidence_path: str | None = None
    raw_evidence_sha256: str | None = None


class WorkflowExecutionRecord(BaseModel):
    """Complete, persistent execution history record for a workflow run."""
    id: str = Field(default_factory=lambda: f"wfexec_{uuid.uuid4().hex[:12]}")
    workflow_id: str
    workflow_name: str
    target: str
    project_id: str | None = None
    user_id: str = "system"
    status: WorkflowStatus = WorkflowStatus.PENDING
    started_at: datetime | None = None
    finished_at: datetime | None = None
    steps: dict[str, StepExecutionRecord] = Field(default_factory=dict)
    summary: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    is_paused: bool = False
    cancellation_requested: bool = False

    @property
    def execution_id(self) -> str:
        return self.id

    @property
    def total_steps(self) -> int:
        return len(self.steps)

    @property
    def completed_steps(self) -> int:
        return sum(1 for s in self.steps.values() if s.status == StepStatus.COMPLETED)

    @property
    def failed_steps(self) -> int:
        return sum(1 for s in self.steps.values() if s.status == StepStatus.FAILED)

    @property
    def skipped_steps(self) -> int:
        return sum(1 for s in self.steps.values() if s.status == StepStatus.SKIPPED)
