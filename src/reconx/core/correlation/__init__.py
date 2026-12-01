"""ReconX Stage 44 — Cross-Source Intelligence Correlation & Unified Relationship Analysis."""

from reconx.core.correlation.catalogue import (
    CORRELATION_PROFILES,
    MANDATORY_CORRELATION_GUARDS,
    get_stage44_parameter_schema,
    resolve_stage44_config,
)
from reconx.core.correlation.confidence import SOURCE_LINEAGE_CATALOG, score_relationship
from reconx.core.correlation.conflicts import ConflictDetectionEngine
from reconx.core.correlation.exporter import CorrelationExporter
from reconx.core.correlation.graph_bridge import CorrelationGraphEngine
from reconx.core.correlation.history import TemporalCorrelationTracker
from reconx.core.correlation.models import (
    CORRELATION_ENGINE_VERSION,
    ConfidenceCategory,
    ConflictResolutionState,
    ConflictSeverityClass,
    CorrelationConfig,
    CorrelationFactInput,
    CorrelationJobRecord,
    CorrelationRelationshipType,
    CorrelationRuleDefinition,
    EpistemicClass,
    ExternalCorrelationStatus,
    GraphQueryParams,
    HistoricalEventType,
    RelationshipDirection,
    RelationshipRecord,
    RelationshipState,
    RuleCategory,
)
from reconx.core.correlation.persistence import CorrelationRepository
from reconx.core.correlation.rules import CorrelationRuleRegistry, DEFAULT_CORRELATION_RULES
from reconx.core.correlation.service import CorrelationService, correlation_service
from reconx.core.correlation.taxonomy import (
    RELATIONSHIP_TAXONOMY,
    get_taxonomy_spec,
    is_valid_relationship_type,
)

__all__ = [
    "CORRELATION_ENGINE_VERSION",
    "CORRELATION_PROFILES",
    "ConfidenceCategory",
    "ConflictDetectionEngine",
    "ConflictResolutionState",
    "ConflictSeverityClass",
    "CorrelationConfig",
    "CorrelationExporter",
    "CorrelationFactInput",
    "CorrelationGraphEngine",
    "CorrelationJobRecord",
    "CorrelationRelationshipType",
    "CorrelationRepository",
    "CorrelationRuleDefinition",
    "CorrelationRuleRegistry",
    "CorrelationService",
    "DEFAULT_CORRELATION_RULES",
    "EpistemicClass",
    "ExternalCorrelationStatus",
    "GraphQueryParams",
    "HistoricalEventType",
    "MANDATORY_CORRELATION_GUARDS",
    "RELATIONSHIP_TAXONOMY",
    "RelationshipDirection",
    "RelationshipRecord",
    "RelationshipState",
    "RuleCategory",
    "SOURCE_LINEAGE_CATALOG",
    "TemporalCorrelationTracker",
    "correlation_service",
    "get_stage44_parameter_schema",
    "get_taxonomy_spec",
    "is_valid_relationship_type",
    "resolve_stage44_config",
    "score_relationship",
]
