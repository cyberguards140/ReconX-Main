"""
Resource Management & Concurrency Control for Stage 8 Workflows.
Enforces global, per-tool, and per-target concurrency ceilings and request budgets.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
import logging
from typing import Any

logger = logging.getLogger("reconx.core.workflow.resources")


class WorkflowResourceManager:
    """Controls execution concurrency, prevents resource starvation, and enforces quotas."""

    def __init__(
        self,
        max_global_concurrency: int = 8,
        default_tool_concurrency: int = 3,
        default_target_concurrency: int = 2,
    ):
        self.max_global_concurrency = max_global_concurrency
        self.default_tool_concurrency = default_tool_concurrency
        self.default_target_concurrency = default_target_concurrency

        self._tool_limits: dict[str, int] = {
            "nmap": 2,
            "masscan": 1,
            "katana": 2,
            "ffuf": 2,
            "gobuster": 2,
            "httpx": 4,
            "subfinder": 3,
            "dnsx": 4,
        }

        self._active_global: int = 0
        self._active_tools: defaultdict[str, int] = defaultdict(int)
        self._active_targets: defaultdict[str, int] = defaultdict(int)
        self._lock = asyncio.Lock()

    def get_tool_limit(self, tool_id: str) -> int:
        return self._tool_limits.get(tool_id.lower(), self.default_tool_concurrency)

    async def can_acquire(self, tool_id: str, target: str) -> bool:
        """Check whether slot is available without incrementing."""
        async with self._lock:
            tid = tool_id.lower()
            if self._active_global >= self.max_global_concurrency:
                return False
            if self._active_tools[tid] >= self.get_tool_limit(tid):
                return False
            if self._active_targets[target] >= self.default_target_concurrency:
                return False
            return True

    async def acquire_slot(self, tool_id: str, target: str, timeout: float = 10.0) -> bool:
        """Attempt to acquire concurrency slot within timeout seconds."""
        tid = tool_id.lower()
        start = asyncio.get_event_loop().time()

        while True:
            async with self._lock:
                if (
                    self._active_global < self.max_global_concurrency
                    and self._active_tools[tid] < self.get_tool_limit(tid)
                    and self._active_targets[target] < self.default_target_concurrency
                ):
                    self._active_global += 1
                    self._active_tools[tid] += 1
                    self._active_targets[target] += 1
                    return True

            if (asyncio.get_event_loop().time() - start) >= timeout:
                return False
            await asyncio.sleep(0.1)

    async def release_slot(self, tool_id: str, target: str) -> None:
        """Release slot previously acquired."""
        async with self._lock:
            tid = tool_id.lower()
            self._active_global = max(0, self._active_global - 1)
            self._active_tools[tid] = max(0, self._active_tools[tid] - 1)
            self._active_targets[target] = max(0, self._active_targets[target] - 1)

    # Aliases
    acquire = acquire_slot
    release = release_slot

    def get_metrics(self) -> dict[str, Any]:
        """Return real-time resource utilization snapshot."""
        return {
            "active_global": self._active_global,
            "max_global": self.max_global_concurrency,
            "active_tools": dict(self._active_tools),
            "tool_limits": dict(self._tool_limits),
            "active_targets": dict(self._active_targets),
        }


resource_manager = WorkflowResourceManager()
