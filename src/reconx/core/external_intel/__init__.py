"""
ReconX Stage 40 — External Intelligence Provider Integration & Unified Intelligence Enrichment.
"""

from reconx.core.external_intel.cache import ExternalIntelCache, make_cache_key
from reconx.core.external_intel.catalogue import (
    MANDATORY_PRIVACY_AND_SAFETY_GUARDS,
    STAGE40_PROFILES,
    get_stage40_parameter_schema,
    resolve_stage40_config,
)
from reconx.core.external_intel.correlator import ExternalIntelCorrelator
from reconx.core.external_intel.executor import ExternalExecutionEngine
from reconx.core.external_intel.exporter import ExternalIntelExporter
from reconx.core.external_intel.history import ExternalHistoryTracker
from reconx.core.external_intel.models import (
    AuthScheme,
    CacheEntry,
    CacheRetentionPolicy,
    CircuitState,
    ConfigValueSource,
    ConflictKind,
    CredentialRef,
    ExtChangeType,
    ExternalChangeRecord,
    ExternalConflictRecord,
    ExternalCorrelationRecord,
    ExternalDiffReport,
    ExternalEvidenceRecord,
    ExternalIntelConfig,
    ExternalIntelResult,
    ExternalIntelSession,
    ExternalSnapshot,
    PrivacyDisclosureRecord,
    ProviderCategory,
    ProviderHealthState,
    ProviderProfile,
    ProviderSuitability,
    QueryExecutionRecord,
    QueryPlan,
    QueryPlanItem,
    QueryType,
    QuotaSourceType,
    QuotaStatus,
)
from reconx.core.external_intel.persistence import ExternalIntelRepository
from reconx.core.external_intel.planner import UnifiedQueryPlanner
from reconx.core.external_intel.providers.registry import ExternalProviderRegistry, external_provider_registry
from reconx.core.external_intel.quota import QuotaRateLimitManager
from reconx.core.external_intel.secrets_vault import LocalSecretVault, SecretVaultKeyError
from reconx.core.external_intel.security import ScopeBoundaryViolationError
from reconx.core.external_intel.service import ExternalIntelService, external_intel_service

__all__ = [
    "AuthScheme",
    "CacheEntry",
    "CacheRetentionPolicy",
    "CircuitState",
    "ConfigValueSource",
    "ConflictKind",
    "CredentialRef",
    "ExtChangeType",
    "ExternalChangeRecord",
    "ExternalConflictRecord",
    "ExternalCorrelationRecord",
    "ExternalDiffReport",
    "ExternalEvidenceRecord",
    "ExternalExecutionEngine",
    "ExternalHistoryTracker",
    "ExternalIntelCache",
    "ExternalIntelConfig",
    "ExternalIntelCorrelator",
    "ExternalIntelExporter",
    "ExternalIntelRepository",
    "ExternalIntelResult",
    "ExternalIntelService",
    "ExternalIntelSession",
    "ExternalProviderRegistry",
    "ExternalSnapshot",
    "LocalSecretVault",
    "MANDATORY_PRIVACY_AND_SAFETY_GUARDS",
    "PrivacyDisclosureRecord",
    "ProviderCategory",
    "ProviderHealthState",
    "ProviderProfile",
    "ProviderSuitability",
    "QueryExecutionRecord",
    "QueryPlan",
    "QueryPlanItem",
    "QueryType",
    "QuotaRateLimitManager",
    "QuotaSourceType",
    "QuotaStatus",
    "STAGE40_PROFILES",
    "ScopeBoundaryViolationError",
    "SecretVaultKeyError",
    "UnifiedQueryPlanner",
    "external_intel_service",
    "external_provider_registry",
    "get_stage40_parameter_schema",
    "make_cache_key",
    "resolve_stage40_config",
]
