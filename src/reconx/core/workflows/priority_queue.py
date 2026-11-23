"""
Priority Execution Queue for Stage 8 Reconnaissance Workflows.
Provides bounded capacity, priority scheduling, fair dispatching, and queue flood protection.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timezone
import logging
from typing import Any, Callable, Coroutine, Optional
import uuid

from reconx.core.workflow.resources import resource_manager

logger = logging.getLogger("reconx.core.workflow.queue")


@dataclass(order=True)
class QueuedItem:
    """Prioritized item in the workflow queue (higher priority value executes first)."""
    sort_key: tuple[int, float] = field(init=False)
    priority: int = field(compare=False)
    enqueued_at: float = field(compare=False)
    item_id: str = field(compare=False)
    workflow_id: str = field(compare=False)
    step_id: str = field(compare=False)
    tool_id: str = field(compare=False)
    target: str = field(compare=False)
    action: Callable[[], Coroutine[Any, Any, Any]] = field(compare=False)

    def __post_init__(self):
        # Inverted priority so higher priority values are popped first, FIFO for equal priority
        self.sort_key = (-self.priority, self.enqueued_at)


class WorkflowExecutionQueue:
    """Bounded, priority-aware execution queue for reconnaissance workflows."""

    def __init__(self, max_capacity: int = 500):
        self.max_capacity = max_capacity
        self._items: list[QueuedItem] = []
        self._lock = asyncio.Lock()
        self._item_available = asyncio.Event()

    @property
    def size(self) -> int:
        return len(self._items)

    async def enqueue(
        self,
        workflow_id: str,
        step_id: str,
        tool_id: str,
        target: str,
        action: Callable[[], Coroutine[Any, Any, Any]],
        priority: int = 5,
    ) -> str:
        """Enqueue a workflow step task. Rejects if capacity exceeded."""
        async with self._lock:
            if len(self._items) >= self.max_capacity:
                raise OverflowError(f"Workflow execution queue reached capacity limit ({self.max_capacity}).")

            item_id = f"qitem_{uuid.uuid4().hex[:8]}"
            item = QueuedItem(
                priority=priority,
                enqueued_at=asyncio.get_event_loop().time(),
                item_id=item_id,
                workflow_id=workflow_id,
                step_id=step_id,
                tool_id=tool_id,
                target=target,
                action=action,
            )
            # Insert maintaining sorted order
            self._items.append(item)
            self._items.sort()
            self._item_available.set()
            return item_id

    async def pop_next_eligible(self) -> QueuedItem | None:
        """
        Pop the highest priority item that currently has available resource slots.
        Enforces fair dispatching without head-of-line blocking.
        """
        async with self._lock:
            for idx, item in enumerate(self._items):
                if await resource_manager.can_acquire(item.tool_id, item.target):
                    return self._items.pop(idx)
            return None

    async def dequeue(self) -> QueuedItem | None:
        """Pop the highest priority item unconditionally."""
        async with self._lock:
            if not self._items:
                return None
            return self._items.pop(0)

    async def remove_by_workflow(self, workflow_id: str) -> int:
        """Cancel and purge all queued steps for a specific workflow."""
        async with self._lock:
            initial_count = len(self._items)
            self._items = [item for item in self._items if item.workflow_id != workflow_id]
            removed = initial_count - len(self._items)
            return removed

    def get_queue_snapshot(self) -> list[dict[str, Any]]:
        """Return list of queued items for observability and dashboard."""
        return [
            {
                "item_id": it.item_id,
                "workflow_id": it.workflow_id,
                "step_id": it.step_id,
                "tool_id": it.tool_id,
                "target": it.target,
                "priority": it.priority,
            }
            for it in self._items
        ]


execution_queue = WorkflowExecutionQueue()
