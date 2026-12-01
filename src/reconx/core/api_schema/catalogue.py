"""
ReconX Stage 35 — Parameter Catalogue, Profiles & Tri-State Boolean Resolution.

Registers Stage 35 parameters cleanly using UniversalParameterRegistry types
with explicit support for tri-state boolean inspection:
  - Not provided -> inherits profile / schema default
  - Explicitly OFF (False)
  - Explicitly ON (True)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from reconx.core.api_schema.models import (
    ApiSchemaConfig,
    ConfigValueSource,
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


STAGE35_CANDIDATE_PATHS: List[str] = [
    "/openapi.json",
    "/openapi.yaml",
    "/openapi.yml",
    "/swagger.json",
    "/swagger.yaml",
    "/swagger.yml",
    "/api-docs",
    "/api-docs.json",
    "/v2/api-docs",
    "/v3/api-docs",
    "/v3/api-docs/swagger-config",
    "/swagger/v1/swagger.json",
    "/swagger/v2/swagger.json",
    "/v1/openapi.json",
    "/v2/openapi.json",
    "/v3/openapi.json",
    "/api/openapi.json",
    "/api/openapi.yaml",
    "/api/swagger.json",
    "/api/swagger.yaml",
    "/.well-known/openapi.json",
    "/.well-known/openapi.yaml",
    "/docs/openapi.json",
    "/schema.json",
    "/api/schema",
    "/api/schema.json",
    "/api/schema.yaml",
]


STAGE35_PROFILES: Dict[str, Dict[str, Any]] = {
    "passive_local": {
        "description": "Passive local-first schema import, parsing, validation, and correlation (no network requests).",
        "enable_discovery": True,
        "enable_retrieval": False,
        "enable_candidate_probing": False,
        "enable_local_import": True,
        "enable_yaml_parsing": True,
        "enable_swagger2": True,
        "enable_openapi31": True,
        "enable_openapi32": True,
        "enable_json_schema": True,
        "enable_internal_ref_resolution": True,
        "enable_external_ref_resolution": False,
        "enable_validation": True,
        "enable_stage34_correlation": True,
        "enable_stage33_asset_linking": True,
        "enable_graph_projection": True,
        "enable_snapshot_history": True,
        "enable_diffing": True,
        "enable_secret_redaction": True,
        "allow_private_network": False,
        "follow_redirects": False,
        "include_external_servers": False,
        "max_candidate_paths": 0,
    },
    "evidence_correlate": {
        "description": "Passive cross-stage evidence ingestion (Stages 24/25/27/30/33/34) and topology correlation without probing.",
        "enable_discovery": True,
        "enable_retrieval": False,
        "enable_candidate_probing": False,
        "enable_local_import": True,
        "enable_yaml_parsing": True,
        "enable_swagger2": True,
        "enable_openapi31": True,
        "enable_openapi32": True,
        "enable_json_schema": True,
        "enable_internal_ref_resolution": True,
        "enable_external_ref_resolution": False,
        "enable_validation": True,
        "enable_stage34_correlation": True,
        "enable_stage33_asset_linking": True,
        "enable_graph_projection": True,
        "enable_snapshot_history": True,
        "enable_diffing": True,
        "enable_secret_redaction": True,
        "allow_private_network": False,
        "follow_redirects": False,
        "include_external_servers": False,
        "max_candidate_paths": 0,
    },
    "authorized_url_fetch": {
        "description": "Fetches explicitly authorized specification URLs (GET/HEAD only) without candidate brute-forcing.",
        "enable_discovery": True,
        "enable_retrieval": True,
        "enable_candidate_probing": False,
        "enable_local_import": True,
        "enable_yaml_parsing": True,
        "enable_swagger2": True,
        "enable_openapi31": True,
        "enable_openapi32": True,
        "enable_json_schema": True,
        "enable_internal_ref_resolution": True,
        "enable_external_ref_resolution": False,
        "enable_validation": True,
        "enable_stage34_correlation": True,
        "enable_stage33_asset_linking": True,
        "enable_graph_projection": True,
        "enable_snapshot_history": True,
        "enable_diffing": True,
        "enable_secret_redaction": True,
        "allow_private_network": False,
        "follow_redirects": True,
        "include_external_servers": False,
        "max_candidate_paths": 0,
    },
    "authorized_candidate_discovery": {
        "description": "Opt-in bounded GET/HEAD probing of well-known OpenAPI/Swagger candidate paths for authorized targets.",
        "enable_discovery": True,
        "enable_retrieval": True,
        "enable_candidate_probing": True,
        "enable_local_import": True,
        "enable_yaml_parsing": True,
        "enable_swagger2": True,
        "enable_openapi31": True,
        "enable_openapi32": True,
        "enable_json_schema": True,
        "enable_internal_ref_resolution": True,
        "enable_external_ref_resolution": False,
        "enable_validation": True,
        "enable_stage34_correlation": True,
        "enable_stage33_asset_linking": True,
        "enable_graph_projection": True,
        "enable_snapshot_history": True,
        "enable_diffing": True,
        "enable_secret_redaction": True,
        "allow_private_network": False,
        "follow_redirects": True,
        "include_external_servers": False,
        "max_candidate_paths": 25,
    },
    "deep_schema_audit": {
        "description": "Deep validation, internal $ref expansion, historical snapshots, structural diffing, and correlation.",
        "enable_discovery": True,
        "enable_retrieval": True,
        "enable_candidate_probing": False,
        "enable_local_import": True,
        "enable_yaml_parsing": True,
        "enable_swagger2": True,
        "enable_openapi31": True,
        "enable_openapi32": True,
        "enable_json_schema": True,
        "enable_internal_ref_resolution": True,
        "enable_external_ref_resolution": False,
        "enable_validation": True,
        "enable_stage34_correlation": True,
        "enable_stage33_asset_linking": True,
        "enable_graph_projection": True,
        "enable_snapshot_history": True,
        "enable_diffing": True,
        "enable_secret_redaction": True,
        "allow_private_network": False,
        "follow_redirects": True,
        "include_external_servers": True,
        "max_candidate_paths": 25,
    },
    "lab_isolated": {
        "description": "Authorized isolated lab environment allowing RFC1918 lab CIDRs while keeping metadata IPs blocked.",
        "enable_discovery": True,
        "enable_retrieval": True,
        "enable_candidate_probing": True,
        "enable_local_import": True,
        "enable_yaml_parsing": True,
        "enable_swagger2": True,
        "enable_openapi31": True,
        "enable_openapi32": True,
        "enable_json_schema": True,
        "enable_internal_ref_resolution": True,
        "enable_external_ref_resolution": False,
        "enable_validation": True,
        "enable_stage34_correlation": True,
        "enable_stage33_asset_linking": True,
        "enable_graph_projection": True,
        "enable_snapshot_history": True,
        "enable_diffing": True,
        "enable_secret_redaction": True,
        "allow_private_network": True,
        "follow_redirects": True,
        "include_external_servers": False,
        "max_candidate_paths": 25,
    },
}


def _b(
    pid: str,
    name: str,
    group: ParameterGroup,
    desc: str,
    default: bool,
    flag: str,
) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"api_schema.{pid}",
        tool_id="api_schema",
        name=name,
        short_flag=None,
        long_flag=flag,
        param_type=ParameterType.BOOLEAN,
        control=ParameterControl.TOGGLE,
        serialization=ParameterSerialization.BOOLEAN_EXPLICIT_VALUE,
        group=group,
        description=desc,
        default=default,
        is_supported=True,
    )


def _int(
    pid: str,
    name: str,
    group: ParameterGroup,
    desc: str,
    default: int,
    min_v: float,
    max_v: float,
    flag: str,
) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"api_schema.{pid}",
        tool_id="api_schema",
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


def build_stage35_parameter_definitions() -> List[ParameterDefinition]:
    """Authoritative list of all Stage 35 configurable parameters & boolean toggles."""
    return [
        # Profile selector & string inputs
        ParameterDefinition(
            parameter_id="api_schema.profile",
            tool_id="api_schema",
            name="Execution Profile",
            short_flag="-p",
            long_flag="--profile",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            serialization=ParameterSerialization.FLAG_VALUE_SPACE,
            group=ParameterGroup.GENERAL,
            description="Preconfigured Stage 35 operating profile controlling passive vs authorized retrieval defaults.",
            default="passive_local",
            allowed_values=list(STAGE35_PROFILES.keys()),
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="api_schema.base_import_dir",
            tool_id="api_schema",
            name="Allowed Import Base Directory",
            short_flag=None,
            long_flag="--base-dir",
            param_type=ParameterType.DIRECTORY,
            control=ParameterControl.PATH_INPUT,
            serialization=ParameterSerialization.FLAG_VALUE_SPACE,
            group=ParameterGroup.TARGET,
            description="Optional confining root directory for safe local specification imports.",
            default=None,
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="api_schema.allowed_domains",
            tool_id="api_schema",
            name="Authorized Domains",
            short_flag=None,
            long_flag="--allowed-domain",
            param_type=ParameterType.STRING_LIST,
            control=ParameterControl.REPEATABLE_INPUT,
            serialization=ParameterSerialization.COMMA_SEPARATED,
            group=ParameterGroup.TARGET,
            description="Comma-separated domains authorized for schema retrieval.",
            default=None,
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="api_schema.candidate_paths",
            tool_id="api_schema",
            name="Custom Candidate Paths",
            short_flag=None,
            long_flag="--candidate-path",
            param_type=ParameterType.STRING_LIST,
            control=ParameterControl.REPEATABLE_INPUT,
            serialization=ParameterSerialization.COMMA_SEPARATED,
            group=ParameterGroup.DISCOVERY,
            description="Custom relative schema paths inspected when candidate probing is enabled.",
            default=None,
            is_supported=True,
        ),
        # Explicit ON/OFF Boolean Toggles (21 booleans)
        _b("enable_discovery", "Enable Cross-Stage Discovery", ParameterGroup.DISCOVERY, "Ingest schema pointers from Stages 24/25/27/30/33/34.", True, "--discovery"),
        _b("enable_retrieval", "Enable Authorized HTTP Retrieval", ParameterGroup.NETWORK, "Allow bounded GET/HEAD HTTP retrieval of authorized schema URLs (OFF by default).", False, "--retrieve"),
        _b("enable_candidate_probing", "Enable Candidate Path Probing", ParameterGroup.PROBE, "Allow opt-in GET/HEAD checks against well-known OpenAPI/Swagger candidate paths (OFF by default).", False, "--probe-candidates"),
        _b("enable_local_import", "Enable Local File Import", ParameterGroup.DISCOVERY, "Allow importing local OpenAPI/Swagger/JSON Schema JSON and YAML files.", True, "--local-import"),
        _b("enable_yaml_parsing", "Enable Bounded YAML SafeLoader", ParameterGroup.GENERAL, "Enable SafeLoader YAML specification parsing with anchor/depth bounds.", True, "--yaml"),
        _b("enable_swagger2", "Enable Swagger 2.0 Adapter", ParameterGroup.GENERAL, "Normalize Swagger 2.0 specifications preserving host/basePath/definitions.", True, "--swagger2"),
        _b("enable_openapi31", "Enable OpenAPI 3.1.x Support", ParameterGroup.GENERAL, "Parse OpenAPI 3.1.x specifications including JSON Schema 2020-12 alignment and webhooks.", True, "--openapi31"),
        _b("enable_openapi32", "Enable OpenAPI 3.2.x Support", ParameterGroup.GENERAL, "Parse verifiable OpenAPI 3.2.x specifications while preserving declared version.", True, "--openapi32"),
        _b("enable_json_schema", "Enable Standalone JSON Schema", ParameterGroup.GENERAL, "Detect and parse standalone JSON Schema Draft 4/6/7/2019-09/2020-12 documents.", True, "--json-schema"),
        _b("enable_internal_ref_resolution", "Resolve Internal $ref Pointers", ParameterGroup.GENERAL, "Safely resolve local #/... JSON Pointers with cycle and depth limits.", True, "--resolve-internal-refs"),
        _b("enable_external_ref_resolution", "Allow External $ref Metadata Flag", ParameterGroup.NETWORK, "Keep external $ref pointers unresolved by default unless explicitly permitted.", False, "--resolve-external-refs"),
        _b("enable_validation", "Validate Structural Integrity", ParameterGroup.GENERAL, "Validate spec structure, duplicate operationIds, methods, and missing parameters.", True, "--validate"),
        _b("enable_stage34_correlation", "Correlate with Stage 34 Endpoints", ParameterGroup.FILTER, "Match documented operations with Stage 34 observed endpoints without merging ambiguities.", True, "--correlate-stage34"),
        _b("enable_stage33_asset_linking", "Link Frontend & Stage 33 Assets", ParameterGroup.FILTER, "Associate specs with referring JS bundles, crawl URLs, and app pages.", True, "--link-js-assets"),
        _b("enable_graph_projection", "Project into Topology Graph", ParameterGroup.OUTPUT, "Project Application -> Spec -> Operation relationships into Stage 22 topology graph.", True, "--graph"),
        _b("enable_snapshot_history", "Persist Immutable Snapshots", ParameterGroup.OUTPUT, "Store SHA-256 content-addressed redacted snapshots in SQLite history.", True, "--snapshot"),
        _b("enable_diffing", "Compute Historical Diffs", ParameterGroup.OUTPUT, "Compare sequential snapshots to classify breaking and non-breaking changes.", True, "--diff"),
        _b("enable_secret_redaction", "Redact Credential Examples", ParameterGroup.ADVANCED, "Redact tokens, API keys, passwords, and URL userinfo from stored specs and exports.", True, "--redact-secrets"),
        _b("allow_private_network", "Authorize Private / Lab Networks", ParameterGroup.ADVANCED, "Permit RFC1918 lab CIDRs when authorized (cloud metadata 169.254.169.254 always blocked).", False, "--allow-private"),
        _b("follow_redirects", "Follow Same-Scope Redirects", ParameterGroup.NETWORK, "Follow HTTP 3xx redirects during authorized retrieval with per-hop SSRF validation.", False, "--follow-redirects"),
        _b("include_external_servers", "Index External Server Entries", ParameterGroup.FILTER, "Retain external third-party server URLs in inventory (tagged external, never probed).", False, "--include-external-servers"),
        # Resource limits & bounds (9 scalar bounds)
        _int("max_spec_size_bytes", "Max Spec Size (bytes)", ParameterGroup.TIMING, "Maximum specification payload size in bytes.", 5 * 1024 * 1024, 1024, 50 * 1024 * 1024, "--max-bytes"),
        _int("max_yaml_depth", "Max YAML/JSON Nesting Depth", ParameterGroup.ADVANCED, "Maximum structural nesting depth allowed during parsing.", 32, 4, 128, "--max-depth"),
        _int("max_yaml_nodes", "Max YAML/JSON AST Nodes", ParameterGroup.ADVANCED, "Maximum total nodes parsed per document to block billion-laughs DoS.", 50000, 100, 500000, "--max-nodes"),
        _int("max_ref_depth", "Max $ref Chain Depth", ParameterGroup.ADVANCED, "Maximum nested internal $ref dereference depth.", 16, 1, 64, "--max-ref-depth"),
        _int("max_ref_expansions", "Max Total $ref Expansions", ParameterGroup.ADVANCED, "Maximum $ref resolutions performed per specification.", 5000, 10, 100000, "--max-ref-expansions"),
        _int("max_candidate_paths", "Max Candidate Paths", ParameterGroup.PROBE, "Upper bound on well-known candidate paths inspected per target.", 25, 0, 200, "--max-candidates"),
        _int("max_redirects", "Max HTTP Redirect Hops", ParameterGroup.NETWORK, "Maximum redirect hops followed when redirects are enabled.", 3, 0, 10, "--max-redirects"),
        ParameterDefinition(
            parameter_id="api_schema.request_timeout_seconds",
            tool_id="api_schema",
            name="HTTP Request Timeout (sec)",
            short_flag="-t",
            long_flag="--timeout",
            param_type=ParameterType.DECIMAL,
            control=ParameterControl.NUMBER,
            serialization=ParameterSerialization.FLAG_VALUE_SPACE,
            group=ParameterGroup.TIMING,
            description="Per-request HTTP timeout in seconds during authorized retrieval.",
            default=10.0,
            min_value=1.0,
            max_value=60.0,
            is_supported=True,
        ),
        _int("max_concurrency", "Max Fetch Concurrency", ParameterGroup.TIMING, "Maximum concurrent HTTP retrieval requests.", 4, 1, 20, "--concurrency"),
    ]


def get_stage35_parameter_schema() -> ToolParameterSchema:
    """Build ToolParameterSchema for Stage 35 API Schema Intelligence."""
    defs = build_stage35_parameter_definitions()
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
        tool_id="api_schema",
        tool_name="API Schema Intelligence",
        version="3.5.0",
        is_retired=False,
        parameters=param_map,
        groups=sorted(groups),
        total_parameters=len(param_map),
        boolean_count=bool_cnt,
        non_boolean_count=len(param_map) - bool_cnt,
        supported_count=sup_cnt,
        unsupported_count=len(param_map) - sup_cnt,
    )


def resolve_stage35_config(
    raw_config: Optional[ApiSchemaConfig] = None,
    *,
    profile: Optional[str] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
) -> Tuple[ApiSchemaConfig, Dict[str, ResolvedFlag]]:
    """
    Resolve Stage 35 configuration while preserving tri-state boolean provenance:
      - EXPLICITLY_ON: caller explicitly passed True
      - EXPLICITLY_OFF: caller explicitly passed False
      - INHERITED_DEFAULT: caller omitted value; resolved from selected profile or schema default
    """
    base_cfg = raw_config.model_copy(deep=True) if raw_config else ApiSchemaConfig()
    prof_name = profile or base_cfg.profile or "passive_local"
    if prof_name not in STAGE35_PROFILES:
        raise ValueError(f"Unknown Stage 35 profile '{prof_name}'. Available: {', '.join(STAGE35_PROFILES)}")

    prof_defaults = STAGE35_PROFILES[prof_name]
    overrides = explicit_overrides or {}
    resolved_flags: Dict[str, ResolvedFlag] = {}

    schema = get_stage35_parameter_schema()
    bool_fields = [
        k for k, p in schema.parameters.items()
        if p.param_type == ParameterType.BOOLEAN
    ]

    for field in bool_fields:
        if field in overrides and overrides[field] is not None:
            val = bool(overrides[field])
            src = ConfigValueSource.EXPLICITLY_ON if val else ConfigValueSource.EXPLICITLY_OFF
        elif getattr(base_cfg, field, None) is not None:
            val = bool(getattr(base_cfg, field))
            src = ConfigValueSource.EXPLICITLY_ON if val else ConfigValueSource.EXPLICITLY_OFF
        else:
            default_bool = bool(prof_defaults.get(field, schema.parameters[field].default or False))
            val = default_bool
            src = ConfigValueSource.INHERITED_DEFAULT

        setattr(base_cfg, field, val)
        resolved_flags[field] = ResolvedFlag(param_id=f"api_schema.{field}", value=val, source=src)

    # Scalar overrides & profile defaults
    base_cfg.profile = prof_name
    if "max_candidate_paths" not in overrides and raw_config is None:
        base_cfg.max_candidate_paths = int(prof_defaults.get("max_candidate_paths", base_cfg.max_candidate_paths))
    for k, v in overrides.items():
        if k not in bool_fields and v is not None and hasattr(base_cfg, k):
            setattr(base_cfg, k, v)

    base_cfg.resolved_flags = resolved_flags
    return base_cfg, resolved_flags


def _register_in_universal_registry() -> None:
    try:
        from reconx.core.parameters.registry import parameter_registry

        parameter_registry.register_subsystem_schema(get_stage35_parameter_schema())
    except Exception:
        pass


_register_in_universal_registry()
