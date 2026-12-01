"""
Backward-compatible import shim for Stage 8 WorkflowExecutionQueue.
Authoritative implementation resides in `reconx.core.workflows.priority_queue`.
"""

from reconx.core.workflows.priority_queue import QueuedItem, WorkflowExecutionQueue

__all__ = ["QueuedItem", "WorkflowExecutionQueue"]
