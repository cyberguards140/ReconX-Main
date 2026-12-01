"""
ReconX Stage 44 — Correlation Profiles, Mandatory Safety Guards & 62-Parameter Schema.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from reconx.core.correlation.models import (
    CORRELATION_ENGINE_VERSION,
    CorrelationConfig,
    ResolvedCorrelationFlag,
)
from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)

MANDATORY_CORRELATION_GUARDS = frozenset({
    "require_evidence_for_relationship",
    "forbid_auto_ownership_inference",
    "forbid_destructive_obs_modification",
    "enforce_workspace_and_scope_limits",
    "redact_secrets_in_explanations",
})

CORRELATION_PROFILES: Dict[str, Dict[str, Any]] = {
    "incremental_strict": {
        "description": "Default safe incremental correlation: evaluates new/updated observations, preserves source independence & history, never guesses ownership.",
        "dry_run": False,
        "incremental_only": True,
        "enable_conflict_detection": True,
        "enable_historical_tracking": True,
        "enable_stage22_graph_sync": True,
        "allow_hypothetical_relationships": False,
        "min_confidence": 0.25,
    },
    "full_ecosystem_correlate": {
        "description": "Full cross-stage correlation across Stage 7-43 records with bounded graph sync, history delta classification and analytics views.",
        "dry_run": False,
        "incremental_only": False,
        "enable_backfill": True,
        "enable_conflict_detection": True,
        "enable_historical_tracking": True,
        "enable_stage22_graph_sync": True,
        "batch_size": 500,
    },
    "dry_run_preview": {
        "description": "Simulates rule evaluation, confidence calculation and conflict checks without persisting relationship mutations.",
        "dry_run": True,
        "enable_conflict_detection": True,
        "include_confidence_breakdown": True,
    },
    "application_deep_analysis": {
        "description": "Focuses on web origins, pages, JS assets, Stage 34-37 API endpoints/schemas/parameters, and technology/lifecycle links.",
        "rule_groups": "web,js_api,technology,infrastructure",
        "enable_application_view": True,
        "enable_cross_app_view": True,
        "max_graph_depth": 3,
    },
    "infrastructure_audit": {
        "description": "Focuses on DNS chains, IP/ASN/CIDR, services, certificates, CDN/WAF, hosting providers and cross-source discrepancies.",
        "rule_groups": "dns_domain,network,infrastructure,external_intel,tool_evidence",
        "enable_infrastructure_view": True,
        "detect_shared_infrastructure": True,
        "flag_stale_provider_data": True,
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
    ser: Optional[ParameterSerialization] = None,
) -> ParameterDefinition:
    if ser is None:
        ser = ParameterSerialization.BOOLEAN_SWITCH if ptype == ParameterType.BOOLEAN else ParameterSerialization.FLAG_VALUE_SPACE
    return ParameterDefinition(
        parameter_id=f"correlation.{name}",
        tool_id="correlation",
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


CORRELATION_PARAMETERS: List[ParameterDefinition] = [
    # 21 Non-Boolean Parameters
    _p("workspace_id", "Workspace Identifier", "Workspace isolation boundary for correlation records.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.GENERAL, "default", "--workspace"),
    _p("profile", "Correlation Profile", "Predefined correlation execution profile.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.GENERAL, "incremental_strict", "--profile", allowed=list(CORRELATION_PROFILES.keys())),
    _p("target_scope", "Target Scope Filter", "Optional target/application scope boundary filter.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.GENERAL, "", "--target"),
    _p("enabled_rules", "Specific Rule IDs", "Comma-separated correlation rule IDs to execute (blank = all enabled).", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.DISCOVERY, "", "--rules"),
    _p("rule_groups", "Rule Category Groups", "Comma-separated rule groups (all, dns_domain, network, web, js_api, technology, infrastructure, external_intel, tool_evidence).", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.DISCOVERY, "all", "--rule-groups"),
    _p("entity_type_filter", "Entity Type Filter", "Comma-separated canonical entity types to include.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, "", "--entity-types"),
    _p("relationship_type_filter", "Relationship Type Filter", "Comma-separated relationship types to emit or traverse.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, "", "--rel-types"),
    _p("source_filter", "Source Tool/Provider Filter", "Comma-separated source tools or providers.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, "", "--sources"),
    _p("min_confidence", "Minimum Confidence Threshold", "Minimum confidence threshold required to persist/display relationships.", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.FILTER, 0.25, "--min-confidence", min_v=0.0, max_v=1.0),
    _p("high_confidence_threshold", "High Confidence Threshold", "Score threshold for High/Strongly Corroborated label.", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.FILTER, 0.80, "--high-confidence", min_v=0.5, max_v=1.0),
    _p("observation_window_days", "Observation Time Window (Days)", "Active correlation observation window in days.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 90, "--window-days", min_v=1, max_v=3650),
    _p("historical_range_days", "Historical Comparison Range (Days)", "Lookback range for historical timeline comparisons.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 180, "--history-days", min_v=1, max_v=3650),
    _p("stale_provider_days", "Stale Provider Age Threshold (Days)", "Age after which external provider data is flagged stale.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 30, "--stale-days", min_v=1, max_v=730),
    _p("relationship_ttl_days", "Explicit Relationship Expiry TTL (Days)", "Policy TTL when explicit auto-expiry is enabled.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 365, "--ttl-days", min_v=1, max_v=3650),
    _p("batch_size", "Batch Size", "Input facts processed per checkpoint batch.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 250, "--batch-size", min_v=10, max_v=5000),
    _p("max_concurrency", "Rule Evaluation Concurrency", "Bounded parallel rule evaluation workers.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 4, "--concurrency", min_v=1, max_v=16),
    _p("max_graph_depth", "Maximum Graph Traversal Depth", "Hard BFS depth cap for interactive graph and search traversal.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.PROBE, 2, "--graph-depth", min_v=1, max_v=5),
    _p("max_graph_nodes", "Maximum Graph Nodes Limit", "Bounded node limit preventing giant graph payloads.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.PROBE, 150, "--graph-max-nodes", min_v=5, max_v=500),
    _p("max_graph_edges", "Maximum Graph Edges Limit", "Bounded edge limit preventing giant graph payloads.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.PROBE, 300, "--graph-max-edges", min_v=5, max_v=1500),
    _p("max_backfill_records", "Maximum Historical Backfill Cap", "Hard safety cap for backfill scans.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.ADVANCED, 2500, "--max-backfill", min_v=10, max_v=5000),
    _p("max_retry_attempts", "Transient Rule Retry Attempts", "Bounded retries for transient SQLite lock errors.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 2, "--retries", min_v=0, max_v=5),
    # 46 Boolean Toggle Parameters (41 configurable + 5 mandatory locked guards)
    _p("dry_run", "Dry-Run Correlation Preview", "Evaluate rules and return summary without writing relationships.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, False, "--dry-run"),
    _p("incremental_only", "Incremental Delta Correlation", "Process un-correlated or updated inputs incrementally.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--incremental"),
    _p("include_dns_domain_rules", "Enable Domain & DNS Rules", "Run subdomain, A/AAAA/CNAME/MX/NS/TXT & CT certificate correlation.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--dns-rules"),
    _p("include_network_rules", "Enable Network & ASN Rules", "Run IP->ASN, CIDR, port, service & TLS correlation.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--net-rules"),
    _p("include_web_http_rules", "Enable Web & HTTP Rules", "Run origin, page, asset, redirect & HTTP metadata correlation.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--web-rules"),
    _p("include_js_api_rules", "Enable JS & API Rules", "Run JS asset, call-site, endpoint, schema & parameter correlation.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--api-rules"),
    _p("include_tech_lifecycle_rules", "Enable Tech & Lifecycle Rules", "Run product, vendor, version & Stage 41 lifecycle correlation.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--tech-rules"),
    _p("include_infra_rules", "Enable Infrastructure Rules", "Run CDN, WAF, reverse proxy, cloud & edge correlation.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--infra-rules"),
    _p("include_external_provider_rules", "Enable External Provider Rules", "Correlate Stage 40 external provider records against local observations.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--ext-rules"),
    _p("include_tool_evidence_rules", "Enable Tool & Evidence Rules", "Link observations to Stage 42 tools, adapters and artifacts.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--tool-rules"),
    _p("detect_shared_infrastructure", "Detect Shared Infrastructure", "Identify shared IP/NS/CDN edges clearly labeled without implying ownership.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--shared-infra"),
    _p("enable_conflict_detection", "Enable Conflict Detection", "Identify DNS, tech, version, API method & provider contradictions.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--detect-conflicts"),
    _p("flag_stale_provider_data", "Flag Stale Provider Records", "Distinguish stale external datasets from fresh local scans.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--flag-stale"),
    _p("distinguish_legitimate_cdn_variation", "Recognize Multi-IP CDN Rotation", "Classify anycast/CDN multi-IP observations as variation when evidenced.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--cdn-variation"),
    _p("enable_historical_tracking", "Enable Historical State Tracking", "Record relationship discoveries, confidence deltas & temporal transitions.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, True, "--track-history"),
    _p("enable_backfill", "Enable Historical Backfill", "Include historical Stage 7-43 records within capped backfill limits.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, False, "--backfill"),
    _p("mark_unseen_as_not_observed_only", "Never Delete Single-Scan Absences", "Mark temporarily absent edges as not_observed_latest rather than deleted.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--preserve-unseen"),
    _p("enable_stage22_graph_sync", "Sync to Stage 22 Graph Engine", "Project target relationships cleanly into Stage 22/7 graph views.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--graph-sync"),
    _p("include_tool_health_in_graph", "Include Tool-Health Edges in Target Graph", "Opt-in toggle to show tool/evidence nodes alongside target graph.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, False, "--graph-tool-health"),
    _p("deduplicate_equivalent_edges", "Deduplicate Equivalent Graph Edges", "Consolidate identical (src, tgt, type, dir, ctx) edges across sources.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--dedup-edges"),
    _p("preserve_distinct_edge_semantics", "Preserve Distinct Relationship Types", "Never collapse semantically distinct edge types between identical nodes.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--preserve-edge-types"),
    _p("corroborate_multi_source", "Score Multi-Source Corroboration", "Boost confidence only when genuinely independent upstream sources agree.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--corroborate"),
    _p("dedup_same_source_repeats", "Collapse Same-Source Repeats", "Prevent duplicate scans/mirrors from inflating independent source count.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--collapse-repeats"),
    _p("penalize_single_header_weak_tech", "Cap Single-Header Weak Tech Confidence", "Prevent high confidence from ambiguous single HTTP headers alone.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--cap-weak-tech"),
    _p("block_cdn_origin_inference", "Forbid CDN IP Origin Attribution", "Do not infer backend origin hosting solely from CDN edge IPs.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--block-cdn-origin"),
    _p("resume_from_checkpoint", "Resume Interrupted Correlation Jobs", "Allow checkpoint resumption on batch runs.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, True, "--resume"),
    _p("isolate_failing_rules", "Isolate Individual Rule Failures", "Prevent an exception in one rule from halting unrelated rules.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, True, "--isolate-rules"),
    _p("enable_search_indexing", "Enable Relationship Search Indexing", "Keep multi-dimensional search filters updated.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--search-index"),
    _p("enable_application_view", "Compute Application Relationship View", "Enable connected application stack & API analysis view.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--app-view"),
    _p("enable_infrastructure_view", "Compute Infrastructure Relationship View", "Enable DNS/IP/ASN/CDN/WAF infrastructure view.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--infra-view"),
    _p("enable_cross_app_view", "Compute Cross-App Shared View", "Enable cross-application shared frontend/API/infra view.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--cross-app-view"),
    _p("require_independent_corroboration", "Require >=2 Independent Sources Filter", "Only emit relationships corroborated by >=2 independent sources.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, False, "--require-corroboration"),
    _p("allow_hypothetical_relationships", "Allow Hypothetical Candidates", "Include explicitly labeled hypothetical relationships when weakly indicated.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, False, "--allow-hypothetical"),
    _p("auto_expire_stale_relationships", "Expire Stale Relationships By Policy TTL", "Transition relationships exceeding policy TTL to expired status cleanly.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, False, "--auto-expire"),
    _p("include_contradictory_evidence", "Attach Contradictory Evidence Details", "Include opposing observations inside relationship explanations.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--include-contradictions"),
    _p("include_confidence_breakdown", "Attach Explainable Confidence Math", "Include factor-by-factor confidence scoring breakdown.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--include-breakdown"),
    _p("redact_secrets", "Scrub Secret Patterns in Outputs", "Apply secret scrubbing to responses and evidence excerpts.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--redact"),
    _p("output_json", "Enable JSON Report Export", "Enable redacted JSON relationship & graph report export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-json"),
    _p("output_markdown", "Enable Markdown Report Export", "Enable Markdown correlation intelligence export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-md"),
    _p("output_html", "Enable Escaped HTML Export", "Enable XSS-escaped HTML correlation report export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-html"),
    _p("output_csv", "Enable Formula-Safe CSV Export", "Enable CSV-injection-neutralized relationship table export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-csv"),
    # 5 Mandatory Locked Guards
    _p("require_evidence_for_relationship", "Guard: Require Evidence Per Relationship", "Mandatory guard: no relationship created without source observation & explanation.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-require-evidence"),
    _p("forbid_auto_ownership_inference", "Guard: Forbid Ownership Claims From Shared Infra", "Mandatory guard: shared IP/NS/CDN/redirect never proves shared ownership.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-no-ownership"),
    _p("forbid_destructive_obs_modification", "Guard: Preserve Immutable Source Observations", "Mandatory guard: source observations remain immutable across conflicts & updates.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-immutable-obs"),
    _p("enforce_workspace_and_scope_limits", "Guard: Enforce Workspace & Scope Boundaries", "Mandatory guard: blocks cross-workspace leaks and enforces graph/backfill bounds.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-scope-limits"),
    _p("redact_secrets_in_explanations", "Guard: Redact Secrets in Explanations & Exports", "Mandatory guard: scrubs tokens, credentials & secrets before persistence or export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-redact-secrets"),
]


def get_stage44_parameter_schema() -> ToolParameterSchema:
    params_dict = {d.parameter_id.split(".", 1)[1]: d for d in CORRELATION_PARAMETERS}
    b_cnt = sum(1 for d in CORRELATION_PARAMETERS if d.param_type == ParameterType.BOOLEAN)
    nb_cnt = len(CORRELATION_PARAMETERS) - b_cnt
    groups = sorted({d.group.value for d in CORRELATION_PARAMETERS})
    return ToolParameterSchema(
        tool_id="correlation",
        tool_name="Cross-Source Correlation Engine (Stage 44)",
        version=CORRELATION_ENGINE_VERSION,
        parameters=params_dict,
        groups=groups,
        total_parameters=len(CORRELATION_PARAMETERS),
        boolean_count=b_cnt,
        non_boolean_count=nb_cnt,
        supported_count=len(CORRELATION_PARAMETERS),
        unsupported_count=0,
    )


def resolve_stage44_config(
    *,
    profile: Optional[str] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
    persisted_config: Optional[Dict[str, Any]] = None,
) -> Tuple[CorrelationConfig, Dict[str, ResolvedCorrelationFlag], List[str]]:
    """Precedence resolver preserving omitted vs explicit OFF vs explicit ON and enforcing mandatory guards."""
    schema = get_stage44_parameter_schema()
    resolved_flags: Dict[str, ResolvedCorrelationFlag] = {}
    warnings: List[str] = []
    values: Dict[str, Any] = {}

    prof_name = (profile or (explicit_overrides or {}).get("profile") or "incremental_strict").strip()
    if prof_name not in CORRELATION_PROFILES:
        warnings.append(f"Unknown profile '{prof_name}'; falling back cleanly to 'incremental_strict'.")
        prof_name = "incremental_strict"
    prof_vals = CORRELATION_PROFILES.get(prof_name, {})

    for key, pdef in schema.parameters.items():
        if key in MANDATORY_CORRELATION_GUARDS:
            if explicit_overrides and explicit_overrides.get(key) is False:
                raise ValueError(f"Mandatory safety guard '{key}' cannot be disabled.")
            values[key] = True
            resolved_flags[key] = ResolvedCorrelationFlag(key=key, value=True, source="mandatory_guard", locked=True)
            continue
        if explicit_overrides and key in explicit_overrides and explicit_overrides[key] is not None:
            val = explicit_overrides[key]
            src = "explicit_override"
        elif explicit_overrides and f"correlation.{key}" in explicit_overrides and explicit_overrides[f"correlation.{key}"] is not None:
            val = explicit_overrides[f"correlation.{key}"]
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
        resolved_flags[key] = ResolvedCorrelationFlag(key=key, value=val, source=src, locked=False)

    values["profile"] = prof_name
    cfg = CorrelationConfig(**values, resolved_flags=resolved_flags)
    return cfg, resolved_flags, warnings
