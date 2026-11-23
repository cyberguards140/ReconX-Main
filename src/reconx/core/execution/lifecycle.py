"""
Execution context and lifecycle state machine for Stage 6.
"""

import asyncio
from datetime import datetime, timezone
import io
import logging
from pathlib import Path
from typing import Any, Callable

from reconx.core.execution.models import ExecutionEvent, ExecutionResult, ExecutionState

logger = logging.getLogger("reconx.core.execution.lifecycle")


class ExecutionContext:
    """Carries complete runtime state and isolation handles for a single tool execution."""

    def __init__(
        self,
        execution_id: str,
        tool_id: str,
        target: str,
        options: dict[str, Any] | None = None,
        timeout: float | None = 300.0,
        project_id: str | None = None,
        scan_id: str | None = None,
        user_id: str | None = None,
        workspace_dir: Path | None = None,
        on_stdout: Callable[[str], Any] | None = None,
        on_stderr: Callable[[str], Any] | None = None,
        on_state_change: Callable[[ExecutionState, "ExecutionContext"], Any] | None = None,
    ):
        self.execution_id = execution_id
        self.tool_id = tool_id
        self.target = target
        self.options = options or {}
        self.timeout = timeout or 300.0
        self.project_id = project_id
        self.scan_id = scan_id
        self.user_id = user_id
        self.workspace_dir = workspace_dir
        self.state = ExecutionState.CREATED
        self.started_at: datetime | None = None
        self.completed_at: datetime | None = None
        self.duration_seconds: float = 0.0
        self.proc: asyncio.subprocess.Process | None = None
        self.cancel_requested = asyncio.Event()

        # Callbacks
        self.on_stdout = on_stdout
        self.on_stderr = on_stderr
        self.on_state_change = on_state_change

        # Execution tracking metrics
        self.command_tokens: list[str] = []
        self.command_args: list[str] = []
        self.masked_command: list[str] = []
        self.safe_preview: str = ""
        self.redacted_preview: str = ""
        self.exit_code: int = 0
        self.error_message: str | None = None
        self.raw_output_path: str | None = None
        self.raw_output_sha256: str | None = None
        self.stdout_buffer = io.StringIO()
        self.stderr_buffer = io.StringIO()
        self.stdout_text: str = ""
        self.stderr_text: str = ""
        self.total_output_bytes: int = 0
        self.truncated: bool = False
        self.is_truncated: bool = False
        self.execution_mode: str = "native"
        self.capability_level: str = "full"
        self.fallback_reason: str | None = None

        # Normalized data containers
        self.normalized_observations: list[Any] = []
        self.assets: list[dict[str, Any]] = []
        self.findings: list[dict[str, Any]] = []

    def transition(
        self,
        new_state: ExecutionState,
        message: str | None = None,
        error_msg: str | None = None,
    ) -> None:
        """Advance lifecycle state and notify listeners."""
        old_state = self.state
        self.state = new_state
        msg = message or error_msg
        if msg:
            self.error_message = msg

        if new_state in (ExecutionState.STARTING, ExecutionState.RUNNING) and not self.started_at:
            self.started_at = datetime.now(timezone.utc)

        if new_state.is_terminal:
            self.completed_at = datetime.now(timezone.utc)
            if self.started_at:
                self.duration_seconds = max(0.0, (self.completed_at - self.started_at).total_seconds())

        logger.info(
            f"Execution [{self.execution_id}] ({self.tool_id}): {old_state.value} -> {new_state.value}"
        )

        if self.on_state_change:
            try:
                if asyncio.iscoroutinefunction(self.on_state_change):
                    try:
                        loop = asyncio.get_running_loop()
                        loop.create_task(self.on_state_change(new_state, self))
                    except RuntimeError:
                        pass
                else:
                    self.on_state_change(new_state, self)
            except Exception as e:
                logger.debug(f"Error in on_state_change callback: {e}")

    def request_cancellation(self, reason: str = "User cancelled execution") -> None:
        """Mark context for cancellation."""
        self.cancel_requested.set()
        self.error_message = reason
        logger.info(f"Cancellation requested for [{self.execution_id}]: {reason}")

    def cancel(self, reason: str = "User cancelled execution") -> None:
        """Alias for request_cancellation."""
        self.request_cancellation(reason)

    def is_cancelled(self) -> bool:
        return self.cancel_requested.is_set()

    def to_result(self) -> ExecutionResult:
        """Compile final ExecutionResult."""
        duration = self.duration_seconds
        if self.completed_at and self.started_at and duration == 0.0:
            duration = (self.completed_at - self.started_at).total_seconds()

        stdout_val = self.stdout_text or self.stdout_buffer.getvalue()
        stderr_val = self.stderr_text or self.stderr_buffer.getvalue()

        return ExecutionResult(
            execution_id=self.execution_id,
            tool_id=self.tool_id,
            target=self.target,
            state=self.state,
            exit_code=self.exit_code,
            stdout=stdout_val,
            stderr=stderr_val,
            duration_seconds=max(0.0, duration),
            started_at=self.started_at or datetime.now(timezone.utc),
            completed_at=self.completed_at,
            command_args=self.command_tokens or self.command_args,
            masked_command=self.masked_command,
            safe_preview=self.safe_preview,
            redacted_preview=self.redacted_preview,
            applied_options=self.options,
            raw_output_path=self.raw_output_path,
            raw_output_sha256=self.raw_output_sha256,
            is_truncated=self.truncated or self.is_truncated,
            total_output_bytes=self.total_output_bytes or len(stdout_val.encode("utf-8", errors="replace")),
            error_message=self.error_message,
            assets_count=len(self.assets),
            findings_count=len(self.findings),
            observations_count=len(self.normalized_observations),
            execution_mode=self.execution_mode,
            capability_level=self.capability_level,
            fallback_reason=self.fallback_reason,
        )


class ExecutionLifecycleManager:
    """Maintains active execution contexts, manages transitions, and terminates orphaned processes."""

    def __init__(self):
        self._active_contexts: dict[str, ExecutionContext] = {}
        self._history: dict[str, ExecutionResult] = {}

    def register(self, context: ExecutionContext) -> None:
        self._active_contexts[context.execution_id] = context

    def get(self, execution_id: str) -> ExecutionContext | None:
        return self._active_contexts.get(execution_id)

    def get_context(self, execution_id: str) -> ExecutionContext | None:
        return self.get(execution_id)

    def get_active(self) -> list[ExecutionContext]:
        return [ctx for ctx in self._active_contexts.values() if ctx.state.is_active]

    async def cancel(self, execution_id: str, reason: str = "User cancelled execution") -> bool:
        ctx = self._active_contexts.get(execution_id)
        if not ctx:
            return False
        ctx.request_cancellation(reason)
        if ctx.proc and ctx.proc.pid:
            from reconx.core.jobs.process_manager import ProcessManager
            await ProcessManager.terminate_process_group(ctx.proc.pid)
        ctx.transition(ExecutionState.CANCELLED, error_msg=reason)
        return True

    def complete(self, context: ExecutionContext) -> ExecutionResult:
        result = context.to_result()
        self._history[context.execution_id] = result
        self._active_contexts.pop(context.execution_id, None)
        return result

    def get_result(self, execution_id: str) -> ExecutionResult | None:
        return self._history.get(execution_id)


# Global singleton lifecycle manager
lifecycle_manager = ExecutionLifecycleManager()
