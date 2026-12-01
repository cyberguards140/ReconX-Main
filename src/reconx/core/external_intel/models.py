"""
ReconX Stage 40 — Canonical External Intelligence Provider Integration & Enrichment Models.

Defines strictly typed provider taxonomy, capability descriptors, credential references
(without plaintext secrets), quota & circuit-breaker tracking, dry-run query plans,
normalized multi-provider results, provenance links, native correlations, conflicts,
privacy disclosure records, caches, and temporal snapshots.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, computed_field


class ProviderCategory(str, Enum):
    DOMAIN_SUBDOMAIN = "domain_subdomain"
    DNS_INTELLIGENCE = "dns_intelligence"
    IP_ASN = "ip_asn"
    CERTIFICATE_TRANSPARENCY = "certificate_transparency"
    INTERNET_ASSET = "internet_asset"
    URL_HISTORICAL = "url_historical"
    REPUTATION_THREAT = "reputation_threat"
    TECHNOLOGY_INFRA = "technology_infra"


class QueryType(str, Enum):
    DOMAIN_INFO = "domain_info"
    SUBDOMAIN_ENUM = "subdomain_enum"
    DNS_LIVE = "dns_live"
    DNS_HISTORY = "dns_history"
    IP_LOOKUP = "ip_lookup"
    ASN_LOOKUP = "asn_lookup"
    CT_LOGS = "ct_logs"
    HOST_ASSETS = "host_assets"
    URL_HISTORY = "url_history"
    REPUTATION = "reputation"
    URL_SCAN_SUBMIT = "url_scan_submit"
    TECH_LOOKUP = "tech_lookup"


class AuthScheme(str, Enum):
    NONE = "none"
    HEADER_KEY = "header_key"
    BEARER_TOKEN = "bearer_token"
    QUERY_PARAM = "query_param"
    BASIC_AUTH = "basic_auth"
    DUAL_KEY_HEADER = "dual_key_header"
    MULTI_FIELD = "multi_field"


class ProviderSuitability(str, Enum):
    RECOMMENDED = "recommended"
    OPTIONAL = "optional"
    EXISTING_REUSE = "existing_reuse"
    NOT_SUITABLE = "not_suitable"
    REQUIRES_CREDENTIALS = "requires_credentials"
    REQUIRES_SUBSCRIPTION = "requires_subscription"


class ProviderHealthState(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    RATE_LIMITED = "rate_limited"
    AUTHENTICATION_FAILED = "authentication_failed"
    QUOTA_EXHAUSTED = "quota_exhausted"
    UNAVAILABLE = "unavailable"
    DISABLED = "disabled"
    NOT_CONFIGURED = "not_configured"
    UNKNOWN = "unknown"


class QuotaSourceType(str, Enum):
    PROVIDER_REPORTED = "provider_reported"
    LOCALLY_ESTIMATED = "locally_estimated"
    UNKNOWN = "unknown"


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CacheRetentionPolicy(str, Enum):
    STANDARD_TTL = "standard_ttl"
    SHORT_VOLATILE = "short_volatile"
    TRANSIENT_CACHE_ONLY = "transient_cache_only"
    NO_RAW_RETENTION = "no_raw_retention"


class ConflictKind(str, Enum):
    PROVIDER_DISAGREEMENT = "provider_disagreement"
    LOCAL_VS_PROVIDER_DISAGREEMENT = "local_vs_provider_disagreement"
    TIMESTAMP_DISAGREEMENT = "timestamp_disagreement"
    OWNERSHIP_DISAGREEMENT = "ownership_disagreement"
    VERSION_DISAGREEMENT = "version_disagreement"
    CONFIDENCE_DISAGREEMENT = "confidence_disagreement"
    STALE_PROVIDER_DATA = "stale_provider_data"
    INCOMPLETE_PROVIDER_RESPONSE = "incomplete_provider_response"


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


class ExtChangeType(str, Enum):
    NEWLY_OBSERVED = "newly_observed"
    NO_LONGER_OBSERVED = "no_longer_observed"
    ATTRIBUTES_CHANGED = "attributes_changed"
    CONFLICT_EMERGED = "conflict_emerged"
    STALE_FLAGGED = "stale_flagged"
    HISTORICAL_ONLY = "historical_only"


class ProviderCapabilitySpec(BaseModel):
    model_config = ConfigDict(extra="ignore")

    query_type: QueryType
    endpoint_path: str
    http_method: str = "GET"
    supports_pagination: bool = False
    supports_batch: bool = False
    estimated_credit_cost: int = 1
    requires_disclosure_optin: bool = False
    description: str = ""


class ProviderProfile(BaseModel):
    """Registered metadata, configuration & operational posture for one external provider."""

    model_config = ConfigDict(extra="ignore")

    provider_id: str
    display_name: str
    vendor: str
    primary_category: ProviderCategory
    secondary_categories: List[ProviderCategory] = Field(default_factory=list)
    adapter_id: str
    api_version: str
    base_url: str
    allowed_hosts: List[str] = Field(default_factory=list)
    documentation_url: str
    enabled: bool = True
    is_reused_existing: bool = False
    existing_module_ref: Optional[str] = None
    auth_scheme: AuthScheme = AuthScheme.NONE
    credential_fields: List[str] = Field(default_factory=list)
    env_var_hints: List[str] = Field(default_factory=list)
    requires_credentials: bool = False
    requires_subscription: bool = False
    suitability: ProviderSuitability = ProviderSuitability.RECOMMENDED
    capabilities: List[ProviderCapabilitySpec] = Field(default_factory=list)
    supported_query_types: List[QueryType] = Field(default_factory=list)
    default_rpm_limit: Optional[int] = None
    default_daily_limit: Optional[int] = None
    default_monthly_limit: Optional[int] = None
    rate_limit_notes: str = ""
    free_tier_notes: str = ""
    retention_policy: CacheRetentionPolicy = CacheRetentionPolicy.STANDARD_TTL
    default_cache_ttl_seconds: int = 3600
    terms_notes: str = ""
    limitations: str = ""
    health_status: ProviderHealthState = ProviderHealthState.UNKNOWN
    last_success_at: Optional[datetime] = None
    last_failure_at: Optional[datetime] = None
    last_error: Optional[str] = None
    config_overrides: Dict[str, Any] = Field(default_factory=dict)
    config_version: str = "1.0.0"
    provider_version: str = "4.0.0"
    registration_provenance: str = "stage40_builtin_catalogue"


class CredentialRef(BaseModel):
    """Non-secret metadata reference to a securely stored or environment credential."""

    model_config = ConfigDict(extra="ignore")

    cred_ref_id: str = Field(default_factory=lambda: f"ecred-{uuid.uuid4().hex[:12]}")
    provider_id: str
    credential_label: str = "default"
    auth_scheme: AuthScheme = AuthScheme.HEADER_KEY
    source_kind: str = "encrypted_vault"  # encrypted_vault | environment
    masked_preview: str = "***"
    key_version: str = "aes256gcm-v1"
    env_var_name: Optional[str] = None
    is_active: bool = True
    is_valid_format: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    rotated_at: Optional[datetime] = None


class QuotaStatus(BaseModel):
    model_config = ConfigDict(extra="ignore")

    provider_id: str
    quota_source: QuotaSourceType = QuotaSourceType.LOCALLY_ESTIMATED
    requests_made_total: int = 0
    requests_made_day: int = 0
    requests_made_month: int = 0
    daily_limit: Optional[int] = None
    monthly_limit: Optional[int] = None
    rpm_limit: Optional[int] = None
    remaining_reported: Optional[int] = None
    reset_at: Optional[datetime] = None
    cooldown_until: Optional[datetime] = None
    retry_after_seconds: Optional[int] = None
    circuit_state: CircuitState = CircuitState.CLOSED
    failure_streak: int = 0
    manual_paused: bool = False
    usage_warning_pct: int = 80
    near_limit: bool = False
    exhausted: bool = False
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PrivacyDisclosureRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    disclosure_id: str = Field(default_factory=lambda: f"epriv-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    provider_id: str
    submitted_identifier: str
    identifier_kind: str
    confirmed_by_operator: bool = False
    retention_warning: str
    quota_impact_note: Optional[str] = None
    blocked: bool = False
    block_reason: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class QueryPlanItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    provider_id: str
    provider_name: str
    query_type: QueryType
    selected: bool = True
    will_hit_cache: bool = False
    expected_requests: int = 1
    requires_credentials: bool = False
    credential_available: bool = False
    estimated_quota_impact: Optional[int] = None
    skip_reason: Optional[str] = None
    disclosure_note: Optional[str] = None


class QueryPlan(BaseModel):
    model_config = ConfigDict(extra="ignore")

    plan_id: str = Field(default_factory=lambda: f"eplan-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    target: str
    query_type: QueryType
    dry_run: bool = False
    expected_calls: int = 0
    cache_hits: int = 0
    items: List[QueryPlanItem] = Field(default_factory=list)
    disclosure_warnings: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class QueryExecutionRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    exec_id: str = Field(default_factory=lambda: f"eexec-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    provider_id: str
    query_type: QueryType
    query_value: str
    status: str = "completed"  # completed | cached | failed | skipped | cancelled | rate_limited | auth_failed
    cache_hit: bool = False
    http_status: Optional[int] = None
    latency_ms: float = 0.0
    attempts: int = 1
    error_message: Optional[str] = None
    executed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExternalIntelResult(BaseModel):
    """Canonical normalized intelligence observation produced from a provider response."""

    model_config = ConfigDict(extra="ignore")

    result_id: str = Field(default_factory=lambda: f"eres-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    provider_id: str
    provider_name: str
    api_version: str
    query_type: QueryType
    query_identifier: str
    data_category: ProviderCategory
    normalized_entity: str
    original_entity_ref: Optional[str] = None
    attributes: Dict[str, Any] = Field(default_factory=dict)
    provider_confidence_raw: Optional[str] = None
    provider_confidence_semantics: Optional[str] = None
    source_url: Optional[str] = None
    cache_status: str = "miss"  # hit | miss | stale
    transformation_version: str = "4.0.0"
    limitations: Optional[str] = None
    is_partial: bool = False
    error_status: Optional[str] = None
    observed_at: Optional[datetime] = None
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None


class ExternalEvidenceRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    evidence_id: str = Field(default_factory=lambda: f"eev-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    result_id: str = ""
    provider_id: str
    source_category: ProviderCategory
    query_summary: str
    raw_reference: Optional[str] = None
    raw_retained_excerpt: Optional[str] = None
    retention_policy: CacheRetentionPolicy = CacheRetentionPolicy.STANDARD_TTL
    authorization_context: str = "authorized_scope_explicit"
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExternalCorrelationRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    corr_id: str = Field(default_factory=lambda: f"ecorr-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    target: str
    correlation_domain: str  # domain | dns | ip_asn | certificate | url | technology | infrastructure | reputation
    entity_value: str
    native_stage: Optional[str] = None
    native_summary: Optional[str] = None
    external_provider_id: str
    result_id: str
    agreement_state: str = "enriched_new"  # corroborated | enriched_new | conflict
    notes: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExternalConflictRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    conflict_id: str = Field(default_factory=lambda: f"econf-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    entity_key: str
    conflict_kind: ConflictKind
    source_a: str
    detail_a: str
    source_b: str
    detail_b: str
    resolution_note: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CacheEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")

    cache_key: str
    provider_id: str
    query_type: QueryType
    normalized_query: str
    data_category: ProviderCategory
    payload: Dict[str, Any] = Field(default_factory=dict)
    retention_class: CacheRetentionPolicy = CacheRetentionPolicy.STANDARD_TTL
    hit_count: int = 0
    is_stale: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime
    purge_after: Optional[datetime] = None


class ExternalSnapshot(BaseModel):
    model_config = ConfigDict(extra="ignore")

    snapshot_id: str = Field(default_factory=lambda: f"esnap-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    target: str
    canonical_key: str
    schema_version: str = "4.0.0"
    content_sha256: str
    total_results: int = 0
    digest: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExternalChangeRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    change_id: str = Field(default_factory=lambda: f"echg-{uuid.uuid4().hex[:12]}")
    baseline_snapshot_id: str
    current_snapshot_id: str
    target: str
    subject_identity: str
    change_type: ExtChangeType
    field_changed: str
    before_summary: Optional[str] = None
    after_summary: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExternalDiffReport(BaseModel):
    model_config = ConfigDict(extra="ignore")

    baseline_snapshot_id: str
    current_snapshot_id: str
    target: str
    total_changes: int = 0
    newly_observed_count: int = 0
    no_longer_observed_count: int = 0
    attributes_changed_count: int = 0
    conflict_emerged_count: int = 0
    changes: List[ExternalChangeRecord] = Field(default_factory=list)


class ExternalIntelConfig(BaseModel):
    """Complete resolved Stage 40 configuration spanning all Section 20 settings."""

    model_config = ConfigDict(extra="ignore")

    profile: str = "passive_keyless_public"
    # Master & Category toggles
    enable_external_intelligence: Optional[bool] = None
    enable_domain_providers: Optional[bool] = None
    enable_dns_providers: Optional[bool] = None
    enable_ip_asn_providers: Optional[bool] = None
    enable_ct_providers: Optional[bool] = None
    enable_asset_providers: Optional[bool] = None
    enable_url_history_providers: Optional[bool] = None
    enable_reputation_providers: Optional[bool] = None
    enable_tech_infra_providers: Optional[bool] = None
    # Query & correlation features
    enable_query_deduplication: Optional[bool] = None
    enable_query_batching: Optional[bool] = None
    enable_pagination: Optional[bool] = None
    dry_run: Optional[bool] = None
    enable_response_normalization: Optional[bool] = None
    enable_correlation: Optional[bool] = None
    enable_conflict_detection: Optional[bool] = None
    enable_historical_comparison: Optional[bool] = None
    enable_graph_integration: Optional[bool] = None
    reuse_existing_adapters: Optional[bool] = None
    # Privacy & Scope boundaries (strictly conservative defaults)
    enable_external_disclosure: Optional[bool] = None
    enable_public_submissions: Optional[bool] = None
    public_submission_confirmed: Optional[bool] = None
    enable_reputation_queries: Optional[bool] = None
    exclude_sensitive_domains: Optional[bool] = None
    exclude_private_assets: Optional[bool] = None
    exclude_internal_ips: Optional[bool] = None
    exclude_authenticated_urls: Optional[bool] = None
    block_credential_leakage: Optional[bool] = None
    redact_exports: Optional[bool] = None
    redact_logs_and_errors: Optional[bool] = None
    validate_provider_endpoints_ssrf: Optional[bool] = None
    no_cost_retries_only: Optional[bool] = None
    # Cache & Retention
    enable_cache: Optional[bool] = None
    force_refresh: Optional[bool] = None
    retain_stale_on_failure: Optional[bool] = None
    store_raw_response_where_permitted: Optional[bool] = None
    retain_normalized_evidence: Optional[bool] = None
    respect_provider_retention_limits: Optional[bool] = None
    # Reliability & Execution toggles
    enable_retries: Optional[bool] = None
    enable_circuit_breaker: Optional[bool] = None
    respect_provider_rate_limits: Optional[bool] = None
    allow_cancellation: Optional[bool] = None
    # Output toggles
    output_json: Optional[bool] = None
    output_markdown: Optional[bool] = None
    output_html: Optional[bool] = None
    output_csv: Optional[bool] = None
    include_provider_metadata: Optional[bool] = None
    include_provenance: Optional[bool] = None
    include_confidence: Optional[bool] = None
    include_quota_usage: Optional[bool] = None
    include_errors: Optional[bool] = None
    include_cache_status: Optional[bool] = None
    include_conflicts: Optional[bool] = None
    # Non-boolean settings
    selected_providers: Optional[str] = None
    selected_categories: Optional[str] = None
    query_type: str = QueryType.DOMAIN_INFO.value
    api_version_override: Optional[str] = None
    region_override: Optional[str] = None
    max_results_per_provider: int = 100
    page_size: int = 50
    max_pages: int = 3
    request_timeout_seconds: float = 10.0
    max_retries: int = 2
    backoff_base_seconds: float = 0.5
    max_concurrency: int = 4
    provider_request_budget: int = 25
    per_run_request_budget: int = 50
    per_query_budget: int = 15
    cache_duration_seconds: int = 3600
    quota_warning_threshold_pct: int = 80
    cooldown_seconds: int = 60
    max_response_bytes: int = 2_097_152
    sensitive_domain_patterns: Optional[str] = None
    stale_result_policy: str = "flag_and_retain"  # flag_and_retain | skip_stale | purge_stale

    resolved_flags: Dict[str, ResolvedFlag] = Field(default_factory=dict)


class ExternalIntelSession(BaseModel):
    model_config = ConfigDict(extra="ignore")

    session_id: str = Field(default_factory=lambda: f"ext-{uuid.uuid4().hex[:12]}")
    target: str
    profile: str = "passive_keyless_public"
    status: str = "completed"
    cancelled: bool = False
    dry_run: bool = False
    config: ExternalIntelConfig = Field(default_factory=ExternalIntelConfig)
    plan: Optional[QueryPlan] = None
    executions: List[QueryExecutionRecord] = Field(default_factory=list)
    results: List[ExternalIntelResult] = Field(default_factory=list)
    evidence: List[ExternalEvidenceRecord] = Field(default_factory=list)
    correlations: List[ExternalCorrelationRecord] = Field(default_factory=list)
    conflicts: List[ExternalConflictRecord] = Field(default_factory=list)
    disclosures: List[PrivacyDisclosureRecord] = Field(default_factory=list)
    snapshots: List[ExternalSnapshot] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None

    @computed_field
    @property
    def summary_counts(self) -> Dict[str, int]:
        return {
            "total_results": len(self.results),
            "executions_count": len(self.executions),
            "providers_queried": len({e.provider_id for e in self.executions if e.status in ("completed", "cached")}),
            "cache_hits": sum(1 for e in self.executions if e.cache_hit),
            "failures_count": sum(1 for e in self.executions if e.status in ("failed", "rate_limited", "auth_failed")),
            "evidence_count": len(self.evidence),
            "correlations_count": len(self.correlations),
            "conflicts_count": len(self.conflicts),
            "disclosures_count": len(self.disclosures),
        }
