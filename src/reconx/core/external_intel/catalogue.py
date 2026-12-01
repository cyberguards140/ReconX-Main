"""
ReconX Stage 40 — Universal Parameter Catalogue (`external_intel`), Profiles & Guards.

Covers every Section 20 parameter group: provider settings, query settings, privacy settings,
execution settings, rate-limit/quota settings, cache settings, evidence settings, and output settings,
preserving omitted / OFF / ON / inherited state cleanly across CLI, REST, and Dashboard V2.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from reconx.core.external_intel.models import (
    ConfigValueSource,
    ExternalIntelConfig,
    QueryType,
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


MANDATORY_PRIVACY_AND_SAFETY_GUARDS = {
    "block_credential_leakage",
    "redact_exports",
    "redact_logs_and_errors",
    "validate_provider_endpoints_ssrf",
    "no_cost_retries_only",
    "respect_provider_retention_limits",
}


def _b(pid: str, name: str, grp: ParameterGroup, desc: str, default: bool, flag: str, *, guard: bool = False) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"external_intel.{pid}",
        tool_id="external_intel",
        name=name,
        long_flag=flag,
        param_type=ParameterType.BOOLEAN,
        control=ParameterControl.TOGGLE,
        serialization=ParameterSerialization.BOOLEAN_EXPLICIT_VALUE,
        group=grp,
        description=desc + (" [Mandatory privacy/safety safeguard; cannot be disabled]" if guard else ""),
        default=default,
        is_supported=True,
    )


def _i(pid: str, name: str, grp: ParameterGroup, desc: str, default: int, lo: float, hi: float, flag: str) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"external_intel.{pid}",
        tool_id="external_intel",
        name=name,
        long_flag=flag,
        param_type=ParameterType.INTEGER,
        control=ParameterControl.NUMBER,
        serialization=ParameterSerialization.FLAG_VALUE_SPACE,
        group=grp,
        description=desc,
        default=default,
        min_value=lo,
        max_value=hi,
        is_supported=True,
    )


def _f(pid: str, name: str, grp: ParameterGroup, desc: str, default: float, lo: float, hi: float, flag: str) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"external_intel.{pid}",
        tool_id="external_intel",
        name=name,
        long_flag=flag,
        param_type=ParameterType.DECIMAL,
        control=ParameterControl.NUMBER,
        serialization=ParameterSerialization.FLAG_VALUE_SPACE,
        group=grp,
        description=desc,
        default=default,
        min_value=lo,
        max_value=hi,
        is_supported=True,
    )


def _s(pid: str, name: str, grp: ParameterGroup, desc: str, default: Optional[str], flag: str, *, allowed: Optional[List[str]] = None) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"external_intel.{pid}",
        tool_id="external_intel",
        name=name,
        long_flag=flag,
        param_type=ParameterType.ENUM if allowed else ParameterType.STRING,
        control=ParameterControl.DROPDOWN if allowed else ParameterControl.TEXT,
        serialization=ParameterSerialization.FLAG_VALUE_SPACE,
        group=grp,
        description=desc,
        default=default,
        allowed_values=allowed,
        is_supported=True,
    )


STAGE40_PROFILES: Dict[str, Dict[str, Any]] = {
    "passive_keyless_public": {
        "description": "Zero-credential public intelligence only (crt.sh, Google/Cloudflare DoH, RIPEstat, Wayback, CommonCrawl, RDAP).",
        "enable_external_intelligence": True,
        "enable_external_disclosure": True,
        "enable_public_submissions": False,
        "public_submission_confirmed": False,
        "enable_reputation_providers": False,
        "dry_run": False,
    },
    "standard_free_tier_keys": {
        "description": "Enables all documented providers whose credentials/env keys are present while honoring free-tier quotas.",
        "enable_external_intelligence": True,
        "enable_external_disclosure": True,
        "enable_reputation_providers": True,
        "enable_public_submissions": False,
        "public_submission_confirmed": False,
        "respect_provider_rate_limits": True,
    },
    "domain_and_dns_enrichment": {
        "description": "Focused subdomain, CT, passive DNS history, and DoH DNS correlation.",
        "enable_external_intelligence": True,
        "enable_domain_providers": True,
        "enable_dns_providers": True,
        "enable_ct_providers": True,
        "enable_asset_providers": False,
        "enable_reputation_providers": False,
    },
    "threat_and_reputation_triage": {
        "description": "Advisory reputation lookups across VirusTotal, AbuseIPDB, OTX, URLhaus & ThreatFox without public URL submission.",
        "enable_external_intelligence": True,
        "enable_reputation_providers": True,
        "enable_reputation_queries": True,
        "enable_public_submissions": False,
        "query_type": QueryType.REPUTATION.value,
    },
    "asset_and_ct_deep": {
        "description": "Indexed internet asset & CT enrichment (Shodan, Censys, Cert Spotter, crt.sh, ipinfo, RIPEstat).",
        "enable_external_intelligence": True,
        "enable_asset_providers": True,
        "enable_ct_providers": True,
        "enable_ip_asn_providers": True,
        "enable_tech_infra_providers": True,
        "enable_pagination": True,
    },
    "dry_run_audit_only": {
        "description": "Computes provider eligibility, cache hits & quota estimate with strictly ZERO outbound HTTP requests.",
        "enable_external_intelligence": True,
        "dry_run": True,
    },
}


def build_stage40_parameter_definitions() -> List[ParameterDefinition]:
    G = ParameterGroup
    return [
        # General & Query Scope Settings (5 non-bools)
        ParameterDefinition(
            parameter_id="external_intel.profile",
            tool_id="external_intel",
            name="Execution Profile",
            short_flag="-p",
            long_flag="--profile",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            serialization=ParameterSerialization.FLAG_VALUE_SPACE,
            group=G.GENERAL,
            description="Stage 40 external intelligence operating profile.",
            default="passive_keyless_public",
            allowed_values=list(STAGE40_PROFILES.keys()),
            is_supported=True,
        ),
        _s("selected_providers", "Selected Provider IDs", G.FILTER, "Comma-separated provider IDs to restrict query planning.", None, "--providers"),
        _s("selected_categories", "Selected Categories", G.FILTER, "Comma-separated Section 4 provider categories to include.", None, "--categories"),
        _s("query_type", "Query Capability Type", G.DISCOVERY, "Target query capability executed by planner.", QueryType.DOMAIN_INFO.value, "--query-type", allowed=[e.value for e in QueryType]),
        _s("api_version_override", "Provider API Version Override", G.GENERAL, "Optional API version override where supported.", None, "--api-version"),
        _s("region_override", "Provider API Region", G.GENERAL, "Optional provider endpoint region hint.", None, "--region"),
        _s("sensitive_domain_patterns", "Sensitive Exclusion Patterns", G.FILTER, "Comma-separated substrings blocked from external disclosure.", None, "--exclude-sensitive"),
        _s("stale_result_policy", "Stale Cache Policy", G.ADVANCED, "Behavior when cached data exceeds provider TTL.", "flag_and_retain", "--stale-policy", allowed=["flag_and_retain", "skip_stale", "purge_stale"]),
        # Master & Category Discovery Toggles (9 booleans)
        _b("enable_external_intelligence", "Enable External Intelligence", G.DISCOVERY, "Master switch for Stage 40 external enrichment.", True, "--ext-intel"),
        _b("enable_domain_providers", "Enable Domain & Subdomain Providers", G.DISCOVERY, "Allow domain/subdomain providers (SecurityTrails, WhoisXML, DNSdumpster, etc.).", True, "--domain-providers"),
        _b("enable_dns_providers", "Enable DNS Intelligence Providers", G.DISCOVERY, "Allow DoH & DNS history providers (Google DNS, Cloudflare DoH, etc.).", True, "--dns-providers"),
        _b("enable_ip_asn_providers", "Enable IP & ASN Providers", G.DISCOVERY, "Allow RIPEstat, ipinfo, IP2Location.", True, "--ip-asn-providers"),
        _b("enable_ct_providers", "Enable Certificate Transparency Providers", G.DISCOVERY, "Allow crt.sh & Cert Spotter CT log enrichment.", True, "--ct-providers"),
        _b("enable_asset_providers", "Enable Internet Asset Providers", G.DISCOVERY, "Allow Shodan & Censys indexed host lookups.", True, "--asset-providers"),
        _b("enable_url_history_providers", "Enable Historical URL Providers", G.DISCOVERY, "Allow Wayback CDX, CommonCrawl & urlscan read search.", True, "--url-providers"),
        _b("enable_reputation_providers", "Enable Reputation & Threat Providers", G.DISCOVERY, "Allow VirusTotal, AbuseIPDB, OTX, URLhaus & ThreatFox advisory checks.", False, "--rep-providers"),
        _b("enable_tech_infra_providers", "Enable Tech & Infra Enrichment", G.DISCOVERY, "Correlate external server/ASN/CDN observations with Stages 38 & 39.", True, "--tech-infra-providers"),
        # Query Planning, Correlation & Reuse Toggles (10 booleans)
        _b("enable_query_deduplication", "Deduplicate External Results", G.ADVANCED, "Collapse identical entity observations per provider.", True, "--dedup-queries"),
        _b("enable_query_batching", "Allow Supported Query Batching", G.ADVANCED, "Group multi-entity queries cleanly where provider supports batching.", True, "--batch-queries"),
        _b("enable_pagination", "Follow Bounded Pagination", G.DISCOVERY, "Fetch paginated results up to --max-pages.", True, "--paginate"),
        _b("dry_run", "Dry-Run Plan Only (Zero Requests)", G.GENERAL, "Preview selected providers, cache hits & quota estimate without network requests.", False, "--dry-run"),
        _b("enable_response_normalization", "Normalize Provider Payloads", G.ADVANCED, "Enforce canonical `ExternalIntelResult` normalization.", True, "--normalize"),
        _b("enable_correlation", "Correlate with Native Stages 9-39", G.ADVANCED, "Correlate external results against ReconX native evidence.", True, "--correlate"),
        _b("enable_conflict_detection", "Detect & Preserve Conflicts", G.ADVANCED, "Flag cross-provider & local-vs-external disagreements.", True, "--detect-conflicts"),
        _b("enable_historical_comparison", "Enable Historical Snapshots", G.OUTPUT, "Create SHA-256 digests and track external observation drift.", True, "--history"),
        _b("enable_graph_integration", "Project Into Stage 22 Graph", G.OUTPUT, "Store `SOURCE_REPORTED` edges into Stage 22 topology_service.", True, "--graph"),
        _b("reuse_existing_adapters", "Reuse Existing ReconX Adapters", G.DISCOVERY, "Reuse Stage 9/10/17/27 crt.sh, OTX, Wayback & urlscan integrations.", True, "--reuse-existing"),
        # Privacy, Authorized Scope & Disclosure Boundaries (13 booleans; 6 mandatory non-overridable guards)
        _b("enable_external_disclosure", "Allow Authorized External Disclosure", G.PROBE, "Explicit authorization switch permitting query identifiers to leave localhost.", True, "--allow-disclosure"),
        _b("enable_public_submissions", "Allow Public Scan Submission (Opt-In)", G.PROBE, "Permits active submit endpoints (VirusTotal/urlscan POST) ONLY with confirmation.", False, "--allow-public-submit"),
        _b("public_submission_confirmed", "Confirm Public Submission Retention Warning", G.PROBE, "Operator acknowledges submitted URLs may be retained/published by provider.", False, "--confirm-public-submit"),
        _b("enable_reputation_queries", "Allow Passive Reputation Lookups", G.PROBE, "Permits read-only domain/IP/URL reputation queries.", True, "--allow-reputation"),
        _b("exclude_sensitive_domains", "Exclude Sensitive Domain Patterns", G.FILTER, "Block sensitive domains matching --exclude-sensitive externally.", True, "--exclude-sensitive-doms"),
        _b("exclude_private_assets", "Exclude Local & Private Hostnames", G.FILTER, "Never disclose `.local`, `.internal`, `.localhost`, RFC1918 externally.", True, "--exclude-private"),
        _b("exclude_internal_ips", "Exclude RFC1918 / Loopback / Link-Local IPs", G.FILTER, "Never query external providers with private, loopback, or metadata IPs.", True, "--exclude-internal-ips"),
        _b("exclude_authenticated_urls", "Strip Query Auth / Tokens from URLs", G.FILTER, "Prevent transmitting query tokens, passwords, or auth secrets in URLs.", True, "--exclude-auth-urls"),
        _b("block_credential_leakage", "Prevent Credential Exposure", G.ADVANCED, "Never log, return via API, store in browser, or export raw credentials.", True, "--block-cred-leak", guard=True),
        _b("redact_exports", "Redacted Export Output", G.ADVANCED, "Enforce secret redaction & CSV/HTML safety across all reports.", True, "--redact-exports", guard=True),
        _b("redact_logs_and_errors", "Redact Secrets in Logs & Errors", G.ADVANCED, "Mask API tokens/keys across exceptions and execution error traces.", True, "--redact-logs", guard=True),
        _b("validate_provider_endpoints_ssrf", "Enforce Provider Host SSRF Allowlist", G.ADVANCED, "Require HTTPS allowlisted official provider hostnames only.", True, "--ssrf-guard", guard=True),
        _b("no_cost_retries_only", "Block Auto-Retries on Paid/Credit Calls", G.TIMING, "Never retry cost-bearing operations or 401/403 authentication errors.", True, "--no-cost-retries", guard=True),
        _b("respect_provider_retention_limits", "Enforce Provider Retention TTLs", G.GENERAL, "Purge expired raw provider cache per provider licensing/retention limits.", True, "--respect-retention", guard=True),
        # Cache, Reliability & Rate-Limit Toggles (8 booleans)
        _b("enable_cache", "Enable Local Response Cache", G.GENERAL, "Use local TTL cache to minimize redundant calls and API quotas.", True, "--cache"),
        _b("force_refresh", "Bypass Cache (Force Refresh)", G.PROBE, "Ignore non-expired cached payloads when refreshing provider intel.", False, "--force-refresh"),
        _b("retain_stale_on_failure", "Serve Flagged Stale Cache on Outage", G.ADVANCED, "Return stale cached intelligence flagged cleanly when provider fails.", True, "--retain-stale"),
        _b("store_raw_response_where_permitted", "Retain Redacted Raw Excerpts", G.OUTPUT, "Store bounded redacted raw snippets when provider policy allows.", True, "--store-raw"),
        _b("retain_normalized_evidence", "Retain Normalized Evidence History", G.OUTPUT, "Preserve normalized ReconX evidence even when raw cache expires.", True, "--retain-normalized"),
        _b("enable_retries", "Enable Bounded Transient Retries", G.TIMING, "Retry transient 5xx/429 responses up to --max-retries cleanly.", True, "--retries"),
        _b("enable_circuit_breaker", "Enable Per-Provider Circuit Breaker", G.TIMING, "Open temporary circuit cooldown after consecutive provider failures.", True, "--circuit-breaker"),
        _b("respect_provider_rate_limits", "Enforce Provider Rate & Quota Limits", G.TIMING, "Honor documented RPM, daily/monthly budgets & Retry-After.", True, "--respect-quotas"),
        _b("allow_cancellation", "Allow Cooperative Cancellation", G.GENERAL, "Check cancellation flags across concurrent provider executions.", True, "--allow-cancel"),
        # Output toggles (11 booleans)
        _b("output_json", "Enable JSON Export", G.OUTPUT, "Allow JSON serialization of Stage 40 sessions.", True, "--out-json"),
        _b("output_markdown", "Enable Markdown Export", G.OUTPUT, "Allow Markdown report rendering.", True, "--out-md"),
        _b("output_html", "Enable HTML Export", G.OUTPUT, "Allow HTML-escaped report rendering.", True, "--out-html"),
        _b("output_csv", "Enable CSV Export", G.OUTPUT, "Allow formula-safe CSV inventory export.", True, "--out-csv"),
        _b("include_provider_metadata", "Include Provider Metadata", G.OUTPUT, "Include provider display name and API version.", True, "--include-provider-meta"),
        _b("include_provenance", "Include Provenance Trail", G.OUTPUT, "Include query provenance records in exports.", True, "--include-provenance"),
        _b("include_confidence", "Include Provider Confidence Semantics", G.OUTPUT, "Include uncollapsed provider confidence metadata.", True, "--include-confidence"),
        _b("include_quota_usage", "Include Quota Metrics", G.OUTPUT, "Include locally tracked & provider-reported quota usage.", True, "--include-quota"),
        _b("include_errors", "Include Partial Errors & Skips", G.OUTPUT, "Include execution errors & skip explanations cleanly.", True, "--include-errors"),
        _b("include_cache_status", "Include Cache Hit/Miss/Stale Metadata", G.OUTPUT, "Include cache status metadata on results.", True, "--include-cache-status"),
        _b("include_conflicts", "Include Disagreements & Conflicts", G.OUTPUT, "Include preserved cross-provider & local-vs-external conflicts.", True, "--include-conflicts"),
        # Numeric Budgets, Timeouts, Concurrency & Cache Bounds (12 numbers)
        _i("max_results_per_provider", "Max Results Per Provider", G.FILTER, "Cap normalized records stored per provider.", 100, 1, 2000, "--max-results"),
        _i("page_size", "Page Size", G.DISCOVERY, "Records requested per paginated API call.", 50, 1, 500, "--page-size"),
        _i("max_pages", "Max Paginated Pages", G.TIMING, "Maximum pages traversed per supported provider.", 3, 1, 20, "--max-pages"),
        _f("request_timeout_seconds", "Request Timeout (sec)", G.TIMING, "Per-request HTTP timeout ceiling.", 10.0, 0.5, 60.0, "--timeout"),
        _i("max_retries", "Max Transient Retries", G.TIMING, "Maximum retry attempts on safe idempotent GETs.", 2, 0, 5, "--max-retries"),
        _f("backoff_base_seconds", "Retry Backoff Base (sec)", G.TIMING, "Exponential backoff interval base.", 0.5, 0.1, 10.0, "--backoff"),
        _i("max_concurrency", "Global Concurrency Limit", G.TIMING, "Max concurrent outbound provider tasks.", 4, 1, 16, "--concurrency"),
        _i("provider_request_budget", "Per-Provider Request Budget", G.TIMING, "Max network requests allowed per provider.", 25, 1, 500, "--provider-budget"),
        _i("per_run_request_budget", "Per-Run Request Budget", G.TIMING, "Total outbound calls permitted in one session.", 50, 1, 1000, "--run-budget"),
        _i("per_query_budget", "Per-Query Request Budget", G.TIMING, "Cap per query identifier across providers.", 15, 1, 100, "--query-budget"),
        _i("cache_duration_seconds", "Cache TTL (sec)", G.GENERAL, "Override cache retention duration in seconds.", 3600, 10, 2592000, "--cache-ttl"),
        _i("quota_warning_threshold_pct", "Quota Warning Threshold (%)", G.TIMING, "Percentage of daily/monthly limit triggering near_limit alert.", 80, 10, 99, "--quota-warn-pct"),
        _i("cooldown_seconds", "Rate-Limit / Circuit Cooldown (sec)", G.TIMING, "Default cooldown duration on 429 or tripped circuit.", 60, 5, 3600, "--cooldown"),
        _i("max_response_bytes", "Max Provider Response Bytes", G.TIMING, "Maximum HTTP response body bytes accepted.", 2097152, 4096, 10485760, "--max-resp-bytes"),
    ]


def get_stage40_parameter_schema() -> ToolParameterSchema:
    defs = build_stage40_parameter_definitions()
    pmap: Dict[str, ParameterDefinition] = {}
    groups = set()
    bcnt = 0
    scnt = 0
    for d in defs:
        sk = d.parameter_id.split(".", 1)[-1]
        pmap[sk] = d
        groups.add(d.group.value)
        if d.param_type == ParameterType.BOOLEAN:
            bcnt += 1
        if d.is_supported:
            scnt += 1
    return ToolParameterSchema(
        tool_id="external_intel",
        tool_name="External Intelligence Provider Enrichment",
        version="4.0.0",
        is_retired=False,
        parameters=pmap,
        groups=sorted(groups),
        total_parameters=len(pmap),
        boolean_count=bcnt,
        non_boolean_count=len(pmap) - bcnt,
        supported_count=scnt,
        unsupported_count=len(pmap) - scnt,
    )


def resolve_stage40_config(
    raw_config: Optional[ExternalIntelConfig] = None,
    *,
    profile: Optional[str] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
) -> Tuple[ExternalIntelConfig, Dict[str, ResolvedFlag], List[str]]:
    cfg = raw_config.model_copy(deep=True) if raw_config else ExternalIntelConfig()
    prof_name = profile or cfg.profile or "passive_keyless_public"
    if prof_name not in STAGE40_PROFILES:
        raise ValueError(f"Unknown Stage 40 profile '{prof_name}'. Available: {', '.join(STAGE40_PROFILES)}")

    prof_defaults = STAGE40_PROFILES[prof_name]
    std_defaults = STAGE40_PROFILES["passive_keyless_public"]
    overrides = dict(explicit_overrides or {})
    warnings: List[str] = []
    resolved_flags: Dict[str, ResolvedFlag] = {}

    schema = get_stage40_parameter_schema()
    bool_fields = [k for k, p in schema.parameters.items() if p.param_type == ParameterType.BOOLEAN]

    for field in bool_fields:
        if field in overrides and overrides[field] is not None:
            requested = bool(overrides[field])
            if field in MANDATORY_PRIVACY_AND_SAFETY_GUARDS and requested is False:
                val = True
                src = ConfigValueSource.EXPLICITLY_ON
                warnings.append(f"Mandatory privacy/safety safeguard '{field}' cannot be disabled; enforced ON.")
            else:
                val = requested
                src = ConfigValueSource.EXPLICITLY_ON if val else ConfigValueSource.EXPLICITLY_OFF
        elif getattr(cfg, field, None) is not None:
            requested = bool(getattr(cfg, field))
            if field in MANDATORY_PRIVACY_AND_SAFETY_GUARDS and requested is False:
                val = True
                src = ConfigValueSource.EXPLICITLY_ON
                warnings.append(f"Mandatory privacy/safety safeguard '{field}' cannot be disabled; enforced ON.")
            else:
                val = requested
                src = ConfigValueSource.EXPLICITLY_ON if val else ConfigValueSource.EXPLICITLY_OFF
        else:
            default_bool = bool(prof_defaults.get(field, std_defaults.get(field, schema.parameters[field].default or False)))
            val = True if field in MANDATORY_PRIVACY_AND_SAFETY_GUARDS else default_bool
            src = ConfigValueSource.INHERITED_DEFAULT

        setattr(cfg, field, val)
        resolved_flags[field] = ResolvedFlag(param_id=f"external_intel.{field}", value=val, source=src)

    cfg.profile = prof_name
    for key in ("query_type", "stale_result_policy"):
        if key not in overrides and key in prof_defaults:
            setattr(cfg, key, prof_defaults[key])

    for k, v in overrides.items():
        if k not in bool_fields and v is not None and hasattr(cfg, k):
            setattr(cfg, k, v)

    # Gate public submission strictly behind explicit disclosure + confirmation flags
    if cfg.enable_public_submissions and (not cfg.public_submission_confirmed or not cfg.enable_external_disclosure):
        cfg.enable_public_submissions = False
        warnings.append("Public scan submission disabled unless BOTH public_submission_confirmed and enable_external_disclosure are True.")

    cfg.resolved_flags = resolved_flags
    return cfg, resolved_flags, warnings


def _register_stage40_subsystem() -> None:
    try:
        from reconx.core.parameters.registry import parameter_registry

        parameter_registry.register_subsystem_schema(get_stage40_parameter_schema())
    except Exception:
        pass


_register_stage40_subsystem()
