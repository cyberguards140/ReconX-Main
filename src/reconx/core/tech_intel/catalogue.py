"""
ReconX Stage 38 — Parameter Catalogue (`tech_intel`), Profiles & Non-Overridable Guards.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)
from reconx.core.tech_intel.models import (
    ConflictingEvidencePolicy,
    ConfigValueSource,
    DuplicateEvidencePolicy,
    ImportedRulePolicy,
    ResolvedFlag,
    RuleValidationMode,
    TechIntelConfig,
    VersionMatchingPolicy,
)


MANDATORY_PRIVACY_FLAGS = {
    "redact_sensitive_headers",
    "redact_cookie_values",
    "redact_secrets",
    "redact_exports",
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
        parameter_id=f"tech_intel.{pid}",
        tool_id="tech_intel",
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
        parameter_id=f"tech_intel.{pid}",
        tool_id="tech_intel",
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


def _flt(pid: str, name: str, group: ParameterGroup, desc: str, default: float, min_v: float, max_v: float, flag: str) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"tech_intel.{pid}",
        tool_id="tech_intel",
        name=name,
        short_flag=None,
        long_flag=flag,
        param_type=ParameterType.DECIMAL,
        control=ParameterControl.NUMBER,
        serialization=ParameterSerialization.FLAG_VALUE_SPACE,
        group=group,
        description=desc,
        default=default,
        min_value=min_v,
        max_value=max_v,
        is_supported=True,
    )


STAGE38_PROFILES: Dict[str, Dict[str, Any]] = {
    "passive_standard": {
        "description": "Default balanced multi-stage technology fingerprinting across Stages 24-37 evidence.",
        "enable_tech_fingerprinting": True,
        "enable_web_server_detection": True,
        "enable_frontend_framework_detection": True,
        "enable_js_library_detection": True,
        "enable_css_framework_detection": True,
        "enable_backend_framework_detection": True,
        "enable_cms_detection": True,
        "enable_build_tool_detection": True,
        "enable_api_tech_detection": True,
        "enable_auth_tech_detection": True,
        "enable_database_signal_detection": True,
        "enable_cdn_hosting_correlation": True,
        "enable_analytics_integration_detection": True,
        "enable_language_runtime_detection": True,
        "enable_version_extraction": True,
        "enable_evidence_correlation": True,
        "enable_historical_comparison": True,
        "enable_third_party_classification": True,
        "enable_page_level_detection": True,
        "enable_asset_level_detection": True,
        "enable_graph_integration": True,
        "enable_external_adapter_ingestion": True,
        "enable_unknown_retention": True,
        "enable_alias_normalization": True,
        "enable_false_positive_filtering": True,
        "allow_cancellation": True,
        "allow_user_rules": True,
        "output_json": True,
        "output_markdown": True,
        "output_html": True,
        "output_csv": True,
        "include_evidence": True,
        "include_confidence": True,
        "include_version_candidates": True,
        "include_historical_changes": True,
        "include_false_positives": True,
        "include_provenance": True,
        "version_matching_policy": "conservative_exact_first",
        "min_confidence_threshold": 0.25,
    },
    "strict_explicit_only": {
        "description": "High-precision mode requiring explicit version & strong non-spoofable signals.",
        "enable_tech_fingerprinting": True,
        "enable_database_signal_detection": False,
        "enable_unknown_retention": False,
        "version_matching_policy": "strict_disclosed_only",
        "min_confidence_threshold": 0.70,
    },
    "frontend_and_js_stack": {
        "description": "Focused profiling of frontend frameworks, JS libraries, CSS frameworks, bundlers & third-party tags.",
        "enable_tech_fingerprinting": True,
        "enable_backend_framework_detection": False,
        "enable_database_signal_detection": False,
        "enable_language_runtime_detection": False,
        "output_csv": True,
    },
    "infrastructure_and_api_stack": {
        "description": "Web servers, reverse proxies, API gateways/protocols, auth platforms & conservative CDN/TLS evidence.",
        "enable_tech_fingerprinting": True,
        "enable_css_framework_detection": False,
        "enable_analytics_integration_detection": False,
    },
    "historical_version_audit": {
        "description": "Full historical snapshot & rule-version diff tracking with asset version hint flagging.",
        "enable_tech_fingerprinting": True,
        "enable_historical_comparison": True,
        "version_matching_policy": "include_asset_hints_flagged",
    },
}


def build_stage38_parameter_definitions() -> List[ParameterDefinition]:
    return [
        ParameterDefinition(
            parameter_id="tech_intel.profile",
            tool_id="tech_intel",
            name="Execution Profile",
            short_flag="-p",
            long_flag="--profile",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            serialization=ParameterSerialization.FLAG_VALUE_SPACE,
            group=ParameterGroup.GENERAL,
            description="Stage 38 technology fingerprinting operating profile.",
            default="passive_standard",
            allowed_values=list(STAGE38_PROFILES.keys()),
            is_supported=True,
        ),
        # Detection Configuration (23 booleans)
        _b("enable_tech_fingerprinting", "Enable Technology Fingerprinting", ParameterGroup.DISCOVERY, "Master switch for Stage 38 technology fingerprinting.", True, "--tech-fp"),
        _b("enable_web_server_detection", "Detect Web Servers & Proxies", ParameterGroup.DISCOVERY, "Identify Nginx, Apache, IIS, Caddy, Envoy, HAProxy, Traefik, etc.", True, "--detect-servers"),
        _b("enable_frontend_framework_detection", "Detect Frontend Frameworks", ParameterGroup.DISCOVERY, "Identify React, Next.js, Vue, Nuxt, Angular, Svelte, Astro, Gatsby, Remix.", True, "--detect-frontend"),
        _b("enable_js_library_detection", "Detect JavaScript Libraries", ParameterGroup.DISCOVERY, "Identify jQuery, Axios, Lodash, Moment.js, Day.js, Redux, Zustand, RxJS.", True, "--detect-js-libs"),
        _b("enable_css_framework_detection", "Detect CSS & UI Frameworks", ParameterGroup.DISCOVERY, "Identify Bootstrap, Tailwind CSS, Bulma, Material UI, Chakra UI, Ant Design.", True, "--detect-css"),
        _b("enable_backend_framework_detection", "Detect Backend Frameworks", ParameterGroup.DISCOVERY, "Identify Django, Flask, FastAPI, Express, NestJS, Laravel, Spring Boot, Rails.", True, "--detect-backend"),
        _b("enable_cms_detection", "Detect CMS Platforms", ParameterGroup.DISCOVERY, "Identify WordPress, Drupal, Joomla, Magento, Shopify, Ghost, Strapi.", True, "--detect-cms"),
        _b("enable_build_tool_detection", "Detect Build Tools & Bundlers", ParameterGroup.DISCOVERY, "Identify Webpack, Vite, Rollup, esbuild, Parcel, Turbopack from manifests/chunks.", True, "--detect-bundlers"),
        _b("enable_api_tech_detection", "Detect API Protocols & Gateways", ParameterGroup.DISCOVERY, "Identify REST, GraphQL, gRPC, WebSocket, SSE, OpenAPI tooling.", True, "--detect-api-tech"),
        _b("enable_auth_tech_detection", "Detect Auth & Identity Systems", ParameterGroup.DISCOVERY, "Identify OAuth 2.0, OIDC, SAML, Keycloak, Auth0, Okta, Entra ID references.", True, "--detect-auth"),
        _b("enable_database_signal_detection", "Detect Exposed Database Signals", ParameterGroup.DISCOVERY, "Identify PostgreSQL, MySQL, Redis, MongoDB, Elasticsearch only from explicit evidence.", True, "--detect-databases"),
        _b("enable_cdn_hosting_correlation", "Correlate CDN & Edge Hosting", ParameterGroup.DISCOVERY, "Conservatively correlate Cloudflare, Akamai, Fastly, CloudFront, Vercel, Netlify.", True, "--detect-cdn"),
        _b("enable_analytics_integration_detection", "Detect Analytics & Monitoring", ParameterGroup.DISCOVERY, "Identify GA, GTM, Matomo, Sentry, Datadog, New Relic, Segment as integrations.", True, "--detect-analytics"),
        _b("enable_language_runtime_detection", "Detect Language & Runtime Hints", ParameterGroup.DISCOVERY, "Distinguish PHP, Python, Java, Go, TypeScript, Node.js evidence.", True, "--detect-languages"),
        _b("enable_version_extraction", "Extract Version Candidates", ParameterGroup.DISCOVERY, "Extract & classify disclosed/inferred/conflicting technology versions.", True, "--extract-versions"),
        _b("enable_evidence_correlation", "Correlate Multi-Stage Evidence", ParameterGroup.DISCOVERY, "Merge independent corroborating evidence without duplicate score inflation.", True, "--correlate-evidence"),
        _b("enable_historical_comparison", "Enable Historical Snapshots", ParameterGroup.OUTPUT, "Create SHA-256 technology snapshots & cross-version temporal diffs.", True, "--history"),
        _b("enable_third_party_classification", "Classify Third-Party Integrations", ParameterGroup.FILTER, "Tag SaaS/analytics/CDN technologies separately from first-party core stacks.", True, "--classify-third-party"),
        _b("enable_page_level_detection", "Associate Page-Level Tech", ParameterGroup.DISCOVERY, "Preserve narrowest page-scoped technology associations.", True, "--page-scope"),
        _b("enable_asset_level_detection", "Associate Asset-Level Tech", ParameterGroup.DISCOVERY, "Link CSS/JS bundle evidence onto specific asset identities.", True, "--asset-scope"),
        _b("enable_graph_integration", "Project Into Stage 22 Graph", ParameterGroup.OUTPUT, "Project technology nodes & typed edges into Stage 22 topology_service.", True, "--graph"),
        _b("enable_external_adapter_ingestion", "Ingest Existing Adapter Outputs", ParameterGroup.DISCOVERY, "Reuse existing HTTPX/tool technology observations when provided.", True, "--ingest-adapters"),
        _b("enable_unknown_retention", "Retain Unknown Tech Candidates", ParameterGroup.FILTER, "Keep unmatched technology indicators in an unclassified catalogue.", True, "--retain-unknown"),
        # Matching Configuration
        _flt("min_confidence_threshold", "Min Confidence Threshold", ParameterGroup.FILTER, "Minimum confidence score to include in default reports.", 0.25, 0.0, 1.0, "--min-confidence"),
        _flt("header_evidence_weight", "HTTP Header Weight", ParameterGroup.ADVANCED, "Weight factor assigned to HTTP header signals.", 0.85, 0.1, 1.0, "--weight-header"),
        _flt("body_evidence_weight", "HTML / JS Body Weight", ParameterGroup.ADVANCED, "Weight factor assigned to HTML & JavaScript structural signatures.", 0.90, 0.1, 1.0, "--weight-body"),
        _flt("asset_evidence_weight", "Asset & Manifest Weight", ParameterGroup.ADVANCED, "Weight factor assigned to CSS/JS manifests and asset signatures.", 0.92, 0.1, 1.0, "--weight-asset"),
        ParameterDefinition(
            parameter_id="tech_intel.duplicate_evidence_policy",
            tool_id="tech_intel",
            name="Duplicate Evidence Policy",
            long_flag="--dup-evidence",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.ADVANCED,
            description="Prevent duplicate signals from inflating detection confidence.",
            default="dedup_by_source_and_rule",
            allowed_values=[e.value for e in DuplicateEvidencePolicy],
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="tech_intel.conflicting_evidence_policy",
            tool_id="tech_intel",
            name="Conflicting Evidence Policy",
            long_flag="--conflict-policy",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.ADVANCED,
            description="How version or server contradictions are retained.",
            default="preserve_conflicting_candidates",
            allowed_values=[e.value for e in ConflictingEvidencePolicy],
            is_supported=True,
        ),
        _b("enable_alias_normalization", "Normalize Technology Aliases", ParameterGroup.FILTER, "Map aliases like 'reactjs'/'React.js' to canonical identities.", True, "--normalize-aliases"),
        ParameterDefinition(
            parameter_id="tech_intel.version_matching_policy",
            tool_id="tech_intel",
            name="Version Matching Policy",
            long_flag="--version-policy",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.FILTER,
            description="How explicit vs inferred asset versions are reported.",
            default="conservative_exact_first",
            allowed_values=[e.value for e in VersionMatchingPolicy],
            is_supported=True,
        ),
        _b("enable_false_positive_filtering", "Apply False-Positive Overrides", ParameterGroup.FILTER, "Apply researcher rejection/correction overrides preserving raw evidence.", True, "--apply-fp"),
        # Resource Limits
        _int("max_rules_per_run", "Max Rules Per Run", ParameterGroup.TIMING, "Maximum enabled fingerprint rules evaluated per target.", 2000, 10, 10000, "--max-rules"),
        _int("max_evidence_per_tech", "Max Evidence Per Tech", ParameterGroup.TIMING, "Upper bound on retained evidence records per detected technology.", 200, 5, 2000, "--max-evidence-tech"),
        _int("max_assets_processed", "Max Assets Processed", ParameterGroup.TIMING, "Maximum JS/CSS/page artifacts scanned per run.", 2000, 10, 20000, "--max-assets"),
        _int("max_response_metadata_bytes", "Max Source Body Size (bytes)", ParameterGroup.TIMING, "Byte ceiling scanned per HTML/JS/CSS document.", 524288, 1024, 5242880, "--max-body-bytes"),
        _int("max_source_excerpt_length", "Max Evidence Excerpt Length", ParameterGroup.ADVANCED, "Character cap on stored sanitized pattern excerpts.", 240, 32, 2000, "--max-excerpt-len"),
        _flt("processing_timeout_seconds", "Processing Timeout (sec)", ParameterGroup.TIMING, "Maximum soft duration allowed for correlation.", 30.0, 1.0, 600.0, "--timeout"),
        _int("max_concurrency", "Max Worker Concurrency", ParameterGroup.TIMING, "Bounded parallelism for independent stage ingestion.", 4, 1, 32, "--concurrency"),
        _b("allow_cancellation", "Allow Session Cancellation", ParameterGroup.GENERAL, "Enable cooperative cancellation checkpoints during scans.", True, "--allow-cancel"),
        _int("max_graph_nodes", "Max Graph Nodes", ParameterGroup.OUTPUT, "Maximum nodes projected into Stage 22 topology graph.", 400, 10, 5000, "--max-graph-nodes"),
        _int("max_graph_edges", "Max Graph Edges", ParameterGroup.OUTPUT, "Maximum edges projected into Stage 22 topology graph.", 1000, 10, 10000, "--max-graph-edges"),
        _int("max_traversal_depth", "Max Graph Traversal Depth", ParameterGroup.OUTPUT, "Maximum traversal hop count for neighborhood queries.", 4, 1, 8, "--max-depth"),
        # Catalogue Configuration
        ParameterDefinition(
            parameter_id="tech_intel.rule_catalogue_path",
            tool_id="tech_intel",
            name="Rule Catalogue Path",
            long_flag="--catalogue-path",
            param_type=ParameterType.FILE,
            control=ParameterControl.PATH_INPUT,
            group=ParameterGroup.GENERAL,
            description="Optional local JSON rule catalogue file path.",
            default=None,
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="tech_intel.user_rule_directory",
            tool_id="tech_intel",
            name="User Rule Directory",
            long_flag="--user-rules-dir",
            param_type=ParameterType.DIRECTORY,
            control=ParameterControl.PATH_INPUT,
            group=ParameterGroup.GENERAL,
            description="Optional directory containing local user fingerprint rule JSONs.",
            default=None,
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="tech_intel.rule_validation_mode",
            tool_id="tech_intel",
            name="Rule Validation Mode",
            long_flag="--rule-validation",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.ADVANCED,
            description="Strict ReDoS/safety verification mode for rule compilation.",
            default="strict_safe_regex",
            allowed_values=[e.value for e in RuleValidationMode],
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="tech_intel.imported_rule_policy",
            tool_id="tech_intel",
            name="Imported Rule Policy",
            long_flag="--import-policy",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.ADVANCED,
            description="Policy governing locally imported user rule validation.",
            default="validate_sandbox_only",
            allowed_values=[e.value for e in ImportedRulePolicy],
            is_supported=True,
        ),
        _b("allow_user_rules", "Allow Local User Rules", ParameterGroup.GENERAL, "Evaluate enabled user-defined local fingerprint rules.", True, "--user-rules"),
        # Mandatory Privacy Guards (4 non-overridable booleans)
        _b("redact_sensitive_headers", "Redact Sensitive Headers", ParameterGroup.ADVANCED, "Strip Authorization, Cookie & API keys from header evidence.", True, "--redact-headers", is_mandatory_guard=True),
        _b("redact_cookie_values", "Redact Cookie Values", ParameterGroup.ADVANCED, "Retain cookie names only; never store cookie values.", True, "--redact-cookies", is_mandatory_guard=True),
        _b("redact_secrets", "Mandatory Secret Redaction", ParameterGroup.ADVANCED, "Redact JWTs, bearer tokens, secrets & credentials in all excerpts.", True, "--redact-secrets", is_mandatory_guard=True),
        _b("redact_exports", "Redacted Export Payloads", ParameterGroup.ADVANCED, "Force redaction across JSON, Markdown, HTML & CSV outputs.", True, "--redact-exports", is_mandatory_guard=True),
        # Output Configuration (10 booleans)
        _b("output_json", "Enable JSON Export", ParameterGroup.OUTPUT, "Allow JSON technology inventory serialization.", True, "--out-json"),
        _b("output_markdown", "Enable Markdown Export", ParameterGroup.OUTPUT, "Allow Markdown technology inventory reporting.", True, "--out-md"),
        _b("output_html", "Enable HTML Export", ParameterGroup.OUTPUT, "Allow HTML-escaped report rendering.", True, "--out-html"),
        _b("output_csv", "Enable CSV Export", ParameterGroup.OUTPUT, "Allow formula-safe CSV inventory export.", True, "--out-csv"),
        _b("include_evidence", "Include Matched Evidence", ParameterGroup.OUTPUT, "Include rule match patterns and sanitized excerpts in reports.", True, "--include-evidence"),
        _b("include_confidence", "Include Confidence & State", ParameterGroup.OUTPUT, "Include calibrated confidence scores and explanations.", True, "--include-confidence"),
        _b("include_version_candidates", "Include Version Candidates", ParameterGroup.OUTPUT, "Include all disclosed/inferred/conflicting version records.", True, "--include-versions"),
        _b("include_historical_changes", "Include Historical Changes", ParameterGroup.OUTPUT, "Include temporal technology deltas across snapshots.", True, "--include-history"),
        _b("include_false_positives", "Include False-Positive Log", ParameterGroup.OUTPUT, "Include rejected detections and reviewer override provenance.", True, "--include-fps"),
        _b("include_provenance", "Include Source Provenance", ParameterGroup.OUTPUT, "Include stage source attribution and rule version metadata.", True, "--include-provenance"),
    ]


def get_stage38_parameter_schema() -> ToolParameterSchema:
    defs = build_stage38_parameter_definitions()
    pmap: Dict[str, ParameterDefinition] = {}
    groups = set()
    bcnt = 0
    scnt = 0
    for p in defs:
        sk = p.parameter_id.split(".", 1)[-1]
        pmap[sk] = p
        groups.add(p.group.value)
        if p.param_type == ParameterType.BOOLEAN:
            bcnt += 1
        if p.is_supported:
            scnt += 1
    return ToolParameterSchema(
        tool_id="tech_intel",
        tool_name="Technology Fingerprinting Intelligence",
        version="3.8.0",
        is_retired=False,
        parameters=pmap,
        groups=sorted(groups),
        total_parameters=len(pmap),
        boolean_count=bcnt,
        non_boolean_count=len(pmap) - bcnt,
        supported_count=scnt,
        unsupported_count=len(pmap) - scnt,
    )


def resolve_stage38_config(
    raw_config: Optional[TechIntelConfig] = None,
    *,
    profile: Optional[str] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
) -> Tuple[TechIntelConfig, Dict[str, ResolvedFlag], List[str]]:
    cfg = raw_config.model_copy(deep=True) if raw_config else TechIntelConfig()
    prof_name = profile or cfg.profile or "passive_standard"
    if prof_name not in STAGE38_PROFILES:
        raise ValueError(f"Unknown Stage 38 profile '{prof_name}'. Available: {', '.join(STAGE38_PROFILES)}")

    prof_defaults = STAGE38_PROFILES[prof_name]
    std_defaults = STAGE38_PROFILES["passive_standard"]
    overrides = dict(explicit_overrides or {})
    warnings: List[str] = []
    resolved_flags: Dict[str, ResolvedFlag] = {}

    schema = get_stage38_parameter_schema()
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
        elif getattr(cfg, field, None) is not None:
            requested = bool(getattr(cfg, field))
            if field in MANDATORY_PRIVACY_FLAGS and requested is False:
                val = True
                src = ConfigValueSource.EXPLICITLY_ON
                warnings.append(f"Mandatory privacy safeguard '{field}' cannot be disabled; enforced ON.")
            else:
                val = requested
                src = ConfigValueSource.EXPLICITLY_ON if val else ConfigValueSource.EXPLICITLY_OFF
        else:
            default_bool = bool(prof_defaults.get(field, std_defaults.get(field, schema.parameters[field].default or False)))
            val = True if field in MANDATORY_PRIVACY_FLAGS else default_bool
            src = ConfigValueSource.INHERITED_DEFAULT

        setattr(cfg, field, val)
        resolved_flags[field] = ResolvedFlag(param_id=f"tech_intel.{field}", value=val, source=src)

    cfg.profile = prof_name
    for key in ("version_matching_policy", "min_confidence_threshold"):
        if key not in overrides and key in prof_defaults:
            val_p = prof_defaults[key]
            if key == "version_matching_policy":
                val_p = VersionMatchingPolicy(val_p)
            setattr(cfg, key, val_p)

    for k, v in overrides.items():
        if k not in bool_fields and v is not None and hasattr(cfg, k):
            if k == "version_matching_policy":
                v = VersionMatchingPolicy(v)
            elif k == "duplicate_evidence_policy":
                v = DuplicateEvidencePolicy(v)
            elif k == "conflicting_evidence_policy":
                v = ConflictingEvidencePolicy(v)
            elif k == "rule_validation_mode":
                v = RuleValidationMode(v)
            elif k == "imported_rule_policy":
                v = ImportedRulePolicy(v)
            setattr(cfg, k, v)

    cfg.resolved_flags = resolved_flags
    return cfg, resolved_flags, warnings


def _register_stage38_subsystem() -> None:
    try:
        from reconx.core.parameters.registry import parameter_registry

        parameter_registry.register_subsystem_schema(get_stage38_parameter_schema())
    except Exception:
        pass


_register_stage38_subsystem()
