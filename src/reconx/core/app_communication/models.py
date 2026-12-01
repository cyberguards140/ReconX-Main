"""
ReconX Stage 37 — Canonical Application Communication & Frontend <-> Backend Relationship Models.

Defines strictly typed Pydantic V2 models bridging Stage 30 applications/pages,
Stage 31/32 frontend assets, Stage 33 JS clients/call sites, Stage 34 backend endpoints/groups,
Stage 35 API specification operations, Stage 36 parameter flows, and Stage 24 HTTP observations.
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


class DynamicReferenceClassification(str, Enum):
    FULLY_RESOLVED_STATIC = "fully_resolved_static"
    PARTIALLY_RESOLVED = "partially_resolved"
    DYNAMIC_KNOWN_PREFIX = "dynamic_known_prefix"
    DYNAMIC_UNKNOWN_TARGET = "dynamic_unknown_target"
    UNRESOLVED = "unresolved"


class EvidenceState(str, Enum):
    STATIC_REFERENCE_DISCOVERED = "static_reference_discovered"
    CLIENT_CONFIG_DISCOVERED = "client_config_discovered"
    SPEC_RELATIONSHIP_DOCUMENTED = "spec_relationship_documented"
    HTTP_COMMUNICATION_OBSERVED = "http_communication_observed"
    HISTORICAL_COMMUNICATION_OBSERVED = "historical_communication_observed"
    IMPORTED_EVIDENCE = "imported_evidence"
    INFERRED_RELATIONSHIP = "inferred_relationship"
    UNVERIFIED_RELATIONSHIP = "unverified_relationship"


class RelationshipClassification(str, Enum):
    EXACT_STATIC_REFERENCE = "exact_static_reference"
    EXACT_BASE_URL_RESOLUTION = "exact_base_url_resolution"
    STRONG_NORMALIZED_MATCH = "strong_normalized_match"
    SPECIFICATION_CORRELATED_MATCH = "specification_correlated_match"
    HTTP_OBSERVED_MATCH = "http_observed_match"
    PARTIAL_PATH_MATCH = "partial_path_match"
    DYNAMIC_REFERENCE = "dynamic_reference"
    HOST_ONLY_RELATIONSHIP = "host_only_relationship"
    AMBIGUOUS_RELATIONSHIP = "ambiguous_relationship"
    UNMATCHED_REFERENCE = "unmatched_reference"


class RelationshipState(str, Enum):
    ACTIVE = "active"
    AMBIGUOUS = "ambiguous"
    UNMATCHED = "unmatched"
    HISTORICAL_ONLY = "historical_only"
    INFERRED = "inferred"


class ProtocolType(str, Enum):
    HTTP = "http"
    HTTPS = "https"
    WEBSOCKET = "websocket"
    SECURE_WEBSOCKET = "secure_websocket"
    SERVER_SENT_EVENTS = "server_sent_events"
    GRAPHQL_OVER_HTTP = "graphql_over_http"
    UNKNOWN = "unknown"


class CommunicationDirection(str, Enum):
    FRONTEND_TO_HTTP_API = "frontend_to_http_api"
    FRONTEND_TO_GRAPHQL = "frontend_to_graphql"
    FRONTEND_TO_WEBSOCKET = "frontend_to_websocket"
    FRONTEND_TO_EVENTSOURCE = "frontend_to_eventsource"
    FRONTEND_TO_THIRD_PARTY = "frontend_to_third_party"
    FRONTEND_TO_INTERNAL_SERVICE = "frontend_to_internal_service"
    UNKNOWN = "unknown"


class ServiceCategory(str, Enum):
    APPLICATION_BACKEND = "application_backend"
    INTERNAL_SERVICE = "internal_service"
    THIRD_PARTY_API = "third_party_api"
    AUTH_SERVICE = "auth_service"
    ANALYTICS_SERVICE = "analytics_service"
    PAYMENT_SERVICE = "payment_service"
    CONTENT_SERVICE = "content_service"
    WEBSOCKET_SERVICE = "websocket_service"
    EVENT_STREAM_SERVICE = "event_stream_service"
    UNKNOWN = "unknown"


class UnmatchedKind(str, Enum):
    UNMATCHED_FRONTEND_REF = "unmatched_frontend_ref"
    ORPHANED_BACKEND_ENDPOINT = "orphaned_backend_endpoint"
    UNREFERENCED_SPEC_OPERATION = "unreferenced_spec_operation"
    ASSET_WITHOUT_API_REFS = "asset_without_api_refs"


class PossibleExplanation(str, Enum):
    NOT_DISCOVERED = "not_discovered"
    NOT_REFERENCED_IN_FRONTEND = "not_referenced_in_frontend"
    BACKEND_ONLY_ENDPOINT = "backend_only_endpoint"
    EXTERNAL_INTEGRATION = "external_integration"
    HISTORICAL_REFERENCE = "historical_reference"
    DYNAMIC_REFERENCE_UNRESOLVED = "dynamic_reference_unresolved"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class CommunicationChangeType(str, Enum):
    ADDED = "added"
    NO_LONGER_OBSERVED = "no_longer_observed"
    MODIFIED = "modified"
    RECLASSIFIED = "reclassified"
    REASSOCIATED = "reassociated"
    DEPRECATED_IN_DOCS = "deprecated_in_docs"
    HISTORICAL_ONLY = "historical_only"
    UNKNOWN_IMPACT = "unknown_impact"


class EndpointMatchingPolicy(str, Enum):
    STRICT_ORIGIN_METHOD_PATH = "strict_origin_method_path"
    NORMALIZED_PATH_TEMPLATE = "normalized_path_template"
    FLEXIBLE_SUFFIX = "flexible_suffix"


class AmbiguousHandlingPolicy(str, Enum):
    PRESERVE_SEPARATE_AMBIGUOUS = "preserve_separate_ambiguous"
    SELECT_HIGHEST_CONFIDENCE_FLAGGED = "select_highest_confidence_flagged"


class DuplicateRelationshipPolicy(str, Enum):
    MERGE_IDENTICAL_KEEP_EVIDENCE = "merge_identical_keep_evidence"
    KEEP_ALL_OCCURRENCES = "keep_all_occurrences"


class ApplicationIdentity(BaseModel):
    model_config = ConfigDict(extra="ignore")

    app_id: str = Field(default_factory=lambda: f"app-{uuid.uuid4().hex[:12]}")
    name: str
    origin: str
    host: str
    port: Optional[int] = None
    base_url: str
    environment: str = "unknown"
    source_stage: str = "stage30"
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PageIdentity(BaseModel):
    model_config = ConfigDict(extra="ignore")

    page_id: str = Field(default_factory=lambda: f"page-{uuid.uuid4().hex[:12]}")
    app_id: str
    original_url: str
    normalized_url: str
    page_path: str = "/"
    classification: str = "content_page"
    title: Optional[str] = None
    discovery_source: str = "stage30"
    referenced_assets: List[str] = Field(default_factory=list)
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class FrontendAssetIdentity(BaseModel):
    model_config = ConfigDict(extra="ignore")

    asset_id: str = Field(default_factory=lambda: f"asset-{uuid.uuid4().hex[:12]}")
    app_id: str
    page_ids: List[str] = Field(default_factory=list)
    original_url: str
    normalized_url: str
    asset_type: str = "javascript"
    content_hash: Optional[str] = None
    framework: Optional[str] = None
    chunk_type: Optional[str] = None
    sourcemap_url: Optional[str] = None
    hosting_classification: str = "same_origin"
    is_third_party: bool = False
    historical_version: Optional[str] = None
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class FrontendApiClientRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    client_id: str = Field(default_factory=lambda: f"client-{uuid.uuid4().hex[:12]}")
    app_id: str
    asset_id: str
    library: str = "unknown"
    client_name: str = "default"
    configured_base_url: Optional[str] = None
    default_header_names: List[str] = Field(default_factory=list)
    default_content_type: Optional[str] = None
    evidence_state: EvidenceState = EvidenceState.CLIENT_CONFIG_DISCOVERED
    source_location: str = "inline"
    source_line: Optional[int] = None
    is_redacted: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class FrontendApiCallSiteRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    call_site_id: str = Field(default_factory=lambda: f"csite-{uuid.uuid4().hex[:12]}")
    app_id: str
    asset_id: str
    client_id: Optional[str] = None
    library: str = "unknown"
    static_pattern: str = "literal"
    raw_expression_redacted: str = ""
    referenced_endpoint: str = "/"
    http_method: Optional[str] = None
    resolution_classification: DynamicReferenceClassification = DynamicReferenceClassification.FULLY_RESOLVED_STATIC
    confidence: float = 0.85
    evidence_state: EvidenceState = EvidenceState.STATIC_REFERENCE_DISCOVERED
    source_location: str = "inline"
    source_line: Optional[int] = None
    parameter_names: List[str] = Field(default_factory=list)
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ApplicationCommunicationRelationship(BaseModel):
    model_config = ConfigDict(extra="ignore")

    relationship_id: str = Field(default_factory=lambda: f"rel-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    app_id: str
    page_id: Optional[str] = None
    asset_id: Optional[str] = None
    client_id: Optional[str] = None
    call_site_id: Optional[str] = None
    endpoint_id: Optional[str] = None
    endpoint_url: str
    endpoint_host: str
    endpoint_path: str
    http_method: str = "GET"
    api_group: Optional[str] = None
    spec_operation_id: Optional[str] = None
    classification: RelationshipClassification = RelationshipClassification.UNMATCHED_REFERENCE
    protocol: ProtocolType = ProtocolType.HTTPS
    direction: CommunicationDirection = CommunicationDirection.FRONTEND_TO_HTTP_API
    service_category: ServiceCategory = ServiceCategory.UNKNOWN
    evidence_state: EvidenceState = EvidenceState.STATIC_REFERENCE_DISCOVERED
    relationship_state: RelationshipState = RelationshipState.ACTIVE
    is_third_party: bool = False
    confidence: float = 0.70
    rules_applied: List[str] = Field(default_factory=list)
    supporting_evidence: List[str] = Field(default_factory=list)
    conflicting_evidence: List[str] = Field(default_factory=list)
    algorithm_version: str = "3.7.0"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ApplicationApiGroupAssociation(BaseModel):
    model_config = ConfigDict(extra="ignore")

    assoc_id: str = Field(default_factory=lambda: f"grp-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    app_id: str
    api_group_name: str
    backend_host: str
    base_url: str
    service_category: ServiceCategory = ServiceCategory.APPLICATION_BACKEND
    protocol: ProtocolType = ProtocolType.HTTPS
    is_third_party: bool = False
    endpoint_count: int = 0
    relationship_count: int = 0
    evidence_state: EvidenceState = EvidenceState.INFERRED_RELATIONSHIP
    confidence: float = 0.80


class FrontendParameterFlowRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    flow_id: str = Field(default_factory=lambda: f"flow-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    relationship_id: str
    app_id: str
    asset_id: Optional[str] = None
    call_site_id: Optional[str] = None
    endpoint_path: str
    param_key_id: Optional[str] = None
    param_name: str
    location: str = "QUERY"
    structural_path: str
    declared_type: Optional[str] = None
    requiredness: str = "unknown"
    sensitivity_label: str = "no_sensitivity_signal"
    source_evidence: str = "static_reference_discovered"
    confidence: float = 0.80
    is_redacted: bool = True


class UnmatchedOrOrphanRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    item_id: str = Field(default_factory=lambda: f"uo-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    kind: UnmatchedKind
    app_id: Optional[str] = None
    asset_id: Optional[str] = None
    endpoint_id: Optional[str] = None
    subject: str
    http_method: Optional[str] = None
    possible_explanation: PossibleExplanation = PossibleExplanation.INSUFFICIENT_EVIDENCE
    evidence_state: EvidenceState = EvidenceState.UNVERIFIED_RELATIONSHIP
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CommunicationSnapshot(BaseModel):
    model_config = ConfigDict(extra="ignore")

    snapshot_id: str = Field(default_factory=lambda: f"csnap-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    target: str
    canonical_key: str
    content_sha256: str
    total_relationships: int = 0
    digest: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CommunicationChangeRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    change_id: str = Field(default_factory=lambda: f"cchg-{uuid.uuid4().hex[:12]}")
    baseline_snapshot_id: str
    current_snapshot_id: str
    target: str
    subject_identity: str
    change_type: CommunicationChangeType
    field_changed: str
    before_summary: Optional[str] = None
    after_summary: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CommunicationDiffReport(BaseModel):
    model_config = ConfigDict(extra="ignore")

    baseline_snapshot_id: str
    current_snapshot_id: str
    target: str
    total_changes: int = 0
    added_count: int = 0
    no_longer_observed_count: int = 0
    modified_count: int = 0
    reassociated_count: int = 0
    changes: List[CommunicationChangeRecord] = Field(default_factory=list)


class AppCommConfig(BaseModel):
    model_config = ConfigDict(extra="ignore")

    profile: str = "passive_standard"
    # Discovery booleans
    enable_relationship_mapping: Optional[bool] = None
    enable_static_ref_ingestion: Optional[bool] = None
    enable_client_config_analysis: Optional[bool] = None
    enable_relative_url_resolution: Optional[bool] = None
    enable_dynamic_ref_analysis: Optional[bool] = None
    enable_application_grouping: Optional[bool] = None
    enable_third_party_classification: Optional[bool] = None
    enable_http_observation_correlation: Optional[bool] = None
    enable_spec_correlation: Optional[bool] = None
    enable_historical_comparison: Optional[bool] = None
    # Matching controls & booleans
    endpoint_matching_policy: EndpointMatchingPolicy = EndpointMatchingPolicy.NORMALIZED_PATH_TEMPLATE
    enable_host_matching: Optional[bool] = None
    enable_origin_matching: Optional[bool] = None
    enable_base_url_resolution: Optional[bool] = None
    enable_path_template_matching: Optional[bool] = None
    enable_method_matching: Optional[bool] = None
    enable_api_group_matching: Optional[bool] = None
    enable_spec_operation_matching: Optional[bool] = None
    min_confidence_threshold: float = 0.25
    ambiguous_match_handling: AmbiguousHandlingPolicy = AmbiguousHandlingPolicy.PRESERVE_SEPARATE_AMBIGUOUS
    duplicate_relationship_handling: DuplicateRelationshipPolicy = DuplicateRelationshipPolicy.MERGE_IDENTICAL_KEEP_EVIDENCE
    # Dynamic reference & bounds
    max_expression_depth: int = 12
    max_resolved_fragments: int = 200
    max_source_references: int = 2000
    max_call_sites_per_asset: int = 500
    max_relationships_per_app: int = 2500
    max_graph_expansion: int = 500
    processing_timeout_seconds: float = 30.0
    allow_cancellation: Optional[bool] = None
    # Graph controls
    max_graph_nodes: int = 400
    max_graph_edges: int = 1000
    max_traversal_depth: int = 4
    include_historical_edges: Optional[bool] = None
    include_inferred_edges: Optional[bool] = None
    include_third_party_relationships: Optional[bool] = None
    graph_min_confidence: float = 0.25
    # Mandatory Privacy & Security Guards
    redact_secrets: Optional[bool] = None
    sensitive_header_names: List[str] = Field(default_factory=list)
    sensitive_parameter_names: List[str] = Field(default_factory=list)
    redact_dashboard_previews: Optional[bool] = None
    redact_exports: Optional[bool] = None
    safe_source_excerpts: Optional[bool] = None
    max_evidence_excerpt_length: int = 240
    # Output toggles
    output_json: Optional[bool] = None
    output_markdown: Optional[bool] = None
    output_html: Optional[bool] = None
    output_csv: Optional[bool] = None
    include_provenance: Optional[bool] = None
    include_confidence: Optional[bool] = None
    include_source_locations: Optional[bool] = None
    include_historical_changes: Optional[bool] = None
    include_graph_relationships: Optional[bool] = None

    resolved_flags: Dict[str, ResolvedFlag] = Field(default_factory=dict)


class AppCommSession(BaseModel):
    model_config = ConfigDict(extra="ignore")

    session_id: str = Field(default_factory=lambda: f"acomm-{uuid.uuid4().hex[:12]}")
    target: str
    profile: str = "passive_standard"
    status: str = "completed"
    cancelled: bool = False
    config: AppCommConfig = Field(default_factory=AppCommConfig)
    applications: List[ApplicationIdentity] = Field(default_factory=list)
    pages: List[PageIdentity] = Field(default_factory=list)
    assets: List[FrontendAssetIdentity] = Field(default_factory=list)
    clients: List[FrontendApiClientRecord] = Field(default_factory=list)
    call_sites: List[FrontendApiCallSiteRecord] = Field(default_factory=list)
    relationships: List[ApplicationCommunicationRelationship] = Field(default_factory=list)
    group_associations: List[ApplicationApiGroupAssociation] = Field(default_factory=list)
    parameter_flows: List[FrontendParameterFlowRecord] = Field(default_factory=list)
    unmatched_orphans: List[UnmatchedOrOrphanRecord] = Field(default_factory=list)
    snapshots: List[CommunicationSnapshot] = Field(default_factory=list)
    graph_metrics: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None

    @property
    def summary_counts(self) -> Dict[str, int]:
        return {
            "total_applications": len(self.applications),
            "total_pages": len(self.pages),
            "total_assets": len(self.assets),
            "total_clients": len(self.clients),
            "total_call_sites": len(self.call_sites),
            "total_relationships": len(self.relationships),
            "third_party_count": sum(1 for r in self.relationships if r.is_third_party),
            "unmatched_count": sum(1 for u in self.unmatched_orphans if u.kind == UnmatchedKind.UNMATCHED_FRONTEND_REF),
            "orphaned_count": sum(1 for u in self.unmatched_orphans if u.kind == UnmatchedKind.ORPHANED_BACKEND_ENDPOINT),
            "parameter_flow_count": len(self.parameter_flows),
        }
