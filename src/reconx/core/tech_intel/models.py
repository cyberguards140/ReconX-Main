"""
ReconX Stage 38 — Canonical Technology Fingerprinting & Web Application Technology Models.

Defines strictly typed Pydantic V2 models spanning taxonomy categories, normalized
technology identities, structured fingerprint rules, correlated multi-stage evidence,
version extraction records, false-positive overrides, conflict tracking, snapshots,
and tri-state configuration contracts.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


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


class TechCategory(str, Enum):
    WEB_SERVER = "web_server"
    REVERSE_PROXY = "reverse_proxy"
    FRONTEND_FRAMEWORK = "frontend_framework"
    JS_LIBRARY = "js_library"
    CSS_UI_FRAMEWORK = "css_ui_framework"
    BACKEND_FRAMEWORK = "backend_framework"
    CMS_PLATFORM = "cms_platform"
    BUILD_TOOL_BUNDLER = "build_tool_bundler"
    API_TECHNOLOGY = "api_technology"
    AUTH_IDENTITY = "auth_identity"
    DATABASE_STORAGE = "database_storage"
    CDN_HOSTING_EDGE = "cdn_hosting_edge"
    ANALYTICS_MONITORING = "analytics_monitoring"
    LANGUAGE_RUNTIME = "language_runtime"
    UNKNOWN_UNCLASSIFIED = "unknown_unclassified"


class TechEvidenceSource(str, Enum):
    HTTP_HEADER = "http_header"
    HTTP_COOKIE_NAME = "http_cookie_name"
    HTTP_META_TAG = "http_meta_tag"
    HTTP_BODY_HTML = "http_body_html"
    HTTP_RESPONSE_METADATA = "http_response_metadata"
    JS_ASSET = "js_asset"
    JS_BANNER = "js_banner"
    JS_GLOBAL_IDENTIFIER = "js_global_identifier"
    JS_PACKAGE_MANIFEST = "js_package_manifest"
    CSS_ASSET = "css_asset"
    ASSET_URL_PATH = "asset_url_path"
    BUILD_MANIFEST = "build_manifest"
    SOURCE_MAP_REFERENCE = "source_map_reference"
    API_ENDPOINT_PATTERN = "api_endpoint_pattern"
    OPENAPI_SPECIFICATION = "openapi_specification"
    PARAMETER_CONVENTION = "parameter_convention"
    APP_COMMUNICATION_RELATION = "app_communication_relation"
    DNS_HOSTING_METADATA = "dns_hosting_metadata"
    TLS_CERTIFICATE_METADATA = "tls_certificate_metadata"
    NETWORK_SERVICE_BANNER = "network_service_banner"
    EXTERNAL_ADAPTER_HTTPX = "external_adapter_httpx"
    HISTORICAL_OBSERVATION = "historical_observation"
    MANUAL_INPUT = "manual_input"


class RuleMatchingMethod(str, Enum):
    HEADER_REGEX = "header_regex"
    COOKIE_NAME = "cookie_name"
    HTML_META_REGEX = "html_meta_regex"
    HTML_STRUCTURAL_REGEX = "html_structural_regex"
    JS_GLOBAL_REGEX = "js_global_regex"
    JS_MODULE_REGEX = "js_module_regex"
    JS_BANNER_REGEX = "js_banner_regex"
    ASSET_PATH_REGEX = "asset_path_regex"
    BUNDLE_CHUNK_REGEX = "bundle_chunk_regex"
    CSS_PATTERN_REGEX = "css_pattern_regex"
    RESPONSE_METADATA_MATCH = "response_metadata_match"
    TLS_CERT_MATCH = "tls_cert_match"
    DNS_HOSTING_MATCH = "dns_hosting_match"
    SPEC_METADATA_MATCH = "spec_metadata_match"
    STAGE_SIGNAL_MAP = "stage_signal_map"


class VersionPrecision(str, Enum):
    EXPLICIT_DISCLOSED = "explicit_disclosed"
    STRONGLY_INFERRED = "strongly_inferred"
    PARTIALLY_IDENTIFIED = "partially_identified"
    UNKNOWN = "unknown"
    CONFLICTING = "conflicting"


class TechDetectionState(str, Enum):
    CONFIRMED_EXPLICIT = "confirmed_explicit"
    STRONGLY_SUPPORTED = "strongly_supported"
    SUPPORTED = "supported"
    WEAK_INDICATION = "weak_indication"
    AMBIGUOUS = "ambiguous"
    CONFLICTING = "conflicting"
    HISTORICAL_ONLY = "historical_only"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    REJECTED_FALSE_POSITIVE = "rejected_false_positive"


class TechScopeLevel(str, Enum):
    INFRASTRUCTURE_GLOBAL = "infrastructure_global"
    APPLICATION = "application"
    PAGE = "page"
    ASSET = "asset"
    API_ENDPOINT = "api_endpoint"
    THIRD_PARTY_INTEGRATION = "third_party_integration"
    HOSTING_CDN = "hosting_cdn"


class ConflictKind(str, Enum):
    VERSION_CONFLICT = "version_conflict"
    CATEGORY_CONFLICT = "category_conflict"
    MUTUAL_EXCLUSION_CONFLICT = "mutual_exclusion_conflict"
    SPOOF_SUSPICION = "spoof_suspicion"


class DuplicateEvidencePolicy(str, Enum):
    DEDUP_BY_SOURCE_AND_RULE = "dedup_by_source_and_rule"
    KEEP_ALL_OCCURRENCES = "keep_all_occurrences"


class ConflictingEvidencePolicy(str, Enum):
    PRESERVE_CONFLICTING_CANDIDATES = "preserve_conflicting_candidates"
    FLAG_DOMINANT_KEEP_CONFLICTS = "flag_dominant_keep_conflicts"


class VersionMatchingPolicy(str, Enum):
    CONSERVATIVE_EXACT_FIRST = "conservative_exact_first"
    STRICT_DISCLOSED_ONLY = "strict_disclosed_only"
    INCLUDE_ASSET_HINTS_FLAGGED = "include_asset_hints_flagged"


class RuleValidationMode(str, Enum):
    STRICT_SAFE_REGEX = "strict_safe_regex"
    LENIENT_SYNTAX_CHECK = "lenient_syntax_check"


class ImportedRulePolicy(str, Enum):
    VALIDATE_SANDBOX_ONLY = "validate_sandbox_only"
    REJECT_ALL_IMPORTS = "reject_all_imports"


class FalsePositiveAction(str, Enum):
    REJECT_DETECTION = "reject_detection"
    REJECT_EVIDENCE = "reject_evidence"
    EXCLUDE_RULE = "exclude_rule"
    CORRECT_ALIAS = "correct_alias"
    CORRECT_CATEGORY = "correct_category"
    ADJUST_CONFIDENCE = "adjust_confidence"


class TechChangeType(str, Enum):
    ADDED = "added"
    NO_LONGER_OBSERVED = "no_longer_observed"
    VERSION_CHANGED = "version_changed"
    RECLASSIFIED = "reclassified"
    CONFIDENCE_CHANGED = "confidence_changed"
    RULE_UPDATED = "rule_updated"
    EVIDENCE_SOURCE_CHANGED = "evidence_source_changed"
    HISTORICAL_ONLY = "historical_only"


class TechIdentity(BaseModel):
    model_config = ConfigDict(extra="ignore")

    tech_id: str
    canonical_name: str
    vendor: str = "Independent"
    category: TechCategory = TechCategory.UNKNOWN_UNCLASSIFIED
    aliases: List[str] = Field(default_factory=list)
    description: str = ""
    website: Optional[str] = None
    is_builtin: bool = True
    is_third_party_integration: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TechRule(BaseModel):
    model_config = ConfigDict(extra="ignore")

    rule_id: str
    rule_name: str
    tech_id: str
    technology_name: str
    category: TechCategory
    vendor: str = "Independent"
    evidence_source: TechEvidenceSource
    matching_method: RuleMatchingMethod
    header_name: Optional[str] = None
    pattern: str
    version_pattern: Optional[str] = None
    confidence_weight: float = 0.75
    priority: int = 50
    rule_version: str = "1.0.0"
    enabled: bool = True
    is_builtin: bool = True
    spoofable: bool = False
    false_positive_notes: str = ""
    documentation: str = ""
    test_fixtures: List[str] = Field(default_factory=list)


class TechEvidenceRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    evidence_id: str = Field(default_factory=lambda: f"tev-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    detection_id: str = ""
    rule_id: str
    rule_version: str = "1.0.0"
    source_stage: str
    evidence_source: TechEvidenceSource
    matching_method: RuleMatchingMethod
    source_location: str
    matched_pattern: str
    raw_excerpt_redacted: Optional[str] = None
    extracted_version: Optional[str] = None
    version_precision: VersionPrecision = VersionPrecision.UNKNOWN
    confidence_contribution: float = 0.75
    is_spoofable_signal: bool = False
    is_rejected: bool = False
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TechVersionRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    version_rec_id: str = Field(default_factory=lambda: f"tver-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    detection_id: str = ""
    tech_id: str
    original_version: Optional[str] = None
    normalized_version: Optional[str] = None
    extraction_method: str
    version_precision: VersionPrecision = VersionPrecision.UNKNOWN
    confidence: float = 0.75
    source_stage: str = "stage38"
    source_location: Optional[str] = None
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TechScopeAssociation(BaseModel):
    model_config = ConfigDict(extra="ignore")

    assoc_id: str = Field(default_factory=lambda: f"tas-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    detection_id: str = ""
    scope_level: TechScopeLevel
    entity_id: str
    entity_label: str
    app_origin: Optional[str] = None
    page_url: Optional[str] = None
    asset_url: Optional[str] = None
    endpoint_path: Optional[str] = None
    confidence: float = 0.80


class TechConflictRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    conflict_id: str = Field(default_factory=lambda: f"tconf-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    detection_id: str = ""
    tech_id: str
    conflict_kind: ConflictKind
    detail_a: str
    detail_b: str
    resolution_note: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class FalsePositiveOverride(BaseModel):
    model_config = ConfigDict(extra="ignore")

    override_id: str = Field(default_factory=lambda: f"tfp-{uuid.uuid4().hex[:12]}")
    session_id: Optional[str] = None
    detection_id: Optional[str] = None
    rule_id: Optional[str] = None
    tech_id: Optional[str] = None
    override_action: FalsePositiveAction
    corrected_tech_name: Optional[str] = None
    corrected_category: Optional[TechCategory] = None
    adjusted_confidence: Optional[float] = None
    reason: str
    reviewer_note: Optional[str] = None
    created_by: str = "researcher"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TechDetectionRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    detection_id: str = Field(default_factory=lambda: f"tdet-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    tech_id: str
    canonical_name: str
    vendor: str = "Independent"
    category: TechCategory = TechCategory.UNKNOWN_UNCLASSIFIED
    application: str
    app_id: Optional[str] = None
    scope_level: TechScopeLevel = TechScopeLevel.APPLICATION
    detection_state: TechDetectionState = TechDetectionState.SUPPORTED
    confidence: float = 0.70
    confidence_explanation: str = ""
    version_summary: Optional[str] = None
    version_candidates: List[TechVersionRecord] = Field(default_factory=list)
    evidence_records: List[TechEvidenceRecord] = Field(default_factory=list)
    evidence_sources: List[str] = Field(default_factory=list)
    matching_rules: List[str] = Field(default_factory=list)
    page_associations: List[str] = Field(default_factory=list)
    asset_associations: List[str] = Field(default_factory=list)
    endpoint_associations: List[str] = Field(default_factory=list)
    scope_associations: List[TechScopeAssociation] = Field(default_factory=list)
    conflicts: List[TechConflictRecord] = Field(default_factory=list)
    has_conflict: bool = False
    is_false_positive: bool = False
    is_third_party: bool = False
    false_positive_overrides: List[FalsePositiveOverride] = Field(default_factory=list)
    rule_version: str = "3.8.0"
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TechSnapshot(BaseModel):
    model_config = ConfigDict(extra="ignore")

    snapshot_id: str = Field(default_factory=lambda: f"tsnap-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    target: str
    canonical_key: str
    rule_catalogue_version: str = "3.8.0"
    content_sha256: str
    total_technologies: int = 0
    digest: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TechChangeRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    change_id: str = Field(default_factory=lambda: f"tchg-{uuid.uuid4().hex[:12]}")
    baseline_snapshot_id: str
    current_snapshot_id: str
    target: str
    subject_identity: str
    change_type: TechChangeType
    field_changed: str
    before_summary: Optional[str] = None
    after_summary: Optional[str] = None
    rule_version_changed: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TechDiffReport(BaseModel):
    model_config = ConfigDict(extra="ignore")

    baseline_snapshot_id: str
    current_snapshot_id: str
    target: str
    baseline_rule_version: str = "3.8.0"
    current_rule_version: str = "3.8.0"
    rule_version_changed: bool = False
    total_changes: int = 0
    added_count: int = 0
    no_longer_observed_count: int = 0
    version_changed_count: int = 0
    reclassified_count: int = 0
    confidence_changed_count: int = 0
    changes: List[TechChangeRecord] = Field(default_factory=list)


class TechIntelConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    profile: str = "passive_standard"
    # Master & category detection booleans
    enable_tech_fingerprinting: Optional[bool] = None
    enable_web_server_detection: Optional[bool] = None
    enable_frontend_framework_detection: Optional[bool] = None
    enable_js_library_detection: Optional[bool] = None
    enable_css_framework_detection: Optional[bool] = None
    enable_backend_framework_detection: Optional[bool] = None
    enable_cms_detection: Optional[bool] = None
    enable_build_tool_detection: Optional[bool] = None
    enable_api_tech_detection: Optional[bool] = None
    enable_auth_tech_detection: Optional[bool] = None
    enable_database_signal_detection: Optional[bool] = None
    enable_cdn_hosting_correlation: Optional[bool] = None
    enable_analytics_integration_detection: Optional[bool] = None
    enable_language_runtime_detection: Optional[bool] = None
    # Feature toggles
    enable_version_extraction: Optional[bool] = None
    enable_evidence_correlation: Optional[bool] = None
    enable_historical_comparison: Optional[bool] = None
    enable_third_party_classification: Optional[bool] = None
    enable_page_level_detection: Optional[bool] = None
    enable_asset_level_detection: Optional[bool] = None
    enable_graph_integration: Optional[bool] = None
    enable_external_adapter_ingestion: Optional[bool] = None
    enable_unknown_retention: Optional[bool] = None
    # Matching & correlation policies
    min_confidence_threshold: float = 0.25
    header_evidence_weight: float = 0.85
    body_evidence_weight: float = 0.90
    asset_evidence_weight: float = 0.92
    duplicate_evidence_policy: DuplicateEvidencePolicy = DuplicateEvidencePolicy.DEDUP_BY_SOURCE_AND_RULE
    conflicting_evidence_policy: ConflictingEvidencePolicy = ConflictingEvidencePolicy.PRESERVE_CONFLICTING_CANDIDATES
    enable_alias_normalization: Optional[bool] = None
    version_matching_policy: VersionMatchingPolicy = VersionMatchingPolicy.CONSERVATIVE_EXACT_FIRST
    enable_false_positive_filtering: Optional[bool] = None
    # Resource bounds
    max_rules_per_run: int = 2000
    max_evidence_per_tech: int = 200
    max_assets_processed: int = 2000
    max_response_metadata_bytes: int = 512 * 1024
    max_source_excerpt_length: int = 240
    processing_timeout_seconds: float = 30.0
    max_concurrency: int = 4
    allow_cancellation: Optional[bool] = None
    # Graph bounds
    max_graph_nodes: int = 400
    max_graph_edges: int = 1000
    max_traversal_depth: int = 4
    # Catalogue & rule validation settings
    rule_catalogue_path: Optional[str] = None
    user_rule_directory: Optional[str] = None
    rule_validation_mode: RuleValidationMode = RuleValidationMode.STRICT_SAFE_REGEX
    imported_rule_policy: ImportedRulePolicy = ImportedRulePolicy.VALIDATE_SANDBOX_ONLY
    allow_user_rules: Optional[bool] = None
    # Mandatory non-overridable privacy guards
    redact_sensitive_headers: Optional[bool] = None
    redact_cookie_values: Optional[bool] = None
    redact_secrets: Optional[bool] = None
    redact_exports: Optional[bool] = None
    # Output toggles
    output_json: Optional[bool] = None
    output_markdown: Optional[bool] = None
    output_html: Optional[bool] = None
    output_csv: Optional[bool] = None
    include_evidence: Optional[bool] = None
    include_confidence: Optional[bool] = None
    include_version_candidates: Optional[bool] = None
    include_historical_changes: Optional[bool] = None
    include_false_positives: Optional[bool] = None
    include_provenance: Optional[bool] = None

    resolved_flags: Dict[str, ResolvedFlag] = Field(default_factory=dict)


class TechIntelSession(BaseModel):
    model_config = ConfigDict(extra="ignore")

    session_id: str = Field(default_factory=lambda: f"tech-{uuid.uuid4().hex[:12]}")
    target: str
    profile: str = "passive_standard"
    status: str = "completed"
    cancelled: bool = False
    rule_catalogue_version: str = "3.8.0"
    config: TechIntelConfig = Field(default_factory=TechIntelConfig)
    catalogue_entries: List[TechIdentity] = Field(default_factory=list)
    detections: List[TechDetectionRecord] = Field(default_factory=list)
    conflicts: List[TechConflictRecord] = Field(default_factory=list)
    false_positives: List[FalsePositiveOverride] = Field(default_factory=list)
    snapshots: List[TechSnapshot] = Field(default_factory=list)
    graph_metrics: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None

    @property
    def summary_counts(self) -> Dict[str, int]:
        active = [d for d in self.detections if not d.is_false_positive]
        return {
            "total_technologies": len(active),
            "total_detections_including_fp": len(self.detections),
            "total_evidence": sum(len(d.evidence_records) for d in self.detections),
            "total_versions": sum(len(d.version_candidates) for d in active),
            "conflicting_count": sum(1 for d in active if d.has_conflict),
            "false_positive_count": sum(1 for d in self.detections if d.is_false_positive),
            "third_party_count": sum(1 for d in active if d.is_third_party),
            "unknown_count": sum(1 for d in active if d.category == TechCategory.UNKNOWN_UNCLASSIFIED),
        }
