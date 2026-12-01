"""
ReconX Stage 45 — Historical Asset Comparison, Change Detection & Evolution Data Models.

Separates six core concepts strictly:
1. Canonical Entity (Stage 43 identity)
2. Observation (immutable evidence at an observation time)
3. Collection Snapshot (collection context, completeness & provenance)
4. Historical State (reconstructed point-in-time state)
5. Change Event (evidence-backed diff across states/snapshots)
6. Comparison Assessment (confidence, completeness warnings & reversible explanation)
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


EVOLUTION_ENGINE_VERSION = "45.1.0"


class SnapshotCompleteness(str, Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    FAILED = "failed"
    INTERRUPTED = "interrupted"
    CANCELLED = "cancelled"
    INCOMPLETE_SOURCE_FAILURE = "incomplete_source_failure"
    NOT_COMPARABLE = "not_comparable"


class PresenceState(str, Enum):
    PRESENT = "present"
    NEWLY_OBSERVED = "newly_observed"
    PREVIOUSLY_OBSERVED = "previously_observed"
    NOT_OBSERVED_LATEST = "not_observed_latest"
    POTENTIALLY_ABSENT = "potentially_absent"
    CONFIRMED_ABSENT = "confirmed_absent"
    COLLECTION_INCOMPLETE = "collection_incomplete"
    SOURCE_UNAVAILABLE = "source_unavailable"
    SCOPE_CHANGED = "scope_changed"
    REAPPEARED = "reappeared"
    UNKNOWN = "unknown"


class PriorityClass(str, Enum):
    """Operational intelligence triage prioritization (not vulnerability severity)."""
    INFORMATIONAL = "informational"
    LOW_ATTENTION = "low_attention"
    MODERATE_ATTENTION = "moderate_attention"
    HIGH_ATTENTION = "high_attention"
    CRITICAL_OPERATIONAL_CHANGE = "critical_operational_change"


class ChangeFamily(str, Enum):
    ASSET_LIFECYCLE = "asset_lifecycle"
    DOMAIN_DNS = "domain_dns"
    NETWORK = "network"
    WEB = "web"
    JAVASCRIPT_API = "javascript_api"
    TECHNOLOGY = "technology"
    INFRASTRUCTURE = "infrastructure"
    RELATIONSHIP = "relationship"


class ChangeType(str, Enum):
    # A. Asset Lifecycle
    NEW_ASSET = "new_asset"
    PREVIOUSLY_KNOWN_ASSET = "previously_known_asset"
    NO_LONGER_OBSERVED = "no_longer_observed"
    POTENTIALLY_ABSENT_ASSET = "potentially_absent_asset"
    CONFIRMED_ABSENT_ASSET = "confirmed_absent_asset"
    REAPPEARED_ASSET = "reappeared_asset"
    IDENTITY_CHANGED = "identity_changed"
    ASSET_ASSOCIATION_CHANGED = "asset_association_changed"
    ASSET_MERGED_STAGE43 = "asset_merged_stage43"
    ASSET_SPLIT_STAGE43 = "asset_split_stage43"
    ASSET_STATUS_UNCERTAIN = "asset_status_uncertain"
    COLLECTION_INCOMPLETE_UNCERTAIN = "collection_incomplete_uncertain"
    SOURCE_UNAVAILABLE_UNCERTAIN = "source_unavailable_uncertain"
    # B. Domain & DNS
    NEW_HOSTNAME = "new_hostname"
    MISSING_HOSTNAME_OBS = "missing_hostname_observation"
    CHANGED_A_RECORD = "changed_a_record"
    CHANGED_AAAA_RECORD = "changed_aaaa_record"
    CHANGED_CNAME = "changed_cname"
    CHANGED_MX = "changed_mx"
    CHANGED_NS = "changed_ns"
    CHANGED_TXT = "changed_txt"
    CHANGED_CAA = "changed_caa"
    CHANGED_TTL = "changed_ttl"
    CHANGED_DNS_PROVIDER = "changed_dns_provider"
    CHANGED_RESOLUTION_BEHAVIOR = "changed_resolution_behavior"
    DNS_RECORD_RESTORED = "dns_record_restored"
    # C. Network
    NEW_IP_ASSOCIATION = "new_ip_association"
    CHANGED_IP_ASSOCIATION = "changed_ip_association"
    NEW_PORT_OBSERVATION = "new_port_observation"
    PORT_NO_LONGER_OBSERVED = "port_no_longer_observed"
    NEW_SERVICE_IDENTIFICATION = "new_service_identification"
    CHANGED_SERVICE_BANNER = "changed_service_banner"
    CHANGED_SERVICE_VERSION = "changed_service_version"
    CHANGED_PROTOCOL_METADATA = "changed_protocol_metadata"
    CHANGED_ASN_ASSOCIATION = "changed_asn_association"
    CHANGED_CIDR_ASSOCIATION = "changed_cidr_association"
    CHANGED_CERT_ASSOCIATION = "changed_cert_association"
    NETWORK_SERVICE_REAPPEARED = "network_service_reappeared"
    # D. Web
    NEW_ORIGIN = "new_origin"
    NEW_URL = "new_url"
    URL_NO_LONGER_OBSERVED = "url_no_longer_observed"
    NEW_PAGE = "new_page"
    CHANGED_PAGE_METADATA = "changed_page_metadata"
    CHANGED_HTTP_STATUS = "changed_http_status"
    CHANGED_RESPONSE_HEADERS = "changed_response_headers"
    CHANGED_REDIRECT_BEHAVIOR = "changed_redirect_behavior"
    NEW_STATIC_ASSET = "new_static_asset"
    REMOVED_ASSET_OBSERVATION = "removed_asset_observation"
    CHANGED_CONTENT_HASH = "changed_content_hash"
    CHANGED_CONTENT_TYPE = "changed_content_type"
    CHANGED_VHOST = "changed_vhost"
    CHANGED_WEB_APP_STRUCTURE = "changed_web_app_structure"
    # E. JavaScript & API
    NEW_JS_ASSET = "new_js_asset"
    MODIFIED_JS_CONTENT = "modified_js_content"
    CHANGED_ASSET_HASH = "changed_asset_hash"
    NEW_SOURCE_MAP_REF = "new_source_map_ref"
    REMOVED_SOURCE_MAP_REF = "removed_source_map_ref"
    NEW_ENDPOINT_REF = "new_endpoint_ref"
    ENDPOINT_REF_NO_LONGER_OBSERVED = "endpoint_ref_no_longer_observed"
    NEW_API_ENDPOINT = "new_api_endpoint"
    CHANGED_HTTP_METHOD_EVIDENCE = "changed_http_method_evidence"
    CHANGED_PARAMETER_NAMES = "changed_parameter_names"
    CHANGED_API_SCHEMA = "changed_api_schema"
    CHANGED_API_VERSION = "changed_api_version"
    CHANGED_FRONTEND_BACKEND_ASSOC = "changed_frontend_backend_assoc"
    CHANGED_WS_OR_GRAPHQL_REF = "changed_ws_or_graphql_ref"
    NEW_FRONTEND_CALL_SITE = "new_frontend_call_site"
    # F. Technology
    NEW_TECH_DETECTION = "new_tech_detection"
    TECH_NO_LONGER_DETECTED = "tech_no_longer_detected"
    PRODUCT_IDENTITY_CHANGED = "product_identity_changed"
    TECH_VERSION_CHANGED = "tech_version_changed"
    TECH_VERSION_CONFIDENCE_CHANGED = "tech_version_confidence_changed"
    VENDOR_ATTRIBUTION_CHANGED = "vendor_attribution_changed"
    LIFECYCLE_STATUS_CHANGED = "lifecycle_status_changed"
    TECH_DETECTION_CONTRADICTED = "tech_detection_contradicted"
    TECH_RESTORED = "tech_restored"
    # G. Infrastructure
    CDN_PROVIDER_CHANGED = "cdn_provider_changed"
    WAF_DETECTION_CHANGED = "waf_detection_changed"
    HOSTING_PROVIDER_CHANGED = "hosting_provider_changed"
    REVERSE_PROXY_CHANGED = "reverse_proxy_changed"
    IP_ASN_ASSOC_CHANGED = "ip_asn_assoc_changed"
    CERTIFICATE_CHANGED = "certificate_changed"
    TLS_CONFIG_CHANGED = "tls_config_changed"
    EDGE_INFRA_CHANGED = "edge_infra_changed"
    HOSTING_PLATFORM_ASSOC_CHANGED = "hosting_platform_assoc_changed"
    # H. Relationship
    NEW_RELATIONSHIP = "new_relationship"
    RELATIONSHIP_CORROBORATED = "relationship_corroborated"
    RELATIONSHIP_CONFIDENCE_INCREASED = "relationship_confidence_increased"
    RELATIONSHIP_CONFIDENCE_DECREASED = "relationship_confidence_decreased"
    RELATIONSHIP_TYPE_CHANGED = "relationship_type_changed"
    RELATIONSHIP_NO_LONGER_OBSERVED = "relationship_no_longer_observed"
    RELATIONSHIP_CONTRADICTED = "relationship_contradicted"
    RELATIONSHIP_RESTORED = "relationship_restored"
    RELATIONSHIP_SUPERSEDED = "relationship_superseded"
    RELATIONSHIP_EVIDENCE_CHANGED = "relationship_evidence_changed"


class SnapshotSourceStatus(BaseModel):
    ss_id: str = Field(default_factory=lambda: _uid("hsrc"))
    snapshot_id: str = ""
    source_name: str
    source_kind: str = "tool"  # tool | provider | stage
    source_version: Optional[str] = None
    status: str = "completed"  # completed | unavailable | rate_limited | timed_out | failed | disabled | empty
    records_count: int = 0
    error_message: Optional[str] = None
    recorded_at: datetime = Field(default_factory=_now)


class SnapshotEntityEntry(BaseModel):
    se_id: str = Field(default_factory=lambda: _uid("hse"))
    snapshot_id: str = ""
    workspace_id: str = "default"
    canonical_id: str
    entity_type: str
    canonical_value: str
    presence_state: PresenceState = PresenceState.PRESENT
    attributes: Dict[str, Any] = Field(default_factory=dict)
    content_hash: Optional[str] = None
    content_algorithm: Optional[str] = None
    content_metadata: Dict[str, Any] = Field(default_factory=dict)
    source_tools: List[str] = Field(default_factory=list)
    confidence: float = 0.85
    observed_at: datetime = Field(default_factory=_now)
    collected_at: datetime = Field(default_factory=_now)
    obs_ref_ids: List[str] = Field(default_factory=list)


class SnapshotRelationshipEntry(BaseModel):
    sr_id: str = Field(default_factory=lambda: _uid("hsr"))
    snapshot_id: str = ""
    workspace_id: str = "default"
    relationship_id: str
    source_canonical_id: str
    source_value: str
    target_canonical_id: str
    target_value: str
    relationship_type: str
    epistemic_class: str = "directly_observed"
    confidence_score: float = 0.85
    independent_source_count: int = 1
    state: str = "active"
    evidence_refs: List[str] = Field(default_factory=list)


class SnapshotRecord(BaseModel):
    snapshot_id: str = Field(default_factory=lambda: _uid("snap"))
    workspace_id: str = "default"
    target_scope: str = "default"
    collection_id: Optional[str] = None
    execution_id: Optional[str] = None
    collection_started_at: datetime = Field(default_factory=_now)
    collection_ended_at: datetime = Field(default_factory=_now)
    created_at: datetime = Field(default_factory=_now)
    source_tools: List[str] = Field(default_factory=list)
    external_providers: List[str] = Field(default_factory=list)
    enabled_stages: List[str] = Field(default_factory=list)
    enabled_capabilities: List[str] = Field(default_factory=list)
    collection_status: str = "completed"
    scope_definition_ref: str = "default"
    completeness_state: SnapshotCompleteness = SnapshotCompleteness.COMPLETE
    is_reconstructed: bool = False
    errors: List[str] = Field(default_factory=list)
    missing_sources: List[str] = Field(default_factory=list)
    unavailable_tools: List[str] = Field(default_factory=list)
    rate_limited_providers: List[str] = Field(default_factory=list)
    disabled_stages: List[str] = Field(default_factory=list)
    timed_out_sources: List[str] = Field(default_factory=list)
    observation_count: int = 0
    entity_count: int = 0
    relationship_count: int = 0
    schema_version: str = EVOLUTION_ENGINE_VERSION
    provenance: Dict[str, Any] = Field(default_factory=dict)
    content_digest: Optional[str] = None


class AttributeDeltaRecord(BaseModel):
    delta_id: str = Field(default_factory=lambda: _uid("hdel"))
    change_id: str = ""
    comparison_id: str = ""
    canonical_id: str
    attribute_name: str
    comparison_mode: str = "semantic"
    before_value: Any = None
    after_value: Any = None
    meaningful_difference: bool = True
    source_precedence_note: str = ""


class ChangeEventRecord(BaseModel):
    change_id: str = Field(default_factory=lambda: _uid("chg"))
    comparison_id: Optional[str] = None
    workspace_id: str = "default"
    target_scope: str = "default"
    canonical_id: str
    entity_type: str
    entity_value: str
    change_family: ChangeFamily
    change_type: ChangeType
    presence_transition: Optional[str] = None
    priority_class: PriorityClass = PriorityClass.INFORMATIONAL
    priority_reason: str = ""
    before_value: Optional[str] = None
    after_value: Optional[str] = None
    changed_attribute: Optional[str] = None
    semantic_diff: Dict[str, Any] = Field(default_factory=dict)
    confidence_score: float = 0.85
    confidence_label: str = "high"
    assessment_explanation: str = ""
    evidence_refs: List[str] = Field(default_factory=list)
    source_tools: List[str] = Field(default_factory=list)
    baseline_obs_at: Optional[datetime] = None
    current_obs_at: Optional[datetime] = None
    baseline_collected_at: Optional[datetime] = None
    current_collected_at: Optional[datetime] = None
    change_interval_start: Optional[datetime] = None
    change_interval_end: Optional[datetime] = None
    assessment_reversible: bool = True
    assessment_status: str = "active"
    detected_at: datetime = Field(default_factory=_now)


class HistoricalGraphDelta(BaseModel):
    gdelta_id: str = Field(default_factory=lambda: _uid("hgd"))
    comparison_id: str
    workspace_id: str = "default"
    baseline_snapshot_id: str
    current_snapshot_id: str
    added_nodes: List[Dict[str, Any]] = Field(default_factory=list)
    no_longer_observed_nodes: List[Dict[str, Any]] = Field(default_factory=list)
    reappeared_nodes: List[Dict[str, Any]] = Field(default_factory=list)
    added_edges: List[Dict[str, Any]] = Field(default_factory=list)
    changed_edges: List[Dict[str, Any]] = Field(default_factory=list)
    no_longer_observed_edges: List[Dict[str, Any]] = Field(default_factory=list)
    restored_edges: List[Dict[str, Any]] = Field(default_factory=list)
    confidence_deltas: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_now)


class ComparisonResultRecord(BaseModel):
    comparison_id: str = Field(default_factory=lambda: _uid("hcmp"))
    workspace_id: str = "default"
    target_scope: str = "default"
    scope_definition_ref: str = "default"
    baseline_snapshot_id: str
    current_snapshot_id: str
    rule_version: str = EVOLUTION_ENGINE_VERSION
    compatibility_status: str = "compatible"
    completeness_warning: Optional[str] = None
    missing_sources: List[str] = Field(default_factory=list)
    total_changes: int = 0
    new_assets_count: int = 0
    previously_known_count: int = 0
    no_longer_observed_count: int = 0
    potentially_absent_count: int = 0
    confirmed_absent_count: int = 0
    reappeared_count: int = 0
    attribute_changes_count: int = 0
    content_changes_count: int = 0
    relationship_changes_count: int = 0
    priority_counts: Dict[str, int] = Field(default_factory=dict)
    summary: str = ""
    summary_data: Dict[str, Any] = Field(default_factory=dict)
    compared_at: datetime = Field(default_factory=_now)


class EvolutionJobRecord(BaseModel):
    job_id: str = Field(default_factory=lambda: _uid("hjob"))
    workspace_id: str = "default"
    job_kind: str = "backfill"
    profile: str = "latest_compatible_diff"
    status: str = "completed"
    dry_run: bool = False
    cancelled: bool = False
    config: Dict[str, Any] = Field(default_factory=dict)
    total_items: int = 0
    processed_items: int = 0
    changes_detected: int = 0
    errors_count: int = 0
    before_snapshot: Dict[str, Any] = Field(default_factory=dict)
    after_snapshot: Dict[str, Any] = Field(default_factory=dict)
    checkpoints: List[Dict[str, Any]] = Field(default_factory=list)
    errors: List[Dict[str, Any]] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=_now)
    completed_at: Optional[datetime] = None


class ResolvedEvolutionFlag(BaseModel):
    key: str
    value: Any
    source: str
    locked: bool = False


class EvolutionConfig(BaseModel):
    workspace_id: str = "default"
    profile: str = "latest_compatible_diff"
    target_scope: str = "default"
    scope_definition_ref: str = "default"
    baseline_snapshot_id: str = ""
    current_snapshot_id: str = ""
    entity_categories: str = "all"
    change_categories: str = "all"
    source_filter: str = ""
    absence_policy: str = "not_observed_default"
    priority_profile: str = "balanced_operational"
    min_confidence: float = 0.30
    min_complete_misses_for_potential_absent: int = 1
    min_complete_misses_for_confirmed_absent: int = 3
    observation_window_days: int = 90
    historical_range_days: int = 365
    snapshot_retention_days: int = 730
    batch_size: int = 250
    max_backfill_records: int = 2500
    max_snapshots_listed: int = 200
    max_timeline_events: int = 500
    dry_run: bool = False
    compare_complete_only: bool = False
    allow_partial_with_warning: bool = True
    reject_incompatible_scopes: bool = True
    enable_entity_presence_diff: bool = True
    enable_attribute_diff: bool = True
    enable_semantic_dns_diff: bool = True
    enable_semantic_network_diff: bool = True
    enable_semantic_web_diff: bool = True
    enable_content_hash_comparison: bool = True
    enable_js_api_schema_diff: bool = True
    enable_tech_lifecycle_history: bool = True
    enable_infra_certificate_diff: bool = True
    enable_stage44_relationship_diff: bool = True
    enable_graph_history_delta: bool = True
    enable_reappearance_detection: bool = True
    require_complete_for_absence: bool = True
    distinguish_source_failure_from_absence: bool = True
    emit_change_intervals_only: bool = True
    include_source_reliability_context: bool = True
    include_stage40_provider_context: bool = True
    include_stage42_tool_health_context: bool = True
    enable_change_prioritization: bool = True
    prioritize_public_exposed_surfaces: bool = True
    allow_reconstructed_snapshots: bool = True
    auto_backfill_on_startup: bool = False
    resume_backfill_from_checkpoint: bool = True
    idempotent_comparisons: bool = True
    preserve_reversible_assessments: bool = True
    enable_incremental_comparison: bool = True
    include_unchanged_summary: bool = True
    include_evidence_refs: bool = True
    include_priority_explanations: bool = True
    redact_secrets: bool = True
    output_json: bool = True
    output_markdown: bool = True
    output_html: bool = True
    output_csv: bool = True
    # 5 Locked Mandatory Safety Guards
    forbid_missing_equals_deleted: bool = True
    forbid_cross_target_comparison: bool = True
    preserve_immutable_history: bool = True
    forbid_vuln_inference_from_lifecycle: bool = True
    redact_secrets_in_history: bool = True
    resolved_flags: Dict[str, ResolvedEvolutionFlag] = Field(default_factory=dict)
