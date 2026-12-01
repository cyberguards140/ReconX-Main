"""
ReconX Stage 43 — Universal Deduplication Engine & Intelligence Record Identity Management.
"""

from reconx.core.deduplication.catalogue import (
    DEDUP_PROFILES,
    DEFAULT_CANONICAL_RULES,
    MANDATORY_DEDUP_GUARDS,
    get_stage43_parameter_schema,
    resolve_stage43_config,
)
from reconx.core.deduplication.exporter import DedupExporter
from reconx.core.deduplication.graph_bridge import DedupGraphBridge
from reconx.core.deduplication.matcher import DuplicateMatcherEngine, trigram_similarity
from reconx.core.deduplication.merger import DeterministicMerger
from reconx.core.deduplication.models import (
    NORMALIZER_RULE_VERSION,
    AgreementState,
    AssociationHistoryRecord,
    AssociationState,
    CanonicalEntityRecord,
    CanonicalRuleSpec,
    DecisionType,
    DedupConfig,
    DedupDecisionRecord,
    DedupEntityType,
    DuplicateCandidateRecord,
    EntityAssociationRecord,
    EntityDetailBundle,
    GraphReconcileReference,
    IdentityAliasRecord,
    IdentityConflictRecord,
    IngestionObservationInput,
    MatchCategory,
    MatchEvaluationRecord,
    MatchStrategy,
    NormalizationStatus,
    NormalizedRepresentation,
    RawObservationRecord,
    ReconciliationCheckpointRecord,
    ReconciliationErrorRecord,
    ReconciliationJobRecord,
)
from reconx.core.deduplication.normalizers import UniversalNormalizerEngine
from reconx.core.deduplication.persistence import DedupRepository
from reconx.core.deduplication.security import (
    redact_secrets_from_text,
    sanitize_csv_cell,
    sanitize_workspace_id,
    scrub_secret_query_values,
    validate_safe_export_path,
    verify_manual_merge_confirmation,
)
from reconx.core.deduplication.service import DeduplicationService, dedup_service

__all__ = [
    "AgreementState",
    "AssociationHistoryRecord",
    "AssociationState",
    "CanonicalEntityRecord",
    "CanonicalRuleSpec",
    "DEDUP_PROFILES",
    "DEFAULT_CANONICAL_RULES",
    "DecisionType",
    "DedupConfig",
    "DedupDecisionRecord",
    "DedupEntityType",
    "DedupExporter",
    "DedupGraphBridge",
    "DedupRepository",
    "DeduplicationService",
    "DeterministicMerger",
    "DuplicateCandidateRecord",
    "DuplicateMatcherEngine",
    "EntityAssociationRecord",
    "EntityDetailBundle",
    "GraphReconcileReference",
    "IdentityAliasRecord",
    "IdentityConflictRecord",
    "IngestionObservationInput",
    "MANDATORY_DEDUP_GUARDS",
    "MatchCategory",
    "MatchEvaluationRecord",
    "MatchStrategy",
    "NORMALIZER_RULE_VERSION",
    "NormalizationStatus",
    "NormalizedRepresentation",
    "RawObservationRecord",
    "ReconciliationCheckpointRecord",
    "ReconciliationErrorRecord",
    "ReconciliationJobRecord",
    "UniversalNormalizerEngine",
    "dedup_service",
    "get_stage43_parameter_schema",
    "redact_secrets_from_text",
    "resolve_stage43_config",
    "sanitize_csv_cell",
    "sanitize_workspace_id",
    "scrub_secret_query_values",
    "trigram_similarity",
    "validate_safe_export_path",
    "verify_manual_merge_confirmation",
]
