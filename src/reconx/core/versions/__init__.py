"""
ReconX Stage 20 — Service Version, Product Fingerprinting & Banner Intelligence.
Exposes public models, normalizers, fingerprint registry, collectors, correlation, and master service.
"""

from reconx.core.versions.banner_engine import BannerCollectionEngine
from reconx.core.versions.confidence import VersionConfidenceEvaluator
from reconx.core.versions.correlation import VersionCorrelationEngine
from reconx.core.versions.fingerprint_registry import FingerprintRegistry
from reconx.core.versions.history import VersionHistoryTracker
from reconx.core.versions.models import (
    HostVersionDossier,
    NormalizedVersion,
    ProductFingerprintDefinition,
    ServiceVersionObservation,
    VersionComparison,
    VersionConfidence,
    VersionDetectionPlan,
    VersionDisclosureState,
    VersionTransition,
)
from reconx.core.versions.nmap_adapter import NmapVersionAdapter
from reconx.core.versions.normalizer import VersionNormalizer
from reconx.core.versions.planner import VersionDetectionPlanner
from reconx.core.versions.relationships import VersionRelationshipBuilder
from reconx.core.versions.service import (
    VersionIntelligenceService,
    version_intelligence_service,
)

__all__ = [
    "VersionIntelligenceService",
    "version_intelligence_service",
    "ServiceVersionObservation",
    "HostVersionDossier",
    "NormalizedVersion",
    "ProductFingerprintDefinition",
    "VersionDetectionPlan",
    "VersionComparison",
    "VersionTransition",
    "VersionConfidence",
    "VersionDisclosureState",
    "BannerCollectionEngine",
    "FingerprintRegistry",
    "VersionNormalizer",
    "VersionConfidenceEvaluator",
    "VersionDetectionPlanner",
    "VersionCorrelationEngine",
    "VersionHistoryTracker",
    "VersionRelationshipBuilder",
    "NmapVersionAdapter",
]
