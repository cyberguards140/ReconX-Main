"""
ReconX Stage 47 — Repository Intelligence, Exposed Metadata Discovery & Source Code Exposure Analysis.
"""

from reconx.core.repo_intel.catalogue import (
    MANDATORY_REPO_GUARDS,
    REPO_INTEL_PROFILES,
    get_stage47_parameter_schema,
    resolve_repo_config,
)
from reconx.core.repo_intel.classifier import ExposureSensitivityClassifier
from reconx.core.repo_intel.correlator import RepoCorrelationEngine
from reconx.core.repo_intel.discovery import PassiveRepoDiscoveryEngine
from reconx.core.repo_intel.exporter import RepoIntelExporter
from reconx.core.repo_intel.manifests import SUPPORTED_MANIFEST_FORMATS, detect_manifest_format, parse_manifest_content
from reconx.core.repo_intel.models import (
    REPO_INTEL_VERSION,
    ArtifactCategory,
    BuildArtifactRecord,
    DataClassification,
    DependencyCategory,
    DependencyRecord,
    DependencyState,
    Ecosystem,
    EvidenceKind,
    ExposureAssessmentRecord,
    ExposureClassification,
    NormalizedRepoURL,
    PackageManifestRecord,
    RepoCorrelationRecord,
    RepoHistoryDelta,
    RepoIntelConfig,
    RepoPlatform,
    RepoReferenceType,
    RepoVisibility,
    RepositoryRecord,
    RepositoryReference,
    VerificationState,
)
from reconx.core.repo_intel.normalizer import extract_repository_urls_from_text, normalize_repository_reference
from reconx.core.repo_intel.persistence import RepoIntelRepository
from reconx.core.repo_intel.providers import (
    STAGE47_PROVIDER_ADAPTERS,
    RepoPublicMetadataEnricher,
    ensure_stage47_providers_registered,
)
from reconx.core.repo_intel.security import (
    ArchivePathSafetyError,
    SafePathAndArchiveGuard,
    SecretSafeRedactor,
    SsrfBlockedError,
    UrlSsrfGuard,
    compute_secret_fingerprint,
    sanitize_csv_cell,
    safe_html,
)
from reconx.core.repo_intel.service import RepoIntelService

__all__ = [
    "REPO_INTEL_VERSION",
    "MANDATORY_REPO_GUARDS",
    "REPO_INTEL_PROFILES",
    "SUPPORTED_MANIFEST_FORMATS",
    "STAGE47_PROVIDER_ADAPTERS",
    "RepoPlatform",
    "RepoReferenceType",
    "RepoVisibility",
    "VerificationState",
    "Ecosystem",
    "DependencyState",
    "DependencyCategory",
    "ArtifactCategory",
    "ExposureClassification",
    "DataClassification",
    "EvidenceKind",
    "NormalizedRepoURL",
    "RepositoryRecord",
    "RepositoryReference",
    "DependencyRecord",
    "PackageManifestRecord",
    "BuildArtifactRecord",
    "ExposureAssessmentRecord",
    "RepoCorrelationRecord",
    "RepoHistoryDelta",
    "RepoIntelConfig",
    "SecretSafeRedactor",
    "UrlSsrfGuard",
    "SsrfBlockedError",
    "SafePathAndArchiveGuard",
    "ArchivePathSafetyError",
    "compute_secret_fingerprint",
    "sanitize_csv_cell",
    "safe_html",
    "normalize_repository_reference",
    "extract_repository_urls_from_text",
    "detect_manifest_format",
    "parse_manifest_content",
    "PassiveRepoDiscoveryEngine",
    "ExposureSensitivityClassifier",
    "RepoPublicMetadataEnricher",
    "ensure_stage47_providers_registered",
    "RepoCorrelationEngine",
    "RepoIntelExporter",
    "RepoIntelRepository",
    "RepoIntelService",
    "get_stage47_parameter_schema",
    "resolve_repo_config",
]
