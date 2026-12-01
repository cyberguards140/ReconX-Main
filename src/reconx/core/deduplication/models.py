"""
ReconX Stage 43 — Universal Deduplication & Intelligence Identity Data Models.
Cleanly separates Immutable RawObservation -> NormalizedRepresentation -> CanonicalEntity -> EntityAssociation.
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


NORMALIZER_RULE_VERSION = "43.1.0"


class DedupEntityType(str, Enum):
    # Domain & DNS
    ROOT_DOMAIN = "root_domain"
    SUBDOMAIN = "subdomain"
    HOSTNAME = "hostname"
    FQDN = "fqdn"
    DNS_RECORD = "dns_record"
    NAMESERVER = "nameserver"
    MX_RECORD = "mx_record"
    TXT_RECORD = "txt_record"
    CAA_RECORD = "caa_record"
    CERT_DOMAIN_REF = "cert_domain_ref"
    DNS_OBSERVATION = "dns_observation"
    # Network
    IPV4 = "ipv4"
    IPV6 = "ipv6"
    CIDR = "cidr"
    ASN = "asn"
    AS_ORG = "as_org"
    PORT = "port"
    NETWORK_SERVICE = "network_service"
    SERVICE_BANNER = "service_banner"
    PROTOCOL = "protocol"
    NETWORK_OBSERVATION = "network_observation"
    # Web
    URL = "url"
    WEB_ORIGIN = "web_origin"
    WEB_HOST = "web_host"
    WEB_PORT = "web_port"
    WEB_PATH = "web_path"
    QUERY_PARAM = "query_param"
    HTTP_RESOURCE = "http_resource"
    WEB_PAGE = "web_page"
    REDIRECT_OBSERVATION = "redirect_observation"
    STATIC_ASSET = "static_asset"
    HISTORICAL_URL = "historical_url"
    VHOST = "vhost"
    # JavaScript & API Intelligence
    JS_ASSET = "js_asset"
    SOURCE_MAP = "source_map"
    SCRIPT_BUNDLE = "script_bundle"
    FRONTEND_APP = "frontend_app"
    APP_PAGE = "app_page"
    API_ENDPOINT = "api_endpoint"
    API_GROUP = "api_group"
    API_SCHEMA = "api_schema"
    API_OPERATION = "api_operation"
    PARAMETER_DEF = "parameter_def"
    GRAPHQL_REF = "graphql_ref"
    WEBSOCKET_ENDPOINT = "websocket_endpoint"
    EVENTSOURCE_REF = "eventsource_ref"
    FRONTEND_CALL_SITE = "frontend_call_site"
    # Technology & Infrastructure
    TECHNOLOGY = "technology"
    PRODUCT = "product"
    VENDOR = "vendor"
    SOFTWARE_VERSION = "software_version"
    LIFECYCLE_RECORD = "lifecycle_record"
    WAF_PRODUCT = "waf_product"
    CDN_PROVIDER = "cdn_provider"
    HOSTING_PROVIDER = "hosting_provider"
    REVERSE_PROXY = "reverse_proxy"
    INFRA_OBSERVATION = "infra_observation"
    # External Intelligence & Tool Ecosystem
    PROVIDER_IDENTITY = "provider_identity"
    PROVIDER_OBSERVATION = "provider_observation"
    EXTERNAL_SOURCE_RECORD = "external_source_record"
    TOOL_IDENTITY = "tool_identity"
    EXECUTABLE_IDENTITY = "executable_identity"
    TOOL_VERSION = "tool_version"
    ADAPTER_IDENTITY = "adapter_identity"
    HEALTH_CHECK_RECORD = "health_check_record"
    DEPENDENCY_IDENTITY = "dependency_identity"
    # Evidence & History
    EVIDENCE_ARTIFACT = "evidence_artifact"
    SOURCE_REFERENCE = "source_reference"
    SCAN_OBSERVATION = "scan_observation"
    HISTORICAL_RECORD = "historical_record"
    RELATIONSHIP_RECORD = "relationship_record"


class NormalizationStatus(str, Enum):
    VALID = "valid"
    AMBIGUOUS = "ambiguous"
    FAILED = "failed"
    REJECTED = "rejected"


class MatchStrategy(str, Enum):
    EXACT_KEY = "exact"
    STRUCTURED = "structured"
    SOURCE_AWARE = "source_aware"
    CONTENT_HASH = "content_hash"
    SIMILARITY = "similarity"


class MatchCategory(str, Enum):
    EXACT_IDENTITY_MATCH = "exact_identity_match"
    STRONG_STRUCTURED_MATCH = "strong_structured_match"
    CORROBORATED_MATCH = "corroborated_match"
    PROBABLE_MATCH = "probable_match"
    WEAK_SIMILARITY = "weak_similarity"
    CONFLICTING_MATCH = "conflicting_match"
    UNRESOLVED = "unresolved"
    NO_MATCH_NEW_ENTITY = "no_match_new_entity"


class AssociationState(str, Enum):
    ACTIVE = "active"
    PROVISIONAL = "provisional"
    SUPERSEDED = "superseded"
    ROLLED_BACK = "rolled_back"
    UNRESOLVED = "unresolved"
    CONFLICTING = "conflicting"


class DecisionType(str, Enum):
    CREATED_CANONICAL = "created_canonical"
    AUTO_ASSOCIATED_EXACT = "auto_associated_exact"
    AUTO_ASSOCIATED_STRUCTURED = "auto_associated_structured"
    HELD_PROVISIONAL_CANDIDATE = "held_provisional_candidate"
    HELD_CONFLICT = "held_conflict"
    HELD_UNRESOLVED_NORM_FAILED = "held_unresolved_norm_failed"
    MANUAL_MERGE_CONFIRMED = "manual_merge_confirmed"
    REVERSED_SPLIT_ROLLBACK = "reversed_split_rollback"


class AgreementState(str, Enum):
    SINGLE_SOURCE = "single_source"
    SAME_SOURCE_REPEATED = "same_source_repeated"
    MULTI_SOURCE_CORROBORATED = "multi_source_corroborated"
    SOURCE_CORRECTION = "source_correction"
    SINGLE_SOURCE_CONFLICT = "single_source_conflict"
    MULTI_SOURCE_CONFLICT = "multi_source_conflict"
    HISTORICAL_ONLY = "historical_only"


class CanonicalRuleSpec(BaseModel):
    rule_id: str
    entity_type: DedupEntityType
    normalizer_version: str = NORMALIZER_RULE_VERSION
    case_policy: str = "lowercase"
    defaults_policy: str = "preserve_unknown"
    distinguishing_fields: List[str] = Field(default_factory=list)
    optional_fields: List[str] = Field(default_factory=list)
    source_identity_fields: List[str] = Field(default_factory=list)
    ambiguity_rules: List[str] = Field(default_factory=list)
    identity_confidence_base: float = 0.95


class RawObservationRecord(BaseModel):
    raw_obs_id: str = Field(default_factory=lambda: _uid("obs"))
    workspace_id: str = "default"
    target_scope: str = "default"
    source_stage: str = "manual"
    source_tool: str = "unknown"
    source_provider: Optional[str] = None
    source_record_id: Optional[str] = None
    entity_type: DedupEntityType
    raw_value: str
    raw_payload: Dict[str, Any] = Field(default_factory=dict)
    evidence_ref: Optional[str] = None
    evidence_sha256: Optional[str] = None
    original_confidence: float = 0.8
    is_immutable: bool = True
    collected_at: datetime = Field(default_factory=_now)
    observed_at: datetime = Field(default_factory=_now)
    ingested_at: datetime = Field(default_factory=_now)


class NormalizedRepresentation(BaseModel):
    norm_id: str = Field(default_factory=lambda: _uid("nrm"))
    raw_obs_id: str
    entity_type: DedupEntityType
    original_value: str
    normalized_value: str
    canonical_key: str
    comparison_key: str
    content_hash: Optional[str] = None
    normalizer_version: str = NORMALIZER_RULE_VERSION
    norm_status: NormalizationStatus = NormalizationStatus.VALID
    norm_confidence: float = 1.0
    error_reason: Optional[str] = None
    distinguishing_attrs: Dict[str, Any] = Field(default_factory=dict)
    optional_attrs: Dict[str, Any] = Field(default_factory=dict)
    ambiguity_notes: List[str] = Field(default_factory=list)
    normalized_at: datetime = Field(default_factory=_now)


class CanonicalEntityRecord(BaseModel):
    canonical_id: str
    workspace_id: str = "default"
    target_scope: str = "default"
    entity_type: DedupEntityType
    canonical_key: str
    canonical_value: str
    display_value: str
    normalized_attributes: Dict[str, Any] = Field(default_factory=dict)
    identity_confidence: float = 1.0
    distinct_source_count: int = 1
    observation_count: int = 1
    evidence_count: int = 0
    agreement_state: AgreementState = AgreementState.SINGLE_SOURCE
    has_conflicts: bool = False
    normalizer_version: str = NORMALIZER_RULE_VERSION
    status: str = "active"
    survivor_of_id: Optional[str] = None
    first_observed_at: datetime = Field(default_factory=_now)
    last_observed_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class IdentityAliasRecord(BaseModel):
    alias_id: str = Field(default_factory=lambda: _uid("als"))
    canonical_id: str
    workspace_id: str = "default"
    entity_type: DedupEntityType
    alias_key: str
    alias_value: str
    alias_kind: str = "variant"
    is_active: bool = True
    created_at: datetime = Field(default_factory=_now)


class EntityAssociationRecord(BaseModel):
    assoc_id: str = Field(default_factory=lambda: _uid("asc"))
    workspace_id: str = "default"
    raw_obs_id: str
    canonical_id: Optional[str] = None
    association_state: AssociationState = AssociationState.ACTIVE
    match_category: MatchCategory = MatchCategory.NO_MATCH_NEW_ENTITY
    confidence_score: float = 1.0
    decision_id: Optional[str] = None
    is_current: bool = True
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class AssociationHistoryRecord(BaseModel):
    hist_id: str = Field(default_factory=lambda: _uid("ahs"))
    workspace_id: str = "default"
    assoc_id: str
    raw_obs_id: str
    from_canonical_id: Optional[str] = None
    to_canonical_id: Optional[str] = None
    action: str
    actor: str = "system"
    reason: str
    reversible_payload: Dict[str, Any] = Field(default_factory=dict)
    recorded_at: datetime = Field(default_factory=_now)


class DuplicateCandidateRecord(BaseModel):
    cand_id: str = Field(default_factory=lambda: _uid("dcd"))
    workspace_id: str = "default"
    entity_type: DedupEntityType
    left_canonical_id: str
    right_canonical_id: str
    match_category: MatchCategory
    confidence_score: float
    matching_fields: List[str] = Field(default_factory=list)
    differing_fields: List[str] = Field(default_factory=list)
    evidence_summary: Dict[str, Any] = Field(default_factory=dict)
    recommended_action: str = "manual_review"
    explanation: str
    review_status: str = "pending"
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=_now)


class MatchEvaluationRecord(BaseModel):
    eval_id: str = Field(default_factory=lambda: _uid("mev"))
    workspace_id: str = "default"
    raw_obs_id: str
    candidate_canonical_id: Optional[str] = None
    match_strategy: MatchStrategy
    match_category: MatchCategory
    compared_fields: List[str] = Field(default_factory=list)
    matching_fields: List[str] = Field(default_factory=list)
    differing_fields: List[str] = Field(default_factory=list)
    missing_fields: List[str] = Field(default_factory=list)
    rules_applied: List[str] = Field(default_factory=list)
    normalizer_version: str = NORMALIZER_RULE_VERSION
    confidence_score: float
    reason: str
    evaluated_at: datetime = Field(default_factory=_now)


class DedupDecisionRecord(BaseModel):
    decision_id: str = Field(default_factory=lambda: _uid("dec"))
    workspace_id: str = "default"
    raw_obs_id: Optional[str] = None
    canonical_id: Optional[str] = None
    decision_type: DecisionType
    match_category: MatchCategory
    confidence_score: float
    reason: str
    confirmation_required: bool = False
    confirmed_by: Optional[str] = None
    reversible: bool = True
    rollback_payload: Dict[str, Any] = Field(default_factory=dict)
    decided_at: datetime = Field(default_factory=_now)


class IdentityConflictRecord(BaseModel):
    conflict_id: str = Field(default_factory=lambda: _uid("cnf"))
    workspace_id: str = "default"
    entity_type: DedupEntityType
    canonical_id: Optional[str] = None
    raw_obs_id_a: str
    raw_obs_id_b: str
    conflicting_field: str
    value_a: str
    value_b: str
    source_a: str
    source_b: str
    resolution_status: str = "open"
    explanation: str
    detected_at: datetime = Field(default_factory=_now)


class ReconciliationCheckpointRecord(BaseModel):
    ckpt_id: str = Field(default_factory=lambda: _uid("ckp"))
    job_id: str
    source_stage: str
    batch_index: int = 0
    last_cursor: Optional[str] = None
    processed_count: int = 0
    updated_at: datetime = Field(default_factory=_now)


class ReconciliationErrorRecord(BaseModel):
    err_id: str = Field(default_factory=lambda: _uid("derr"))
    job_id: str
    raw_obs_id: Optional[str] = None
    source_stage: str
    error_type: str
    error_message: str
    recorded_at: datetime = Field(default_factory=_now)


class ReconciliationJobRecord(BaseModel):
    job_id: str = Field(default_factory=lambda: _uid("recj"))
    workspace_id: str = "default"
    profile: str = "incremental_strict"
    status: str = "completed"
    dry_run: bool = False
    config: Dict[str, Any] = Field(default_factory=dict)
    total_scanned: int = 0
    exact_merged: int = 0
    structured_merged: int = 0
    candidates_created: int = 0
    conflicts_flagged: int = 0
    failed_normalizations: int = 0
    errors_count: int = 0
    before_snapshot: Dict[str, Any] = Field(default_factory=dict)
    after_snapshot: Dict[str, Any] = Field(default_factory=dict)
    cancelled: bool = False
    checkpoints: List[ReconciliationCheckpointRecord] = Field(default_factory=list)
    errors: List[ReconciliationErrorRecord] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=_now)
    completed_at: Optional[datetime] = Field(default_factory=_now)


class GraphReconcileReference(BaseModel):
    ref_id: str = Field(default_factory=lambda: _uid("gref"))
    workspace_id: str = "default"
    canonical_id: str
    graph_node_id: str
    source_canonical_id: str
    target_canonical_id: str
    relationship_type: str
    direction: str = "DIRECTED"
    context_key: str = "default"
    evidence_refs: List[str] = Field(default_factory=list)
    last_reconciled_at: datetime = Field(default_factory=_now)


class IngestionObservationInput(BaseModel):
    workspace_id: str = "default"
    target_scope: str = "default"
    source_stage: str = "manual"
    source_tool: str = "manual"
    source_provider: Optional[str] = None
    source_record_id: Optional[str] = None
    entity_type: DedupEntityType | str
    raw_value: str
    attributes: Dict[str, Any] = Field(default_factory=dict)
    evidence_ref: Optional[str] = None
    evidence_sha256: Optional[str] = None
    confidence: float = 0.85
    observed_at: Optional[datetime] = None


class ResolvedConfigFlag(BaseModel):
    name: str
    value: Any
    source: str  # explicit_override | profile | saved_config | system_default | mandatory_guard


class DedupConfig(BaseModel):
    profile: str = "incremental_strict"
    workspace_id: str = "default"
    target_scope: Optional[str] = None
    selected_entity_types: Optional[str] = None
    selected_source_stages: Optional[str] = None
    merge_conflict_policy: str = "hold_and_flag"
    survivor_selection_policy: str = "highest_confidence_then_oldest"
    normalizer_version_pin: str = NORMALIZER_RULE_VERSION
    enable_deduplication: bool = True
    dry_run: bool = False
    resume_from_checkpoint: bool = True
    include_domain_dns: bool = True
    include_network: bool = True
    include_web: bool = True
    include_js_api: bool = True
    include_tech_infra: bool = True
    include_providers_tools: bool = True
    include_evidence_history: bool = True
    strict_url_port_preservation: bool = True
    preserve_url_fragment_when_meaningful: bool = True
    preserve_query_param_names: bool = True
    preserve_http_method_distinction: bool = True
    preserve_software_version_distinction: bool = True
    preserve_port_protocol_distinction: bool = True
    enable_idn_punycode_normalization: bool = True
    enable_ipv6_compression: bool = True
    enable_exact_matching: bool = True
    enable_structured_matching: bool = True
    enable_source_aware_matching: bool = True
    enable_content_hash_matching: bool = True
    enable_similarity_candidates: bool = True
    auto_associate_exact: bool = True
    auto_associate_structured: bool = True
    auto_merge_probable_matches: bool = False
    auto_merge_similarity_candidates: bool = False
    enable_graph_reconciliation: bool = True
    enable_search_indexing: bool = True
    output_json: bool = True
    output_markdown: bool = True
    output_html: bool = True
    output_csv: bool = True
    # Locked Mandatory Safety Guards
    require_manual_merge_confirmation: bool = True
    forbid_destructive_obs_deletion: bool = True
    preserve_source_provenance: bool = True
    enforce_workspace_isolation: bool = True
    redact_secrets_in_keys: bool = True
    # Quantitative Bounds
    similarity_threshold: float = 0.78
    exact_confidence_floor: float = 0.95
    structured_confidence_floor: float = 0.85
    batch_size: int = 200
    max_records_per_run: int = 5000
    history_retention_days: int = 90
    resolved_flags: Dict[str, ResolvedConfigFlag] = Field(default_factory=dict)


class EntityDetailBundle(BaseModel):
    entity: CanonicalEntityRecord
    aliases: List[IdentityAliasRecord] = Field(default_factory=list)
    observations: List[RawObservationRecord] = Field(default_factory=list)
    normalized_forms: List[NormalizedRepresentation] = Field(default_factory=list)
    associations: List[EntityAssociationRecord] = Field(default_factory=list)
    history: List[AssociationHistoryRecord] = Field(default_factory=list)
    decisions: List[DedupDecisionRecord] = Field(default_factory=list)
    match_evaluations: List[MatchEvaluationRecord] = Field(default_factory=list)
    conflicts: List[IdentityConflictRecord] = Field(default_factory=list)
    graph_references: List[GraphReconcileReference] = Field(default_factory=list)
