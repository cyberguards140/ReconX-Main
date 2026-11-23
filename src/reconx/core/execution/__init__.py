"""
ReconX Stage 6 Universal Tool Adapter & Command Execution Framework.
"""

from reconx.core.execution.adapter import BaseUniversalAdapter, UniversalToolAdapter
from reconx.core.execution.evidence import (
    evidence_manager,
    EvidenceManager,
    ExecutionManifest,
)
from reconx.core.execution.lifecycle import (
    ExecutionContext,
    ExecutionLifecycleManager,
    lifecycle_manager,
)
from reconx.core.execution.models import (
    ExecutionEvent,
    ExecutionRequest,
    ExecutionResult,
    ExecutionState,
)
from reconx.core.execution.normalizer import NormalizedObservation, ResultNormalizer
from reconx.core.execution.parser import UniversalOutputParser
from reconx.core.execution.process import UniversalProcessManager
from reconx.core.execution.resources import (
    concurrency_controller,
    ConcurrencyController,
    IsolatedWorkspaceManager,
)
from reconx.core.execution.service import (
    execution_service,
    UniversalExecutionService,
)

__all__ = [
    "BaseUniversalAdapter",
    "UniversalToolAdapter",
    "evidence_manager",
    "EvidenceManager",
    "ExecutionManifest",
    "ExecutionContext",
    "ExecutionLifecycleManager",
    "lifecycle_manager",
    "ExecutionEvent",
    "ExecutionRequest",
    "ExecutionResult",
    "ExecutionState",
    "NormalizedObservation",
    "ResultNormalizer",
    "UniversalOutputParser",
    "UniversalProcessManager",
    "concurrency_controller",
    "ConcurrencyController",
    "IsolatedWorkspaceManager",
    "execution_service",
    "UniversalExecutionService",
]
