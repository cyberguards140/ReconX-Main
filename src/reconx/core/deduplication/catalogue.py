"""
ReconX Stage 43 — Canonical Rule Catalogue, Profiles, Mandatory Safety Guards & 52-Parameter Schema.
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
from reconx.core.deduplication.models import (
    NORMALIZER_RULE_VERSION,
    CanonicalRuleSpec,
    DedupConfig,
    DedupEntityType,
    ResolvedConfigFlag,
)

MANDATORY_DEDUP_GUARDS = frozenset({
    "require_manual_merge_confirmation",
    "forbid_destructive_obs_deletion",
    "preserve_source_provenance",
    "enforce_workspace_isolation",
    "redact_secrets_in_keys",
})

DEDUP_PROFILES: Dict[str, Dict[str, Any]] = {
    "incremental_strict": {
        "description": "Default safe incremental deduplication: auto-associates exact & structured matches, holds probable/similarity candidates for review, preserves all evidence.",
        "dry_run": False,
        "enable_exact_matching": True,
        "enable_structured_matching": True,
        "enable_source_aware_matching": True,
        "enable_similarity_candidates": True,
        "auto_associate_exact": True,
        "auto_associate_structured": True,
        "auto_merge_probable_matches": False,
        "auto_merge_similarity_candidates": False,
    },
    "full_ecosystem_reconcile": {
        "description": "Idempotent cross-stage & historical batch reconciliation across Stages 7-42 with checkpointing and Stage 22 graph edge reconciliation.",
        "dry_run": False,
        "resume_from_checkpoint": True,
        "enable_graph_reconciliation": True,
        "enable_search_indexing": True,
        "batch_size": 500,
    },
    "dry_run_preview": {
        "description": "Evaluates canonical identities, candidates, and conflicts across observations without persisting entity mutations or merges.",
        "dry_run": True,
        "enable_similarity_candidates": True,
    },
    "candidate_review_strict": {
        "description": "Strict zero-auto-structured mode: auto-associates exact key matches only; routes structured and similarity candidates for review.",
        "auto_associate_exact": True,
        "auto_associate_structured": False,
        "auto_merge_probable_matches": False,
        "auto_merge_similarity_candidates": False,
    },
    "high_throughput_batch": {
        "description": "High-throughput indexed canonical key & exact/structured reconciliation optimized for large URL/DNS/API inventories.",
        "enable_similarity_candidates": False,
        "batch_size": 1000,
        "max_records_per_run": 25000,
    },
}

DEFAULT_CANONICAL_RULES: List[CanonicalRuleSpec] = [
    CanonicalRuleSpec(
        rule_id="rule:domain_hostname",
        entity_type=DedupEntityType.HOSTNAME,
        case_policy="lowercase",
        defaults_policy="strip_trailing_dot_idna",
        distinguishing_fields=["fqdn_labels", "root_domain"],
        optional_fields=["punycode", "unicode"],
        ambiguity_rules=["Never merge subdomain into root_domain; keep wildcard prefixes separate."],
    ),
    CanonicalRuleSpec(
        rule_id="rule:dns_record",
        entity_type=DedupEntityType.DNS_RECORD,
        case_policy="lowercase_host_preserve_txt",
        defaults_policy="normalize_mx_priority_and_rrtype",
        distinguishing_fields=["fqdn", "rrtype", "rdata"],
        optional_fields=["ttl"],
        ambiguity_rules=["Different RRTYPE (A vs AAAA vs CNAME vs MX) or distinct rdata remain separate."],
    ),
    CanonicalRuleSpec(
        rule_id="rule:network_ip",
        entity_type=DedupEntityType.IPV6,
        case_policy="lowercase_rfc5952",
        defaults_policy="compress_ipv6_unwrap_v4mapped",
        distinguishing_fields=["ip_canonical", "ip_version"],
        optional_fields=["rfc_scope"],
        ambiguity_rules=["IPv4-mapped ::ffff:192.0.2.1 resolves identically to 192.0.2.1 IPv4."],
    ),
    CanonicalRuleSpec(
        rule_id="rule:network_service",
        entity_type=DedupEntityType.NETWORK_SERVICE,
        case_policy="lowercase",
        defaults_policy="preserve_port_and_protocol",
        distinguishing_fields=["host", "port", "protocol"],
        optional_fields=["service_name", "banner_hash"],
        ambiguity_rules=["Different port or protocol (80/tcp vs 443/tcp vs 53/udp) NEVER merge."],
    ),
    CanonicalRuleSpec(
        rule_id="rule:web_url",
        entity_type=DedupEntityType.URL,
        case_policy="lowercase_scheme_host",
        defaults_policy="preserve_scheme_path_param_names",
        distinguishing_fields=["scheme", "host", "port", "path", "param_names", "fragment"],
        optional_fields=["status_code", "content_hash"],
        ambiguity_rules=["HTTP vs HTTPS remain distinct unless explicit scheme-upgrade alias is reviewed; redact secret query values."],
    ),
    CanonicalRuleSpec(
        rule_id="rule:api_endpoint",
        entity_type=DedupEntityType.API_ENDPOINT,
        case_policy="uppercase_method_lowercase_origin",
        defaults_policy="template_colon_angle_placeholders_preserve_method",
        distinguishing_fields=["scheme", "host", "port", "http_method", "path_template", "api_version", "application", "param_names"],
        optional_fields=["operation_id", "content_type"],
        ambiguity_rules=["GET vs POST vs PUT vs DELETE or different app/version NEVER merge."],
    ),
    CanonicalRuleSpec(
        rule_id="rule:js_asset",
        entity_type=DedupEntityType.JS_ASSET,
        case_policy="lowercase_origin_preserve_path",
        defaults_policy="distinguish_hash_and_app_context",
        distinguishing_fields=["canonical_url", "application", "content_hash"],
        optional_fields=["sourcemap_url", "build_version"],
        ambiguity_rules=["Identical content hashes at distinct URLs correlate cleanly without merging URLs."],
    ),
    CanonicalRuleSpec(
        rule_id="rule:software_version",
        entity_type=DedupEntityType.SOFTWARE_VERSION,
        case_policy="lowercase_slug_preserve_ver_parts",
        defaults_policy="never_fabricate_patch_digits",
        distinguishing_fields=["product_id", "normalized_version", "application"],
        optional_fields=["vendor", "version_scheme"],
        ambiguity_rules=["Distinct versions (e.g., 1.24 vs 1.24.0 vs 1.26.1) remain strictly separate."],
    ),
    CanonicalRuleSpec(
        rule_id="rule:external_provider",
        entity_type=DedupEntityType.PROVIDER_OBSERVATION,
        case_policy="lowercase_provider_namespace",
        defaults_policy="namespace_by_provider_and_record_id",
        distinguishing_fields=["provider_id", "source_record_id", "query_type", "entity_key"],
        optional_fields=["provider_confidence", "observed_at"],
        ambiguity_rules=["Records from distinct providers remain distinct independent confirmations/conflicts."],
    ),
    CanonicalRuleSpec(
        rule_id="rule:tool_executable",
        entity_type=DedupEntityType.EXECUTABLE_IDENTITY,
        case_policy="preserve_posix_case",
        defaults_policy="resolve_realpath_and_identity",
        distinguishing_fields=["tool_id", "resolved_path", "identity_marker"],
        optional_fields=["detected_version"],
        ambiguity_rules=["python-httpx vs PD httpx identity collisions must stay separate."],
    ),
]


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
    ser: Optional[ParameterSerialization] = None,
) -> ParameterDefinition:
    if ser is None:
        ser = ParameterSerialization.BOOLEAN_SWITCH if ptype == ParameterType.BOOLEAN else ParameterSerialization.FLAG_VALUE_SPACE
    return ParameterDefinition(
        parameter_id=f"deduplication.{name}",
        tool_id="deduplication",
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


DEDUP_PARAMETERS: List[ParameterDefinition] = [
    # 14 Non-Boolean Parameters
    _p("profile", "Deduplication Profile Preset", "Operational profile governing matching strictness and batching.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.GENERAL, "incremental_strict", "--profile", allowed=list(DEDUP_PROFILES.keys())),
    _p("workspace_id", "Workspace Scope Identifier", "Workspace boundary isolating canonical entities, aliases, and graph links.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, "default", "--workspace"),
    _p("target_scope", "Target Scope Filter", "Optional authorized target filter for scoped deduplication/reconciliation.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, None, "--target"),
    _p("selected_entity_types", "Entity Types Filter", "Comma-separated entity types (e.g., hostname,url,api_endpoint).", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, None, "--entity-types"),
    _p("selected_source_stages", "Source Stages Filter", "Comma-separated source stages (e.g., stage7,stage34,stage40).", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, None, "--source-stages"),
    _p("merge_conflict_policy", "Conflict Resolution Policy", "Action when candidate fields conflict across observations.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.FILTER, "hold_and_flag", "--conflict-policy", allowed=["hold_and_flag", "prefer_highest_confidence", "manual_review_only"]),
    _p("survivor_selection_policy", "Canonical Survivor Policy", "Deterministic canonical entity selection rule when merging duplicates.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.DISCOVERY, "highest_confidence_then_oldest", "--survivor-policy", allowed=["highest_confidence_then_oldest", "most_sources_then_lexicographic", "lexicographic_canonical_id"]),
    _p("normalizer_version_pin", "Normalizer Version Pin", "Deterministic normalization rule version identifier.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.PROBE, NORMALIZER_RULE_VERSION, "--norm-version"),
    _p("similarity_threshold", "Similarity Candidate Threshold", "Minimum lexical similarity (0.50-0.99) to surface candidate duplicates for review.", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.TIMING, 0.78, "--sim-threshold", min_v=0.50, max_v=0.99),
    _p("exact_confidence_floor", "Exact Match Confidence Floor", "Minimum confidence score for verified exact identity auto-association.", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.TIMING, 0.95, "--exact-floor", min_v=0.80, max_v=1.00),
    _p("structured_confidence_floor", "Structured Match Confidence Floor", "Minimum confidence score for multi-attribute structured matching.", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.TIMING, 0.85, "--struct-floor", min_v=0.70, max_v=0.99),
    _p("batch_size", "Reconciliation Batch Size", "Records processed per checkpointed transaction batch.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 200, "--batch-size", min_v=10, max_v=5000),
    _p("max_records_per_run", "Max Records Per Reconciliation Run", "Bounded maximum records processed in a single reconciliation execution.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 5000, "--max-records", min_v=10, max_v=100000),
    _p("history_retention_days", "History & Audit Retention (Days)", "Days to retain reversible association history & decision logs.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 90, "--retention-days", min_v=1, max_v=3650),
    # 38 Boolean Toggle Parameters (including 5 Locked Mandatory Guards)
    _p("enable_deduplication", "Enable Universal Deduplication", "Master toggle for Stage 43 normalization and identity resolution.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--enable-dedup"),
    _p("dry_run", "Dry-Run Plan / Preview Mode", "Simulate normalization, matching & reconciliation without modifying entities.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, False, "--dry-run"),
    _p("resume_from_checkpoint", "Resume From Last Checkpoint", "Continue batch reconciliation from saved cursor checkpoint.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--resume"),
    _p("include_domain_dns", "Include Domain & DNS Entities", "Normalize & deduplicate root domains, subdomains, hostnames & DNS records.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--inc-dns"),
    _p("include_network", "Include Network & Service Entities", "Normalize & deduplicate IPv4, IPv6, CIDR, ASN & host:port/proto services.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--inc-network"),
    _p("include_web", "Include Web & Origin Entities", "Normalize & deduplicate URLs, origins, paths, query names, vhosts & pages.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--inc-web"),
    _p("include_js_api", "Include JavaScript & API Entities", "Normalize & deduplicate JS assets, source maps, endpoints, schemas & params.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--inc-js-api"),
    _p("include_tech_infra", "Include Tech & Infrastructure Entities", "Normalize & deduplicate technologies, versions, WAF, CDN & hosting entities.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--inc-tech-infra"),
    _p("include_providers_tools", "Include Providers & Tool Health Entities", "Normalize & deduplicate Stage 40 providers & Stage 42 tools/executables.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--inc-providers-tools"),
    _p("include_evidence_history", "Include Evidence & Historical Records", "Normalize & index evidence artifacts, source refs & historical observations.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--inc-evidence"),
    _p("strict_url_port_preservation", "Preserve Non-Default Ports", "Strip only HTTP :80 and HTTPS :443 default ports; keep non-default ports distinct.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--keep-ports"),
    _p("preserve_url_fragment_when_meaningful", "Preserve Meaningful SPA Fragments", "Keep URL fragments (`#/...`, API hash routes) distinct from empty fragments.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--keep-fragments"),
    _p("preserve_query_param_names", "Preserve Query Parameter Names", "Never drop distinguishing URL/endpoint query parameter names.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--keep-params"),
    _p("preserve_http_method_distinction", "Preserve HTTP Method Distinction", "Keep GET vs POST vs PUT vs DELETE API endpoints strictly separate.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--keep-methods"),
    _p("preserve_software_version_distinction", "Preserve Software Version Distinction", "Prevent different software versions (e.g., 1.24 vs 1.24.0) from merging.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--keep-versions"),
    _p("preserve_port_protocol_distinction", "Preserve Port & Protocol Distinction", "Keep distinct transport protocols (tcp/udp) & ports separate.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--keep-proto-ports"),
    _p("enable_idn_punycode_normalization", "Normalize IDN / Punycode Domains", "Unify equivalent IDN Unicode & `xn--` Punycode labels safely.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--norm-idn"),
    _p("enable_ipv6_compression", "Normalize IPv6 RFC 5952 Compression", "Compress IPv6 expanded addresses consistently to RFC 5952 canonical form.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--norm-ipv6"),
    _p("enable_exact_matching", "Enable Exact Canonical Key Matching", "Match observations sharing deterministic exact canonical identity keys.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--exact-match"),
    _p("enable_structured_matching", "Enable Structured Multi-Field Matching", "Match compound entities where all distinguishing attributes agree.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--struct-match"),
    _p("enable_source_aware_matching", "Enable Source-Aware Namespace Matching", "Equate semantically equivalent records reported across disparate tools cleanly.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--source-match"),
    _p("enable_content_hash_matching", "Enable Content Hash Asset Correlation", "Index SHA-256 content hashes for JS/static assets without conflating URLs.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--hash-match"),
    _p("enable_similarity_candidates", "Enable Similarity Candidate Detection", "Surface near-duplicate candidates for human review without auto-merging.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--sim-candidates"),
    _p("auto_associate_exact", "Auto-Associate Verified Exact Matches", "Automatically link exact canonical key matches onto existing canonical entity.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--auto-exact"),
    _p("auto_associate_structured", "Auto-Associate Verified Structured Matches", "Automatically link strong structured matches when no fields conflict.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--auto-struct"),
    _p("auto_merge_probable_matches", "Permit Probable Auto-Merge (Unsafe if On)", "Keep False so probable matches remain provisional pending evidence.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, False, "--auto-probable"),
    _p("auto_merge_similarity_candidates", "Permit Similarity Auto-Merge (Unsafe if On)", "Keep False; fuzzy similarity never proves canonical identity automatically.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, False, "--auto-similarity"),
    _p("enable_graph_reconciliation", "Reconcile Stage 22 Graph Entities & Edges", "Update Stage 7/22 graph references cleanly while preserving distinct edge types.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--graph-reconcile"),
    _p("enable_search_indexing", "Enable Multi-Form Search Indexing", "Index canonical, original, normalized, alias & source record ID lookups.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--search-index"),
    _p("output_json", "Include JSON Report Format", "Enable secret-redacted JSON deduplication & reconciliation exports.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-json"),
    _p("output_markdown", "Include Markdown Report Format", "Enable Markdown deduplication summary exports.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-md"),
    _p("output_html", "Include Escaped HTML Report Format", "Enable XSS-escaped HTML report exports.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-html"),
    _p("output_csv", "Include Formula-Safe CSV Report Format", "Enable CSV-injection-neutralized entity table exports.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-csv"),
    # 5 Locked Mandatory Safety Guards
    _p("require_manual_merge_confirmation", "Guard: Require Manual Merge Confirmation", "Mandatory guard rejecting unconfirmed manual canonical merges.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-confirm-merge"),
    _p("forbid_destructive_obs_deletion", "Guard: Preserve Immutable Observations", "Mandatory guard prohibiting physical deletion of source observations.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-keep-obs"),
    _p("preserve_source_provenance", "Guard: Preserve Source & Evidence Provenance", "Mandatory guard requiring source IDs, timestamps & hashes stay intact.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-provenance"),
    _p("enforce_workspace_isolation", "Guard: Enforce Workspace & Scope Isolation", "Mandatory guard preventing cross-workspace entity matching or leaks.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-ws-isolation"),
    _p("redact_secrets_in_keys", "Guard: Scrub Secret Tokens From Identity Keys", "Mandatory guard redacting tokens/keys in query strings & payloads prior to hashing.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-redact"),
]


def get_stage43_parameter_schema() -> ToolParameterSchema:
    params_dict = {d.parameter_id.split(".", 1)[1]: d for d in DEDUP_PARAMETERS}
    b_cnt = sum(1 for d in DEDUP_PARAMETERS if d.param_type == ParameterType.BOOLEAN)
    nb_cnt = len(DEDUP_PARAMETERS) - b_cnt
    groups = sorted({d.group.value for d in DEDUP_PARAMETERS})
    return ToolParameterSchema(
        tool_id="deduplication",
        tool_name="Stage 43 Universal Deduplication Engine",
        version=NORMALIZER_RULE_VERSION,
        parameters=params_dict,
        groups=groups,
        total_parameters=len(DEDUP_PARAMETERS),
        boolean_count=b_cnt,
        non_boolean_count=nb_cnt,
        supported_count=len(DEDUP_PARAMETERS),
        unsupported_count=0,
    )


def resolve_stage43_config(
    *,
    profile: Optional[str] = None,
    saved_config: Optional[Dict[str, Any]] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
) -> Tuple[DedupConfig, Dict[str, ResolvedConfigFlag], List[str]]:
    """
    Resolve effective configuration cleanly with provenance:
    explicit_overrides > profile > saved_config > system_default > mandatory_guard.
    """
    warnings: List[str] = []
    schema = get_stage43_parameter_schema()
    prof_name = (profile or (explicit_overrides or {}).get("profile") or "incremental_strict").strip()
    if prof_name not in DEDUP_PROFILES:
        warnings.append(f"Unknown profile '{prof_name}'; falling back cleanly to 'incremental_strict'.")
        prof_name = "incremental_strict"
    prof_vals = DEDUP_PROFILES.get(prof_name, {})

    resolved_vals: Dict[str, Any] = {}
    resolved_flags: Dict[str, ResolvedConfigFlag] = {}

    for key, pdef in schema.parameters.items():
        if key in MANDATORY_DEDUP_GUARDS:
            if explicit_overrides and explicit_overrides.get(key) is False:
                raise ValueError(f"Mandatory safety guard '{key}' cannot be disabled.")
            resolved_vals[key] = True
            resolved_flags[key] = ResolvedConfigFlag(name=key, value=True, source="mandatory_guard")
            continue
        if explicit_overrides and key in explicit_overrides and explicit_overrides[key] is not None:
            val = explicit_overrides[key]
            src = "explicit_override"
        elif key in prof_vals and prof_vals[key] is not None:
            val = prof_vals[key]
            src = "profile"
        elif saved_config and key in saved_config and saved_config[key] is not None:
            val = saved_config[key]
            src = "saved_config"
        else:
            val = pdef.default
            src = "system_default"
        resolved_vals[key] = val
        resolved_flags[key] = ResolvedConfigFlag(name=key, value=val, source=src)

    resolved_vals["profile"] = prof_name
    cfg = DedupConfig(**resolved_vals, resolved_flags=resolved_flags)
    return cfg, resolved_flags, warnings
