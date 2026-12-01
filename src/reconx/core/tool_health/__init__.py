"""
ReconX Stage 42 — External Tool Health, Compatibility, Version & Update Intelligence.
"""

from reconx.core.tool_health.catalogue import (
    MANDATORY_TOOL_HEALTH_GUARDS,
    STAGE42_PROFILES,
    ToolInventoryCatalogue,
    get_stage42_parameter_schema,
    resolve_stage42_config,
)
from reconx.core.tool_health.checks import FunctionalHealthChecker
from reconx.core.tool_health.compatibility import CapabilityMatrixBuilder, CompatibilityEvaluator
from reconx.core.tool_health.dependencies import DependencyHealthAuditor
from reconx.core.tool_health.discovery import MultiPathExecutableDiscovery
from reconx.core.tool_health.evaluator import ToolHealthStatusEngine
from reconx.core.tool_health.exporter import ToolHealthExporter
from reconx.core.tool_health.history import ToolHealthHistoryTracker
from reconx.core.tool_health.models import (
    AdapterCompatibilityReport,
    CandidateExecutableRecord,
    CapabilityStateRecord,
    CompatibilityPolicyRecord,
    CompatibilityState,
    ConfigValueSource,
    DependencyHealthRecord,
    DiagnosticEvidenceRecord,
    FunctionalHealthCheckRecord,
    HealthChangeRecord,
    HealthChangeType,
    HealthDimensionName,
    HealthDimensionRecord,
    ParameterCompatIssue,
    ProviderHealthRecord,
    ToolCatalogEntry,
    ToolCategory,
    ToolHealthConfig,
    ToolHealthDiffReport,
    ToolHealthSession,
    ToolHealthState,
    ToolHealthSummaryRecord,
    ToolType,
    ToolVersionObservation,
    UpdateAdvisoryRecord,
    UpdateAvailabilityState,
)
from reconx.core.tool_health.persistence import ToolHealthRepository
from reconx.core.tool_health.providers_health import ProviderHealthInspector
from reconx.core.tool_health.security import (
    NO_AUTO_UPDATE_POLICY,
    reject_auto_update_attempt,
    validate_diagnostic_args,
    validate_safe_executable_path,
)
from reconx.core.tool_health.service import ToolHealthService, tool_health_service
from reconx.core.tool_health.updates import UpdateAndAdvisoryIntelligence
from reconx.core.tool_health.versioning import ToolVersionDetector

__all__ = [
    "AdapterCompatibilityReport",
    "CandidateExecutableRecord",
    "CapabilityMatrixBuilder",
    "CapabilityStateRecord",
    "CompatibilityEvaluator",
    "CompatibilityPolicyRecord",
    "CompatibilityState",
    "ConfigValueSource",
    "DependencyHealthAuditor",
    "DependencyHealthRecord",
    "DiagnosticEvidenceRecord",
    "FunctionalHealthCheckRecord",
    "FunctionalHealthChecker",
    "HealthChangeRecord",
    "HealthChangeType",
    "HealthDimensionName",
    "HealthDimensionRecord",
    "MANDATORY_TOOL_HEALTH_GUARDS",
    "MultiPathExecutableDiscovery",
    "NO_AUTO_UPDATE_POLICY",
    "ParameterCompatIssue",
    "ProviderHealthInspector",
    "ProviderHealthRecord",
    "STAGE42_PROFILES",
    "ToolCatalogEntry",
    "ToolCategory",
    "ToolHealthConfig",
    "ToolHealthDiffReport",
    "ToolHealthExporter",
    "ToolHealthHistoryTracker",
    "ToolHealthRepository",
    "ToolHealthService",
    "ToolHealthSession",
    "ToolHealthState",
    "ToolHealthStatusEngine",
    "ToolHealthSummaryRecord",
    "ToolInventoryCatalogue",
    "ToolType",
    "ToolVersionDetector",
    "ToolVersionObservation",
    "UpdateAdvisoryRecord",
    "UpdateAndAdvisoryIntelligence",
    "UpdateAvailabilityState",
    "get_stage42_parameter_schema",
    "reject_auto_update_attempt",
    "resolve_stage42_config",
    "tool_health_service",
    "validate_diagnostic_args",
    "validate_safe_executable_path",
]
