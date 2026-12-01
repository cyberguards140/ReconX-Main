"""
ReconX Stage 45 — Evolution Profiles, Mandatory Safety Guards & 62-Parameter Schema.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from reconx.core.evolution.models import (
    EVOLUTION_ENGINE_VERSION,
    EvolutionConfig,
    ResolvedEvolutionFlag,
)
from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)

MANDATORY_EVOLUTION_GUARDS = frozenset({
    "forbid_missing_equals_deleted",
    "forbid_cross_target_comparison",
    "preserve_immutable_history",
    "forbid_vuln_inference_from_lifecycle",
    "redact_secrets_in_history",
})

EVOLUTION_PROFILES: Dict[str, Dict[str, Any]] = {
    "latest_compatible_diff": {
        "description": "Default safe historical comparison across the latest two compatible snapshots, distinguishing missing observations from removal and tracking attributes, content hashes & Stage 44 relationships.",
        "dry_run": False,
        "compare_complete_only": False,
        "allow_partial_with_warning": True,
        "enable_entity_presence_diff": True,
        "enable_attribute_diff": True,
        "enable_content_hash_comparison": True,
        "enable_stage44_relationship_diff": True,
    },
    "strict_complete_only": {
        "description": "Requires both baseline and current snapshots to be COMPLETE before comparing; supports formal absence assessment policies.",
        "compare_complete_only": True,
        "allow_partial_with_warning": False,
        "require_complete_for_absence": True,
    },
    "dry_run_backfill": {
        "description": "Simulates reconstructed historical snapshots and delta extraction from existing Stage 7-44 records without mutating state.",
        "dry_run": True,
        "allow_reconstructed_snapshots": True,
    },
    "app_js_api_drift": {
        "description": "Focused evolution analysis across web origins, JS bundles, source maps, API endpoints, parameters, schemas & frontend-backend comms.",
        "entity_categories": "web_origin,url,web_page,js_asset,source_map,api_endpoint,api_schema,parameter_def",
        "enable_content_hash_comparison": True,
        "enable_js_api_schema_diff": True,
    },
    "infra_lifecycle_audit": {
        "description": "Tracks DNS/IP/ASN/CIDR, services, certificates, CDN/WAF/hosting shifts and Stage 41 software support transitions safely.",
        "entity_categories": "hostname,root_domain,subdomain,dns_record,ipv4,ipv6,network_service,technology,software_version,cdn_provider,waf_product,hosting_provider",
        "enable_tech_lifecycle_history": True,
        "enable_infra_certificate_diff": True,
        "include_stage40_provider_context": True,
        "include_stage42_tool_health_context": True,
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
        parameter_id=f"evolution.{name}",
        tool_id="evolution",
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


EVOLUTION_PARAMETERS: List[ParameterDefinition] = [
    # 18 Non-Boolean Parameters
    _p("workspace_id", "Workspace Identifier", "Workspace boundary isolating snapshots, timelines and changes.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.GENERAL, "default", "--workspace"),
    _p("profile", "Evolution Analysis Profile", "Predefined snapshot comparison and historical analysis profile.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.GENERAL, "latest_compatible_diff", "--profile", allowed=list(EVOLUTION_PROFILES.keys())),
    _p("target_scope", "Target Scope Boundary", "Authorized target identifier isolating comparisons.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, "default", "--target"),
    _p("scope_definition_ref", "Scope Definition Hash/Ref", "Reference preventing silent comparison across incompatible scope rules.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, "default", "--scope-ref"),
    _p("baseline_snapshot_id", "Baseline Snapshot ID", "Explicit baseline snapshot identifier (blank = auto-select compatible).", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.GENERAL, "", "--base"),
    _p("current_snapshot_id", "Current Snapshot ID", "Explicit comparison snapshot identifier (blank = latest).", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.GENERAL, "", "--current"),
    _p("entity_categories", "Entity Categories Filter", "Comma-separated entity types included in comparison (all = all).", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, "all", "--entity-categories"),
    _p("change_categories", "Change Families Filter", "Comma-separated change families (asset_lifecycle,domain_dns,network,web,javascript_api,technology,infrastructure,relationship).", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, "all", "--change-categories"),
    _p("source_filter", "Source Tool/Provider Filter", "Restrict comparison to specific source tools or external providers.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, "", "--sources"),
    _p("absence_policy", "Absence Assessment Policy", "Policy controlling no_longer_observed vs potentially/confirmed absent classifications.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.PROBE, "not_observed_default", "--absence-policy", allowed=["not_observed_default", "conservative_multi_run", "strict_complete_only"]),
    _p("priority_profile", "Change Prioritization Profile", "Operational attention ranking policy (non-vulnerability).", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.PROBE, "balanced_operational", "--priority-profile", allowed=["balanced_operational", "public_surface_focus", "infra_drift_focus"]),
    _p("min_confidence", "Minimum Change Confidence", "Minimum evidence confidence score required for surfacing changes.", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.FILTER, 0.30, "--min-confidence", min_v=0.0, max_v=1.0),
    _p("min_complete_misses_for_potential_absent", "Complete Runs Before Potentially Absent", "Required complete non-observations before flagging potentially_absent.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 1, "--min-potential-misses", min_v=1, max_v=10),
    _p("min_complete_misses_for_confirmed_absent", "Complete Runs Before Confirmed Absent", "Required repeated complete non-observations before confirmed_absent.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 3, "--min-confirmed-misses", min_v=2, max_v=20),
    _p("observation_window_days", "Observation Window (Days)", "Window of observations eligible for snapshot assembly.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 90, "--obs-window-days", min_v=1, max_v=3650),
    _p("historical_range_days", "Historical Timeline Range (Days)", "Bounded lookback days for historical comparison & timelines.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 365, "--history-days", min_v=1, max_v=3650),
    _p("snapshot_retention_days", "Snapshot Retention Policy (Days)", "Informational retention duration (snapshots never deleted automatically).", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 730, "--retention-days", min_v=30, max_v=3650),
    _p("batch_size", "Backfill & Diff Batch Size", "Batch size processed per checkpointed historical job.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 250, "--batch-size", min_v=10, max_v=5000),
    _p("max_backfill_records", "Maximum Backfill Records Cap", "Bounded safety limit for reconstructed snapshot backfills.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.ADVANCED, 2500, "--max-backfill", min_v=10, max_v=5000),
    _p("max_snapshots_listed", "Max Snapshots Returned", "Pagination limit for snapshot queries.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.FILTER, 200, "--max-snapshots", min_v=1, max_v=500),
    _p("max_timeline_events", "Max Timeline Events Returned", "Bounded retrieval limit for entity timeline endpoints.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.FILTER, 500, "--max-timeline", min_v=1, max_v=500),
    # 38 Boolean Toggle Parameters (33 configurable + 5 locked mandatory guards)
    _p("dry_run", "Dry-Run Comparison / Backfill Preview", "Simulate backfill or comparison without writing persisted deltas.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, False, "--dry-run"),
    _p("compare_complete_only", "Require Complete Snapshots Only", "Reject partial or failed snapshots during comparison.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, False, "--complete-only"),
    _p("allow_partial_with_warning", "Allow Partial Snapshots With Explicit Warnings", "Compare partial snapshots while attaching completeness warnings & blocking absence claims.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--allow-partial-warn"),
    _p("reject_incompatible_scopes", "Enforce Scope Definition Match", "Block comparing snapshots whose target/scope definitions differ.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TARGET, True, "--strict-scope"),
    _p("enable_entity_presence_diff", "Enable Entity Presence & Absence Diff", "Track newly discovered, previously known, absent and reappeared entities.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--entity-diff"),
    _p("enable_attribute_diff", "Enable Attribute-Level Change Detection", "Compare normalized attributes across all supported entity categories.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--attr-diff"),
    _p("enable_semantic_dns_diff", "Enable Semantic DNS Record Diff", "Compare RRTYPE, RDATA, TTL, resolver & NS/MX semantics.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--dns-diff"),
    _p("enable_semantic_network_diff", "Enable Semantic Network & Service Diff", "Compare IP, port, proto, banner, version, TLS & ASN/CIDR semantics.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--net-diff"),
    _p("enable_semantic_web_diff", "Enable Semantic Web & Redirect Diff", "Compare scheme, host, port, status, headers, redirect & content type.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--web-diff"),
    _p("enable_content_hash_comparison", "Enable Content Hash & Fingerprint Diff", "Compare SHA-256 hashes cleanly separated from URL changes.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--hash-diff"),
    _p("enable_js_api_schema_diff", "Enable JS Asset, Source Map & API Schema Diff", "Track JS bundle hash, source map, method, param & schema evolution.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--js-api-diff"),
    _p("enable_tech_lifecycle_history", "Enable Tech & Stage 41 Lifecycle Diff", "Track tech detections, versions & Stage 41 support status transitions.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--tech-diff"),
    _p("enable_infra_certificate_diff", "Enable CDN/WAF/Hosting & Cert Diff", "Track infra providers & certificates without assuming ownership change.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--infra-diff"),
    _p("enable_stage44_relationship_diff", "Enable Stage 44 Relationship Evolution Diff", "Compare Stage 44 relationship presence, confidence & contradictions.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--rel-diff"),
    _p("enable_graph_history_delta", "Build Historical Graph Comparison Delta", "Compute before/after added, absent, changed & restored graph elements.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--graph-delta"),
    _p("enable_reappearance_detection", "Enable Reappearance Linking", "Re-link returning assets to existing Stage 43 canonical IDs cleanly.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--detect-reappear"),
    _p("require_complete_for_absence", "Require Complete Coverage For Absence", "Never classify potentially/confirmed absent under partial/failed runs.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--complete-for-absence"),
    _p("distinguish_source_failure_from_absence", "Distinguish Unavailable Tool From Target Absence", "Mark missing items due to tool/provider failure as source_unavailable.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--distinguish-src-fail"),
    _p("emit_change_intervals_only", "Report Bounded Change Intervals", "State interval (t_base .. t_curr) without fabricating exact timestamps.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--interval-timestamps"),
    _p("include_source_reliability_context", "Include Source Reliability Context", "Attach source lineage & availability context to comparisons.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--src-reliability"),
    _p("include_stage40_provider_context", "Integrate Stage 40 Provider Freshness Context", "Account for provider rate-limits & freshness across snapshots.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--stage40-ctx"),
    _p("include_stage42_tool_health_context", "Integrate Stage 42 Tool Health Context", "Flag unavailable/timed-out tools cleanly in snapshot completeness.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--stage42-ctx"),
    _p("enable_change_prioritization", "Enable Non-Vulnerability Change Prioritization", "Classify changes into operational attention tiers cleanly.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--prioritize"),
    _p("prioritize_public_exposed_surfaces", "Boost Public Surface Exposure Priority", "Elevate attention weight for newly exposed public ports/APIs/hosts.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--boost-public"),
    _p("allow_reconstructed_snapshots", "Allow Backfill-Reconstructed Snapshots", "Assemble historical snapshots clearly marked is_reconstructed=True.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, True, "--allow-reconstructed"),
    _p("auto_backfill_on_startup", "Auto Backfill on Startup (Keep False)", "Do not run automatic historical backfill on app startup.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, False, "--auto-backfill"),
    _p("resume_backfill_from_checkpoint", "Resume Interrupted Backfills", "Allow checkpoint resumption for interrupted historical backfill jobs.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, True, "--resume-backfill"),
    _p("idempotent_comparisons", "Enforce Idempotent Comparison IDs", "Ensure repeated comparison of identical snapshots emits no duplicate events.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--idempotent"),
    _p("preserve_reversible_assessments", "Allow Reversible Comparison Assessments", "Support reversing/superseding manual assessments without deleting observations.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--reversible"),
    _p("enable_incremental_comparison", "Enable Incremental Snapshot Delta", "Support comparing new snapshots cleanly against prior baseline.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--incremental"),
    _p("include_unchanged_summary", "Include Retained / Unchanged Counts", "Summarize previously known unchanged assets alongside deltas.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--inc-unchanged"),
    _p("include_evidence_refs", "Attach Evidence References", "Include supporting obs/artifact references on every change event.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--inc-evidence"),
    _p("include_priority_explanations", "Include Prioritization Rationale", "Attach what-changed/why-it-matters/assumptions to priority items.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--inc-priority-exp"),
    _p("redact_secrets", "Scrub Sensitive Tokens in Snapshots & Diffs", "Redact credentials/tokens/JWTs prior to rendering & export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--redact"),
    _p("output_json", "Enable JSON Historical Export", "Enable redacted JSON comparison & timeline reports.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-json"),
    _p("output_markdown", "Enable Markdown Historical Export", "Enable Markdown executive & change diff reports.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-md"),
    _p("output_html", "Enable Escaped HTML Historical Export", "Enable XSS-escaped HTML historical evolution reports.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-html"),
    _p("output_csv", "Enable Formula-Safe CSV Historical Export", "Enable CSV-injection-safe change event exports.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-csv"),
    # 5 Locked Mandatory Guards
    _p("forbid_missing_equals_deleted", "Guard: Never Equate Missing Observation With Deletion", "Mandatory guard ensuring absent observations default to no_longer_observed/uncertain cleanly.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-no-fake-delete"),
    _p("forbid_cross_target_comparison", "Guard: Block Unrelated Target Comparisons", "Mandatory guard rejecting cross-workspace or cross-target comparisons.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-target-iso"),
    _p("preserve_immutable_history", "Guard: Preserve Immutable Historical Evidence", "Mandatory guard forbidding destructive overwrites of prior snapshots or assessments.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-immutable"),
    _p("forbid_vuln_inference_from_lifecycle", "Guard: Never Infer Vulnerabilities From Version/History Changes", "Mandatory guard restricting Stage 45 change prioritization to non-vulnerability awareness.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-no-vuln"),
    _p("redact_secrets_in_history", "Guard: Redact Secrets in Historical Reports & Payloads", "Mandatory guard scrubbing sensitive data before historical storage & export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-redact"),
]


def get_stage45_parameter_schema() -> ToolParameterSchema:
    params_dict = {d.parameter_id.split(".", 1)[1]: d for d in EVOLUTION_PARAMETERS}
    b_cnt = sum(1 for d in EVOLUTION_PARAMETERS if d.param_type == ParameterType.BOOLEAN)
    nb_cnt = len(EVOLUTION_PARAMETERS) - b_cnt
    groups = sorted({d.group.value for d in EVOLUTION_PARAMETERS})
    return ToolParameterSchema(
        tool_id="evolution",
        tool_name="Historical Comparison & Evolution Engine (Stage 45)",
        version=EVOLUTION_ENGINE_VERSION,
        parameters=params_dict,
        groups=groups,
        total_parameters=len(EVOLUTION_PARAMETERS),
        boolean_count=b_cnt,
        non_boolean_count=nb_cnt,
        supported_count=len(EVOLUTION_PARAMETERS),
        unsupported_count=0,
    )


def resolve_stage45_config(
    *,
    profile: Optional[str] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
    persisted_config: Optional[Dict[str, Any]] = None,
) -> Tuple[EvolutionConfig, Dict[str, ResolvedEvolutionFlag], List[str]]:
    """Precedence resolver preserving omitted vs explicit OFF vs ON and enforcing mandatory guards."""
    schema = get_stage45_parameter_schema()
    resolved_flags: Dict[str, ResolvedEvolutionFlag] = {}
    warnings: List[str] = []
    values: Dict[str, Any] = {}

    prof_name = (profile or (explicit_overrides or {}).get("profile") or "latest_compatible_diff").strip()
    if prof_name not in EVOLUTION_PROFILES:
        warnings.append(f"Unknown profile '{prof_name}'; falling back to 'latest_compatible_diff'.")
        prof_name = "latest_compatible_diff"
    prof_vals = EVOLUTION_PROFILES.get(prof_name, {})

    for key, pdef in schema.parameters.items():
        if key in MANDATORY_EVOLUTION_GUARDS:
            if explicit_overrides and (explicit_overrides.get(key) is False or explicit_overrides.get(f"evolution.{key}") is False):
                raise ValueError(f"Mandatory safety guard '{key}' cannot be disabled.")
            values[key] = True
            resolved_flags[key] = ResolvedEvolutionFlag(key=key, value=True, source="mandatory_guard", locked=True)
            continue
        if explicit_overrides and key in explicit_overrides and explicit_overrides[key] is not None:
            val = explicit_overrides[key]
            src = "explicit_override"
        elif explicit_overrides and f"evolution.{key}" in explicit_overrides and explicit_overrides[f"evolution.{key}"] is not None:
            val = explicit_overrides[f"evolution.{key}"]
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
        resolved_flags[key] = ResolvedEvolutionFlag(key=key, value=val, source=src, locked=False)

    values["profile"] = prof_name
    cfg = EvolutionConfig(**values, resolved_flags=resolved_flags)
    return cfg, resolved_flags, warnings
