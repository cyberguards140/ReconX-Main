"""
ReconX Stage 41 — Technology Lifecycle, Version Intelligence & Software Support Status Models.

Defines strictly typed Pydantic V2 models spanning:
- 18-category Technology Lifecycle Taxonomy (without merging distinct products)
- Non-fabricated Version Normalization & 8 Version Identification Confidence states
- 12 normalized Lifecycle Support States & Date Confidence levels
- Version comparison outcomes, Freshness Rules, Provenance, Conflicts & Risk Context
- Strict separation between lifecycle status and vulnerability/exploitability assessment
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, computed_field


class ConfigValueSource(str, Enum):
    NOT_PROVIDED = "not_provided"
    EXPLICITLY_OFF = "explicitly_off"
    EXPLICITLY_ON = "explicitly_on"
    INHERITED_DEFAULT = "inherited_default"


class ResolvedFlag(BaseModel):
    model_config = ConfigDict(extra="ignore")

    param_id: str
    value: bool
    source: ConfigValueSource


class TechLifecycleCategory(str, Enum):
    WEB_SERVER = "web_server"
    REVERSE_PROXY = "reverse_proxy"
    FRONTEND_FRAMEWORK = "frontend_framework"
    JS_LIBRARY = "js_library"
    CSS_UI_FRAMEWORK = "css_ui_framework"
    BACKEND_FRAMEWORK = "backend_framework"
    PROGRAMMING_LANGUAGE_RUNTIME = "programming_language_runtime"
    CMS_PLATFORM = "cms_platform"
    API_FRAMEWORK_GATEWAY = "api_framework_gateway"
    AUTH_IDENTITY = "auth_identity"
    DATABASE_STORAGE = "database_storage"
    BUILD_SYSTEM_BUNDLER = "build_system_bundler"
    PACKAGE_MANAGER = "package_manager"
    CDN_EDGE = "cdn_edge"
    HOSTING_CLOUD = "hosting_cloud"
    MONITORING_ANALYTICS = "monitoring_analytics"
    SERVER_SIDE_PLATFORM = "server_side_platform"
    OTHER_FINGERPRINTABLE = "other_fingerprintable"


class VersionFormat(str, Enum):
    SEMVER = "semver"
    PARTIAL_MAJOR_MINOR = "partial_major_minor"
    MAJOR_ONLY = "major_only"
    CALVER = "calver"
    OPENSSH_P_RELEASE = "openssh_p_release"
    DISTRO_PACKAGE = "distro_package"
    VENDOR_CUSTOM = "vendor_custom"
    VERSION_RANGE = "version_range"
    UNKNOWN_UNPARSEABLE = "unknown_unparseable"


class ReleaseChannel(str, Enum):
    STABLE = "stable"
    LTS = "lts"
    BETA = "beta"
    ALPHA = "alpha"
    PREVIEW = "preview"
    NIGHTLY = "nightly"
    RC = "rc"
    MAINTENANCE = "maintenance"
    UNKNOWN = "unknown"


class VersionIdentificationConfidence(str, Enum):
    EXACT_CONFIRMED_DIRECT = "exact_confirmed_direct"
    EXACT_PROVIDER_REPORTED = "exact_provider_reported"
    INFERRED_FINGERPRINT = "inferred_fingerprint"
    VERSION_RANGE = "version_range"
    MAJOR_ONLY = "major_only"
    TECHNOLOGY_ONLY_VERSION_UNKNOWN = "technology_only_version_unknown"
    CONFLICTING_OBSERVATIONS = "conflicting_observations"
    UNVERIFIED = "unverified"


class LifecycleStatus(str, Enum):
    CURRENT = "current"
    SUPPORTED = "supported"
    MAINTENANCE_ONLY = "maintenance_only"
    SECURITY_MAINTENANCE_ONLY = "security_maintenance_only"
    DEPRECATED = "deprecated"
    END_OF_SUPPORT_ANNOUNCED = "end_of_support_announced"
    END_OF_LIFE = "end_of_life"
    UNSUPPORTED = "unsupported"
    EXTENDED_SUPPORT = "extended_support"
    LEGACY_BUT_SUPPORTED = "legacy_but_supported"
    UNKNOWN = "unknown"
    CONFLICTING_INFORMATION = "conflicting_information"


class DateConfidenceLevel(str, Enum):
    OFFICIALLY_ANNOUNCED = "officially_announced"
    PROVIDER_REPORTED = "provider_reported"
    INDEPENDENTLY_CORROBORATED = "independently_corroborated"
    ESTIMATED = "estimated"
    UNKNOWN = "unknown"


class VersionComparisonOutcome(str, Enum):
    CURRENT = "current"
    NEWER_RELEASE_AVAILABLE = "newer_release_available"
    NEWER_SUPPORTED_RELEASE_AVAILABLE = "newer_supported_release_available"
    MAINTENANCE_ONLY_BRANCH = "maintenance_only_branch"
    PAST_PUBLISHED_SUPPORT_DATE = "past_published_support_date"
    LIFECYCLE_UNAVAILABLE = "lifecycle_unavailable"
    VERSION_COMPARISON_INCONCLUSIVE = "version_comparison_inconclusive"


class ConflictKind(str, Enum):
    VERSION_CONFLICT = "version_conflict"
    LIFECYCLE_DATE_CONFLICT = "lifecycle_date_conflict"
    STATUS_DISAGREEMENT = "status_disagreement"
    VENDOR_PRODUCT_AMBIGUITY = "vendor_product_ambiguity"
    SCHEME_MISMATCH = "scheme_mismatch"
    STALE_POLICY_CONFLICT = "stale_policy_conflict"


class LifecycleChangeType(str, Enum):
    TECH_NEWLY_DETECTED = "tech_newly_detected"
    TECH_NO_LONGER_OBSERVED = "tech_no_longer_observed"
    NOT_OBSERVED_IN_LATER_SCAN = "not_observed_in_later_scan"
    TECH_CONFIRMED_REMOVED = "tech_confirmed_removed"
    VERSION_CHANGED = "version_changed"
    VERSION_CONFIDENCE_CHANGED = "version_confidence_changed"
    VENDOR_PRODUCT_CHANGED = "vendor_product_changed"
    LIFECYCLE_STATUS_CHANGED = "lifecycle_status_changed"
    SUPPORT_DATES_CHANGED = "support_dates_changed"
    NEW_RELEASE_DETECTED = "new_release_detected"
    NEW_EOL_ANNOUNCEMENT = "new_eol_announcement"
    LIFECYCLE_CORRECTED = "lifecycle_corrected"
    CONFLICT_CHANGED = "conflict_changed"
    DATASET_UPDATED = "dataset_updated"


class DataFreshnessClass(str, Enum):
    REALTIME_VOLATILE = "realtime_volatile"
    RELEASE_FEED = "release_feed"
    LIFECYCLE_POLICY = "lifecycle_policy"
    LOCAL_CURATED_CATALOGUE = "local_curated_catalogue"


class FreshnessRule(BaseModel):
    model_config = ConfigDict(extra="ignore")

    freshness_class: DataFreshnessClass
    ttl_seconds: int
    stale_grace_seconds: int
    description: str


class VendorProductRecord(BaseModel):
    """Normalized vendor & product catalogue entry keeping attribution and URLs."""

    model_config = ConfigDict(extra="ignore")

    product_id: str
    canonical_name: str
    product_name: str
    vendor_name: str
    product_family: Optional[str] = None
    category: TechLifecycleCategory = TechLifecycleCategory.OTHER_FINGERPRINTABLE
    alternative_names: List[str] = Field(default_factory=list)
    aliases: List[str] = Field(default_factory=list)
    official_website: Optional[str] = None
    official_docs_url: Optional[str] = None
    release_notes_url: Optional[str] = None
    lifecycle_policy_url: Optional[str] = None
    security_advisory_url: Optional[str] = None
    versioning_scheme: str = "semver"  # semver | major_minor | calver | openssh_p | custom
    supported_channels: List[ReleaseChannel] = Field(default_factory=lambda: [ReleaseChannel.STABLE])
    provider_identifiers: Dict[str, str] = Field(default_factory=dict)  # e.g. {"endoflife_date": "nginx", "pypi_json": "django"}
    catalogue_source: str = "local_curated_baseline"
    last_verified_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ReleaseHistoryRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    release_rec_id: str = Field(default_factory=lambda: f"trel-{uuid.uuid4().hex[:12]}")
    product_id: str
    version_str: str
    channel: ReleaseChannel = ReleaseChannel.STABLE
    release_date: Optional[str] = None  # YYYY-MM-DD
    is_maintenance: bool = False
    is_security_only: bool = False
    branch: Optional[str] = None
    deprecated_branch: bool = False
    release_notes_summary: Optional[str] = None
    source_name: str = "local_curated_baseline"
    source_url: Optional[str] = None
    confidence_level: DateConfidenceLevel = DateConfidenceLevel.OFFICIALLY_ANNOUNCED
    collected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LifecyclePolicyBranch(BaseModel):
    """Support & EOL lifecycle policy for one release cycle / branch of a product."""

    model_config = ConfigDict(extra="ignore")

    policy_id: str = Field(default_factory=lambda: f"tlp-{uuid.uuid4().hex[:12]}")
    product_id: str
    branch_cycle: str  # e.g. "3.12", "20", "2.4", "18"
    lifecycle_status: LifecycleStatus = LifecycleStatus.UNKNOWN
    initial_release_date: Optional[str] = None
    ga_date: Optional[str] = None
    standard_support_start: Optional[str] = None
    standard_support_end: Optional[str] = None
    maintenance_support_end: Optional[str] = None
    security_support_end: Optional[str] = None
    extended_support_end: Optional[str] = None
    eol_announced_date: Optional[str] = None
    eol_effective_date: Optional[str] = None
    extended_maintenance_available: bool = False
    latest_branch_release: Optional[str] = None
    latest_release_date: Optional[str] = None
    date_confidence: DateConfidenceLevel = DateConfidenceLevel.OFFICIALLY_ANNOUNCED
    date_source: str = "local_curated_baseline"
    vendor_terminology: Optional[str] = None
    freshness_class: DataFreshnessClass = DataFreshnessClass.LIFECYCLE_POLICY
    collected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None


class NormalizedVersionDetail(BaseModel):
    """Strictly non-fabricated parsed version keeping exact original string alongside components."""

    model_config = ConfigDict(extra="ignore")

    original_version: Optional[str] = None
    normalized_version: Optional[str] = None
    major: Optional[int] = None
    minor: Optional[int] = None
    patch: Optional[int] = None
    build_or_revision: Optional[str] = None
    release_channel: ReleaseChannel = ReleaseChannel.UNKNOWN
    distribution_suffix: Optional[str] = None
    range_expression: Optional[str] = None
    version_format: VersionFormat = VersionFormat.UNKNOWN_UNPARSEABLE
    parsing_result: str = "unparsed"  # parsed_exact | parsed_partial | parsed_range | parsed_calver | unparseable | missing
    parsing_confidence: float = 0.0
    version_id_confidence: VersionIdentificationConfidence = VersionIdentificationConfidence.TECHNOLOGY_ONLY_VERSION_UNKNOWN
    normalization_method: str = "none"


class VersionObservationRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    obs_id: str = Field(default_factory=lambda: f"tlobs-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    application: str
    raw_tech_name: str
    product_id: Optional[str] = None
    canonical_name: str
    category: TechLifecycleCategory = TechLifecycleCategory.OTHER_FINGERPRINTABLE
    detail: NormalizedVersionDetail = Field(default_factory=NormalizedVersionDetail)
    tech_confidence: float = 0.70
    source_stage: str = "stage38"
    source_location: Optional[str] = None
    infra_context: Optional[str] = None
    frontend_asset: Optional[str] = None
    backend_service: Optional[str] = None
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SourceProvenanceRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    prov_id: str = Field(default_factory=lambda: f"tlprv-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    eval_id: str = ""
    source_type: str  # local_catalogue | imported_dataset | stage40_provider | stage38_detection | stage39_infra | stage20_version
    source_name: str
    source_url: Optional[str] = None
    external_provider_id: Optional[str] = None
    confidence_level: str = DateConfidenceLevel.OFFICIALLY_ANNOUNCED.value
    date_confidence: Optional[str] = None
    raw_excerpt: Optional[str] = None
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LifecycleConflictRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    conflict_id: str = Field(default_factory=lambda: f"tlcf-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    eval_id: str = ""
    product_id: str
    conflict_kind: ConflictKind
    source_a: str
    detail_a: str
    source_b: str
    detail_b: str
    resolution_note: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LifecycleEvaluation(BaseModel):
    """Explainable lifecycle assessment strictly separating support status from vulnerability status."""

    model_config = ConfigDict(extra="ignore")

    eval_id: str = Field(default_factory=lambda: f"tlev-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    obs_id: str
    product_id: Optional[str] = None
    product_name: str
    vendor_name: str = "Unknown"
    category: TechLifecycleCategory = TechLifecycleCategory.OTHER_FINGERPRINTABLE
    application: str = ""
    detected_version_raw: Optional[str] = None
    normalized_version: Optional[str] = None
    policy_id: Optional[str] = None
    matched_branch: Optional[str] = None
    lifecycle_status: LifecycleStatus = LifecycleStatus.UNKNOWN
    tech_detection_confidence: float = 0.0
    version_identification_confidence: float = 0.0
    version_confidence_label: VersionIdentificationConfidence = VersionIdentificationConfidence.TECHNOLOGY_ONLY_VERSION_UNKNOWN
    lifecycle_data_confidence: float = 0.0
    date_confidence: DateConfidenceLevel = DateConfidenceLevel.UNKNOWN
    freshness_state: str = "fresh"  # fresh | stale | expired_refreshed | unavailable
    comparison_result: VersionComparisonOutcome = VersionComparisonOutcome.LIFECYCLE_UNAVAILABLE
    latest_known_release: Optional[str] = None
    latest_supported_release: Optional[str] = None
    latest_security_release: Optional[str] = None
    initial_release_date: Optional[str] = None
    standard_support_end: Optional[str] = None
    maintenance_support_end: Optional[str] = None
    security_support_end: Optional[str] = None
    extended_support_end: Optional[str] = None
    eol_announced_date: Optional[str] = None
    eol_date: Optional[str] = None
    advisory_present: bool = False
    advisory_refs: List[str] = Field(default_factory=list)
    vulnerability_status: str = "not_assessed_by_lifecycle_stage"
    lifecycle_risk_context: str = ""
    explanation: str = ""
    unknown_fields: List[str] = Field(default_factory=list)
    has_conflict: bool = False
    provenance_count: int = 0
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LifecycleSnapshot(BaseModel):
    model_config = ConfigDict(extra="ignore")

    snapshot_id: str = Field(default_factory=lambda: f"tlsnap-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    target: str
    canonical_key: str
    schema_version: str = "4.1.0"
    content_sha256: str
    total_evaluated: int = 0
    digest: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LifecycleChangeRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    change_id: str = Field(default_factory=lambda: f"tlchg-{uuid.uuid4().hex[:12]}")
    baseline_snapshot_id: str
    current_snapshot_id: str
    target: str
    subject_identity: str
    change_type: LifecycleChangeType
    field_changed: str
    before_summary: Optional[str] = None
    after_summary: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LifecycleDiffReport(BaseModel):
    model_config = ConfigDict(extra="ignore")

    baseline_snapshot_id: str
    current_snapshot_id: str
    target: str
    total_changes: int = 0
    newly_detected_count: int = 0
    not_observed_count: int = 0
    version_changed_count: int = 0
    status_changed_count: int = 0
    new_eol_announced_count: int = 0
    changes: List[LifecycleChangeRecord] = Field(default_factory=list)


class RefreshHistoryRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    refresh_id: str = Field(default_factory=lambda: f"tlref-{uuid.uuid4().hex[:12]}")
    source_id: str
    scope: str = "all"
    status: str = "completed"
    items_updated: int = 0
    freshness_ttl_seconds: int = 86400
    cache_hit: bool = False
    error_message: Optional[str] = None
    refreshed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    next_refresh_due_at: Optional[datetime] = None


class TechLifecycleConfig(BaseModel):
    """Complete resolved Stage 41 configuration across all parameter groups."""

    model_config = ConfigDict(extra="ignore")

    profile: str = "passive_local_only"
    # Master & Ingestion toggles
    enable_tech_lifecycle: Optional[bool] = None
    ingest_stage38_detections: Optional[bool] = None
    ingest_stage39_infrastructure: Optional[bool] = None
    ingest_stage37_app_comm: Optional[bool] = None
    ingest_stage20_versions: Optional[bool] = None
    # Category toggles
    include_web_servers: Optional[bool] = None
    include_frameworks_runtimes: Optional[bool] = None
    include_cms_databases: Optional[bool] = None
    include_edge_cloud: Optional[bool] = None
    include_other_technologies: Optional[bool] = None
    # Normalization & Evaluation toggles
    enable_version_normalization: Optional[bool] = None
    strict_non_fabrication: Optional[bool] = None
    enable_release_history_matching: Optional[bool] = None
    enable_eol_evaluation: Optional[bool] = None
    enable_version_comparison: Optional[bool] = None
    preserve_unknowns: Optional[bool] = None
    preserve_conflicts: Optional[bool] = None
    enable_historical_comparison: Optional[bool] = None
    enable_graph_integration: Optional[bool] = None
    # External Stage 40 & Freshness toggles
    enable_external_lifecycle_lookup: Optional[bool] = None
    confirm_external_tech_disclosure: Optional[bool] = None
    reuse_stage40_provider_vault: Optional[bool] = None
    allow_stale_lifecycle_data: Optional[bool] = None
    force_refresh: Optional[bool] = None
    respect_source_freshness_ttl: Optional[bool] = None
    enable_cancellation: Optional[bool] = None
    # Mandatory Privacy & Anti-Vulnerability-Hallucination Guards
    never_infer_vulnerability_from_lifecycle: Optional[bool] = None
    never_fabricate_version_parts: Optional[bool] = None
    never_infer_eol_from_missing_releases: Optional[bool] = None
    redact_credentials_and_secrets: Optional[bool] = None
    validate_source_urls_ssrf: Optional[bool] = None
    # Output toggles
    output_json: Optional[bool] = None
    output_markdown: Optional[bool] = None
    output_html: Optional[bool] = None
    include_provenance: Optional[bool] = None
    include_conflicts: Optional[bool] = None
    include_unknowns: Optional[bool] = None
    include_timeline: Optional[bool] = None
    # Non-boolean settings
    as_of_date: Optional[str] = None
    selected_categories: Optional[str] = None
    selected_external_sources: Optional[str] = None
    min_confidence_threshold: float = 0.0
    upcoming_eol_window_days: int = 180
    freshness_policy_ttl_seconds: int = 86400
    freshness_release_ttl_seconds: int = 21600
    freshness_local_ttl_seconds: int = 604800
    max_technologies: int = 500
    request_timeout_seconds: float = 10.0
    max_concurrency: int = 4
    refresh_mode: str = "cache_first"  # cache_first | force_refresh | local_only
    eol_uncertainty_policy: str = "conservative_unknown"

    resolved_flags: Dict[str, ResolvedFlag] = Field(default_factory=dict)


class TechLifecycleSession(BaseModel):
    model_config = ConfigDict(extra="ignore")

    session_id: str = Field(default_factory=lambda: f"tl-{uuid.uuid4().hex[:12]}")
    target: str
    profile: str = "passive_local_only"
    status: str = "completed"
    cancelled: bool = False
    dry_run: bool = False
    as_of_date: Optional[str] = None
    config: TechLifecycleConfig = Field(default_factory=TechLifecycleConfig)
    observations: List[VersionObservationRecord] = Field(default_factory=list)
    evaluations: List[LifecycleEvaluation] = Field(default_factory=list)
    provenance: List[SourceProvenanceRecord] = Field(default_factory=list)
    conflicts: List[LifecycleConflictRecord] = Field(default_factory=list)
    snapshots: List[LifecycleSnapshot] = Field(default_factory=list)
    refreshed_sources: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    graph_metrics: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None

    @computed_field
    @property
    def summary_counts(self) -> Dict[str, Any]:
        evals = self.evaluations
        return {
            "technologies_detected": len(self.observations),
            "versions_identified": sum(
                1
                for o in self.observations
                if o.detail.version_id_confidence
                not in (
                    VersionIdentificationConfidence.TECHNOLOGY_ONLY_VERSION_UNKNOWN,
                    VersionIdentificationConfidence.UNVERIFIED,
                )
            ),
            "versions_unknown": sum(
                1
                for o in self.observations
                if o.detail.version_id_confidence == VersionIdentificationConfidence.TECHNOLOGY_ONLY_VERSION_UNKNOWN
            ),
            "current_or_supported": sum(
                1
                for e in evals
                if e.lifecycle_status
                in (LifecycleStatus.CURRENT, LifecycleStatus.SUPPORTED, LifecycleStatus.EXTENDED_SUPPORT, LifecycleStatus.LEGACY_BUT_SUPPORTED)
            ),
            "maintenance_only": sum(
                1
                for e in evals
                if e.lifecycle_status in (LifecycleStatus.MAINTENANCE_ONLY, LifecycleStatus.SECURITY_MAINTENANCE_ONLY)
            ),
            "deprecated_or_announced": sum(
                1
                for e in evals
                if e.lifecycle_status in (LifecycleStatus.DEPRECATED, LifecycleStatus.END_OF_SUPPORT_ANNOUNCED)
            ),
            "end_of_life_or_unsupported": sum(
                1 for e in evals if e.lifecycle_status in (LifecycleStatus.END_OF_LIFE, LifecycleStatus.UNSUPPORTED)
            ),
            "unknown_lifecycle": sum(1 for e in evals if e.lifecycle_status == LifecycleStatus.UNKNOWN),
            "conflicting_count": len(self.conflicts),
            "stale_count": sum(1 for e in evals if e.freshness_state == "stale"),
            "provenance_count": len(self.provenance),
        }
