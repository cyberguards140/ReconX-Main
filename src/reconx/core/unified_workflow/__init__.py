"""
ReconX Stage 49 — Unified Workflow Automation, Local AI Assistance, Evidence Management & Reporting Package.
"""

from reconx.core.unified_workflow.catalogue import (
    MANDATORY_STAGE49_GUARDS,
    UNIFIED_WORKFLOW_PARAMETERS,
    UNIFIED_WORKFLOW_PROFILES,
    get_stage49_parameter_schema,
    resolve_workflow_config,
)
from reconx.core.unified_workflow.engine import UnifiedWorkflowOrchestrator
from reconx.core.unified_workflow.evidence_manager import UnifiedEvidenceManager
from reconx.core.unified_workflow.local_ai import (
    EvidenceAwareAiEngine,
    LocalAiProviderManager,
    NaturalLanguageIntelligenceAssistant,
)
from reconx.core.unified_workflow.models import (
    AiAssessmentContract,
    AiProviderStatusContract,
    AiTaskType,
    ConfigOrigin,
    EvidenceCategory,
    EvidenceFreshnessState,
    EvidenceTransformationRecord,
    IntegrityState,
    RedactionState,
    ReportCustomizationContract,
    ReportFormat,
    ReportType,
    STAGE49_VERSION,
    StepRunContract,
    SynthesisBundleContract,
    UnifiedEvidenceRecord,
    UnifiedReportRecord,
    UnifiedStepStatus,
    UnifiedWorkflowConfig,
    UnifiedWorkflowStatus,
    WorkflowCheckpointContract,
    WorkflowDefinitionContract,
    WorkflowPlanContract,
    WorkflowRunContract,
    WorkflowStepContract,
    WorkflowTemplateContract,
)
from reconx.core.unified_workflow.persistence import UnifiedWorkflowRepository
from reconx.core.unified_workflow.planner import DependencyAwarePlanner
from reconx.core.unified_workflow.reporting import UnifiedReportingEngine
from reconx.core.unified_workflow.security import (
    Stage49SecurityError,
    resolve_safe_storage_file,
    sanitize_untrusted_ai_text,
    sanitize_workspace_id,
    scrub_sensitive_text,
    validate_authorized_scope,
    validate_local_ai_endpoint,
)
from reconx.core.unified_workflow.synthesis import DeterministicIntelligenceSynthesizer
from reconx.core.unified_workflow.templates import WorkflowTemplateManager, get_builtin_stage49_templates

__all__ = [
    "AiAssessmentContract",
    "AiProviderStatusContract",
    "AiTaskType",
    "ConfigOrigin",
    "DependencyAwarePlanner",
    "DeterministicIntelligenceSynthesizer",
    "EvidenceAwareAiEngine",
    "EvidenceCategory",
    "EvidenceFreshnessState",
    "EvidenceTransformationRecord",
    "IntegrityState",
    "LocalAiProviderManager",
    "MANDATORY_STAGE49_GUARDS",
    "NaturalLanguageIntelligenceAssistant",
    "RedactionState",
    "ReportCustomizationContract",
    "ReportFormat",
    "ReportType",
    "STAGE49_VERSION",
    "Stage49SecurityError",
    "StepRunContract",
    "SynthesisBundleContract",
    "UNIFIED_WORKFLOW_PARAMETERS",
    "UNIFIED_WORKFLOW_PROFILES",
    "UnifiedEvidenceManager",
    "UnifiedEvidenceRecord",
    "UnifiedReportRecord",
    "UnifiedReportingEngine",
    "UnifiedStepStatus",
    "UnifiedWorkflowConfig",
    "UnifiedWorkflowOrchestrator",
    "UnifiedWorkflowRepository",
    "UnifiedWorkflowStatus",
    "WorkflowCheckpointContract",
    "WorkflowDefinitionContract",
    "WorkflowPlanContract",
    "WorkflowRunContract",
    "WorkflowStepContract",
    "WorkflowTemplateContract",
    "WorkflowTemplateManager",
    "get_builtin_stage49_templates",
    "get_stage49_parameter_schema",
    "resolve_safe_storage_file",
    "resolve_workflow_config",
    "sanitize_untrusted_ai_text",
    "sanitize_workspace_id",
    "scrub_sensitive_text",
    "validate_authorized_scope",
    "validate_local_ai_endpoint",
]
