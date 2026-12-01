"""
ReconX Stage 46 — Graph Explorer Profiles, Locked Mandatory Guards & 60-Parameter Schema.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from reconx.core.graph_explorer.models import (
    ClusterByMode,
    GRAPH_EXPLORER_VERSION,
    GraphExplorerConfig,
    GraphLayoutType,
    GraphProjectionType,
    ResolvedGraphFlag,
)
from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)

MANDATORY_GRAPH_GUARDS = frozenset({
    "require_evidence_provenance_edge",
    "forbid_visual_proximity_fact_inference",
    "enforce_target_scope_isolation",
    "forbid_active_network_fetching",
    "redact_secrets_and_sanitize_labels",
})

GRAPH_EXPLORER_PROFILES: Dict[str, Dict[str, Any]] = {
    "overview_balanced": {
        "description": "Balanced bounded explorer uniting Stage 44/43/7/22 intelligence with evidence styling and accessible controls.",
        "projection": "full",
        "layout": "force_directed",
        "max_depth": 2,
        "max_nodes": 250,
        "max_edges": 600,
        "enable_clustering": False,
    },
    "domain_infra_map": {
        "description": "Hierarchical domain -> subdomain -> DNS -> IP -> ASN -> service & edge infrastructure topology.",
        "projection": "domain_infrastructure",
        "layout": "hierarchical",
        "cluster_by": "root_domain",
        "enable_clustering": True,
    },
    "webapp_api_flow": {
        "description": "Layered web origin -> application -> pages -> JS assets -> API endpoints & schema dependency graph.",
        "projection": "web_application",
        "layout": "layered",
        "cluster_by": "api_group",
        "enable_clustering": True,
    },
    "provenance_audit": {
        "description": "Exposes sources, tools, external providers, Stage 44 rules, confidence scores & conflicting evidence trails.",
        "projection": "intelligence_provenance",
        "layout": "radial",
        "include_tool_ecosystem": True,
        "include_conflicting": True,
        "include_unverified": True,
    },
    "historical_delta_overlay": {
        "description": "Projects Stage 45 snapshot diffs onto the attack surface highlighting newly observed, unobserved and reappeared items.",
        "projection": "historical_diff",
        "layout": "hierarchical",
        "enable_historical_overlay": True,
        "include_no_longer_observed": True,
    },
}


def _p(
    name: str,
    title: str,
    desc: str,
    ptype: ParameterType,
    control: ParameterControl,
    group: ParameterGroup,
    default: Any,
    flag: str,
    *,
    allowed: Optional[List[str]] = None,
    min_v: Optional[float] = None,
    max_v: Optional[float] = None,
) -> ParameterDefinition:
    ser = ParameterSerialization.BOOLEAN_SWITCH if ptype == ParameterType.BOOLEAN else ParameterSerialization.FLAG_VALUE_SPACE
    return ParameterDefinition(
        parameter_id=f"graph_explorer.{name}",
        tool_id="graph_explorer",
        name=title,
        description=desc,
        long_flag=flag,
        param_type=ptype,
        control=control,
        group=group,
        default=default,
        allowed_values=allowed,
        min_value=min_v,
        max_value=max_v,
        serialization=ser,
        risk_level="safe",
        is_supported=True,
    )


GRAPH_EXPLORER_PARAMETERS: List[ParameterDefinition] = [
    # 18 Non-Boolean Parameters
    _p("workspace_id", "Workspace Identifier", "Workspace boundary isolating graph views, annotations and entities.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.GENERAL, "default", "--workspace"),
    _p("target_scope", "Target Scope Filter", "Strict target scope isolation filter.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, "default", "--target"),
    _p("profile", "Graph Explorer Profile", "Predefined topology projection, layout & bounding preset.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.GENERAL, "overview_balanced", "--profile", allowed=list(GRAPH_EXPLORER_PROFILES.keys())),
    _p("projection", "Topology Projection", "Specialized graph projection over shared intelligence.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.DISCOVERY, "full", "--projection", allowed=[e.value for e in GraphProjectionType]),
    _p("layout", "Graph Layout Algorithm", "Visual arrangement layout (never alters underlying intelligence).", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.GENERAL, "force_directed", "--layout", allowed=[e.value for e in GraphLayoutType]),
    _p("cluster_by", "Clustering / Aggregation Mode", "Visual grouping mode preserving underlying node identities.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.FILTER, "none", "--cluster-by", allowed=[e.value for e in ClusterByMode]),
    _p("max_depth", "Traversal Depth Limit", "Maximum BFS neighbor expansion depth (1-5 hops).", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 2, "--depth", min_v=1, max_v=5),
    _p("max_nodes", "Maximum Graph Nodes", "Bounded node budget preventing giant unrendered graphs.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 250, "--max-nodes", min_v=1, max_v=500),
    _p("max_edges", "Maximum Graph Edges", "Bounded relationship edge cap.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 600, "--max-edges", min_v=1, max_v=1500),
    _p("max_path_depth", "Path Exploration Depth Cap", "Maximum hop length for bounded path search (1-5).", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.PROBE, 4, "--path-depth", min_v=1, max_v=5),
    _p("max_paths_returned", "Maximum Paths Returned", "Cap on distinct relationship paths per query.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.PROBE, 10, "--max-paths", min_v=1, max_v=25),
    _p("min_confidence", "Minimum Confidence Filter", "Filter edges below this normalized confidence threshold.", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.FILTER, 0.0, "--min-confidence", min_v=0.0, max_v=1.0),
    _p("max_confidence", "Maximum Confidence Filter", "Filter edges above this normalized confidence threshold.", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.FILTER, 1.0, "--max-confidence", min_v=0.0, max_v=1.0),
    _p("search_query", "Node / Entity Search Query", "Search matching canonical IDs, hostnames, IPs, URLs, APIs or providers.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, "", "--search"),
    _p("node_types", "Node Entity Types Filter", "Comma-separated node types to include (all = all).", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, "all", "--node-types"),
    _p("relationship_types", "Relationship Types Filter", "Comma-separated Stage 44/22 relationship types (all = all).", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, "all", "--rel-types"),
    _p("source_filter", "Source Tool / Provider Filter", "Filter nodes/edges originating from specific tools or providers.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, "", "--sources"),
    _p("snapshot_id", "Historical Snapshot ID", "Stage 45 snapshot identifier for point-in-time graph view.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, "", "--snapshot"),
    _p("historical_range_days", "Historical Lookback Days", "Bounded days window for temporal filtering.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 180, "--history-days", min_v=1, max_v=3650),
    _p("export_format", "Graph Export Format", "Default serialized export representation.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.OUTPUT, "json", "--fmt", allowed=["json", "csv_nodes", "csv_edges", "graphml", "markdown", "html"]),
    _p("export_max_records", "Export Record Limit", "Safety limit capping exported graph records.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.OUTPUT, 2500, "--export-limit", min_v=10, max_v=5000),

    # 34 Boolean Toggles (29 configurable + 5 locked mandatory guards)
    _p("include_inferred", "Include Inferred Relationships", "Display deterministically inferred edges with dashed non-color indicator.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--inferred"),
    _p("include_probable", "Include Probable Relationships", "Display probable/multi-signal edges.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--probable"),
    _p("include_unverified", "Include Unverified Relationships", "Display unverified observations marked explicitly uncertain.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--unverified"),
    _p("include_conflicting", "Include Conflicting Evidence Edges", "Display conflicting observations with warning visual style.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--conflicting"),
    _p("include_no_longer_observed", "Include No-Longer-Observed Overlay", "Show historical edges/nodes no longer seen in latest snapshot.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--no-longer-obs"),
    _p("include_tool_ecosystem", "Include Tool/Provider Ecosystem Nodes", "Expose tools, external providers and source provenance nodes.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, False, "--tool-ecosystem"),
    _p("include_evidence_refs", "Attach Evidence Trail References", "Include supporting/contradictory observation refs on every edge.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--evidence-refs"),
    _p("show_node_labels", "Show Node Labels", "Render concise sanitized labels beside graph nodes.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--node-labels"),
    _p("show_edge_labels", "Show Edge Relationship Labels", "Render relationship types on selected or active edges.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--edge-labels"),
    _p("show_confidence_badges", "Show Confidence & Provenance Badges", "Annotate nodes/edges with confidence labels.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--conf-badges"),
    _p("show_non_color_indicators", "Show Non-Color Visual Indicators", "Render line dash styles, pattern badges & text markers alongside colors.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--non-color-ui"),
    _p("enable_clustering", "Enable Controlled Visual Clustering", "Aggregate nodes according to cluster_by mode.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, False, "--cluster"),
    _p("collapse_low_value_obs", "Aggregate Low-Value Observations", "Avoid flooding graph with noisy raw observation leaves by default.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--collapse-obs"),
    _p("preserve_cluster_identities", "Preserve Underlying Canonical IDs in Clusters", "Keep canonical IDs & membership counts inspectable inside clusters.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--preserve-ids"),
    _p("enable_path_highlighting", "Enable Path Highlighting", "Allow two-node bounded path tracing and canvas highlighting.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--path-highlight"),
    _p("distinguish_direct_vs_multihop", "Distinguish Direct vs Multi-Hop Paths", "Label 1-hop direct connections separately from multi-hop paths.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--distinguish-hops"),
    _p("enable_historical_overlay", "Integrate Stage 45 Historical Overlay", "Allow snapshot timeline & diff overlays inside Graph Explorer.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--history-overlay"),
    _p("enable_stage7_fallback", "Include Stage 7 Attack Surface Graph", "Read traced Stage 7 attack_surface_nodes/edges for target scope.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--stage7"),
    _p("enable_stage22_merge", "Include Stage 22 Topology Graph", "Bridge Stage 22 topology relationships cleanly.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--stage22"),
    _p("enable_stage44_correlation", "Include Stage 44 Correlated Relationships", "Prioritize Stage 44 evidence-backed relationships & conflicts.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--stage44"),
    _p("enable_stage45_history", "Include Stage 45 Snapshot Deltas", "Attach Stage 45 presence & delta transitions cleanly.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--stage45"),
    _p("enable_annotations", "Enable Graph Annotations", "Allow personal non-evidential notes on nodes, edges, clusters & views.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--annotations"),
    _p("enable_saved_views", "Enable Saved Graph Views", "Allow saving, loading, editing & deleting personal graph views.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--saved-views"),
    _p("persist_layout_prefs", "Persist Visual Layout Preferences", "Store user layout & accessibility settings separately from facts.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--persist-prefs"),
    _p("enable_accessible_list_view", "Enable Accessible Node/Edge Table Fallback", "Expose accessible tabular graph explorer alongside canvas.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--accessible-table"),
    _p("enable_keyboard_navigation", "Enable Keyboard Graph Navigation", "Support arrow/tab/enter/+- shortcuts in Dashboard Graph Explorer.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--keyboard-nav"),
    _p("strict_scope_isolation", "Strict Target & Workspace Isolation", "Reject queries attempting cross-target/cross-workspace traversal.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TARGET, True, "--strict-scope"),
    _p("audit_graph_queries", "Audit Graph Queries & Mutations", "Record query and mutation audit events in viz_query_audits.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--audit"),
    _p("redact_secrets", "Redact Secrets in Nodes, Labels & Exports", "Scrub API keys/tokens/JWTs before rendering or exporting.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--redact"),
    _p("output_json", "Allow JSON Graph Export", "Enable redacted JSON graph export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-json"),
    _p("output_csv", "Allow CSV Edge/Node List Export", "Enable CSV formula-safe node/edge export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-csv"),
    _p("output_graphml", "Allow GraphML XML Export", "Enable standards-compliant XML GraphML export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-graphml"),
    _p("output_markdown", "Allow Markdown Summary Export", "Enable human-readable Markdown topology export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-md"),
    _p("output_html", "Allow Escaped HTML Report Export", "Enable XSS-escaped HTML graph report export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-html"),

    # 5 Locked Mandatory Safety Guards
    _p("require_evidence_provenance_edge", "Guard: Require Traceable Edge Evidence", "Mandatory guard ensuring every displayed edge links to real DB/correlation provenance.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-evidence"),
    _p("forbid_visual_proximity_fact_inference", "Guard: Visual Proximity Is Not Factual Relationship", "Mandatory guard prohibiting invented edges from visual proximity or shared clusters.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-no-fake-edge"),
    _p("enforce_target_scope_isolation", "Guard: Enforce Workspace & Target Scope Boundaries", "Mandatory guard blocking cross-target or unauthorized graph leakage.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-scope"),
    _p("forbid_active_network_fetching", "Guard: Zero Active Probing From Visualization", "Mandatory guard preventing graph rendering from triggering network requests to targets.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-passive-viz"),
    _p("redact_secrets_and_sanitize_labels", "Guard: Sanitize Graph Labels & Redact Credentials", "Mandatory guard scrubbing tokens and preventing XSS/CSV injection in graph labels.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-sanitize"),
]


def get_stage46_parameter_schema() -> ToolParameterSchema:
    params_dict = {d.parameter_id.split(".", 1)[1]: d for d in GRAPH_EXPLORER_PARAMETERS}
    b_cnt = sum(1 for d in GRAPH_EXPLORER_PARAMETERS if d.param_type == ParameterType.BOOLEAN)
    nb_cnt = len(GRAPH_EXPLORER_PARAMETERS) - b_cnt
    groups = sorted({d.group.value for d in GRAPH_EXPLORER_PARAMETERS})
    return ToolParameterSchema(
        tool_id="graph_explorer",
        tool_name="Attack Surface Graph Explorer (Stage 46)",
        version=GRAPH_EXPLORER_VERSION,
        parameters=params_dict,
        groups=groups,
        total_parameters=len(GRAPH_EXPLORER_PARAMETERS),
        boolean_count=b_cnt,
        non_boolean_count=nb_cnt,
        supported_count=len(GRAPH_EXPLORER_PARAMETERS),
        unsupported_count=0,
    )


def resolve_graph_config(
    *,
    profile: Optional[str] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
    persisted_config: Optional[Dict[str, Any]] = None,
) -> Tuple[GraphExplorerConfig, Dict[str, ResolvedGraphFlag], List[str]]:
    """Precedence resolver preserving omitted vs explicit OFF vs ON & locked safety guards."""
    schema = get_stage46_parameter_schema()
    resolved_flags: Dict[str, ResolvedGraphFlag] = {}
    warnings: List[str] = []
    values: Dict[str, Any] = {}

    prof_name = (profile or (explicit_overrides or {}).get("profile") or "overview_balanced").strip()
    if prof_name not in GRAPH_EXPLORER_PROFILES:
        warnings.append(f"Unknown graph profile '{prof_name}'; falling back to 'overview_balanced'.")
        prof_name = "overview_balanced"
    prof_vals = GRAPH_EXPLORER_PROFILES.get(prof_name, {})

    for key, pdef in schema.parameters.items():
        if key in MANDATORY_GRAPH_GUARDS:
            if explicit_overrides and (explicit_overrides.get(key) is False or explicit_overrides.get(f"graph_explorer.{key}") is False):
                raise ValueError(f"Mandatory safety guard '{key}' cannot be disabled.")
            values[key] = True
            resolved_flags[key] = ResolvedGraphFlag(key=key, value=True, source="mandatory_guard", locked=True)
            continue
        if explicit_overrides and key in explicit_overrides and explicit_overrides[key] is not None:
            val = explicit_overrides[key]
            src = "explicit_override"
        elif explicit_overrides and f"graph_explorer.{key}" in explicit_overrides and explicit_overrides[f"graph_explorer.{key}"] is not None:
            val = explicit_overrides[f"graph_explorer.{key}"]
            src = "explicit_override"
        elif key in prof_vals and prof_vals[key] is not None:
            val = prof_vals[key]
            src = "profile"
        elif persisted_config and key in persisted_config and persisted_config[key] is not None:
            val = persisted_config[key]
            src = "persisted_config"
        else:
            val = pdef.default
            src = "system_default"
        values[key] = val
        resolved_flags[key] = ResolvedGraphFlag(key=key, value=val, source=src, locked=False)

    values["profile"] = prof_name
    cfg = GraphExplorerConfig(**values, resolved_flags=resolved_flags)
    return cfg, resolved_flags, warnings
