"""
Pydantic data models and enums for Stage 6 Universal Tool Execution Framework.
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class ExecutionState(str, Enum):
    """Authoritative lifecycle states for process execution."""
    CREATED = "CREATED"
    QUEUED = "QUEUED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    COLLECTING = "COLLECTING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    TIMED_OUT = "TIMED_OUT"

    @property
    def is_terminal(self) -> bool:
        return self in (
            ExecutionState.COMPLETED,
            ExecutionState.FAILED,
            ExecutionState.CANCELLED,
            ExecutionState.TIMED_OUT,
        )

    @property
    def is_active(self) -> bool:
        return self in (
            ExecutionState.STARTING,
            ExecutionState.RUNNING,
            ExecutionState.COLLECTING,
            ExecutionState.PROCESSING,
        )


class ExecutionRequest(BaseModel):
    """Standardized submission request for executing an external tool."""
    tool_id: str
    target: str
    options: dict[str, Any] = Field(default_factory=dict)
    timeout: float | None = None
    project_id: str | None = None
    scan_id: str | None = None
    user_id: str | None = None
    execution_id: str | None = None
    stream_events: bool = True
    priority: int = 100


class ExecutionEvent(BaseModel):
    """Event emitted during execution lifecycle for streaming/logging."""
    execution_id: str
    tool_id: str
    target: str
    event_type: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    payload: dict[str, Any] = Field(default_factory=dict)


class ExecutionResult(BaseModel):
    """Complete execution record, metrics, and evidence reference."""
    execution_id: str
    tool_id: str
    tool_version: str | None = None
    target: str
    state: ExecutionState
    exit_code: int = 0
    stdout: str = ""
    stderr: str = ""
    duration_seconds: float = 0.0
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None
    command_args: list[str] = Field(default_factory=list)
    masked_command: list[str] = Field(default_factory=list)
    safe_preview: str = ""
    redacted_preview: str = ""
    applied_options: dict[str, Any] = Field(default_factory=dict)
    raw_output_path: str | None = None
    raw_output_sha256: str | None = None
    is_truncated: bool = False
    truncated: bool = False
    total_output_bytes: int = 0
    error_message: str | None = None
    assets_count: int = 0
    findings_count: int = 0
    observations_count: int = 0
    execution_mode: str = "native"
    capability_level: str = "full"
    fallback_reason: str | None = None
