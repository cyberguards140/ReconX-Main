import asyncio
import hashlib
import logging
import os
import signal
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger("reconx.core.jobs.process_manager")

MAX_OUTPUT_BUFFER_BYTES = 10 * 1024 * 1024  # 10 MB per stream memory cap


@dataclass
class ProcessResult:
    command: list[str]
    exit_code: int
    stdout: str
    stderr: str
    duration_seconds: float
    timed_out: bool = False
    cancelled: bool = False
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime = field(default=None)  # type: ignore
    execution_mode: str = "native"  # "native" | "fallback" | "unavailable"
    capability_level: str = "full"  # "full" | "reduced" | "none"
    fallback_reason: str | None = None
    raw_output_path: str | None = None
    raw_output_sha256: str | None = None
    is_truncated: bool = False
    total_output_bytes: int = 0

    def __post_init__(self):
        if self.completed_at is None:
            if self.duration_seconds and self.duration_seconds > 0:
                self.completed_at = datetime.fromtimestamp(
                    self.started_at.timestamp() + self.duration_seconds, tz=timezone.utc
                )
            else:
                self.completed_at = self.started_at


class ProcessManager:
    """Safely executes system commands in isolated process groups with streaming and tree termination."""

    @staticmethod
    async def run_command(
        command: list[str],
        timeout: float | None = 300.0,
        cwd: str | None = None,
        env: dict | None = None,
        on_stdout: Callable[[str], Any] | None = None,
        on_stderr: Callable[[str], Any] | None = None,
        max_buffer_bytes: int = MAX_OUTPUT_BUFFER_BYTES,
    ) -> ProcessResult:
        """Execute a command array without a shell, streaming lines and enforcing timeouts and memory bounds."""
        if not command or not isinstance(command, (list, tuple)):
            raise ValueError("Command must be a non-empty list of arguments")

        started_at = datetime.now(timezone.utc)
        start_time = asyncio.get_running_loop().time()

        exec_env = os.environ.copy()
        if env:
            exec_env.update(env)

        logger.info(f"Starting process: {' '.join(command)}")

        try:
            # start_new_session=True creates a new process group so we can kill the entire tree
            proc = await asyncio.create_subprocess_exec(
                *command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=cwd,
                env=exec_env,
                start_new_session=True,
                limit=10 * 1024 * 1024,
            )
        except Exception as e:
            logger.error(f"Failed to launch process {command[0]}: {e}")
            now = datetime.now(timezone.utc)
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

        stdout_chunks: list[str] = []
        stderr_chunks: list[str] = []
        timed_out = False
        cancelled = False
        any_truncated = False

        # Prepare evidence disk logging to preserve full raw output even when in-memory buffer is capped
        repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
        raw_log_dir = os.path.join(
            repo_root,
            "data",
            "evidence",
            "raw_outputs",
        )
        os.makedirs(raw_log_dir, exist_ok=True)
        ts_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        cmd_name = Path(command[0]).stem
        raw_log_path = os.path.join(raw_log_dir, f"{cmd_name}_{proc.pid}_{ts_str}.log")
        # Open with restrictive permissions (0o600: read/write by owner only) to safeguard evidence
        raw_fd = os.open(raw_log_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        raw_log_file = os.fdopen(raw_fd, "wb")
        hasher = hashlib.sha256()
        total_output_bytes = 0

        async def _read_stream(stream: asyncio.StreamReader, is_stderr: bool):
            nonlocal any_truncated, total_output_bytes
            chunks = stderr_chunks if is_stderr else stdout_chunks
            bytes_count = 0
            truncated = False
            stream_name = "stderr" if is_stderr else "stdout"

            while True:
                line_bytes = await stream.readline()
                if not line_bytes:
                    break
                line = line_bytes.decode("utf-8", errors="replace")

                # 1. File-backed raw output preservation: stream all raw bytes to disk
                raw_log_file.write(line_bytes)
                hasher.update(line_bytes)
                total_output_bytes += len(line_bytes)

                # 2. Real-time streaming callbacks always fire regardless of in-memory buffer caps
                if is_stderr:
                    if on_stderr:
                        try:
                            if asyncio.iscoroutinefunction(on_stderr):
                                await on_stderr(line)
                            else:
                                on_stderr(line)
                        except Exception as cb_err:
                            logger.debug(f"Error in on_stderr callback: {cb_err}")
                else:
                    if on_stdout:
                        try:
                            if asyncio.iscoroutinefunction(on_stdout):
                                await on_stdout(line)
                            else:
                                on_stdout(line)
                        except Exception as cb_err:
                            logger.debug(f"Error in on_stdout callback: {cb_err}")

                # 3. Enforce memory buffer cap on retained in-memory string chunks
                line_len = len(line_bytes)
                if bytes_count + line_len <= max_buffer_bytes:
                    chunks.append(line)
                    bytes_count += line_len
                elif not truncated:
                    truncated = True
                    any_truncated = True
                    warning_msg = (
                        f"\n[WARNING: {stream_name} exceeded memory buffer limit "
                        f"({max_buffer_bytes // (1024*1024)}MB). Subsequent output truncated from memory buffer. "
                        f"Complete raw output preserved in {raw_log_path}]\n"
                    )
                    chunks.append(warning_msg)
                    logger.warning(
                        f"Process {command[0]} {stream_name} exceeded memory buffer limit of {max_buffer_bytes} bytes; "
                        f"raw output saved to {raw_log_path}"
                    )

        if proc.stdout is None or proc.stderr is None:
            raise RuntimeError(
                "proc.stdout and proc.stderr must not be None when stdout=PIPE and stderr=PIPE"
            )
        reader_tasks = [
            asyncio.create_task(_read_stream(proc.stdout, is_stderr=False)),
            asyncio.create_task(_read_stream(proc.stderr, is_stderr=True)),
        ]

        try:
            if timeout:
                await asyncio.wait_for(proc.wait(), timeout=timeout)
            else:
                await proc.wait()
        except asyncio.TimeoutError:
            logger.warning(
                f"Process {command[0]} timed out after {timeout}s. Terminating process group."
            )
            timed_out = True
            await ProcessManager.terminate_process_group(proc.pid)
            # Reap the leader after terminating the process group so returncode is populated.
            await proc.wait()
        except asyncio.CancelledError:
            logger.info(f"Process {command[0]} was cancelled. Terminating process group.")
            cancelled = True
            await ProcessManager.terminate_process_group(proc.pid)
            try:
                await asyncio.wait_for(proc.wait(), timeout=0.5)
            except Exception:
                pass
            raise
        finally:
            # Ensure reader tasks finish capturing buffered data without hanging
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

        return ProcessResult(
            command=list(command),
            exit_code=exit_code,
            stdout="".join(stdout_chunks),
            stderr="".join(stderr_chunks),
            duration_seconds=duration,
            timed_out=timed_out,
            cancelled=cancelled,
            started_at=started_at,
            completed_at=completed_at,
            execution_mode="native",
            capability_level="full",
            fallback_reason=None,
            raw_output_path=raw_log_path,
            raw_output_sha256=raw_output_sha256,
            is_truncated=any_truncated,
            total_output_bytes=total_output_bytes,
        )

    @staticmethod
    def _find_descendants(pid: int) -> set[int]:
        """Find all descendant PIDs recursively via /proc or pgrep to terminate setsid children."""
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

    @staticmethod
    async def terminate_process_group(pid: int, grace_period: float = 2.0) -> None:
        """Safely kill the entire process group and all descendant processes starting with SIGTERM and falling back to SIGKILL."""
        descendants = ProcessManager._find_descendants(pid)
        pgid = None
        try:
            pgid = os.getpgid(pid)
        except (ProcessLookupError, PermissionError):
            pass

        for dpid in descendants:
            try:
                os.kill(dpid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                pass

        if pgid is not None:
            try:
                os.killpg(pgid, signal.SIGTERM)
                logger.debug(f"Sent SIGTERM to process group {pgid}")
            except ProcessLookupError:
                pass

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
            await asyncio.sleep(0.1)

        descendants |= ProcessManager._find_descendants(pid)
        for dpid in descendants:
            try:
                os.kill(dpid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass

        if pgid is not None:
            try:
                os.killpg(pgid, signal.SIGKILL)
                logger.debug(f"Sent SIGKILL to process group {pgid}")
            except ProcessLookupError:
                pass
