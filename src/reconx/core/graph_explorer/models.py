"""
ReconX Stage 46 — Attack Surface Relationship Visualization & Graph Explorer Data Models.

Strictly separates the 9 core architectural concepts:
1. Canonical entity (Stage 43 identity reference)
2. Graph node (visual representation + metadata)
3. Relationship (Stage 44 connection reference)
4. Evidence (supporting / contradicting observations)
5. Graph projection (selected domain slice of the unified graph)
6. Graph layout (visual positioning kept separate from source truth)
7. Graph filter (non-mutating view filter specification)
8. Historical graph state (Stage 45 snapshot reconstruction)
9. Graph comparison (Stage 45 diff overlay highlighting additions/absences/reappearances)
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


GRAPH_EXPLORER_VERSION = "46.1.0"


class GraphProjectionType(str, Enum):
    FULL = "full"
    DOMAIN_INFRASTRUCTURE = "domain_infrastructure"
    WEB_APPLICATION = "web_application"
    NETWORK = "network"
    TECHNOLOGY = "technology"
    INFRASTRUCTURE = "infrastructure"
    INTELLIGENCE_PROVENANCE = "intelligence_provenance"
    HISTORICAL_DIFF = "historical_diff"
    REPOSITORY_INTELLIGENCE = "repository_intelligence"
    VISUAL_INTELLIGENCE = "visual_intelligence"


class GraphLayoutType(str, Enum):
    FORCE_DIRECTED = "force_directed"
    HIERARCHICAL = "hierarchical"
    RADIAL = "radial"
    TREE = "tree"
    CIRCULAR = "circular"
    LAYERED = "layered"


class ClusterByMode(str, Enum):
    NONE = "none"
    ROOT_DOMAIN = "root_domain"
    CIDR_ASN = "cidr_asn"
    HOST = "host"
    APPLICATION = "application"
    API_GROUP = "api_group"
    TECHNOLOGY = "technology"
    SOURCE = "source"
    RELATIONSHIP_TYPE = "relationship_type"


class EdgeEvidenceState(str, Enum):
    DIRECTLY_OBSERVED = "directly_observed"
    SOURCE_REPORTED = "source_reported"
    DERIVED = "derived"
    INFERRED = "inferred"
    PROBABLE = "probable"
    HYPOTHETICAL = "hypothetical"
    CONFLICTING = "conflicting"
    UNVERIFIED = "unverified"
    NO_LONGER_OBSERVED = "no_longer_observed"
    SUPERSEDED = "superseded"


class NodeCategory(str, Enum):
    DOMAIN_DNS = "domain_dns"
    NETWORK = "network"
    WEB_APPLICATION = "web_application"
    TECHNOLOGY = "technology"
    INFRASTRUCTURE = "infrastructure"
    INTELLIGENCE_SOURCE = "intelligence_source"


class GraphNode(BaseModel):
    graph_id: str
    canonical_id: Optional[str] = None
    entity_type: str
    category: NodeCategory = NodeCategory.DOMAIN_DNS
    display_label: str
    normalized_identity: str
    target_scope: str = "default"
    workspace_id: str = "default"
    source_layer: str = "stage44_correlation"
    source_references: List[str] = Field(default_factory=list)
    evidence_references: List[str] = Field(default_factory=list)
    first_observed: Optional[datetime] = None
    last_observed: Optional[datetime] = None
    confidence_score: float = 0.85
    confidence_label: str = "high"
    historical_presence_state: str = "present"
    relationship_count: int = 0
    cluster_id: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    visible: bool = True
    pinned: bool = False
    x: Optional[float] = None
    y: Optional[float] = None
    aria_label: str = ""


class GraphEdge(BaseModel):
    relationship_id: str
    source_id: str
    target_id: str
    source_label: str = ""
    target_label: str = ""
    relationship_type: str
    category: str = "general"
    direction: str = "directed"
    evidence_state: EdgeEvidenceState = EdgeEvidenceState.DIRECTLY_OBSERVED
    confidence_score: float = 0.85
    confidence_label: str = "high"
    independent_source_count: int = 1
    observation_count: int = 1
    source_provenance: List[str] = Field(default_factory=list)
    evidence_references: List[str] = Field(default_factory=list)
    has_conflicts: bool = False
    conflict_notes: List[str] = Field(default_factory=list)
    ownership_implied: bool = False
    rule_id: Optional[str] = None
    rule_version: Optional[str] = None
    explanation: str = ""
    source_layer: str = "stage44_correlation"
    first_observed: Optional[datetime] = None
    last_observed: Optional[datetime] = None
    historical_state: str = "present"
    # Accessible non-color encodings
    line_style: str = "solid"  # solid | dashed | dotted | double_wave
    visual_badge: str = "[DIRECT]"
    aria_label: str = ""


class EvidenceTrailDetail(BaseModel):
    relationship_id: str
    relationship_type: str
    source_entity: str
    target_entity: str
    evidence_state: EdgeEvidenceState
    confidence_score: float
    source_tools_providers: List[str] = Field(default_factory=list)
    supporting_observations: List[Dict[str, Any]] = Field(default_factory=list)
    contradictory_observations: List[Dict[str, Any]] = Field(default_factory=list)
    first_observed: Optional[datetime] = None
    last_observed: Optional[datetime] = None
    historical_changes: List[Dict[str, Any]] = Field(default_factory=list)
    rule_id: Optional[str] = None
    rule_version: Optional[str] = None
    explanation: str = ""


class GraphFilterSpec(BaseModel):
    workspace_id: str = "default"
    target_scope: Optional[str] = None
    projection: GraphProjectionType = GraphProjectionType.FULL
    node_types: List[str] = Field(default_factory=list)
    relationship_types: List[str] = Field(default_factory=list)
    source_tools: List[str] = Field(default_factory=list)
    external_providers: List[str] = Field(default_factory=list)
    evidence_states: List[str] = Field(default_factory=list)
    min_confidence: float = 0.0
    max_confidence: float = 1.0
    first_observed_after: Optional[datetime] = None
    last_observed_before: Optional[datetime] = None
    snapshot_id: Optional[str] = None
    change_category: Optional[str] = None
    application_focus: Optional[str] = None
    infra_category: Optional[str] = None
    tech_category: Optional[str] = None
    search_query: Optional[str] = None
    seed_id: Optional[str] = None
    direction: str = "both"
    max_depth: int = 2
    max_nodes: int = 250
    max_edges: int = 600
    include_tool_ecosystem: bool = False
    include_inferred: bool = True
    include_unverified: bool = True
    include_historical_unobserved: bool = True
    cluster_by: ClusterByMode = ClusterByMode.NONE
    layout: GraphLayoutType = GraphLayoutType.FORCE_DIRECTED


class GraphCluster(BaseModel):
    cluster_id: str
    cluster_by: ClusterByMode
    label: str
    member_count: int
    member_ids: List[str] = Field(default_factory=list)
    entity_types: Dict[str, int] = Field(default_factory=dict)
    internal_edges_count: int = 0
    external_edges_count: int = 0
    note: str = "Presentation cluster only; canonical entities remain distinct and no ownership is implied."


class GraphPathHop(BaseModel):
    hop_index: int
    relationship_id: str
    from_id: str
    from_label: str
    to_id: str
    to_label: str
    relationship_type: str
    direction: str
    evidence_state: str
    confidence_score: float
    sources: List[str] = Field(default_factory=list)


class GraphPathResult(BaseModel):
    source_id: str
    target_id: str
    is_direct: bool
    path_length: int
    min_confidence: float
    hops: List[GraphPathHop] = Field(default_factory=list)
    reachability_note: str = "Graph path reflects traced evidence only; does NOT establish ownership, control or exploitability."


class SavedGraphView(BaseModel):
    view_id: str = Field(default_factory=lambda: _uid("gview"))
    workspace_id: str = "default"
    target_scope: str = "default"
    view_name: str
    description: str = ""
    projection: str = GraphProjectionType.FULL.value
    layout: str = GraphLayoutType.FORCE_DIRECTED.value
    filters: Dict[str, Any] = Field(default_factory=dict)
    viewport: Dict[str, Any] = Field(default_factory=dict)
    selected_nodes: List[str] = Field(default_factory=list)
    hidden_nodes: List[str] = Field(default_factory=list)
    pinned_nodes: Dict[str, Dict[str, float]] = Field(default_factory=dict)
    snapshot_id: Optional[str] = None
    created_by: str = "operator"
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class GraphAnnotation(BaseModel):
    ann_id: str = Field(default_factory=lambda: _uid("gann"))
    workspace_id: str = "default"
    target_scope: str = "default"
    target_kind: str  # node | edge | cluster | view | comparison
    target_ref_id: str
    note_text: str
    tag: Optional[str] = None
    author: str = "operator"
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


class ResolvedGraphFlag(BaseModel):
    key: str
    value: Any
    source: str
    locked: bool = False


class GraphExplorerConfig(BaseModel):
    workspace_id: str = "default"
    target_scope: str = "default"
    profile: str = "overview_balanced"
    projection: str = GraphProjectionType.FULL.value
    layout: str = GraphLayoutType.FORCE_DIRECTED.value
    cluster_by: str = ClusterByMode.NONE.value
    max_depth: int = 2
    max_nodes: int = 250
    max_edges: int = 600
    max_path_depth: int = 4
    max_paths_returned: int = 10
    min_confidence: float = 0.0
    max_confidence: float = 1.0
    search_query: str = ""
    node_types: str = "all"
    relationship_types: str = "all"
    source_filter: str = ""
    evidence_states: str = "all"
    snapshot_id: str = ""
    historical_range_days: int = 180
    export_format: str = "json"
    export_max_records: int = 2500

    # Boolean controls (all exposed to GUI/CLI/API)
    include_inferred: bool = True
    include_probable: bool = True
    include_unverified: bool = True
    include_conflicting: bool = True
    include_no_longer_observed: bool = True
    include_tool_ecosystem: bool = False
    include_evidence_refs: bool = True
    show_node_labels: bool = True
    show_edge_labels: bool = True
    show_confidence_badges: bool = True
    show_non_color_indicators: bool = True
    enable_clustering: bool = False
    collapse_low_value_obs: bool = True
    preserve_cluster_identities: bool = True
    enable_path_highlighting: bool = True
    distinguish_direct_vs_multihop: bool = True
    enable_historical_overlay: bool = True
    enable_stage7_fallback: bool = True
    enable_stage22_merge: bool = True
    enable_stage44_correlation: bool = True
    enable_stage45_history: bool = True
    enable_annotations: bool = True
    enable_saved_views: bool = True
    persist_layout_prefs: bool = True
    enable_accessible_list_view: bool = True
    enable_keyboard_navigation: bool = True
    strict_scope_isolation: bool = True
    audit_graph_queries: bool = True
    redact_secrets: bool = True
    output_json: bool = True
    output_csv: bool = True
    output_graphml: bool = True
    output_markdown: bool = True
    output_html: bool = True

    # Mandatory locked safety guards
    require_evidence_provenance_edge: bool = True
    forbid_visual_proximity_fact_inference: bool = True
    enforce_target_scope_isolation: bool = True
    forbid_active_network_fetching: bool = True
    redact_secrets_and_sanitize_labels: bool = True
    resolved_flags: Dict[str, ResolvedGraphFlag] = Field(default_factory=dict)
