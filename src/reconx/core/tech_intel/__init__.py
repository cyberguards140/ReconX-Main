"""
ReconX Stage 38 — Technology Fingerprinting & Web Application Technology Intelligence.
"""

from reconx.core.tech_intel.catalogue import (
    MANDATORY_PRIVACY_FLAGS,
    STAGE38_PROFILES,
    build_stage38_parameter_definitions,
    get_stage38_parameter_schema,
    resolve_stage38_config,
)
from reconx.core.tech_intel.correlator import TechnologyCorrelator
from reconx.core.tech_intel.exporter import TechnologyExporter
from reconx.core.tech_intel.graph import TechnologyGraphAdapter
from reconx.core.tech_intel.history import TechnologyHistoryTracker
from reconx.core.tech_intel.ingestion import StageTechnologyIngestor
from reconx.core.tech_intel.models import (
    ConfigValueSource,
    ConflictKind,
    ConflictingEvidencePolicy,
    DuplicateEvidencePolicy,
    FalsePositiveAction,
    FalsePositiveOverride,
    ImportedRulePolicy,
    ResolvedFlag,
    RuleMatchingMethod,
    RuleValidationMode,
    TechCategory,
    TechChangeRecord,
    TechChangeType,
    TechConflictRecord,
    TechDetectionRecord,
    TechDetectionState,
    TechDiffReport,
    TechEvidenceRecord,
    TechEvidenceSource,
    TechIdentity,
    TechIntelConfig,
    TechIntelSession,
    TechRule,
    TechScopeAssociation,
    TechScopeLevel,
    TechSnapshot,
    TechVersionRecord,
    VersionMatchingPolicy,
    VersionPrecision,
)
from reconx.core.tech_intel.persistence import TechIntelRepository
from reconx.core.tech_intel.rules import TechRuleCatalogue, tech_rule_catalogue
from reconx.core.tech_intel.service import TechIntelService, tech_intel_service

__all__ = [
    "ConfigValueSource",
    "ConflictKind",
    "ConflictingEvidencePolicy",
    "DuplicateEvidencePolicy",
    "FalsePositiveAction",
    "FalsePositiveOverride",
    "ImportedRulePolicy",
    "MANDATORY_PRIVACY_FLAGS",
    "ResolvedFlag",
    "RuleMatchingMethod",
    "RuleValidationMode",
    "STAGE38_PROFILES",
    "StageTechnologyIngestor",
    "TechCategory",
    "TechChangeRecord",
    "TechChangeType",
    "TechConflictRecord",
    "TechDetectionRecord",
    "TechDetectionState",
    "TechDiffReport",
    "TechEvidenceRecord",
    "TechEvidenceSource",
    "TechIdentity",
    "TechIntelConfig",
    "TechIntelRepository",
    "TechIntelService",
    "TechIntelSession",
    "TechRule",
    "TechRuleCatalogue",
    "TechScopeAssociation",
    "TechScopeLevel",
    "TechSnapshot",
    "TechVersionRecord",
    "TechnologyCorrelator",
    "TechnologyExporter",
    "TechnologyGraphAdapter",
    "TechnologyHistoryTracker",
    "VersionMatchingPolicy",
    "VersionPrecision",
    "build_stage38_parameter_definitions",
    "get_stage38_parameter_schema",
    "resolve_stage38_config",
    "tech_intel_service",
    "tech_rule_catalogue",
]
