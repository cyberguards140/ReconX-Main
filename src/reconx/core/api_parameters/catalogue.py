"""
ReconX Stage 36 — Universal Parameter Catalogue, Reusable Semantic Taxonomy,
Profiles & Non-Overridable Mandatory Redaction Resolver.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from reconx.core.api_parameters.models import (
    CaseComparisonPolicy,
    ConfigValueSource,
    DuplicateHandlingPolicy,
    ParameterConfig,
    QueryDecodingPolicy,
    ResolvedFlag,
    SemanticCategory,
    UnicodeNormalizationPolicy,
)
from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)


SEMANTIC_CATEGORY_CATALOGUE: Dict[SemanticCategory, set[str]] = {
    SemanticCategory.PAGINATION: {"page", "per_page", "pagesize", "page_size", "limit", "offset", "start", "count", "take", "skip"},
    SemanticCategory.SORTING: {"sort", "sort_by", "sortby", "order", "order_by", "orderby", "dir", "direction", "asc", "desc"},
    SemanticCategory.FILTERING: {"filter", "filters", "where", "status", "category", "type", "tag", "tags", "from", "to", "since", "until"},
    SemanticCategory.SEARCH: {"q", "query", "search", "keyword", "keywords", "term", "terms", "find", "match"},
    SemanticCategory.LOCALE_TIMEZONE: {"lang", "language", "locale", "tz", "timezone", "region", "country", "currency"},
    SemanticCategory.VERSIONING: {"v", "ver", "version", "api_version", "apiversion", "api-version"},
    SemanticCategory.CURSOR_CONTINUATION: {"cursor", "next_cursor", "prev_cursor", "next_token", "page_token", "after", "before", "continuation"},
    SemanticCategory.AUTHENTICATION: {"authorization", "api_key", "apikey", "token", "access_token", "refresh_token", "id_token", "client_secret", "signature", "sig"},
    SemanticCategory.SESSION: {"session", "sessionid", "session_id", "sid", "csrf", "xsrf", "_csrf", "state", "nonce"},
    SemanticCategory.IDENTIFIER: {"id", "user_id", "uid", "account_id", "org_id", "tenant_id", "project_id", "item_id", "uuid", "slug"},
}


def classify_semantic_category(
    normalized_name: str,
    *,
    location: Optional[str] = None,
) -> Tuple[SemanticCategory, float]:
    """
    Descriptive heuristic classification for reusable parameter grouping.
    Never infers server-side behavior beyond descriptive naming similarity.
    """
    low = (normalized_name or "").strip().lower()
    # Strip bracket/dot tails for top-level lookup (e.g. filter[status] -> filter)
    base_token = low.split("[")[0].split(".")[0].strip()
    for cat, words in SEMANTIC_CATEGORY_CATALOGUE.items():
        if low in words or base_token in words:
            conf = 0.78 if low in words else 0.65
            return cat, conf
    if low.endswith("_id") or low.endswith("id") and len(low) > 2:
        return SemanticCategory.IDENTIFIER, 0.55
    return SemanticCategory.UNKNOWN, 0.30


MANDATORY_REDACTION_FLAGS = {
    "redact_query_values",
    "redact_header_values",
    "redact_cookie_values",
    "redact_example_values",
    "redact_body_examples",
}


STAGE36_PROFILES: Dict[str, Dict[str, Any]] = {
    "passive_standard": {
        "description": "Default local-first parameter ingestion across Stages 24–35 with mandatory secret redaction and ambiguity preservation.",
        "enable_parameter_intelligence": True,
        "enable_query_string_extraction": True,
        "enable_js_parameter_extraction": True,
        "enable_spec_parameter_extraction": True,
        "enable_html_form_extraction": True,
        "enable_http_metadata_correlation": True,
        "enable_graphql_extraction": True,
        "enable_historical_ingestion": True,
        "enable_array_notation": True,
        "enable_nested_key_notation": True,
        "enable_sensitivity_classification": True,
        "enable_type_normalization": True,
        "enable_requiredness_inference": True,
        "enable_unknown_classification": True,
        "enable_method_matching": True,
        "enable_location_matching": True,
        "enable_structural_path_matching": True,
        "enable_type_conflict_detection": True,
        "enable_ambiguity_preservation": True,
        "enable_history_comparison": True,
        "enable_snapshot_creation": True,
        "enable_renamed_candidate_detection": True,
        "include_provenance": True,
        "include_source_locations": True,
        "include_confidence": True,
        "include_change_history": True,
        "redact_query_values": True,
        "redact_header_values": True,
        "redact_cookie_values": True,
        "redact_example_values": True,
        "redact_body_examples": True,
        "case_comparison_policy": "case_insensitive_key",
    },
    "deep_cross_stage": {
        "description": "Full cross-stage extraction across specs, deep body schemas, JS AST/URLSearchParams, forms, GraphQL & history.",
        "enable_parameter_intelligence": True,
        "enable_query_string_extraction": True,
        "enable_js_parameter_extraction": True,
        "enable_spec_parameter_extraction": True,
        "enable_html_form_extraction": True,
        "enable_http_metadata_correlation": True,
        "enable_graphql_extraction": True,
        "enable_historical_ingestion": True,
        "enable_array_notation": True,
        "enable_nested_key_notation": True,
        "enable_sensitivity_classification": True,
        "enable_type_normalization": True,
        "enable_requiredness_inference": True,
        "enable_unknown_classification": True,
        "enable_method_matching": True,
        "enable_location_matching": True,
        "enable_structural_path_matching": True,
        "enable_type_conflict_detection": True,
        "enable_ambiguity_preservation": True,
        "enable_history_comparison": True,
        "enable_snapshot_creation": True,
        "enable_renamed_candidate_detection": True,
        "include_provenance": True,
        "include_source_locations": True,
        "include_confidence": True,
        "include_change_history": True,
        "redact_query_values": True,
        "redact_header_values": True,
        "redact_cookie_values": True,
        "redact_example_values": True,
        "redact_body_examples": True,
        "case_comparison_policy": "case_insensitive_key",
    },
    "strict_case_sensitive": {
        "description": "Preserves exact key casing during normalization & correlation with strict single-pass URL decoding.",
        "enable_parameter_intelligence": True,
        "enable_query_string_extraction": True,
        "enable_js_parameter_extraction": True,
        "enable_spec_parameter_extraction": True,
        "enable_html_form_extraction": True,
        "enable_http_metadata_correlation": True,
        "enable_graphql_extraction": True,
        "enable_historical_ingestion": True,
        "enable_array_notation": True,
        "enable_nested_key_notation": True,
        "enable_sensitivity_classification": True,
        "enable_type_normalization": True,
        "enable_requiredness_inference": True,
        "enable_unknown_classification": True,
        "enable_method_matching": True,
        "enable_location_matching": True,
        "enable_structural_path_matching": True,
        "enable_type_conflict_detection": True,
        "enable_ambiguity_preservation": True,
        "enable_history_comparison": True,
        "enable_snapshot_creation": True,
        "enable_renamed_candidate_detection": False,
        "include_provenance": True,
        "include_source_locations": True,
        "include_confidence": True,
        "include_change_history": True,
        "redact_query_values": True,
        "redact_header_values": True,
        "redact_cookie_values": True,
        "redact_example_values": True,
        "redact_body_examples": True,
        "case_comparison_policy": "case_sensitive",
    },
    "spec_and_js_audit": {
        "description": "Focuses on OpenAPI/Swagger documented schemas vs JavaScript client references to surface conflicts.",
        "enable_parameter_intelligence": True,
        "enable_query_string_extraction": True,
        "enable_js_parameter_extraction": True,
        "enable_spec_parameter_extraction": True,
        "enable_html_form_extraction": False,
        "enable_http_metadata_correlation": False,
        "enable_graphql_extraction": True,
        "enable_historical_ingestion": False,
        "enable_array_notation": True,
        "enable_nested_key_notation": True,
        "enable_sensitivity_classification": True,
        "enable_type_normalization": True,
        "enable_requiredness_inference": False,
        "enable_unknown_classification": True,
        "enable_method_matching": True,
        "enable_location_matching": True,
        "enable_structural_path_matching": True,
        "enable_type_conflict_detection": True,
        "enable_ambiguity_preservation": True,
        "enable_history_comparison": True,
        "enable_snapshot_creation": True,
        "enable_renamed_candidate_detection": True,
        "include_provenance": True,
        "include_source_locations": True,
        "include_confidence": True,
        "include_change_history": True,
        "redact_query_values": True,
        "redact_header_values": True,
        "redact_cookie_values": True,
        "redact_example_values": True,
        "redact_body_examples": True,
        "case_comparison_policy": "case_insensitive_key",
    },
    "historical_drift_audit": {
        "description": "Emphasizes temporal snapshot ingestion, archive URL query strings, and renamed-parameter candidate tracking.",
        "enable_parameter_intelligence": True,
        "enable_query_string_extraction": True,
        "enable_js_parameter_extraction": True,
        "enable_spec_parameter_extraction": True,
        "enable_html_form_extraction": True,
        "enable_http_metadata_correlation": True,
        "enable_graphql_extraction": True,
        "enable_historical_ingestion": True,
        "enable_array_notation": True,
        "enable_nested_key_notation": True,
        "enable_sensitivity_classification": True,
        "enable_type_normalization": True,
        "enable_requiredness_inference": True,
        "enable_unknown_classification": True,
        "enable_method_matching": True,
        "enable_location_matching": True,
        "enable_structural_path_matching": True,
        "enable_type_conflict_detection": True,
        "enable_ambiguity_preservation": True,
        "enable_history_comparison": True,
        "enable_snapshot_creation": True,
        "enable_renamed_candidate_detection": True,
        "include_provenance": True,
        "include_source_locations": True,
        "include_confidence": True,
        "include_change_history": True,
        "redact_query_values": True,
        "redact_header_values": True,
        "redact_cookie_values": True,
        "redact_example_values": True,
        "redact_body_examples": True,
        "case_comparison_policy": "case_insensitive_key",
    },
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
        parameter_id=f"api_parameters.{pid}",
        tool_id="api_parameters",
        name=name,
        short_flag=None,
        long_flag=flag,
        param_type=ParameterType.BOOLEAN,
        control=ParameterControl.TOGGLE,
        serialization=ParameterSerialization.BOOLEAN_EXPLICIT_VALUE,
        group=group,
        description=desc + (" [Mandatory security control; cannot be disabled]" if is_mandatory_guard else ""),
        default=default,
        is_supported=True,
    )


def _int(pid: str, name: str, group: ParameterGroup, desc: str, default: int, min_v: float, max_v: float, flag: str) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"api_parameters.{pid}",
        tool_id="api_parameters",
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


def build_stage36_parameter_definitions() -> List[ParameterDefinition]:
    """Authoritative list of all Stage 36 parameters across Discovery, Normalization, Classification, Correlation, Redaction, History & Output."""
    return [
        ParameterDefinition(
            parameter_id="api_parameters.profile",
            tool_id="api_parameters",
            name="Execution Profile",
            short_flag="-p",
            long_flag="--profile",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            serialization=ParameterSerialization.FLAG_VALUE_SPACE,
            group=ParameterGroup.GENERAL,
            description="Stage 36 parameter intelligence operating profile.",
            default="passive_standard",
            allowed_values=list(STAGE36_PROFILES.keys()),
            is_supported=True,
        ),
        # 15.1 Discovery Controls (8 booleans)
        _b("enable_parameter_intelligence", "Enable Parameter Intelligence", ParameterGroup.DISCOVERY, "Master switch for Stage 36 parameter discovery and correlation.", True, "--param-intel"),
        _b("enable_query_string_extraction", "Extract Query-String Parameters", ParameterGroup.DISCOVERY, "Parse URL query strings preserving ordering and repeated keys.", True, "--query-strings"),
        _b("enable_js_parameter_extraction", "Extract JS Parameters", ParameterGroup.DISCOVERY, "Ingest Stage 33 JS AST parameters, URLSearchParams, FormData, and template literals.", True, "--js-params"),
        _b("enable_spec_parameter_extraction", "Extract Specification Parameters", ParameterGroup.DISCOVERY, "Ingest OpenAPI/Swagger parameters and nested request/response schemas from Stage 35.", True, "--spec-params"),
        _b("enable_html_form_extraction", "Extract HTML Form Fields", ParameterGroup.DISCOVERY, "Ingest Stage 25/30 HTML form field names without form submission.", True, "--form-params"),
        _b("enable_http_metadata_correlation", "Correlate HTTP Metadata", ParameterGroup.DISCOVERY, "Ingest Stage 24 headers, cookies, and observed URLs passively.", True, "--http-meta"),
        _b("enable_graphql_extraction", "Extract GraphQL Variables & Args", ParameterGroup.DISCOVERY, "Parse static GraphQL query/mutation variables and field arguments without introspection.", True, "--graphql-params"),
        _b("enable_historical_ingestion", "Ingest Historical URL Parameters", ParameterGroup.DISCOVERY, "Ingest Stage 27 archive URLs and historical query parameter summaries.", True, "--historical-params"),
        # 15.2 Normalization Controls
        ParameterDefinition(
            parameter_id="api_parameters.query_decoding_policy",
            tool_id="api_parameters",
            name="Query Decoding Policy",
            long_flag="--query-decoding",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.GENERAL,
            description="Percent-decoding strategy for query-string names.",
            default="safe_utf8",
            allowed_values=[e.value for e in QueryDecodingPolicy],
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="api_parameters.unicode_normalization_policy",
            tool_id="api_parameters",
            name="Unicode Normalization Policy",
            long_flag="--unicode-norm",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.GENERAL,
            description="Unicode canonical normalization mode (NFC, NFKC, none).",
            default="NFC",
            allowed_values=[e.value for e in UnicodeNormalizationPolicy],
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="api_parameters.case_comparison_policy",
            tool_id="api_parameters",
            name="Key Casing Comparison Policy",
            long_flag="--case-policy",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.FILTER,
            description="Whether comparison keys preserve or fold character case (original name is always kept).",
            default="case_insensitive_key",
            allowed_values=[e.value for e in CaseComparisonPolicy],
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="api_parameters.duplicate_handling_policy",
            tool_id="api_parameters",
            name="Duplicate Parameter Policy",
            long_flag="--duplicate-policy",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.FILTER,
            description="How repeated identical or differing query parameters are recorded.",
            default="preserve_all_occurrences",
            allowed_values=[e.value for e in DuplicateHandlingPolicy],
            is_supported=True,
        ),
        _b("enable_array_notation", "Recognize Array Notation (items[])", ParameterGroup.GENERAL, "Recognize bracketed array keys such as items[] cleanly.", True, "--array-notation"),
        _b("enable_nested_key_notation", "Recognize Nested Keys (a[b]/a.b)", ParameterGroup.GENERAL, "Recognize structured bracket and dotted key notations.", True, "--nested-notation"),
        _int("max_structural_path_depth", "Max Structural Path Depth", ParameterGroup.ADVANCED, "Maximum nested object property traversal depth.", 16, 2, 64, "--max-depth"),
        _int("max_parameters_per_endpoint", "Max Parameters Per Endpoint", ParameterGroup.TIMING, "Bound on distinct parameter records tracked per endpoint.", 250, 10, 5000, "--max-params-endpoint"),
        _int("max_occurrences_per_document", "Max Occurrences Per Source", ParameterGroup.TIMING, "Bound on raw occurrences processed per source document.", 5000, 50, 50000, "--max-occurrences"),
        # 15.3 Classification Controls
        _b("enable_sensitivity_classification", "Classify Sensitive Names", ParameterGroup.ADVANCED, "Apply conservative heuristic sensitivity classification to parameter names.", True, "--classify-sensitivity"),
        _b("enable_type_normalization", "Normalize Structural Types", ParameterGroup.GENERAL, "Normalize declared schema types & formats into canonical structural types.", True, "--normalize-types"),
        _b("enable_requiredness_inference", "Evaluate Requiredness Metadata", ParameterGroup.GENERAL, "Distinguish explicit requiredness from inferred/unknown states.", True, "--infer-required"),
        _b("enable_unknown_classification", "Retain Explicit Unknown States", ParameterGroup.GENERAL, "Record UNKNOWN explicitly rather than guessing ambiguous types/provenance.", True, "--retain-unknown"),
        ParameterDefinition(
            parameter_id="api_parameters.min_confidence_threshold",
            tool_id="api_parameters",
            name="Min Confidence Threshold",
            long_flag="--min-confidence",
            param_type=ParameterType.DECIMAL,
            control=ParameterControl.NUMBER,
            group=ParameterGroup.FILTER,
            description="Minimum confidence score threshold for correlation matches.",
            default=0.25,
            min_value=0.0,
            max_value=1.0,
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="api_parameters.custom_sensitive_names",
            tool_id="api_parameters",
            name="Custom Sensitive Names",
            long_flag="--sensitive-name",
            param_type=ParameterType.STRING_LIST,
            control=ParameterControl.REPEATABLE_INPUT,
            serialization=ParameterSerialization.COMMA_SEPARATED,
            group=ParameterGroup.ADVANCED,
            description="Additional custom parameter names flagged as potentially sensitive.",
            default=None,
            is_supported=True,
        ),
        # 15.4 Correlation Controls
        _b("enable_method_matching", "Match HTTP Method on Correlation", ParameterGroup.FILTER, "Enforce HTTP method compatibility during cross-source correlation.", True, "--match-method"),
        _b("enable_location_matching", "Match Location on Correlation", ParameterGroup.FILTER, "Track location alignment and surface location conflicts.", True, "--match-location"),
        _b("enable_structural_path_matching", "Match Structural Paths", ParameterGroup.FILTER, "Correlate nested dot/bracket body property paths accurately.", True, "--match-path"),
        _b("enable_type_conflict_detection", "Detect Type & Requiredness Conflicts", ParameterGroup.FILTER, "Identify conflicts between documented specs and observed/JS evidence.", True, "--detect-conflicts"),
        _b("enable_ambiguity_preservation", "Preserve Ambiguous Matches Separately", ParameterGroup.ADVANCED, "Never auto-merge multi-candidate ambiguous parameter matches.", True, "--preserve-ambiguity"),
        # 15.5 Redaction Controls (Mandatory non-overridable protections)
        _b("redact_query_values", "Redact Query-String Values", ParameterGroup.ADVANCED, "Mandatory redaction of captured URL query values.", True, "--redact-query", is_mandatory_guard=True),
        _b("redact_header_values", "Redact Header Values", ParameterGroup.ADVANCED, "Mandatory redaction of captured request/response header values.", True, "--redact-headers", is_mandatory_guard=True),
        _b("redact_cookie_values", "Redact Cookie Values", ParameterGroup.ADVANCED, "Mandatory redaction of cookie values in inventory, logs & exports.", True, "--redact-cookies", is_mandatory_guard=True),
        _b("redact_example_values", "Redact Example Values", ParameterGroup.ADVANCED, "Mandatory redaction of sensitive parameter examples & defaults.", True, "--redact-examples", is_mandatory_guard=True),
        _b("redact_body_examples", "Redact Request-Body Examples", ParameterGroup.ADVANCED, "Mandatory redaction of sensitive body payload examples.", True, "--redact-body-examples", is_mandatory_guard=True),
        # 15.6 Historical Controls
        _b("enable_history_comparison", "Enable Historical Comparison", ParameterGroup.OUTPUT, "Compute deterministic parameter change diffs across snapshots.", True, "--history"),
        _b("enable_snapshot_creation", "Create Parameter Snapshots", ParameterGroup.OUTPUT, "Persist content-addressed SHA-256 inventory snapshots.", True, "--snapshots"),
        _b("enable_renamed_candidate_detection", "Detect Renamed Candidates", ParameterGroup.OUTPUT, "Identify likely renamed parameters within the same endpoint & type.", True, "--detect-renames"),
        _int("history_retention_limit", "Snapshot Retention Limit", ParameterGroup.TIMING, "Maximum historical snapshots retained per target.", 50, 1, 1000, "--retention-limit"),
        # 15.7 Output Controls
        _b("include_provenance", "Include Source Provenance in Reports", ParameterGroup.OUTPUT, "Include source stages and evidence classifications in exports.", True, "--include-provenance"),
        _b("include_source_locations", "Include File/URL Source Locations", ParameterGroup.OUTPUT, "Include sanitized script URLs, line numbers & pages in exports.", True, "--include-sources"),
        _b("include_confidence", "Include Confidence Scores", ParameterGroup.OUTPUT, "Include numerical confidence scores in outputs.", True, "--include-confidence"),
        _b("include_change_history", "Include Historical Change Ledger", ParameterGroup.OUTPUT, "Include historical delta summaries in exported dossiers.", True, "--include-history"),
    ]


def get_stage36_parameter_schema() -> ToolParameterSchema:
    defs = build_stage36_parameter_definitions()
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
        tool_id="api_parameters",
        tool_name="API Parameter Intelligence",
        version="3.6.0",
        is_retired=False,
        parameters=param_map,
        groups=sorted(groups),
        total_parameters=len(param_map),
        boolean_count=bool_cnt,
        non_boolean_count=len(param_map) - bool_cnt,
        supported_count=sup_cnt,
        unsupported_count=len(param_map) - sup_cnt,
    )


def resolve_stage36_config(
    raw_config: Optional[ParameterConfig] = None,
    *,
    profile: Optional[str] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
) -> Tuple[ParameterConfig, Dict[str, ResolvedFlag], List[str]]:
    """
    Resolve Stage 36 config tracking exact tri-state boolean provenance while enforcing
    that mandatory redaction safeguards CANNOT be disabled by user overrides.
    """
    base_cfg = raw_config.model_copy(deep=True) if raw_config else ParameterConfig()
    prof_name = profile or base_cfg.profile or "passive_standard"
    if prof_name not in STAGE36_PROFILES:
        raise ValueError(f"Unknown Stage 36 profile '{prof_name}'. Available: {', '.join(STAGE36_PROFILES)}")

    prof_defaults = STAGE36_PROFILES[prof_name]
    overrides = dict(explicit_overrides or {})
    warnings: List[str] = []
    resolved_flags: Dict[str, ResolvedFlag] = {}

    schema = get_stage36_parameter_schema()
    bool_fields = [k for k, p in schema.parameters.items() if p.param_type == ParameterType.BOOLEAN]

    for field in bool_fields:
        if field in overrides and overrides[field] is not None:
            requested = bool(overrides[field])
            if field in MANDATORY_REDACTION_FLAGS and requested is False:
                val = True
                src = ConfigValueSource.EXPLICITLY_ON
                warnings.append(
                    f"Mandatory safety safeguard '{field}' cannot be disabled; enforced ON."
                )
            else:
                val = requested
                src = ConfigValueSource.EXPLICITLY_ON if val else ConfigValueSource.EXPLICITLY_OFF
        elif getattr(base_cfg, field, None) is not None:
            requested = bool(getattr(base_cfg, field))
            if field in MANDATORY_REDACTION_FLAGS and requested is False:
                val = True
                src = ConfigValueSource.EXPLICITLY_ON
                warnings.append(
                    f"Mandatory safety safeguard '{field}' cannot be disabled; enforced ON."
                )
            else:
                val = requested
                src = ConfigValueSource.EXPLICITLY_ON if val else ConfigValueSource.EXPLICITLY_OFF
        else:
            default_bool = bool(prof_defaults.get(field, schema.parameters[field].default or False))
            val = True if field in MANDATORY_REDACTION_FLAGS else default_bool
            src = ConfigValueSource.INHERITED_DEFAULT

        setattr(base_cfg, field, val)
        resolved_flags[field] = ResolvedFlag(param_id=f"api_parameters.{field}", value=val, source=src)

    base_cfg.profile = prof_name
    if "case_comparison_policy" not in overrides and "case_comparison_policy" in prof_defaults:
        base_cfg.case_comparison_policy = CaseComparisonPolicy(prof_defaults["case_comparison_policy"])
    for k, v in overrides.items():
        if k not in bool_fields and v is not None and hasattr(base_cfg, k):
            setattr(base_cfg, k, v)

    base_cfg.resolved_flags = resolved_flags
    return base_cfg, resolved_flags, warnings


def _register_stage36_subsystem() -> None:
    try:
        from reconx.core.parameters.registry import parameter_registry

        parameter_registry.register_subsystem_schema(get_stage36_parameter_schema())
    except Exception:
        pass


_register_stage36_subsystem()
