"""
Central Universal Execution Service for ReconX Stage 6.
Orchestrates the 14-step execution lifecycle, enforcing concurrency, process tree
isolation, cryptographic evidence preservation, and structured normalization.
"""

import asyncio
from datetime import datetime, timezone
import logging
from pathlib import Path
from typing import Any, Callable
import uuid

from reconx.core.execution.adapter import BaseUniversalAdapter, UniversalToolAdapter
from reconx.core.execution.evidence import evidence_manager, ExecutionManifest
from reconx.core.execution.lifecycle import ExecutionContext, lifecycle_manager
from reconx.core.execution.models import (
    ExecutionEvent,
    ExecutionRequest,
    ExecutionResult,
    ExecutionState,
)
from reconx.core.execution.resources import (
    concurrency_controller,
    IsolatedWorkspaceManager,
)
from reconx.core.jobs.process_manager import ProcessResult
from reconx.core.parameters.registry import parameter_registry

logger = logging.getLogger("reconx.core.execution.service")


class UniversalExecutionService:
    """Authoritative execution coordinator for all external reconnaissance tools."""

    def __init__(self):
        self.lifecycle = lifecycle_manager
        self.concurrency = concurrency_controller
        self.evidence = evidence_manager
        self._completed_results: dict[str, ExecutionResult] = {}
        self._normalized_records: dict[str, dict[str, Any]] = {}

    def get_adapter(self, tool_id: str) -> UniversalToolAdapter | None:
        """Resolve adapter from ToolRegistry."""
        from reconx.core.tools.registry import tool_registry
        adapter = tool_registry.get_adapter(tool_id)
        if adapter and isinstance(adapter, UniversalToolAdapter):
            return adapter
        return adapter  # May be a BaseToolAdapter

    async def run_tool(
        self,
        request: ExecutionRequest,
        on_stdout: Callable[[str], Any] | None = None,
        on_stderr: Callable[[str], Any] | None = None,
    ) -> ExecutionResult:
        """Execute a tool through the full 14-step execution pipeline."""
        exec_id = f"exec_{uuid.uuid4().hex[:12]}"
        tool_id = request.tool_id.lower().strip()
        target = request.target.strip()
        options = request.options or {}
        timeout = request.timeout or 300.0

        # Step 1: Tool Resolution
        adapter = self.get_adapter(tool_id)
        if not adapter:
            res = ExecutionResult(
                execution_id=exec_id,
                tool_id=tool_id,
                target=target,
                state=ExecutionState.FAILED,
                exit_code=1,
                error_message=f"Tool '{tool_id}' is not registered in ToolRegistry",
            )
            self._completed_results[exec_id] = res
            return res

        # Step 2: Health & Readiness Check
        from reconx.core.tools.registry import tool_registry
        health = tool_registry.check_health(tool_id)
        # Note: if tool is not installed, fallback execution is allowed if implemented,
        # otherwise marked as unavailable
        if hasattr(adapter, "metadata") and getattr(adapter.metadata, "category", "") == "retired":
            res = ExecutionResult(
                execution_id=exec_id,
                tool_id=tool_id,
                target=target,
                state=ExecutionState.FAILED,
                exit_code=1,
                error_message=f"Tool '{tool_id}' is retired from active execution",
            )
            self._completed_results[exec_id] = res
            return res

        # Stage 42 User Enablement & Version-Specific Parameter Gate
        try:
            from reconx.core.tool_health.service import tool_health_service

            t_cfg = tool_health_service.get_tool_setting(tool_id)
            if t_cfg.get("user_enabled") is False:
                res = ExecutionResult(
                    execution_id=exec_id,
                    tool_id=tool_id,
                    target=target,
                    state=ExecutionState.FAILED,
                    exit_code=1,
                    error_message=f"Tool '{tool_id}' is explicitly disabled by user configuration (Stage 42)",
                )
                self._completed_results[exec_id] = res
                return res

            inst_ver = getattr(getattr(adapter, "metadata", None), "version", None)
            if inst_ver and inst_ver != "detected" and options:
                p_chk = tool_health_service.check_parameter_compatibility(
                    tool_id, options=options, installed_version=inst_ver
                )
                if not p_chk.get("compatible", True):
                    res = ExecutionResult(
                        execution_id=exec_id,
                        tool_id=tool_id,
                        target=target,
                        state=ExecutionState.FAILED,
                        exit_code=1,
                        error_message="; ".join(i["message"] for i in p_chk.get("issues", [])),
                    )
                    self._completed_results[exec_id] = res
                    return res
        except Exception:
            pass

        # Step 3 & 4: Target & Parameter Validation
        if hasattr(adapter, "validate"):
            is_valid, val_err = adapter.validate(target, options)
            if not is_valid:
                res = ExecutionResult(
                    execution_id=exec_id,
                    tool_id=tool_id,
                    target=target,
                    state=ExecutionState.FAILED,
                    exit_code=1,
                    error_message=f"Validation failed: {val_err}",
                )
                self._completed_results[exec_id] = res
                return res

        # RX-03: Consistent restricted-address / SSRF policy with /api/v1/tools/{tool_id}/run
        import socket
        from urllib.parse import urlsplit
        from reconx.core.scope import TargetValidationError, is_restricted_target_address, normalize_target

        try:
            norm = normalize_target(target)
        except TargetValidationError as exc:
            res = ExecutionResult(
                execution_id=exec_id,
                tool_id=tool_id,
                target=target,
                state=ExecutionState.FAILED,
                exit_code=1,
                error_message=f"Invalid target: {exc}",
            )
            self._completed_results[exec_id] = res
            return res

        clean_host = norm.value
        if norm.target_type == "url":
            clean_host = urlsplit(norm.value).hostname or ""
        elif "/" in norm.value:
            clean_host = norm.value.split("/")[0]
        elif norm.value.startswith("[") and "]" in norm.value:
            clean_host = norm.value[1:norm.value.index("]")]
        elif ":" in norm.value and norm.value.count(":") == 1:
            clean_host = norm.value.split(":")[0]
        clean_host = clean_host.strip("[]").strip().lower()

        if is_restricted_target_address(clean_host):
            res = ExecutionResult(
                execution_id=exec_id,
                tool_id=tool_id,
                target=target,
                state=ExecutionState.FAILED,
                exit_code=1,
                error_message=f"Target address '{target}' is restricted (loopback/internal/metadata)",
            )
            self._completed_results[exec_id] = res
            return res

        try:
            for _, _, _, _, sockaddr in socket.getaddrinfo(clean_host, None):
                ip_cand = sockaddr[0].strip("[]")
                if ip_cand in ("127.0.0.1", "::1", "0.0.0.0", "169.254.169.254") or ip_cand.startswith("127."):
                    res = ExecutionResult(
                        execution_id=exec_id,
                        tool_id=tool_id,
                        target=target,
                        state=ExecutionState.FAILED,
                        exit_code=1,
                        error_message=f"Target address '{target}' resolves to restricted address '{ip_cand}'",
                    )
                    self._completed_results[exec_id] = res
                    return res
        except (socket.gaierror, socket.herror, OSError):
            pass

        # Step 5: Argument Construction
        if hasattr(adapter, "build_arguments"):
            command_tokens = adapter.build_arguments(target, options)
        else:
            command_tokens = adapter.build_command(target, options)

        # Step 6: Concurrency Slot Acquisition
        async with self.concurrency.acquire(tool_id, target):
            # Step 7: Isolated Workspace Preparation
            with IsolatedWorkspaceManager.create_workspace(tool_id, exec_id) as workspace_dir:
                # Step 8: Context Registration & State Machine
                ctx = ExecutionContext(
                    execution_id=exec_id,
                    tool_id=tool_id,
                    target=target,
                    options=options,
                    timeout=timeout,
                    project_id=request.project_id,
                    scan_id=request.scan_id,
                    user_id=request.user_id,
                    workspace_dir=workspace_dir,
                    on_stdout=on_stdout,
                    on_stderr=on_stderr,
                )
                ctx.command_tokens = command_tokens
                self.lifecycle.register(ctx)
                ctx.transition(ExecutionState.QUEUED, message="Waiting in execution queue")

                if hasattr(adapter, "prepare"):
                    adapter.prepare(ctx)

                ctx.transition(ExecutionState.STARTING, message="Initializing process session")

                # Step 9: Asynchronous Process Execution
                try:
                    if hasattr(adapter, "execute") and asyncio.iscoroutinefunction(adapter.execute):
                        proc_res = await adapter.execute(ctx)
                    else:
                        proc_res = await adapter.run(
                            target=target,
                            options=options,
                            timeout=timeout,
                            on_stdout=on_stdout,
                            on_stderr=on_stderr,
                        )
                except asyncio.CancelledError:
                    ctx.transition(ExecutionState.CANCELLED, message="Execution cancelled by user")
                    proc_res = ProcessResult(
                        command=command_tokens,
                        exit_code=-15,
                        stdout=ctx.stdout_buffer.getvalue(),
                        stderr="Execution was cancelled",
                        duration_seconds=(datetime.now(timezone.utc) - (ctx.started_at or datetime.now(timezone.utc))).total_seconds(),
                    )
                except Exception as ex:
                    logger.exception(f"Unexpected error executing {tool_id}: {ex}")
                    ctx.transition(ExecutionState.FAILED, message=str(ex))
                    proc_res = ProcessResult(
                        command=command_tokens,
                        exit_code=1,
                        stdout=ctx.stdout_buffer.getvalue(),
                        stderr=f"Execution error: {ex}",
                        duration_seconds=0.0,
                    )

                # Step 10: Output Collection, Provenance Capture & State Transition
                ctx.transition(ExecutionState.COLLECTING, message="Collecting and parsing tool outputs")
                stdout_text = proc_res.stdout or ctx.stdout_buffer.getvalue()
                stderr_text = proc_res.stderr or ctx.stderr_buffer.getvalue()
                exit_code = proc_res.exit_code
                ctx.exit_code = exit_code
                ctx.stdout_text = stdout_text
                ctx.stderr_text = stderr_text
                ctx.execution_mode = getattr(proc_res, "execution_mode", "native") or "native"
                ctx.capability_level = getattr(proc_res, "capability_level", "full") or "full"
                ctx.fallback_reason = getattr(proc_res, "fallback_reason", None)
                executed_command = list(proc_res.command) if proc_res.command else list(command_tokens)
                ctx.command_tokens = executed_command

                # Step 11: Structured Parsing
                ctx.transition(ExecutionState.PROCESSING, message="Normalizing output records")
                parsed_records = []
                if hasattr(adapter, "parse_output"):
                    try:
                        parsed_records = adapter.parse_output(stdout_text, exit_code)
                    except Exception as parse_err:
                        logger.warning(f"Failed to parse output for {tool_id}: {parse_err}")

                # Step 12: Result Normalization
                assets: list[dict[str, Any]] = []
                findings: list[dict[str, Any]] = []
                if hasattr(adapter, "normalize"):
                    try:
                        assets, findings = adapter.normalize(stdout_text, target, exit_code)
                    except Exception as norm_err:
                        logger.warning(f"Failed to normalize results for {tool_id}: {norm_err}")
                else:
                    assets = adapter.normalize_assets(stdout_text, target)
                    findings = adapter.normalize_findings(stdout_text, target)

                # Step 13: Evidence Persistence (preserve true native/fallback provenance)
                manifest = self.evidence.persist_evidence(
                    execution_id=exec_id,
                    tool_id=tool_id,
                    target=target,
                    command_tokens=executed_command,
                    exit_code=exit_code,
                    duration_seconds=proc_res.duration_seconds,
                    status=ctx.state.value,
                    started_at=ctx.started_at or datetime.now(timezone.utc),
                    completed_at=ctx.completed_at or datetime.now(timezone.utc),
                    raw_output=stdout_text,
                    raw_output_path=ctx.raw_output_path,
                    raw_sha256=ctx.raw_output_sha256,
                    truncated=ctx.truncated,
                    assets_count=len(assets),
                    findings_count=len(findings),
                    metadata={
                        "options": options,
                        "planned_command": command_tokens,
                        "executed_command": executed_command,
                        "execution_mode": ctx.execution_mode,
                        "capability_level": ctx.capability_level,
                        "fallback_reason": ctx.fallback_reason,
                    },
                )

                # Step 14: Lifecycle Finalization & Resource Release
                final_state = ExecutionState.COMPLETED if exit_code == 0 else ExecutionState.FAILED
                if ctx.state == ExecutionState.CANCELLED:
                    final_state = ExecutionState.CANCELLED
                elif ctx.state == ExecutionState.TIMED_OUT:
                    final_state = ExecutionState.TIMED_OUT

                ctx.transition(
                    final_state,
                    message=(
                        ctx.fallback_reason
                        if ctx.execution_mode != "native" and ctx.fallback_reason
                        else f"Execution concluded with code {exit_code}"
                    ),
                )
                result = ctx.to_result()
                result.assets_count = len(assets)
                result.findings_count = len(findings)
                result.raw_output_path = manifest.raw_output_path
                result.raw_output_sha256 = manifest.raw_output_sha256
                result.is_truncated = ctx.truncated or ctx.is_truncated
                result.truncated = result.is_truncated
                result.command_args = executed_command
                result.execution_mode = ctx.execution_mode
                result.capability_level = ctx.capability_level
                result.fallback_reason = ctx.fallback_reason
                if ctx.execution_mode == "unavailable" and not result.error_message:
                    result.error_message = ctx.fallback_reason or f"Tool '{tool_id}' is unavailable"

                self._completed_results[exec_id] = result
                self._normalized_records[exec_id] = {
                    "execution_id": exec_id,
                    "tool_id": tool_id,
                    "target": target,
                    "execution_mode": ctx.execution_mode,
                    "capability_level": ctx.capability_level,
                    "fallback_reason": ctx.fallback_reason,
                    "assets": assets,
                    "findings": findings,
                    "parsed_records": parsed_records,
                }
                return result

    async def cancel_execution(self, execution_id: str) -> bool:
        """Request cooperative or forced termination of an active execution."""
        return await self.lifecycle.cancel(execution_id)

    def get_status(self, execution_id: str) -> ExecutionState | None:
        """Query current execution state."""
        ctx = self.lifecycle.get(execution_id)
        if ctx:
            return ctx.state
        res = self._completed_results.get(execution_id)
        if res:
            return res.state
        return None

    def get_context(self, execution_id: str) -> ExecutionContext | None:
        """Retrieve execution context if still active or tracked."""
        return self.lifecycle.get(execution_id)

    def get_output(self, execution_id: str) -> str | None:
        """Fetch raw output for a given execution."""
        ctx = self.lifecycle.get(execution_id)
        if ctx:
            return ctx.stdout_buffer.getvalue()
        manifest = self.evidence.get_manifest(execution_id)
        if manifest and manifest.raw_output_path:
            p = Path(manifest.raw_output_path)
            if p.exists():
                try:
                    return p.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    pass
        res = self._completed_results.get(execution_id)
        if res:
            return res.stdout
        return None

    def get_results(self, execution_id: str) -> dict[str, Any] | None:
        """Retrieve structured normalized assets and findings for an execution."""
        if execution_id in self._normalized_records:
            return self._normalized_records[execution_id]
        manifest = self.evidence.get_manifest(execution_id)
        if manifest:
            return {
                "execution_id": execution_id,
                "tool_id": manifest.tool_id,
                "target": manifest.target,
                "assets_count": manifest.assets_extracted,
                "findings_count": manifest.findings_extracted,
                "exit_code": manifest.exit_code,
                "duration_seconds": manifest.duration_seconds,
                "reproducibility_command": manifest.reproducibility_command,
            }
        return None

    def list_active_executions(self) -> list[dict[str, Any]]:
        """List all currently active executions."""
        return [
            {
                "execution_id": ctx.execution_id,
                "tool_id": ctx.tool_id,
                "target": ctx.target,
                "state": ctx.state.value,
                "started_at": ctx.started_at.isoformat() if ctx.started_at else None,
            }
            for ctx in self.lifecycle.get_active()
        ]

    def list_recent_executions(self, limit: int = 50) -> list[dict[str, Any]]:
        """List recently concluded executions."""
        results = list(self._completed_results.values())[-limit:]
        return [
            {
                "execution_id": r.execution_id,
                "tool_id": r.tool_id,
                "target": r.target,
                "state": r.state.value,
                "exit_code": r.exit_code,
                "duration_seconds": r.duration_seconds,
                "execution_mode": r.execution_mode,
                "capability_level": r.capability_level,
                "fallback_reason": r.fallback_reason,
                "assets_count": r.assets_count,
                "findings_count": r.findings_count,
            }
            for r in reversed(results)
        ]


execution_service = UniversalExecutionService()
