"""
ReconX Stage 41 — Technology Lifecycle, Version Intelligence & Software Support Status.
"""

from reconx.core.tech_lifecycle.catalogue import (
    DEFAULT_FRESHNESS_RULES,
    MANDATORY_LIFECYCLE_GUARDS,
    STAGE41_PROFILES,
    VendorProductCatalogue,
    get_stage41_parameter_schema,
    resolve_stage41_config,
)
from reconx.core.tech_lifecycle.evaluator import LifecycleRuleEngine, map_vendor_terminology
from reconx.core.tech_lifecycle.exporter import TechLifecycleExporter
from reconx.core.tech_lifecycle.graph import LifecycleGraphAdapter
from reconx.core.tech_lifecycle.history import LifecycleHistoryTracker
from reconx.core.tech_lifecycle.ingestion import StageLifecycleIngestor
from reconx.core.tech_lifecycle.models import (
    ConfigValueSource,
    ConflictKind,
    DataFreshnessClass,
    DateConfidenceLevel,
    FreshnessRule,
    LifecycleChangeRecord,
    LifecycleChangeType,
    LifecycleConflictRecord,
    LifecycleDiffReport,
    LifecycleEvaluation,
    LifecyclePolicyBranch,
    LifecycleSnapshot,
    LifecycleStatus,
    NormalizedVersionDetail,
    RefreshHistoryRecord,
    ReleaseChannel,
    ReleaseHistoryRecord,
    ResolvedFlag,
    SourceProvenanceRecord,
    TechLifecycleCategory,
    TechLifecycleConfig,
    TechLifecycleSession,
    VendorProductRecord,
    VersionComparisonOutcome,
    VersionFormat,
    VersionIdentificationConfidence,
    VersionObservationRecord,
)
from reconx.core.tech_lifecycle.persistence import TechLifecycleRepository
from reconx.core.tech_lifecycle.providers import (
    STAGE41_LIFECYCLE_ADAPTERS,
    register_stage41_lifecycle_providers,
)
from reconx.core.tech_lifecycle.service import TechLifecycleService, tech_lifecycle_service
from reconx.core.tech_lifecycle.version_engine import LifecycleVersionEngine

__all__ = [
    "ConfigValueSource",
    "ConflictKind",
    "DEFAULT_FRESHNESS_RULES",
    "DataFreshnessClass",
    "DateConfidenceLevel",
    "FreshnessRule",
    "LifecycleChangeRecord",
    "LifecycleChangeType",
    "LifecycleConflictRecord",
    "LifecycleDiffReport",
    "LifecycleEvaluation",
    "LifecycleGraphAdapter",
    "LifecycleHistoryTracker",
    "LifecyclePolicyBranch",
    "LifecycleRuleEngine",
    "LifecycleSnapshot",
    "LifecycleStatus",
    "LifecycleVersionEngine",
    "MANDATORY_LIFECYCLE_GUARDS",
    "NormalizedVersionDetail",
    "RefreshHistoryRecord",
    "ReleaseChannel",
    "ReleaseHistoryRecord",
    "ResolvedFlag",
    "STAGE41_LIFECYCLE_ADAPTERS",
    "STAGE41_PROFILES",
    "SourceProvenanceRecord",
    "StageLifecycleIngestor",
    "TechLifecycleCategory",
    "TechLifecycleConfig",
    "TechLifecycleExporter",
    "TechLifecycleRepository",
    "TechLifecycleService",
    "TechLifecycleSession",
    "VendorProductCatalogue",
    "VendorProductRecord",
    "VersionComparisonOutcome",
    "VersionFormat",
    "VersionIdentificationConfidence",
    "VersionObservationRecord",
    "get_stage41_parameter_schema",
    "map_vendor_terminology",
    "register_stage41_lifecycle_providers",
    "resolve_stage41_config",
    "tech_lifecycle_service",
]
