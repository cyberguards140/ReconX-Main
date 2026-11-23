"""
Safe, asynchronous process execution engine with process-group management and evidence logging.
"""

import asyncio
from datetime import datetime, timezone
import hashlib
import logging
import os
from pathlib import Path
import signal
from typing import Any, Callable

from reconx.core.execution.lifecycle import ExecutionContext
from reconx.core.execution.models import ExecutionState
from reconx.core.jobs.process_manager import ProcessResult, MAX_OUTPUT_BUFFER_BYTES

logger = logging.getLogger("reconx.core.execution.process")


class UniversalProcessManager:
    """Manages process launch, stream collection, timeouts, and tree termination."""

    @staticmethod
    def _find_descendants(pid: int) -> set[int]:
        """Find all descendant PIDs recursively."""
        descendants: set[int] = set()
        queue = [pid]
        while queue:
            curr = queue.pop(0)
            children: list[int] = []
            task_dir = f"/proc/{curr}/task"
            if os.path.exists(task_dir):
                try:
                    for tid in os.listdir(task_dir):
                        child_file = os.path.join(task_dir, tid, "children")
                        if os.path.exists(child_file):
                            try:
                                with open(child_file, "r") as cf:
                                    for cpid_str in cf.read().split():
                                        children.append(int(cpid_str))
                            except Exception:
                                pass
                except Exception:
                    pass
            if not children:
                try:
                    import subprocess  # nosec B404
                    out = subprocess.check_output(  # nosec B603
                        ["pgrep", "-P", str(curr)],
                        stderr=subprocess.DEVNULL,
                        text=True,
                    )
                    for line in out.splitlines():
                        if line.strip().isdigit():
                            children.append(int(line.strip()))
                except Exception:
                    pass
            for cpid in children:
                if cpid not in descendants and cpid != pid:
                    descendants.add(cpid)
                    queue.append(cpid)
        return descendants

    @classmethod
    async def terminate_process_group(cls, pid: int, grace_period: float = 2.0) -> None:
        """Safely kill the entire process group and all descendant processes."""
        descendants = cls._find_descendants(pid)
        pgid = None
        try:
            pgid = os.getpgid(pid)
        except (ProcessLookupError, PermissionError):
            pass

        # 1. Send SIGTERM to descendants and process group
        for dpid in descendants:
            try:
                os.kill(dpid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                pass

        if pgid is not None:
            try:
                os.killpg(pgid, signal.SIGTERM)
            except ProcessLookupError:
                pass

        # 2. Wait up to grace_period for processes to exit
        start = asyncio.get_running_loop().time()
        while (asyncio.get_running_loop().time() - start) < grace_period:
            alive = False
            if pgid is not None:
                try:
                    os.killpg(pgid, 0)
                    alive = True
                except ProcessLookupError:
                    pass
            for dpid in list(descendants):
                try:
                    os.kill(dpid, 0)
                    alive = True
                except ProcessLookupError:
                    descendants.discard(dpid)
            if not alive:
                return
            await asyncio.sleep(0.05)

        # 3. Force kill with SIGKILL if still running
        for dpid in descendants:
            try:
                os.kill(dpid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass

        if pgid is not None:
            try:
                os.killpg(pgid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    @classmethod
    async def execute_process(
        cls,
        context: ExecutionContext,
        command: list[str] | None = None,
        cwd: Path | str | None = None,
        env: dict[str, str] | None = None,
        timeout: float | None = None,
        on_stdout: Callable[[str], Any] | None = None,
        on_stderr: Callable[[str], Any] | None = None,
        max_buffer_bytes: int = MAX_OUTPUT_BUFFER_BYTES,
        **kwargs: Any,
    ) -> ProcessResult:
        """Execute command array in an isolated process group with stream capture and tree cleanup."""
        # Support flexible argument ordering if command was passed positionally first or in kwargs
        if command is None:
            if "cmd" in kwargs:
                command = kwargs["cmd"]
            elif isinstance(context, (list, tuple)):
                # Called as execute_process(cmd, ctx)
                command, context = context, kwargs.get("context")

        if not command or not isinstance(command, (list, tuple)):
            raise ValueError("Command must be a non-empty list of arguments")

        if timeout:
            context.timeout = timeout
        if on_stdout:
            context.on_stdout = on_stdout
        if on_stderr:
            context.on_stderr = on_stderr

        started_at = datetime.now(timezone.utc)
        start_time = asyncio.get_running_loop().time()

        exec_env = os.environ.copy()
        if env:
            exec_env.update(env)

        context.command_args = list(command)
        context.transition(ExecutionState.STARTING)

        logger.info(f"Launching process [{context.execution_id}]: {' '.join(command)}")

        try:
            proc = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(cwd) if cwd else None,
                env=exec_env,
                start_new_session=True,
                limit=10 * 1024 * 1024,
            )
            context.proc = proc
        except Exception as e:
            logger.error(f"Process launch failed for [{context.execution_id}]: {e}")
            now = datetime.now(timezone.utc)
            context.transition(ExecutionState.FAILED, error_msg=f"Launch error: {e}")
            return ProcessResult(
                command=list(command),
                exit_code=-1,
                stdout="",
                stderr=str(e),
                duration_seconds=0.0,
                started_at=started_at,
                completed_at=now,
                execution_mode="unavailable",
                capability_level="none",
                fallback_reason=f"Process launch failed: {e}",
            )

        context.transition(ExecutionState.RUNNING)

        stdout_chunks: list[str] = []
        stderr_chunks: list[str] = []
        timed_out = False
        cancelled = False
        any_truncated = False

        # Raw output file logging for tamper-evident evidence preservation
        raw_log_dir = Path("data/evidence/raw_outputs")
        raw_log_dir.mkdir(parents=True, exist_ok=True)
        ts_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        cmd_name = Path(command[0]).stem
        raw_log_path = raw_log_dir / f"{cmd_name}_{proc.pid}_{ts_str}.log"
        raw_fd = os.open(str(raw_log_path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        raw_log_file = os.fdopen(raw_fd, "wb")
        hasher = hashlib.sha256()
        total_output_bytes = 0

        async def _read_stream(stream: asyncio.StreamReader, is_stderr: bool):
            nonlocal any_truncated, total_output_bytes
            chunks = stderr_chunks if is_stderr else stdout_chunks
            buf = context.stderr_buffer if is_stderr else context.stdout_buffer
            bytes_count = 0
            truncated = False
            stream_name = "stderr" if is_stderr else "stdout"

            while True:
                line_bytes = await stream.readline()
                if not line_bytes:
                    break
                line = line_bytes.decode("utf-8", errors="replace")

                raw_log_file.write(line_bytes)
                hasher.update(line_bytes)
                total_output_bytes += len(line_bytes)
                buf.write(line)

                # Real-time streaming callbacks
                cb = context.on_stderr if is_stderr else context.on_stdout
                if cb:
                    try:
                        if asyncio.iscoroutinefunction(cb):
                            await cb(line)
                        else:
                            cb(line)
                    except Exception as cb_err:
                        logger.debug(f"Stream callback error: {cb_err}")

                # Memory buffer capping
                line_len = len(line_bytes)
                if bytes_count + line_len <= max_buffer_bytes:
                    chunks.append(line)
                    bytes_count += line_len
                elif not truncated:
                    truncated = True
                    any_truncated = True
                    warning_msg = (
                        f"\n[WARNING: {stream_name} exceeded memory buffer limit. Truncated from memory; "
                        f"complete log saved to {raw_log_path}]\n"
                    )
                    chunks.append(warning_msg)

        reader_tasks = [
            asyncio.create_task(_read_stream(proc.stdout, is_stderr=False)),
            asyncio.create_task(_read_stream(proc.stderr, is_stderr=True)),
        ]

        context.transition(ExecutionState.COLLECTING)

        try:
            wait_task = asyncio.create_task(proc.wait())
            cancel_task = asyncio.create_task(context.cancel_requested.wait())

            done, pending = await asyncio.wait(
                [wait_task, cancel_task],
                timeout=context.timeout,
                return_when=asyncio.FIRST_COMPLETED,
            )

            if cancel_task in done:
                logger.info(f"Execution [{context.execution_id}] cancelled by user request.")
                cancelled = True
                await cls.terminate_process_group(proc.pid)
                wait_task.cancel()
            elif wait_task in done:
                cancel_task.cancel()
            else:
                # Timeout occurred
                logger.warning(
                    f"Execution [{context.execution_id}] timed out after {context.timeout}s."
                )
                timed_out = True
                await cls.terminate_process_group(proc.pid)
                wait_task.cancel()
                cancel_task.cancel()

        except asyncio.CancelledError:
            cancelled = True
            await cls.terminate_process_group(proc.pid)
            raise
        finally:
            try:
                await asyncio.wait_for(
                    asyncio.gather(*reader_tasks, return_exceptions=True),
                    timeout=2.0,
                )
            except asyncio.TimeoutError:
                for t in reader_tasks:
                    if not t.done():
                        t.cancel()
                await asyncio.gather(*reader_tasks, return_exceptions=True)
            finally:
                raw_log_file.flush()
                raw_log_file.close()

        duration = asyncio.get_running_loop().time() - start_time
        completed_at = datetime.now(timezone.utc)
        exit_code = proc.returncode if proc.returncode is not None else -1
        raw_output_sha256 = hasher.hexdigest() if total_output_bytes > 0 else None

        # Update context
        context.exit_code = exit_code
        context.stdout_text = "".join(stdout_chunks)
        context.stderr_text = "".join(stderr_chunks)
        context.raw_output_path = str(raw_log_path)
        context.raw_output_sha256 = raw_output_sha256
        context.total_output_bytes = total_output_bytes
        context.is_truncated = any_truncated
        context.completed_at = completed_at

        if cancelled:
            context.transition(ExecutionState.CANCELLED, error_msg="Execution cancelled by user")
        elif timed_out:
            context.transition(
                ExecutionState.TIMED_OUT,
                error_msg=f"Execution exceeded timeout limit of {context.timeout}s",
            )
        elif exit_code == 0:
            context.transition(ExecutionState.PROCESSING)
        else:
            context.transition(
                ExecutionState.FAILED,
                error_msg=f"Process exited with non-zero code {exit_code}",
            )

        return ProcessResult(
            command=list(command),
            exit_code=exit_code,
            stdout=context.stdout_text,
            stderr=context.stderr_text,
            duration_seconds=duration,
            timed_out=timed_out,
            cancelled=cancelled,
            started_at=started_at,
            completed_at=completed_at,
            execution_mode="native",
            capability_level="full",
            fallback_reason=None,
            raw_output_path=str(raw_log_path),
            raw_output_sha256=raw_output_sha256,
            is_truncated=any_truncated,
            total_output_bytes=total_output_bytes,
        )
