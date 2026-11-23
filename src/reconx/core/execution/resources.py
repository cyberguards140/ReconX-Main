"""
Concurrency, resource quotas, and isolated workspace management for Stage 6.
"""

import asyncio
from contextlib import asynccontextmanager, contextmanager
import logging
import os
from pathlib import Path
import shutil
import tempfile

logger = logging.getLogger("reconx.core.execution.resources")

DEFAULT_GLOBAL_MAX_CONCURRENCY = 10
DEFAULT_TOOL_MAX_CONCURRENCY = 3
DEFAULT_TARGET_MAX_CONCURRENCY = 2
MAX_OUTPUT_BUFFER_BYTES = 10 * 1024 * 1024  # 10 MB per stream
DEFAULT_EXECUTION_TIMEOUT = 300.0  # 5 minutes
MAX_EXECUTION_TIMEOUT = 1800.0  # 30 minutes


class ConcurrencyController:
    """Enforces multi-tier concurrency limits: platform-wide, per-tool, and per-target."""

    def __init__(
        self,
        global_max: int = DEFAULT_GLOBAL_MAX_CONCURRENCY,
        tool_max: int = DEFAULT_TOOL_MAX_CONCURRENCY,
        target_max: int = DEFAULT_TARGET_MAX_CONCURRENCY,
    ):
        self.global_max = global_max
        self.tool_max = tool_max
        self.target_max = target_max

        self._global_semaphore = asyncio.Semaphore(global_max)
        self._tool_semaphores: dict[str, asyncio.Semaphore] = {}
        self._target_semaphores: dict[str, asyncio.Semaphore] = {}
        self._lock = asyncio.Lock()

    async def _get_tool_semaphore(self, tool_id: str) -> asyncio.Semaphore:
        async with self._lock:
            if tool_id not in self._tool_semaphores:
                self._tool_semaphores[tool_id] = asyncio.Semaphore(self.tool_max)
            return self._tool_semaphores[tool_id]

    async def _get_target_semaphore(self, target: str) -> asyncio.Semaphore:
        clean = target.strip().lower()
        async with self._lock:
            if clean not in self._target_semaphores:
                self._target_semaphores[clean] = asyncio.Semaphore(self.target_max)
            return self._target_semaphores[clean]

    @asynccontextmanager
    async def acquire_slot(self, tool_id: str, target: str):
        """Acquire slots across global, per-tool, and per-target semaphores."""
        tool_sem = await self._get_tool_semaphore(tool_id)
        target_sem = await self._get_target_semaphore(target)

        # Acquire in strict hierarchical order to avoid deadlocks
        await self._global_semaphore.acquire()
        try:
            await tool_sem.acquire()
            try:
                await target_sem.acquire()
                try:
                    yield
                finally:
                    target_sem.release()
            finally:
                tool_sem.release()
        finally:
            self._global_semaphore.release()

    # Alias for convenient caller syntax
    acquire = acquire_slot


class IsolatedWorkspaceManager:
    """Provisions and cleans isolated working directories to prevent file collisions."""

    @classmethod
    @contextmanager
    def create_workspace(cls, tool_id: str, execution_id: str):
        """Context manager provisioning a dedicated, owner-only (0o700) temporary directory."""
        prefix = f"reconx_{tool_id}_{execution_id[:8]}_"
        temp_dir = tempfile.mkdtemp(prefix=prefix)
        os.chmod(temp_dir, 0o700)
        p = Path(temp_dir)
        try:
            yield p
        finally:
            cls.cleanup_workspace(p)

    @classmethod
    def provision_workspace(cls, tool_id: str, execution_id: str) -> Path:
        """Create a workspace directory without auto-cleanup."""
        prefix = f"reconx_{tool_id}_{execution_id[:8]}_"
        temp_dir = tempfile.mkdtemp(prefix=prefix)
        os.chmod(temp_dir, 0o700)
        return Path(temp_dir)

    @staticmethod
    def cleanup_workspace(workspace_dir: Path | str | None) -> None:
        """Safely delete the isolated workspace."""
        if not workspace_dir:
            return
        path = Path(workspace_dir)
        if path.exists() and path.is_dir():
            try:
                shutil.rmtree(path, ignore_errors=True)
                logger.debug(f"Cleaned up isolated workspace: {path}")
            except Exception as e:
                logger.warning(f"Failed to remove workspace {path}: {e}")


# Global singleton concurrency controller
concurrency_controller = ConcurrencyController()
