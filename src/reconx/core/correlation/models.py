"""
ReconX Stage 44 — Cross-Source Intelligence Correlation & Relationship Analysis Data Models.

Separates five first-class concepts strictly:
1. Canonical Entity (managed by Stage 43)
2. Observation (immutable evidence reported/measured by a source)
3. Relationship (evidence-backed typed connection between canonical entities)
4. Correlation Rule (documented versioned evaluator producing candidate relationships)
5. Correlation Assessment (confidence breakdown, source independence, explanation & history)
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, Field


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


CORRELATION_ENGINE_VERSION = "44.1.0"


class EpistemicClass(str, Enum):
    DIRECTLY_OBSERVED = "directly_observed"
    SOURCE_REPORTED = "source_reported"
    DERIVED = "derived"
    INFERRED = "inferred"
    PROBABLE = "probable"
    HYPOTHETICAL = "hypothetical"
    CONFLICTING = "conflicting"
    UNVERIFIED = "unverified"


class ConfidenceCategory(str, Enum):
    CONFIRMED_DIRECT = "confirmed_direct"
    STRONGLY_CORROBORATED = "strongly_corroborated"
    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"
    CONFLICTING = "conflicting"
    UNVERIFIED = "unverified"


class RelationshipState(str, Enum):
    ACTIVE = "active"
    CORROBORATED = "corroborated"
    PROVISIONAL = "provisional"
    NOT_OBSERVED_LATEST = "not_observed_latest"
    CONFIRMED_REMOVED = "confirmed_removed"
    EXPIRED = "expired"
    PROVIDER_WITHDRAWN = "provider_withdrawn"
    SOURCE_UNAVAILABLE = "source_unavailable"
    INVALIDATED = "invalidated"
    CONFLICTING = "conflicting"
    SUPERSEDED = "superseded"


class HistoricalEventType(str, Enum):
    NEWLY_DISCOVERED = "newly_discovered"
    CORROBORATED = "corroborated"
    CONFIDENCE_INCREASED = "confidence_increased"
    CONFIDENCE_DECREASED = "confidence_decreased"
    CHANGED = "changed"
    NO_LONGER_OBSERVED = "no_longer_observed"
    CONTRADICTED = "contradicted"
    SUPERSEDED = "superseded"
    RESTORED = "restored"
    EXPIRED = "expired"


class ExternalCorrelationStatus(str, Enum):
    EXACT_AGREEMENT = "exact_agreement"
    PARTIAL_AGREEMENT = "partial_agreement"
    CONTRADICTION = "contradiction"
    MISSING_LOCAL_OBSERVATION = "missing_local_observation"
    MISSING_EXTERNAL_OBSERVATION = "missing_external_observation"
    UNAVAILABLE_PROVIDER = "unavailable_provider"
    STALE_PROVIDER_DATA = "stale_provider_data"


class ConflictSeverityClass(str, Enum):
    """Non-vulnerability informational discrepancy classification."""
    HIGH_DIVERGENCE = "high_divergence"
    MEDIUM_DIVERGENCE = "medium_divergence"
    STALE_VS_FRESH = "stale_vs_fresh"
    LOW_VARIATION = "low_variation"


class ConflictResolutionState(str, Enum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    SUPERSEDED_BY_NEWER_EVIDENCE = "superseded_by_newer_evidence"
    ACCEPTED_LEGITIMATE_VARIATION = "accepted_legitimate_variation"
    UNRESOLVED = "unresolved"


class RuleCategory(str, Enum):
    EXACT_IDENTITY = "exact_identity_relationship"
    DIRECT_OBSERVATION = "direct_observation_relationship"
    DNS_DERIVED = "dns_derived_relationship"
    NETWORK_DERIVED = "network_derived_relationship"
    HTTP_DERIVED = "http_derived_relationship"
    JAVASCRIPT_DERIVED = "javascript_derived_relationship"
    API_DERIVED = "api_derived_relationship"
    TECHNOLOGY_DERIVED = "technology_derived_relationship"
    INFRASTRUCTURE_DERIVED = "infrastructure_derived_relationship"
    EXTERNAL_PROVIDER = "external_provider_correlation"
    HISTORICAL = "historical_relationship"
    CROSS_SOURCE_CORROBORATION = "cross_source_corroboration"
    CONFLICT_DETECTION = "conflict_detection"


class RelationshipDirection(str, Enum):
    DIRECTED = "DIRECTED"
    BIDIRECTIONAL = "BIDIRECTIONAL"
    UNDIRECTED = "UNDIRECTED"


class CorrelationRelationshipType(str, Enum):
    # A. Domain & DNS
    DOMAIN_HAS_SUBDOMAIN = "domain_has_subdomain"
    HOSTNAME_RESOLVES_TO_IP = "hostname_resolves_to_ip"
    HOSTNAME_ALIASES_CNAME = "hostname_aliases_cname"
    DOMAIN_USES_NAMESERVER = "domain_uses_nameserver"
    DOMAIN_USES_MAIL_EXCHANGER = "domain_uses_mail_exchanger"
    DOMAIN_PUBLISHES_DNS_RECORD = "domain_publishes_dns_record"
    HOSTNAME_SHARES_IP = "hostname_shares_ip"
    HOSTNAME_SHARES_NAMESERVER = "hostname_shares_nameserver"
    DOMAIN_ASSOCIATED_WITH_CERTIFICATE = "domain_associated_with_certificate"
    DOMAIN_REFERENCES_EXTERNAL_HOSTNAME = "domain_references_external_hostname"
    # B. Network
    IP_BELONGS_TO_ASN = "ip_belongs_to_asn"
    IP_BELONGS_TO_CIDR = "ip_belongs_to_cidr"
    IP_ASSOCIATED_WITH_HOSTING_PROVIDER = "ip_associated_with_hosting_provider"
    IP_EXPOSES_OBSERVED_SERVICE = "ip_exposes_observed_service"
    PORT_RUNS_SERVICE = "port_runs_service"
    SERVICE_USES_PROTOCOL = "service_uses_protocol"
    SERVICE_IDENTIFIED_AS_PRODUCT = "service_identified_as_product"
    SERVICE_ASSOCIATED_WITH_CERTIFICATE = "service_associated_with_certificate"
    IP_ASSOCIATED_WITH_INFRA_OBSERVATION = "ip_associated_with_infra_observation"
    # C. Web
    WEB_ORIGIN_HOSTS_APPLICATION = "web_origin_hosts_application"
    APPLICATION_CONTAINS_PAGE = "application_contains_page"
    PAGE_REFERENCES_RESOURCE = "page_references_resource"
    PAGE_LOADS_JS_ASSET = "page_loads_js_asset"
    PAGE_REFERENCES_API_ENDPOINT = "page_references_api_endpoint"
    URL_REDIRECTS_TO_URL = "url_redirects_to_url"
    HOSTNAME_SERVES_WEB_ORIGIN = "hostname_serves_web_origin"
    WEB_ORIGIN_USES_CDN = "web_origin_uses_cdn"
    WEB_ORIGIN_PROTECTED_BY_WAF = "web_origin_protected_by_waf"
    WEB_ORIGIN_ASSOCIATED_WITH_HOSTING_PROVIDER = "web_origin_associated_with_hosting_provider"
    # D. JavaScript & API
    APPLICATION_USES_FRONTEND_ASSET = "application_uses_frontend_asset"
    ASSET_REFERENCES_API_ENDPOINT = "asset_references_api_endpoint"
    ASSET_CONTAINS_API_CLIENT = "asset_contains_api_client"
    FRONTEND_CALL_SITE_REFERENCES_ENDPOINT = "frontend_call_site_references_endpoint"
    ENDPOINT_BELONGS_TO_API_GROUP = "endpoint_belongs_to_api_group"
    ENDPOINT_DOCUMENTED_BY_SCHEMA = "endpoint_documented_by_schema"
    ENDPOINT_EXPOSES_PARAMETER = "endpoint_exposes_parameter"
    ENDPOINT_COMMUNICATES_THROUGH_PROTOCOL = "endpoint_communicates_through_protocol"
    API_GROUP_ASSOCIATED_WITH_APPLICATION = "api_group_associated_with_application"
    FRONTEND_APP_COMMUNICATES_WITH_BACKEND = "frontend_app_communicates_with_backend"
    # E. Technology
    APPLICATION_USES_TECHNOLOGY = "application_uses_technology"
    TECHNOLOGY_HAS_PRODUCT_IDENTITY = "technology_has_product_identity"
    PRODUCT_BELONGS_TO_VENDOR = "product_belongs_to_vendor"
    PRODUCT_HAS_DETECTED_VERSION = "product_has_detected_version"
    VERSION_HAS_LIFECYCLE_STATUS = "version_has_lifecycle_status"
    APPLICATION_USES_FRAMEWORK = "application_uses_framework"
    WEB_ORIGIN_EXPOSES_TECHNOLOGY_EVIDENCE = "web_origin_exposes_technology_evidence"
    TECHNOLOGY_ASSOCIATED_WITH_HOSTING_INFRA = "technology_associated_with_hosting_infra"
    # F. Infrastructure
    DOMAIN_USES_CDN = "domain_uses_cdn"
    DOMAIN_USES_REVERSE_PROXY = "domain_uses_reverse_proxy"
    WEB_ORIGIN_HOSTED_BY_PROVIDER = "web_origin_hosted_by_provider"
    IP_ASSOCIATED_WITH_ASN = "ip_associated_with_asn"
    SERVICE_ASSOCIATED_WITH_INFRASTRUCTURE = "service_associated_with_infrastructure"
    HOSTNAME_SHARES_INFRASTRUCTURE = "hostname_shares_infrastructure"
    APPLICATION_DEPLOYED_ON_PLATFORM = "application_deployed_on_platform"
    ORIGIN_OBSERVATION_ASSOCIATED_WITH_EDGE = "origin_observation_associated_with_edge"
    # G. External Intelligence
    ENTITY_REPORTED_BY_PROVIDER = "entity_reported_by_provider"
    ENTITY_REFERENCED_BY_EXTERNAL_SOURCE = "entity_referenced_by_external_source"
    PROVIDER_OBS_CORROBORATES_OBS = "provider_obs_corroborates_obs"
    PROVIDER_OBS_CONFLICTS_WITH_OBS = "provider_obs_conflicts_with_obs"
    ENTITY_ASSOCIATED_WITH_EXTERNAL_RECORD = "entity_associated_with_external_record"
    # H. Tool & Evidence (isolated from target infrastructure by default)
    OBS_PRODUCED_BY_TOOL = "obs_produced_by_tool"
    OBS_RETURNED_BY_PROVIDER = "obs_returned_by_provider"
    OBS_SUPPORTED_BY_EVIDENCE_ARTIFACT = "obs_supported_by_evidence_artifact"
    TOOL_IMPLEMENTS_CAPABILITY = "tool_implements_capability"
    TOOL_USES_ADAPTER = "tool_uses_adapter"
    TOOL_HAS_HEALTH_OBSERVATION = "tool_has_health_observation"
    EVIDENCE_SUPPORTS_RELATIONSHIP = "evidence_supports_relationship"


class TaxonomySpec(BaseModel):
    relationship_type: CorrelationRelationshipType
    family: str
    direction: RelationshipDirection = RelationshipDirection.DIRECTED
    allowed_source_types: List[str] = Field(default_factory=list)
    allowed_target_types: List[str] = Field(default_factory=list)
    default_epistemic_class: EpistemicClass = EpistemicClass.DIRECTLY_OBSERVED
    required_evidence_fields: List[str] = Field(default_factory=list)
    ownership_implied: bool = False
    is_tool_ecosystem: bool = False
    stage22_mapping: Optional[str] = None
    description: str = ""
    safety_note: str = ""


class CorrelationFactInput(BaseModel):
    """Unified correlation input built from Stage 43 entities and cross-stage observations."""
    obs_id: str = Field(default_factory=lambda: _uid("cobs"))
    workspace_id: str = "default"
    target_scope: str = "default"
    source_stage: str = "manual"
    source_tool: str = "unknown"
    source_provider: Optional[str] = None
    upstream_origin: Optional[str] = None
    source_canonical_id: Optional[str] = None
    source_entity_type: str
    source_value: str
    target_canonical_id: Optional[str] = None
    target_entity_type: Optional[str] = None
    target_value: Optional[str] = None
    fact_kind: str = "observation"
    directness: EpistemicClass = EpistemicClass.DIRECTLY_OBSERVED
    reliability: float = Field(default=0.85, ge=0.0, le=1.0)
    identity_confidence: float = Field(default=0.95, ge=0.0, le=1.0)
    evidence_ref: Optional[str] = None
    evidence_sha256: Optional[str] = None
    attributes: Dict[str, Any] = Field(default_factory=dict)
    observed_at: datetime = Field(default_factory=_now)


class CorrelationRuleDefinition(BaseModel):
    rule_id: str
    name: str
    description: str
    category: RuleCategory
    source_types: List[str]
    target_types: List[str]
    relationship_type: CorrelationRelationshipType
    required_fields: List[str] = Field(default_factory=list)
    optional_fields: List[str] = Field(default_factory=list)
    matching_conditions: List[str] = Field(default_factory=list)
    exclusion_conditions: List[str] = Field(default_factory=list)
    confidence_formula: str = "weighted_evidence_independence_recency"
    evidence_requirements: List[str] = Field(default_factory=list)
    time_window_days: int = 90
    supported_sources: List[str] = Field(default_factory=list)
    rule_version: str = CORRELATION_ENGINE_VERSION
    enabled: bool = True
    execution_cost: str = "low"
    base_confidence: float = 0.85
    test_fixtures: Dict[str, Any] = Field(default_factory=dict)


class RelationshipEvidenceItem(BaseModel):
    rel_ev_id: str = Field(default_factory=lambda: _uid("crev"))
    relationship_id: str
    workspace_id: str = "default"
    obs_id: str
    source_stage: str
    source_tool: str
    source_provider: Optional[str] = None
    upstream_origin: str
    directness: EpistemicClass
    reliability: float = 0.85
    evidence_ref: Optional[str] = None
    evidence_sha256: Optional[str] = None
    summary: str = ""
    payload_redacted: Dict[str, Any] = Field(default_factory=dict)
    observed_at: datetime = Field(default_factory=_now)
    recorded_at: datetime = Field(default_factory=_now)


class CandidateRelationship(BaseModel):
    source_canonical_id: str
    source_entity_type: str
    source_value: str
    target_canonical_id: str
    target_entity_type: str
    target_value: str
    relationship_type: CorrelationRelationshipType
    direction: RelationshipDirection = RelationshipDirection.DIRECTED
    context_key: str = "default"
    epistemic_class: EpistemicClass = EpistemicClass.DIRECTLY_OBSERVED
    rule_id: str
    rule_version: str = CORRELATION_ENGINE_VERSION
    explanation: str
    ownership_implied: bool = False
    is_tool_ecosystem: bool = False
    attributes: Dict[str, Any] = Field(default_factory=dict)
    evidence: RelationshipEvidenceItem
    first_observed_at: datetime = Field(default_factory=_now)
    last_observed_at: datetime = Field(default_factory=_now)


class RelationshipRecord(BaseModel):
    relationship_id: str
    workspace_id: str = "default"
    target_scope: str = "default"
    source_canonical_id: str
    source_entity_type: str
    source_value: str
    target_canonical_id: str
    target_entity_type: str
    target_value: str
    relationship_type: CorrelationRelationshipType
    direction: RelationshipDirection = RelationshipDirection.DIRECTED
    context_key: str = "default"
    epistemic_class: EpistemicClass = EpistemicClass.DIRECTLY_OBSERVED
    confidence_score: float = 0.8
    confidence_label: ConfidenceCategory = ConfidenceCategory.HIGH
    relationship_state: RelationshipState = RelationshipState.ACTIVE
    historical_status: HistoricalEventType = HistoricalEventType.NEWLY_DISCOVERED
    independent_source_count: int = 1
    observation_count: int = 1
    evidence_count: int = 1
    has_conflicts: bool = False
    ownership_implied: bool = False
    is_tool_ecosystem: bool = False
    rule_id: str
    rule_version: str = CORRELATION_ENGINE_VERSION
    source_tools: List[str] = Field(default_factory=list)
    explanation: str = ""
    confidence_breakdown: Dict[str, Any] = Field(default_factory=dict)
    attributes: Dict[str, Any] = Field(default_factory=dict)
    contradictions: List[Dict[str, Any]] = Field(default_factory=list)
    first_observed_at: datetime = Field(default_factory=_now)
    last_observed_at: datetime = Field(default_factory=_now)
    assessed_at: datetime = Field(default_factory=_now)
    expires_at: Optional[datetime] = None


class RelationshipAssessmentRecord(BaseModel):
    assessment_id: str = Field(default_factory=lambda: _uid("cass"))
    relationship_id: str
    workspace_id: str = "default"
    rule_id: str
    rule_version: str = CORRELATION_ENGINE_VERSION
    epistemic_class: EpistemicClass
    confidence_score: float
    confidence_label: ConfidenceCategory
    independent_source_count: int
    breakdown: Dict[str, Any] = Field(default_factory=dict)
    explanation: str
    assessed_at: datetime = Field(default_factory=_now)


class ConflictEvidenceItem(BaseModel):
    ce_id: str = Field(default_factory=lambda: _uid("ccfe"))
    conflict_id: str
    obs_id: str
    source_name: str
    observed_value: str
    reliability: float = 0.8
    observed_at: datetime = Field(default_factory=_now)


class CorrelationConflictRecord(BaseModel):
    conflict_id: str = Field(default_factory=lambda: _uid("cconf"))
    workspace_id: str = "default"
    target_scope: str = "default"
    relationship_id: Optional[str] = None
    conflict_kind: str
    conflicting_field: str
    affected_entities: List[str] = Field(default_factory=list)
    observations: List[Dict[str, Any]] = Field(default_factory=list)
    sources: List[str] = Field(default_factory=list)
    timestamps: List[str] = Field(default_factory=list)
    potential_explanations: List[str] = Field(default_factory=list)
    confidence_impact: float = -0.2
    severity_class: ConflictSeverityClass = ConflictSeverityClass.MEDIUM_DIVERGENCE
    resolution_state: ConflictResolutionState = ConflictResolutionState.OPEN
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class ConflictResolutionRecord(BaseModel):
    resolution_id: str = Field(default_factory=lambda: _uid("cres"))
    conflict_id: str
    workspace_id: str = "default"
    previous_state: ConflictResolutionState
    new_state: ConflictResolutionState
    actor: str = "operator"
    rationale: str
    reversible: bool = True
    rollback_payload: Dict[str, Any] = Field(default_factory=dict)
    resolved_at: datetime = Field(default_factory=_now)


class HistoricalStateRecord(BaseModel):
    history_id: str = Field(default_factory=lambda: _uid("chis"))
    workspace_id: str = "default"
    relationship_id: str
    event_type: HistoricalEventType
    previous_state: Optional[str] = None
    new_state: str
    previous_confidence: Optional[float] = None
    new_confidence: float
    reason: str = ""
    job_id: Optional[str] = None
    recorded_at: datetime = Field(default_factory=_now)


class CorrelationCheckpointRecord(BaseModel):
    ckpt_id: str = Field(default_factory=lambda: _uid("cckp"))
    job_id: str
    rule_id: str
    batch_index: int = 0
    cursor_token: Optional[str] = None
    processed_count: int = 0
    updated_at: datetime = Field(default_factory=_now)


class CorrelationErrorRecord(BaseModel):
    err_id: str = Field(default_factory=lambda: _uid("cerr"))
    job_id: str
    rule_id: str
    stage_name: str = "correlation"
    error_type: str
    error_message: str
    recorded_at: datetime = Field(default_factory=_now)


class CorrelationJobRecord(BaseModel):
    job_id: str = Field(default_factory=lambda: _uid("cjob"))
    workspace_id: str = "default"
    profile: str = "incremental_strict"
    trigger_mode: str = "manual"
    target_scope: str = "default"
    status: str = "completed"
    dry_run: bool = False
    cancelled: bool = False
    config: Dict[str, Any] = Field(default_factory=dict)
    total_inputs: int = 0
    evaluated_rules: int = 0
    relationships_created: int = 0
    relationships_updated: int = 0
    conflicts_detected: int = 0
    errors_count: int = 0
    before_snapshot: Dict[str, Any] = Field(default_factory=dict)
    after_snapshot: Dict[str, Any] = Field(default_factory=dict)
    checkpoints: List[CorrelationCheckpointRecord] = Field(default_factory=list)
    errors: List[CorrelationErrorRecord] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=_now)
    completed_at: Optional[datetime] = None


class GraphQueryParams(BaseModel):
    workspace_id: str = "default"
    seed_canonical_id: Optional[str] = None
    max_depth: int = Field(default=2, ge=1, le=5)
    max_nodes: int = Field(default=150, ge=1, le=500)
    max_edges: int = Field(default=300, ge=1, le=1500)
    relationship_types: List[str] = Field(default_factory=list)
    epistemic_classes: List[str] = Field(default_factory=list)
    min_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    source_tool: Optional[str] = None
    target_scope: Optional[str] = None
    time_window_days: Optional[int] = Field(default=None, ge=1, le=3650)
    include_tool_ecosystem: bool = False


class ResolvedCorrelationFlag(BaseModel):
    key: str
    value: Any
    source: str
    locked: bool = False


class CorrelationConfig(BaseModel):
    workspace_id: str = "default"
    profile: str = "incremental_strict"
    target_scope: Optional[str] = None
    dry_run: bool = False
    incremental_only: bool = True
    include_dns_domain_rules: bool = True
    include_network_rules: bool = True
    include_web_http_rules: bool = True
    include_js_api_rules: bool = True
    include_tech_lifecycle_rules: bool = True
    include_infra_rules: bool = True
    include_external_provider_rules: bool = True
    include_tool_evidence_rules: bool = True
    detect_shared_infrastructure: bool = True
    enable_conflict_detection: bool = True
    flag_stale_provider_data: bool = True
    distinguish_legitimate_cdn_variation: bool = True
    enable_historical_tracking: bool = True
    enable_backfill: bool = False
    mark_unseen_as_not_observed_only: bool = True
    enable_stage22_graph_sync: bool = True
    include_tool_health_in_graph: bool = False
    deduplicate_equivalent_edges: bool = True
    preserve_distinct_edge_semantics: bool = True
    corroborate_multi_source: bool = True
    dedup_same_source_repeats: bool = True
    penalize_single_header_weak_tech: bool = True
    block_cdn_origin_inference: bool = True
    resume_from_checkpoint: bool = True
    isolate_failing_rules: bool = True
    enable_search_indexing: bool = True
    enable_application_view: bool = True
    enable_infrastructure_view: bool = True
    enable_cross_app_view: bool = True
    require_independent_corroboration: bool = False
    allow_hypothetical_relationships: bool = False
    auto_expire_stale_relationships: bool = False
    include_contradictory_evidence: bool = True
    include_confidence_breakdown: bool = True
    redact_secrets: bool = True
    output_json: bool = True
    output_markdown: bool = True
    output_html: bool = True
    output_csv: bool = True
    # Locked mandatory safety guards
    require_evidence_for_relationship: bool = True
    forbid_auto_ownership_inference: bool = True
    forbid_destructive_obs_modification: bool = True
    enforce_workspace_and_scope_limits: bool = True
    redact_secrets_in_explanations: bool = True
    # Non-boolean parameters
    enabled_rules: str = ""
    rule_groups: str = "all"
    entity_type_filter: str = ""
    relationship_type_filter: str = ""
    source_filter: str = ""
    min_confidence: float = 0.25
    high_confidence_threshold: float = 0.80
    observation_window_days: int = 90
    historical_range_days: int = 180
    stale_provider_days: int = 30
    relationship_ttl_days: int = 365
    batch_size: int = 250
    max_concurrency: int = 4
    max_graph_depth: int = 2
    max_graph_nodes: int = 150
    max_graph_edges: int = 300
    max_backfill_records: int = 2500
    max_retry_attempts: int = 2
    resolved_flags: Dict[str, ResolvedCorrelationFlag] = Field(default_factory=dict)
