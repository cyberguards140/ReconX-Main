"""
ReconX Stage 47 — Repository Intelligence, Exposed Metadata & Package Dependency Models.

Separates:
1. Canonical repository entity vs observed reference occurrence (root/file/commit/tag/branch/release/docs)
2. Platform taxonomy & verification states (verified public vs unverified vs inaccessible)
3. Package manifests vs resolved/declared/bundled/observed dependencies
4. Build artifacts & source maps
5. Metadata exposure & secret-safe redacted assessments (HMAC/SHA-256 fingerprint only, zero plaintext secrets)
6. Cross-stage correlations & historical evolution deltas
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, Field

REPO_INTEL_VERSION = "47.1.0"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_uid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


class RepoPlatform(str, Enum):
    GITHUB = "github"
    GITLAB = "gitlab"
    BITBUCKET = "bitbucket"
    CODEBERG = "codeberg"
    SOURCEHUT = "sourcehut"
    SELF_HOSTED_GIT = "self_hosted_git"


class RepoReferenceType(str, Enum):
    REPOSITORY_ROOT = "repository_root"
    COMMIT_REFERENCE = "commit_reference"
    TAG_REFERENCE = "tag_reference"
    BRANCH_REFERENCE = "branch_reference"
    FILE_PATH = "file_path"
    RELEASE_PAGE = "release_page"
    DOCUMENTATION_REF = "documentation_ref"
    ISSUE_OR_PR_REF = "issue_or_pr_ref"
    SOURCE_MAP_REF = "source_map_ref"
    PACKAGE_MANIFEST = "package_manifest"
    BUILD_ARTIFACT = "build_artifact"


class RepoVisibility(str, Enum):
    PUBLIC_VERIFIED = "public_verified"
    PUBLIC_UNVERIFIED = "public_unverified"
    PRIVATE_OR_INACCESSIBLE = "private_or_inaccessible"
    UNKNOWN = "unknown"


class VerificationState(str, Enum):
    VERIFIED_PUBLIC = "verified_public"
    UNVERIFIED = "unverified"
    INACCESSIBLE = "inaccessible"
    CONFLICTING = "conflicting"


class Ecosystem(str, Enum):
    NPM = "npm"
    PYPI = "pypi"
    CARGO = "cargo"
    GO = "go"
    MAVEN = "maven"
    GRADLE = "gradle"
    RUBYGEMS = "rubygems"
    COMPOSER = "composer"


class DependencyState(str, Enum):
    DECLARED = "declared"
    LOCKED = "locked"
    BUNDLED = "bundled"
    OBSERVED_TEXT = "observed_text"


class DependencyCategory(str, Enum):
    RUNTIME = "runtime"
    DEVELOPMENT = "development"
    OPTIONAL = "optional"
    PEER = "peer"
    BUILD = "build"


class ArtifactCategory(str, Enum):
    SOURCE_MAP = "source_map"
    WEBPACK_MANIFEST = "webpack_manifest"
    VITE_MANIFEST = "vite_manifest"
    NEXTJS_MANIFEST = "nextjs_manifest"
    PARCEL_MANIFEST = "parcel_manifest"
    ASSET_MANIFEST = "asset_manifest"
    BUILD_ID = "build_id"
    SERVICE_WORKER = "service_worker"
    JS_BUNDLE = "js_bundle"


class ExposureClassification(str, Enum):
    INTENTIONAL_PUBLIC_INFO = "intentional_public_info"
    OPERATIONAL_BUILD_METADATA = "operational_build_metadata"
    SENSITIVE_EXPOSED_METADATA = "sensitive_exposed_metadata"
    CRITICAL_SECRET_EXPOSURE = "critical_secret_exposure"


class DataClassification(str, Enum):
    PUBLIC_METADATA = "public_metadata"
    INTERNAL_OPERATIONAL_METADATA = "internal_operational_metadata"
    SENSITIVE_DISCLOSURE = "sensitive_disclosure"
    CREDENTIAL_LIKE_ARTIFACT = "credential_like_artifact"


class EvidenceKind(str, Enum):
    DIRECTLY_OBSERVED = "directly_observed"
    SOURCE_REPORTED = "source_reported"
    DERIVED = "derived"
    INFERRED = "inferred"
    CONFLICTING = "conflicting"


class NormalizedRepoURL(BaseModel):
    platform: RepoPlatform
    namespace: str
    repo_name: str
    canonical_url: str
    original_reference: str
    normalized_reference: str
    reference_type: RepoReferenceType
    branch_or_tag: Optional[str] = None
    commit_sha: Optional[str] = None
    subpath: Optional[str] = None
    is_fork_candidate: bool = False
    host: str = ""
    preservation_notes: str = ""


class RepositoryRecord(BaseModel):
    repo_id: str = Field(default_factory=lambda: new_uid("repo"))
    canonical_id: str
    workspace_id: str = "default"
    target_scope: str = "default"
    platform: RepoPlatform
    namespace: str = ""
    repo_name: str = ""
    canonical_url: str
    original_url: str
    visibility: RepoVisibility = RepoVisibility.UNKNOWN
    default_branch: Optional[str] = None
    description: Optional[str] = None
    language: Optional[str] = None
    license_spdx: Optional[str] = None
    is_fork: bool = False
    public_metadata: Dict[str, Any] = Field(default_factory=dict)
    confidence_score: float = 0.75
    verification_state: VerificationState = VerificationState.UNVERIFIED
    enrichment_provider: Optional[str] = None
    first_observed_at: datetime = Field(default_factory=utc_now)
    last_observed_at: datetime = Field(default_factory=utc_now)
    enriched_at: Optional[datetime] = None


class RepositoryReference(BaseModel):
    ref_id: str = Field(default_factory=lambda: new_uid("rref"))
    repo_id: str
    workspace_id: str = "default"
    target_scope: str = "default"
    reference_type: RepoReferenceType
    platform: RepoPlatform
    original_reference: str
    normalized_reference: str
    branch_or_tag: Optional[str] = None
    commit_sha: Optional[str] = None
    subpath: Optional[str] = None
    source_url: str
    source_asset_id: Optional[str] = None
    extraction_context: str = ""
    discovery_method: str = "static_text"
    evidence_ref: Optional[str] = None
    confidence_score: float = 0.75
    verification_state: VerificationState = VerificationState.UNVERIFIED
    observed_at: datetime = Field(default_factory=utc_now)
    collected_at: datetime = Field(default_factory=utc_now)


class DependencyRecord(BaseModel):
    dep_id: str = Field(default_factory=lambda: new_uid("rdep"))
    manifest_id: str = ""
    workspace_id: str = "default"
    target_scope: str = "default"
    repo_id: Optional[str] = None
    ecosystem: Ecosystem
    package_name: str
    version_constraint: Optional[str] = None
    resolved_version: Optional[str] = None
    dependency_state: DependencyState = DependencyState.DECLARED
    dependency_category: DependencyCategory = DependencyCategory.RUNTIME
    is_direct: bool = True
    license_spdx: Optional[str] = None
    source_repo_url: Optional[str] = None
    registry_url: Optional[str] = None
    observed_at: datetime = Field(default_factory=utc_now)


class PackageManifestRecord(BaseModel):
    manifest_id: str = Field(default_factory=lambda: new_uid("rman"))
    workspace_id: str = "default"
    target_scope: str = "default"
    repo_id: Optional[str] = None
    source_url: str
    manifest_format: str
    package_manager: str
    ecosystem: Ecosystem
    is_lockfile: bool = False
    declared_count: int = 0
    locked_count: int = 0
    repo_url_extracted: Optional[str] = None
    license_spdx: Optional[str] = None
    raw_summary: Dict[str, Any] = Field(default_factory=dict)
    dependencies: List[DependencyRecord] = Field(default_factory=list)
    parse_warnings: List[str] = Field(default_factory=list)
    observed_at: datetime = Field(default_factory=utc_now)
    collected_at: datetime = Field(default_factory=utc_now)


class BuildArtifactRecord(BaseModel):
    art_id: str = Field(default_factory=lambda: new_uid("rart"))
    workspace_id: str = "default"
    target_scope: str = "default"
    repo_id: Optional[str] = None
    artifact_category: ArtifactCategory
    build_tool: str
    source_url: str
    sourcemap_url: Optional[str] = None
    sourcemap_fetched: bool = False
    revision_sha: Optional[str] = None
    bundler_metadata: Dict[str, Any] = Field(default_factory=dict)
    confidence_score: float = 0.75
    observed_at: datetime = Field(default_factory=utc_now)


class RedactedSecretMatch(BaseModel):
    rule_id: str
    category: str
    secret_fingerprint: str
    redacted_snippet: str
    line_number: Optional[int] = None
    confidence_score: float = 0.85
    verification_status: str = "unverified"
    suppressed_false_positive: bool = False


class ExposureAssessmentRecord(BaseModel):
    exp_id: str = Field(default_factory=lambda: new_uid("rexp"))
    workspace_id: str = "default"
    target_scope: str = "default"
    repo_id: Optional[str] = None
    artifact_type: str
    source_location: str
    exposure_classification: ExposureClassification
    data_classification: DataClassification
    confidence_score: float = 0.75
    verification_status: str = "unverified"
    secret_fingerprint: Optional[str] = None
    redacted_snippet: str = ""
    recommended_action: str = ""
    assessed_at: datetime = Field(default_factory=utc_now)


class RepoCorrelationRecord(BaseModel):
    rcorr_id: str = Field(default_factory=lambda: new_uid("rcor"))
    workspace_id: str = "default"
    target_scope: str = "default"
    repo_id: str
    entity_canonical_id: str
    entity_type: str
    entity_value: str
    relationship_type: str
    evidence_kind: EvidenceKind = EvidenceKind.DERIVED
    confidence_score: float = 0.75
    source_count: int = 1
    explanation: str = ""
    created_at: datetime = Field(default_factory=utc_now)


class RepoHistoryDelta(BaseModel):
    rhist_id: str = Field(default_factory=lambda: new_uid("rhst"))
    workspace_id: str = "default"
    target_scope: str = "default"
    repo_id: str
    event_type: str
    previous_value: Optional[str] = None
    new_value: Optional[str] = None
    change_summary: str = ""
    confidence_score: float = 0.8
    recorded_at: datetime = Field(default_factory=utc_now)


class ResolvedRepoFlag(BaseModel):
    key: str
    value: Any
    source: str
    locked: bool = False


class RepoIntelConfig(BaseModel):
    profile: str = "passive_safe_baseline"
    # Boolean parameters
    enable_url_discovery: bool = True
    enable_manifest_parsing: bool = True
    enable_lockfile_parsing: bool = True
    enable_sourcemap_inspection: bool = True
    enable_build_artifact_detection: bool = True
    enable_well_known_metadata: bool = True
    enable_vcs_probe: bool = False
    enable_sourcemap_fetch: bool = False
    enable_secret_redaction_scan: bool = True
    enable_entropy_secret_check: bool = True
    enable_false_positive_filter: bool = True
    enable_provider_enrichment: bool = True
    enable_github_enrichment: bool = True
    enable_gitlab_enrichment: bool = True
    enable_bitbucket_enrichment: bool = True
    enable_codeberg_enrichment: bool = True
    enable_pypi_enrichment: bool = True
    enable_npm_enrichment: bool = True
    enable_internal_pkg_detection: bool = True
    enable_license_extraction: bool = True
    enable_commit_ref_extraction: bool = True
    enable_fork_preservation: bool = True
    enable_correlator: bool = True
    enable_history_tracking: bool = True
    enable_graph_projection: bool = True
    strict_scope_isolation: bool = True
    allow_cache_reuse: bool = True
    dry_run: bool = False
    output_json: bool = True
    output_markdown: bool = True
    output_csv: bool = True
    output_html: bool = True
    audit_operations: bool = True
    # Locked mandatory safety guards
    require_secret_redaction: bool = True
    forbid_private_repo_access: bool = True
    forbid_token_validation: bool = True
    enforce_ssrf_network_guard: bool = True
    forbid_code_execution_or_clone: bool = True
    # Non-boolean parameters
    max_repositories: int = 500
    max_manifests_per_run: int = 200
    max_manifest_bytes: int = 2097152
    max_sourcemap_bytes: int = 5242880
    max_dependency_rows: int = 5000
    request_timeout_seconds: int = 10
    rate_limit_rpm: int = 30
    cache_ttl_seconds: int = 3600
    min_confidence: float = 0.25
    retention_days: int = 90
    custom_git_hosts: str = ""
    internal_pkg_prefixes: str = "@internal/,internal-"
    resolved_flags: Dict[str, ResolvedRepoFlag] = Field(default_factory=dict)
