"""ReconX Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution."""

from reconx.core.evolution.attributes import AttributeComparator, DEFAULT_COMPARISON_RULES
from reconx.core.evolution.catalogue import (
    EVOLUTION_PROFILES,
    MANDATORY_EVOLUTION_GUARDS,
    get_stage45_parameter_schema,
    resolve_stage45_config,
)
from reconx.core.evolution.comparator import SnapshotComparisonEngine
from reconx.core.evolution.exporter import EvolutionExporter
from reconx.core.evolution.models import (
    AttributeDeltaRecord,
    ChangeEventRecord,
    ChangeFamily,
    ChangeType,
    ComparisonResultRecord,
    EVOLUTION_ENGINE_VERSION,
    EvolutionConfig,
    EvolutionJobRecord,
    HistoricalGraphDelta,
    PresenceState,
    PriorityClass,
    SnapshotCompleteness,
    SnapshotEntityEntry,
    SnapshotRecord,
    SnapshotRelationshipEntry,
    SnapshotSourceStatus,
)
from reconx.core.evolution.persistence import EvolutionRepository
from reconx.core.evolution.presence import PresenceAndAbsenceEvaluator
from reconx.core.evolution.priority import ChangePrioritizer
from reconx.core.evolution.security import verify_snapshot_compatibility
from reconx.core.evolution.service import HistoricalEvolutionService, evolution_service
from reconx.core.evolution.snapshots import SnapshotAssembler, evaluate_completeness

__all__ = [
    "AttributeComparator",
    "AttributeDeltaRecord",
    "ChangeEventRecord",
    "ChangeFamily",
    "ChangePrioritizer",
    "ChangeType",
    "ComparisonResultRecord",
    "DEFAULT_COMPARISON_RULES",
    "EVOLUTION_ENGINE_VERSION",
    "EVOLUTION_PROFILES",
    "EvolutionConfig",
    "EvolutionExporter",
    "EvolutionJobRecord",
    "EvolutionRepository",
    "HistoricalEvolutionService",
    "HistoricalGraphDelta",
    "MANDATORY_EVOLUTION_GUARDS",
    "PresenceAndAbsenceEvaluator",
    "PresenceState",
    "PriorityClass",
    "SnapshotAssembler",
    "SnapshotComparisonEngine",
    "SnapshotCompleteness",
    "SnapshotEntityEntry",
    "SnapshotRecord",
    "SnapshotRelationshipEntry",
    "SnapshotSourceStatus",
    "evaluate_completeness",
    "evolution_service",
    "get_stage45_parameter_schema",
    "resolve_stage45_config",
    "verify_snapshot_compatibility",
]
