"""
ReconX Stage 15 — Cloud Asset, Hosting Provider & Infrastructure Discovery Package.
"""

from __future__ import annotations

from reconx.core.cloud.catalogue import (
    CloudProviderCatalogue,
    PROVIDERS,
    cloud_catalogue,
)
from reconx.core.cloud.classifier import (
    CloudInfrastructureClassifier,
    cloud_classifier,
)
from reconx.core.cloud.datasets import (
    CloudDatasetManager,
    cloud_dataset_manager,
)
from reconx.core.cloud.history import (
    CloudHistoryManager,
    cloud_history_manager,
)
from reconx.core.cloud.models import (
    CloudAssetClassification,
    CloudDatasetMetadata,
    CloudDriftRecord,
    CloudEvidenceItem,
    CloudEvidenceType,
    CloudIPRange,
    CloudProviderCategory,
    CloudProviderDefinition,
    CloudQueryConfig,
    CloudServiceCategory,
    ConfidenceBand,
    HostnamePatternRule,
    InfrastructureRole,
)
from reconx.core.cloud.patterns import (
    HostnamePatternMatcher,
    pattern_matcher,
)
from reconx.core.cloud.relationships import (
    CloudRelationshipBuilder,
    cloud_relationship_builder,
)
from reconx.core.cloud.service import (
    CloudIntelligenceService,
    cloud_service,
)

__all__ = [
    "CloudAssetClassification",
    "CloudDatasetManager",
    "CloudDatasetMetadata",
    "CloudDriftRecord",
    "CloudEvidenceItem",
    "CloudEvidenceType",
    "CloudIPRange",
    "CloudInfrastructureClassifier",
    "CloudIntelligenceService",
    "CloudHistoryManager",
    "CloudProviderCatalogue",
    "CloudProviderCategory",
    "CloudProviderDefinition",
    "CloudQueryConfig",
    "CloudRelationshipBuilder",
    "CloudServiceCategory",
    "ConfidenceBand",
    "HostnamePatternMatcher",
    "HostnamePatternRule",
    "InfrastructureRole",
    "PROVIDERS",
    "cloud_catalogue",
    "cloud_classifier",
    "cloud_dataset_manager",
    "cloud_history_manager",
    "cloud_relationship_builder",
    "cloud_service",
    "pattern_matcher",
]
