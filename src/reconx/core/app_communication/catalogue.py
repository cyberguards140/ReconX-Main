"""
ReconX Stage 37 — Parameter Catalogue, Operating Profiles & Non-Overridable Privacy Safeguards.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from reconx.core.app_communication.models import (
    AmbiguousHandlingPolicy,
    AppCommConfig,
    ConfigValueSource,
    DuplicateRelationshipPolicy,
    EndpointMatchingPolicy,
    ResolvedFlag,
)
from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)


MANDATORY_PRIVACY_FLAGS = {
    "redact_secrets",
    "redact_dashboard_previews",
    "redact_exports",
    "safe_source_excerpts",
}


def _b(
    pid: str,
    name: str,
    group: ParameterGroup,
    desc: str,
    default: bool,
    flag: str,
    *,
    is_mandatory_guard: bool = False,
) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"app_communication.{pid}",
        tool_id="app_communication",
        name=name,
        short_flag=None,
        long_flag=flag,
        param_type=ParameterType.BOOLEAN,
        control=ParameterControl.TOGGLE,
        serialization=ParameterSerialization.BOOLEAN_EXPLICIT_VALUE,
        group=group,
        description=desc + (" [Mandatory privacy safeguard; cannot be disabled]" if is_mandatory_guard else ""),
        default=default,
        is_supported=True,
    )


def _int(pid: str, name: str, group: ParameterGroup, desc: str, default: int, min_v: float, max_v: float, flag: str) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"app_communication.{pid}",
        tool_id="app_communication",
        name=name,
        short_flag=None,
        long_flag=flag,
        param_type=ParameterType.INTEGER,
        control=ParameterControl.NUMBER,
        serialization=ParameterSerialization.FLAG_VALUE_SPACE,
        group=group,
        description=desc,
        default=default,
        min_value=min_v,
        max_value=max_v,
        is_supported=True,
    )


STAGE37_PROFILES: Dict[str, Dict[str, Any]] = {
    "passive_standard": {
        "description": "Default passive multi-stage frontend-to-backend communication mapping across Stages 24-36.",
        "enable_relationship_mapping": True,
        "enable_static_ref_ingestion": True,
        "enable_client_config_analysis": True,
        "enable_relative_url_resolution": True,
        "enable_dynamic_ref_analysis": True,
        "enable_application_grouping": True,
        "enable_third_party_classification": True,
        "enable_http_observation_correlation": True,
        "enable_spec_correlation": True,
        "enable_historical_comparison": True,
        "enable_host_matching": True,
        "enable_origin_matching": True,
        "enable_base_url_resolution": True,
        "enable_path_template_matching": True,
        "enable_method_matching": True,
        "enable_api_group_matching": True,
        "enable_spec_operation_matching": True,
        "allow_cancellation": True,
        "include_historical_edges": True,
        "include_inferred_edges": True,
        "include_third_party_relationships": True,
        "redact_secrets": True,
        "redact_dashboard_previews": True,
        "redact_exports": True,
        "safe_source_excerpts": True,
        "output_json": True,
        "output_markdown": True,
        "output_html": True,
        "output_csv": True,
        "include_provenance": True,
        "include_confidence": True,
        "include_source_locations": True,
        "include_historical_changes": True,
        "include_graph_relationships": True,
        "endpoint_matching_policy": "normalized_path_template",
    },
    "deep_frontend_correlation": {
        "description": "Deep extraction of clients, base URLs, relative resolution, dynamic templates, specs & parameter flows.",
        "enable_relationship_mapping": True,
        "enable_static_ref_ingestion": True,
        "enable_client_config_analysis": True,
        "enable_relative_url_resolution": True,
        "enable_dynamic_ref_analysis": True,
        "enable_application_grouping": True,
        "enable_third_party_classification": True,
        "enable_http_observation_correlation": True,
        "enable_spec_correlation": True,
        "enable_historical_comparison": True,
        "enable_host_matching": True,
        "enable_origin_matching": True,
        "enable_base_url_resolution": True,
        "enable_path_template_matching": True,
        "enable_method_matching": True,
        "enable_api_group_matching": True,
        "enable_spec_operation_matching": True,
        "allow_cancellation": True,
        "include_historical_edges": True,
        "include_inferred_edges": True,
        "include_third_party_relationships": True,
        "output_json": True,
        "output_markdown": True,
        "output_html": True,
        "output_csv": True,
        "include_provenance": True,
        "include_confidence": True,
        "include_source_locations": True,
        "include_historical_changes": True,
        "include_graph_relationships": True,
        "endpoint_matching_policy": "normalized_path_template",
    },
    "strict_origin_and_method": {
        "description": "Strict matching requiring exact origin, HTTP method, and path alignment while isolating ambiguous candidates.",
        "enable_relationship_mapping": True,
        "enable_static_ref_ingestion": True,
        "enable_client_config_analysis": True,
        "enable_relative_url_resolution": True,
        "enable_dynamic_ref_analysis": False,
        "enable_application_grouping": True,
        "enable_third_party_classification": True,
        "enable_http_observation_correlation": True,
        "enable_spec_correlation": True,
        "enable_historical_comparison": True,
        "enable_host_matching": True,
        "enable_origin_matching": True,
        "enable_base_url_resolution": True,
        "enable_path_template_matching": False,
        "enable_method_matching": True,
        "enable_api_group_matching": True,
        "enable_spec_operation_matching": True,
        "allow_cancellation": True,
        "include_historical_edges": True,
        "include_inferred_edges": False,
        "include_third_party_relationships": True,
        "output_json": True,
        "output_markdown": True,
        "output_html": True,
        "output_csv": False,
        "include_provenance": True,
        "include_confidence": True,
        "include_source_locations": True,
        "include_historical_changes": True,
        "include_graph_relationships": True,
        "endpoint_matching_policy": "strict_origin_method_path",
    },
    "third_party_audit": {
        "description": "Focuses on external SaaS, payment, analytics, auth, and CDN API calls originating in frontend bundles.",
        "enable_relationship_mapping": True,
        "enable_static_ref_ingestion": True,
        "enable_client_config_analysis": True,
        "enable_relative_url_resolution": False,
        "enable_dynamic_ref_analysis": True,
        "enable_application_grouping": True,
        "enable_third_party_classification": True,
        "enable_http_observation_correlation": True,
        "enable_spec_correlation": False,
        "enable_historical_comparison": True,
        "enable_host_matching": True,
        "enable_origin_matching": True,
        "enable_base_url_resolution": False,
        "enable_path_template_matching": True,
        "enable_method_matching": False,
        "enable_api_group_matching": True,
        "enable_spec_operation_matching": False,
        "allow_cancellation": True,
        "include_historical_edges": True,
        "include_inferred_edges": True,
        "include_third_party_relationships": True,
        "output_json": True,
        "output_markdown": True,
        "output_html": True,
        "output_csv": True,
        "include_provenance": True,
        "include_confidence": True,
        "include_source_locations": True,
        "include_historical_changes": True,
        "include_graph_relationships": True,
        "endpoint_matching_policy": "normalized_path_template",
    },
    "historical_evolution_audit": {
        "description": "Tracks frontend-to-backend communication snapshot evolution and temporal provenance deltas.",
        "enable_relationship_mapping": True,
        "enable_static_ref_ingestion": True,
        "enable_client_config_analysis": True,
        "enable_relative_url_resolution": True,
        "enable_dynamic_ref_analysis": True,
        "enable_application_grouping": True,
        "enable_third_party_classification": True,
        "enable_http_observation_correlation": True,
        "enable_spec_correlation": True,
        "enable_historical_comparison": True,
        "enable_host_matching": True,
        "enable_origin_matching": True,
        "enable_base_url_resolution": True,
        "enable_path_template_matching": True,
        "enable_method_matching": True,
        "enable_api_group_matching": True,
        "enable_spec_operation_matching": True,
        "allow_cancellation": True,
        "include_historical_edges": True,
        "include_inferred_edges": True,
        "include_third_party_relationships": True,
        "output_json": True,
        "output_markdown": True,
        "output_html": True,
        "output_csv": True,
        "include_provenance": True,
        "include_confidence": True,
        "include_source_locations": True,
        "include_historical_changes": True,
        "include_graph_relationships": True,
        "endpoint_matching_policy": "normalized_path_template",
    },
}


def build_stage37_parameter_definitions() -> List[ParameterDefinition]:
    """Authoritative list of all Stage 37 parameters."""
    return [
        ParameterDefinition(
            parameter_id="app_communication.profile",
            tool_id="app_communication",
            name="Execution Profile",
            short_flag="-p",
            long_flag="--profile",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            serialization=ParameterSerialization.FLAG_VALUE_SPACE,
            group=ParameterGroup.GENERAL,
            description="Stage 37 frontend-to-backend communication mapping profile.",
            default="passive_standard",
            allowed_values=list(STAGE37_PROFILES.keys()),
            is_supported=True,
        ),
        # Discovery (10 booleans)
        _b("enable_relationship_mapping", "Enable Relationship Mapping", ParameterGroup.DISCOVERY, "Master switch for Stage 37 communication mapping.", True, "--comm-map"),
        _b("enable_static_ref_ingestion", "Ingest Static JS & App References", ParameterGroup.DISCOVERY, "Ingest static endpoint references from Stages 30-33.", True, "--static-refs"),
        _b("enable_client_config_analysis", "Analyze API Client Configurations", ParameterGroup.DISCOVERY, "Extract Axios/Fetch/Angular client instances and configured baseURLs.", True, "--client-config"),
        _b("enable_relative_url_resolution", "Resolve Relative URLs", ParameterGroup.DISCOVERY, "Resolve relative frontend paths using client baseURLs or app origin.", True, "--resolve-relative"),
        _b("enable_dynamic_ref_analysis", "Analyze Dynamic URL Constructions", ParameterGroup.DISCOVERY, "Classify template literals and concatenations retaining uncertainty cleanly.", True, "--dynamic-refs"),
        _b("enable_application_grouping", "Enable Application-to-API Grouping", ParameterGroup.DISCOVERY, "Associate applications with Stage 34 backend API groups and service types.", True, "--app-grouping"),
        _b("enable_third_party_classification", "Classify Third-Party APIs", ParameterGroup.DISCOVERY, "Identify external payment/auth/analytics/CDN API references conservatively.", True, "--classify-third-party"),
        _b("enable_http_observation_correlation", "Correlate HTTP Observations", ParameterGroup.DISCOVERY, "Corroborate relationships with existing Stage 24 HTTP observations passively.", True, "--correlate-http"),
        _b("enable_spec_correlation", "Correlate OpenAPI/Swagger Specs", ParameterGroup.DISCOVERY, "Link frontend calls to Stage 35 documented OpenAPI/Swagger operations.", True, "--correlate-specs"),
        _b("enable_historical_comparison", "Enable Historical Comparison", ParameterGroup.OUTPUT, "Create SHA-256 communication snapshots and temporal delta ledgers.", True, "--history"),
        # Matching (3 non-booleans + 7 booleans)
        ParameterDefinition(
            parameter_id="app_communication.endpoint_matching_policy",
            tool_id="app_communication",
            name="Endpoint Matching Policy",
            long_flag="--match-policy",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.FILTER,
            description="Strictness when aligning frontend paths against backend endpoints.",
            default="normalized_path_template",
            allowed_values=[e.value for e in EndpointMatchingPolicy],
            is_supported=True,
        ),
        _b("enable_host_matching", "Match Host Identity", ParameterGroup.FILTER, "Enforce host alignment using IDN-normalized hostnames.", True, "--match-host"),
        _b("enable_origin_matching", "Match Origin Boundary", ParameterGroup.FILTER, "Respect scheme/host/port origin boundaries without merging distinct ports.", True, "--match-origin"),
        _b("enable_base_url_resolution", "Resolve Against Client Base URL", ParameterGroup.FILTER, "Resolve client relative paths using detected configured baseURL.", True, "--match-base-url"),
        _b("enable_path_template_matching", "Match Path Parameter Templates", ParameterGroup.FILTER, "Align concrete JS calls like /v1/users/42 with /v1/users/{id}.", True, "--match-path-templates"),
        _b("enable_method_matching", "Match HTTP Methods", ParameterGroup.FILTER, "Factor HTTP methods into exact vs method-mismatch relationship verdicts.", True, "--match-method"),
        _b("enable_api_group_matching", "Correlate Backend API Groups", ParameterGroup.FILTER, "Group endpoint relationships into Stage 34 backend service groups.", True, "--match-api-group"),
        _b("enable_spec_operation_matching", "Match Spec Operation IDs", ParameterGroup.FILTER, "Associate Stage 35 operationId metadata onto matched links.", True, "--match-spec-op"),
        ParameterDefinition(
            parameter_id="app_communication.min_confidence_threshold",
            tool_id="app_communication",
            name="Min Confidence Threshold",
            long_flag="--min-confidence",
            param_type=ParameterType.DECIMAL,
            control=ParameterControl.NUMBER,
            group=ParameterGroup.FILTER,
            description="Minimum confidence threshold for reporting non-unmatched relationships.",
            default=0.25,
            min_value=0.0,
            max_value=1.0,
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="app_communication.ambiguous_match_handling",
            tool_id="app_communication",
            name="Ambiguous Match Handling",
            long_flag="--ambiguous-policy",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.ADVANCED,
            description="How multiple competing backend/base-URL candidates are handled.",
            default="preserve_separate_ambiguous",
            allowed_values=[e.value for e in AmbiguousHandlingPolicy],
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="app_communication.duplicate_relationship_handling",
            tool_id="app_communication",
            name="Duplicate Relationship Policy",
            long_flag="--duplicate-policy",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.ADVANCED,
            description="Deduplicate identical relationships while accumulating provenance vs keeping all.",
            default="merge_identical_keep_evidence",
            allowed_values=[e.value for e in DuplicateRelationshipPolicy],
            is_supported=True,
        ),
        # Dynamic reference processing & bounds (7 non-booleans + 1 boolean)
        _int("max_expression_depth", "Max Expression Depth", ParameterGroup.ADVANCED, "Maximum JS expression nesting depth analyzed.", 12, 1, 64, "--max-expr-depth"),
        _int("max_resolved_fragments", "Max Resolved Fragments", ParameterGroup.ADVANCED, "Cap on resolved fragments retained per template expression.", 200, 10, 5000, "--max-fragments"),
        _int("max_source_references", "Max Source References", ParameterGroup.TIMING, "Maximum upstream endpoint/resource references ingested per session.", 2000, 50, 50000, "--max-source-refs"),
        _int("max_call_sites_per_asset", "Max Call Sites Per Asset", ParameterGroup.TIMING, "Upper bound on static API call sites extracted per frontend asset.", 500, 10, 5000, "--max-call-sites"),
        _int("max_relationships_per_app", "Max Relationships Per App", ParameterGroup.TIMING, "Upper bound on communication relationships tracked per application.", 2500, 50, 25000, "--max-rels-app"),
        _int("max_graph_expansion", "Max Graph Expansion Nodes", ParameterGroup.ADVANCED, "Upper bound on graph expansion breadth.", 500, 20, 5000, "--max-graph-expansion"),
        ParameterDefinition(
            parameter_id="app_communication.processing_timeout_seconds",
            tool_id="app_communication",
            name="Processing Timeout (sec)",
            long_flag="--timeout",
            param_type=ParameterType.DECIMAL,
            control=ParameterControl.NUMBER,
            group=ParameterGroup.TIMING,
            description="Maximum soft processing duration for mapping correlation.",
            default=30.0,
            min_value=1.0,
            max_value=600.0,
            is_supported=True,
        ),
        _b("allow_cancellation", "Allow Session Cancellation", ParameterGroup.GENERAL, "Enable cooperative cancellation checkpoints during ingestion & correlation.", True, "--allow-cancel"),
        # Graph controls (4 non-booleans + 3 booleans)
        _int("max_graph_nodes", "Max Graph Nodes", ParameterGroup.OUTPUT, "Upper bound on nodes projected into Stage 22 graph.", 400, 20, 5000, "--max-graph-nodes"),
        _int("max_graph_edges", "Max Graph Edges", ParameterGroup.OUTPUT, "Upper bound on edges projected into Stage 22 graph.", 1000, 20, 10000, "--max-graph-edges"),
        _int("max_traversal_depth", "Max Graph Traversal Depth", ParameterGroup.OUTPUT, "Maximum neighborhood traversal hop depth.", 4, 1, 8, "--max-depth"),
        _b("include_historical_edges", "Include Historical Graph Edges", ParameterGroup.OUTPUT, "Project historical-only edges into topology graph.", True, "--graph-historical"),
        _b("include_inferred_edges", "Include Inferred Graph Edges", ParameterGroup.OUTPUT, "Project statically inferred edges into topology graph.", True, "--graph-inferred"),
        _b("include_third_party_relationships", "Include Third-Party Graph Links", ParameterGroup.OUTPUT, "Project third-party API nodes & edges into topology graph.", True, "--graph-third-party"),
        ParameterDefinition(
            parameter_id="app_communication.graph_min_confidence",
            tool_id="app_communication",
            name="Graph Min Confidence",
            long_flag="--graph-min-conf",
            param_type=ParameterType.DECIMAL,
            control=ParameterControl.NUMBER,
            group=ParameterGroup.FILTER,
            description="Minimum relationship confidence required for Stage 22 graph projection.",
            default=0.25,
            min_value=0.0,
            max_value=1.0,
            is_supported=True,
        ),
        # Privacy and security controls (4 mandatory guard booleans + 3 non-booleans)
        _b("redact_secrets", "Mandatory Secret Redaction", ParameterGroup.ADVANCED, "Redact tokens, Authorization headers, cookies & credentials from configs and calls.", True, "--redact-secrets", is_mandatory_guard=True),
        ParameterDefinition(
            parameter_id="app_communication.sensitive_header_names",
            tool_id="app_communication",
            name="Sensitive Header Catalogue",
            long_flag="--sensitive-header",
            param_type=ParameterType.STRING_LIST,
            control=ParameterControl.REPEATABLE_INPUT,
            serialization=ParameterSerialization.COMMA_SEPARATED,
            group=ParameterGroup.ADVANCED,
            description="Additional custom header names flagged sensitive (names only stored).",
            default=None,
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="app_communication.sensitive_parameter_names",
            tool_id="app_communication",
            name="Sensitive Parameter Catalogue",
            long_flag="--sensitive-param",
            param_type=ParameterType.STRING_LIST,
            control=ParameterControl.REPEATABLE_INPUT,
            serialization=ParameterSerialization.COMMA_SEPARATED,
            group=ParameterGroup.ADVANCED,
            description="Additional custom parameter names flagged for redacted flow views.",
            default=None,
            is_supported=True,
        ),
        _b("redact_dashboard_previews", "Redacted Dashboard Previews", ParameterGroup.ADVANCED, "Force redaction & HTML escaping in Dashboard V2 communication views.", True, "--redact-dashboard", is_mandatory_guard=True),
        _b("redact_exports", "Redacted Export Payloads", ParameterGroup.ADVANCED, "Force secret redaction across JSON, Markdown, HTML & CSV exports.", True, "--redact-exports", is_mandatory_guard=True),
        _b("safe_source_excerpts", "Safe Source-Code Excerpts", ParameterGroup.ADVANCED, "Strip embedded credentials & control chars from JS call-site excerpts.", True, "--safe-excerpts", is_mandatory_guard=True),
        _int("max_evidence_excerpt_length", "Max Evidence Excerpt Length", ParameterGroup.ADVANCED, "Maximum character length retained for sanitized call-site snippets.", 240, 32, 2000, "--max-excerpt-len"),
        # Output controls (9 booleans)
        _b("output_json", "Enable JSON Output", ParameterGroup.OUTPUT, "Allow JSON serialization & export of communication maps.", True, "--out-json"),
        _b("output_markdown", "Enable Markdown Output", ParameterGroup.OUTPUT, "Allow Markdown report export.", True, "--out-md"),
        _b("output_html", "Enable HTML Output", ParameterGroup.OUTPUT, "Allow HTML-escaped report export.", True, "--out-html"),
        _b("output_csv", "Enable CSV Output", ParameterGroup.OUTPUT, "Allow formula-safe CSV relationship export.", True, "--out-csv"),
        _b("include_provenance", "Include Source Provenance", ParameterGroup.OUTPUT, "Include stage attribution and matching rule trails in outputs.", True, "--include-provenance"),
        _b("include_confidence", "Include Confidence Metadata", ParameterGroup.OUTPUT, "Include numerical & categorical confidence ratings in outputs.", True, "--include-confidence"),
        _b("include_source_locations", "Include Source Locations", ParameterGroup.OUTPUT, "Include sanitized script URLs and source line numbers in exports.", True, "--include-sources"),
        _b("include_historical_changes", "Include Historical Changes", ParameterGroup.OUTPUT, "Include snapshot deltas in communication reports.", True, "--include-history"),
        _b("include_graph_relationships", "Include Graph Projection", ParameterGroup.OUTPUT, "Project relationships into Stage 22 topology graph & return graph metrics.", True, "--include-graph"),
    ]


def get_stage37_parameter_schema() -> ToolParameterSchema:
    defs = build_stage37_parameter_definitions()
    param_map: Dict[str, ParameterDefinition] = {}
    groups = set()
    bool_cnt = 0
    sup_cnt = 0
    for p in defs:
        short_key = p.parameter_id.split(".", 1)[-1]
        param_map[short_key] = p
        groups.add(p.group.value)
        if p.param_type == ParameterType.BOOLEAN:
            bool_cnt += 1
        if p.is_supported:
            sup_cnt += 1
    return ToolParameterSchema(
        tool_id="app_communication",
        tool_name="App Communication Mapping",
        version="3.7.0",
        is_retired=False,
        parameters=param_map,
        groups=sorted(groups),
        total_parameters=len(param_map),
        boolean_count=bool_cnt,
        non_boolean_count=len(param_map) - bool_cnt,
        supported_count=sup_cnt,
        unsupported_count=len(param_map) - sup_cnt,
    )


def resolve_stage37_config(
    raw_config: Optional[AppCommConfig] = None,
    *,
    profile: Optional[str] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
) -> Tuple[AppCommConfig, Dict[str, ResolvedFlag], List[str]]:
    """Resolve tri-state flags cleanly while enforcing non-overridable privacy guards."""
    base_cfg = raw_config.model_copy(deep=True) if raw_config else AppCommConfig()
    prof_name = profile or base_cfg.profile or "passive_standard"
    if prof_name not in STAGE37_PROFILES:
        raise ValueError(f"Unknown Stage 37 profile '{prof_name}'. Available: {', '.join(STAGE37_PROFILES)}")

    prof_defaults = STAGE37_PROFILES[prof_name]
    overrides = dict(explicit_overrides or {})
    warnings: List[str] = []
    resolved_flags: Dict[str, ResolvedFlag] = {}

    schema = get_stage37_parameter_schema()
    bool_fields = [k for k, p in schema.parameters.items() if p.param_type == ParameterType.BOOLEAN]

    for field in bool_fields:
        if field in overrides and overrides[field] is not None:
            requested = bool(overrides[field])
            if field in MANDATORY_PRIVACY_FLAGS and requested is False:
                val = True
                src = ConfigValueSource.EXPLICITLY_ON
                warnings.append(f"Mandatory privacy safeguard '{field}' cannot be disabled; enforced ON.")
            else:
                val = requested
                src = ConfigValueSource.EXPLICITLY_ON if val else ConfigValueSource.EXPLICITLY_OFF
        elif getattr(base_cfg, field, None) is not None:
            requested = bool(getattr(base_cfg, field))
            if field in MANDATORY_PRIVACY_FLAGS and requested is False:
                val = True
                src = ConfigValueSource.EXPLICITLY_ON
                warnings.append(f"Mandatory privacy safeguard '{field}' cannot be disabled; enforced ON.")
            else:
                val = requested
                src = ConfigValueSource.EXPLICITLY_ON if val else ConfigValueSource.EXPLICITLY_OFF
        else:
            default_bool = bool(prof_defaults.get(field, schema.parameters[field].default or False))
            val = True if field in MANDATORY_PRIVACY_FLAGS else default_bool
            src = ConfigValueSource.INHERITED_DEFAULT

        setattr(base_cfg, field, val)
        resolved_flags[field] = ResolvedFlag(param_id=f"app_communication.{field}", value=val, source=src)

    base_cfg.profile = prof_name
    if "endpoint_matching_policy" not in overrides and "endpoint_matching_policy" in prof_defaults:
        base_cfg.endpoint_matching_policy = EndpointMatchingPolicy(prof_defaults["endpoint_matching_policy"])
    for k, v in overrides.items():
        if k not in bool_fields and v is not None and hasattr(base_cfg, k):
            setattr(base_cfg, k, v)

    base_cfg.resolved_flags = resolved_flags
    return base_cfg, resolved_flags, warnings


def _register_stage37_subsystem() -> None:
    try:
        from reconx.core.parameters.registry import parameter_registry

        parameter_registry.register_subsystem_schema(get_stage37_parameter_schema())
    except Exception:
        pass


_register_stage37_subsystem()
