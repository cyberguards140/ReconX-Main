"""
ReconX Stage 49 — 74-Parameter Registry Schema, Execution Profiles & Layered Config Precedence.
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
from reconx.core.unified_workflow.models import (
    ConfigOrigin,
    ResolvedParameterEntry,
    STAGE49_VERSION,
    UnifiedWorkflowConfig,
)

MANDATORY_STAGE49_GUARDS = frozenset({
    "forbid_arbitrary_command_exec",
    "enforce_authorized_scope_guard",
    "forbid_cloud_ai_upload_by_default",
    "forbid_unconfirmed_ai_execution",
    "forbid_unverified_vuln_claims",
})

UNIFIED_WORKFLOW_PROFILES: Dict[str, Dict[str, Any]] = {
    "balanced_passive_orchestration": {
        "description": "Default passive-first dependency-aware workflow orchestration with evidence indexing, correlation & executive reporting.",
        "enable_port_discovery": False,
        "enable_crawling": False,
        "enable_external_providers": False,
        "enable_local_ai": False,
        "auto_generate_report": True,
    },
    "domain_and_infra_deep_dive": {
        "description": "Domain, subdomain, DNS, IP/ASN, TLS, WAF/CDN, lifecycle & Stage 46 infrastructure graph orchestration.",
        "enable_domain_discovery": True,
        "enable_subdomain_enum": True,
        "enable_dns_intel": True,
        "enable_ip_asn_intel": True,
        "enable_certificate_intel": True,
        "enable_waf_cdn_hosting": True,
        "enable_tech_lifecycle": True,
        "enable_crawling": False,
        "enable_port_discovery": False,
    },
    "web_api_visual_synthesis": {
        "description": "Web application, HTTP, JS, API inventory, tech stack, repository metadata & Stage 48 visual intelligence workflow.",
        "enable_http_probing": True,
        "enable_js_analysis": True,
        "enable_api_discovery": True,
        "enable_parameter_intel": True,
        "enable_tech_fingerprinting": True,
        "enable_repo_intel": True,
        "enable_visual_intel": True,
    },
    "offline_synthesis_and_reporting": {
        "description": "Zero-network synthesis over existing ReconX SQLite intelligence, evidence verification & multi-format reporting.",
        "allow_step_reuse": True,
        "enable_external_providers": False,
        "enable_crawling": False,
        "enable_port_discovery": False,
        "enable_intelligence_synthesis": True,
        "enable_evidence_indexing": True,
        "verify_evidence_hashes": True,
        "auto_generate_report": True,
    },
    "strict_airgapped_audit": {
        "description": "Local-only dry-run audit mode disabling all external calls and requiring deterministic fallback.",
        "dry_run": True,
        "enable_external_providers": False,
        "enable_local_ai": False,
        "strict_scope_isolation": True,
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
        parameter_id=f"unified_workflow.{name}",
        tool_id="unified_workflow",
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


UNIFIED_WORKFLOW_PARAMETERS: List[ParameterDefinition] = [
    _p("profile", "Workflow Profile", "Execution & orchestration profile.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.GENERAL, "balanced_passive_orchestration", "--profile", allowed=list(UNIFIED_WORKFLOW_PROFILES.keys())),
    # 50 Boolean parameters (45 configurable ON/OFF toggles + 5 locked mandatory safety guards)
    _p("enable_domain_discovery", "Enable Domain Discovery Step", "Run apex domain normalization and discovery.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--domain-discovery"),
    _p("enable_subdomain_enum", "Enable Subdomain Enumeration", "Run Stage 10-11 subdomain enumeration.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--subdomain-enum"),
    _p("enable_dns_intel", "Enable DNS Intelligence", "Collect DNS A/AAAA/CNAME/MX/NS/TXT/SOA intel.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--dns-intel"),
    _p("enable_ip_asn_intel", "Enable IP & ASN Intelligence", "Collect Stage 15-16 IP and ASN ownership intelligence.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--ip-asn-intel"),
    _p("enable_certificate_intel", "Enable Certificate Intelligence", "Collect Stage 17 TLS & CT certificate data.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--cert-intel"),
    _p("enable_port_discovery", "Enable Port Discovery", "Run Stage 18-19 authorized port discovery.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, False, "--port-discovery"),
    _p("enable_service_detection", "Enable Service Detection", "Run Stage 20 service identification.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, False, "--service-detect"),
    _p("enable_tls_inspection", "Enable TLS Configuration Analysis", "Run Stage 21-22 passive TLS analysis.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--tls-inspect"),
    _p("enable_http_probing", "Enable HTTP Probing", "Run Stage 24 HTTP intelligence probing.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, True, "--http-probe"),
    _p("enable_crawling", "Enable Web Crawling", "Run Stage 25-26 bounded crawling.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, False, "--crawl"),
    _p("enable_content_discovery", "Enable Content Discovery", "Run Stage 27-28 content discovery when authorized.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, False, "--content-discovery"),
    _p("enable_js_analysis", "Enable JavaScript Asset Intelligence", "Run Stage 32-33 JS and endpoint discovery.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--js-analysis"),
    _p("enable_api_discovery", "Enable API & Schema Intelligence", "Run Stage 34-35 API and OpenAPI discovery.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--api-discovery"),
    _p("enable_parameter_intel", "Enable API Parameter Intelligence", "Run Stage 36 parameter intelligence extraction.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--param-intel"),
    _p("enable_tech_fingerprinting", "Enable Technology Fingerprinting", "Run Stage 38 technology fingerprinting.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--tech-fingerprint"),
    _p("enable_waf_cdn_hosting", "Enable WAF/CDN/Hosting Intel", "Run Stage 39 infrastructure & WAF/CDN detection.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--waf-cdn-hosting"),
    _p("enable_external_providers", "Enable External Intel Providers", "Allow Stage 40 external providers (requires consent).", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, False, "--external-providers"),
    _p("require_external_provider_consent", "Require Explicit Provider Consent", "Block external provider calls without explicit consent.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.AUTHENTICATION, True, "--require-provider-consent"),
    _p("enable_tech_lifecycle", "Enable Tech Lifecycle Intelligence", "Run Stage 41 EOL/support lifecycle correlation.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--tech-lifecycle"),
    _p("enable_tool_health_preflight", "Run Stage 42 Tool Health Preflight", "Check executable availability & compatibility before execution.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--tool-health-preflight"),
    _p("enable_deduplication", "Run Stage 43 Deduplication", "Canonicalize entities preserving observation lineage.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--dedup"),
    _p("enable_correlation", "Run Stage 44 Cross-Source Correlation", "Correlate multi-source intelligence and conflicts.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--correlate"),
    _p("enable_historical_comparison", "Run Stage 45 Historical Comparison", "Compare against prior snapshots and detect surface drift.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--history-compare"),
    _p("enable_graph_projection", "Update Stage 46 Graph Explorer", "Expose unified entities & evidence in Graph Explorer.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--graph-projection"),
    _p("enable_repo_intel", "Run Stage 47 Repository Intelligence", "Include public repository & manifest metadata.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--repo-intel"),
    _p("enable_visual_intel", "Run Stage 48 Visual Intelligence", "Include headless screenshot & content classification.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--visual-intel"),
    _p("enable_ocr", "Enable Optional OCR in Visual Steps", "Forward OCR setting to visual steps when local binary exists.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, False, "--ocr"),
    _p("enable_intelligence_synthesis", "Run Deterministic Synthesis Engine", "Build cross-stage evidence-linked intelligence synthesis.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--synthesize"),
    _p("enable_evidence_indexing", "Index Unified Evidence & Lineage", "Register all artifacts & hashes in Stage 49 evidence index.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--index-evidence"),
    _p("verify_evidence_hashes", "Verify Evidence Cryptographic Hashes", "Recompute SHA-256 checksums on read and report generation.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--verify-hashes"),
    _p("enable_local_ai", "Enable Optional Local AI Assistant", "Run local AI summaries & query assistance (off by default).", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, False, "--local-ai"),
    _p("ai_deterministic_fallback", "Deterministic Fallback When AI Offline", "Fall back cleanly to deterministic synthesis when local AI unavailable.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--ai-fallback"),
    _p("enable_nl_assistant", "Enable Natural-Language Local Search", "Enable scoped natural-language queries over local records.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--nl-assistant"),
    _p("ai_require_citation_validation", "Validate AI Citations Against DB IDs", "Reject AI outputs referencing unknown entity or evidence IDs.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--ai-validate-citations"),
    _p("ai_strip_prompt_injection", "Neutralize Prompt Injection Payloads", "Strip untrusted target-injected instructions before AI input.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--ai-strip-injection"),
    _p("auto_generate_report", "Auto-Generate Report On Completion", "Compile configured report automatically at workflow end.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--auto-report"),
    _p("enable_checkpointing", "Persist Resumable Step Checkpoints", "Save step/artifact checkpoints to SQLite for restart recovery.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, True, "--checkpointing"),
    _p("allow_step_reuse", "Reuse Fresh Existing Evidence", "Skip redundant collection when valid recent evidence exists.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, True, "--allow-reuse"),
    _p("allow_partial_completion", "Preserve Valid Results on Partial Fail", "Continue independent branches when non-mandatory steps fail.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--partial-ok"),
    _p("allow_retry_transient", "Retry Transient Step Failures", "Allow bounded exponential backoff retries on transient errors.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, True, "--retry-transient"),
    _p("allow_retry_billable_external", "Allow Retrying Billable External Steps", "Disabled by default so paid API calls never retry unexpectedly.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, False, "--retry-billable"),
    _p("allow_local_harness", "Allow Local Test Harness Scope", "Permits controlled 127.0.0.1 lab fixtures in local verification.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, False, "--allow-local-harness"),
    _p("dry_run", "Dry-Run Plan Without Tool Execution", "Validate DAG, dependencies & config without mutating targets.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, False, "--dry-run"),
    _p("strict_scope_isolation", "Enforce Authorized Scope On Every Step", "Re-validate target scope before scheduling & running every step.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TARGET, True, "--strict-scope"),
    _p("audit_all_operations", "Record Immutable Workflow Audit Log", "Log workflow/AI/evidence/report actions into wf49_audit_events.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--audit"),
    _p("redact_secrets_and_pii", "Redact Secrets & PII Before Storage", "Scrub tokens, keys, emails & phones before AI or DB persistence.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--redact-secrets"),
    _p("redact_report_exports", "Scrub Exports & Neutralize Injection", "Apply secret redaction, CSV formula guard & HTML/XML escaping.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--redact-exports"),
    # 5 Locked mandatory safety guards
    _p("forbid_arbitrary_command_exec", "Guard: Block Arbitrary AI/Shell Exec", "Locked guard preventing AI or user templates from running arbitrary OS commands.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-no-exec"),
    _p("enforce_authorized_scope_guard", "Guard: Block Private/Out-of-Scope Targets", "Locked guard forbidding internal/metadata/unauthorized targets.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-scope"),
    _p("forbid_cloud_ai_upload_by_default", "Guard: Block Cloud AI Data Transmission", "Locked guard blocking remote non-loopback AI endpoints by default.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-local-ai-only"),
    _p("forbid_unconfirmed_ai_execution", "Guard: Require Confirmation For AI Plans", "Locked guard preventing AI natural-language queries from auto-starting workflows.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-ai-confirm"),
    _p("forbid_unverified_vuln_claims", "Guard: No Unverified Vulnerability Claims", "Locked guard ensuring synthesis/AI never asserts exploitability or CVE severity.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-no-vuln-claims"),
    # 23 Non-boolean numeric/enum/string controls (total 74)
    _p("max_concurrent_workflows", "Max Concurrent Workflows", "Maximum active workflows per workspace.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 2, "--max-workflows", min_v=1, max_v=16),
    _p("max_concurrent_steps", "Max Concurrent Steps Per Wave", "Parallel step ceiling inside one workflow wave.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 4, "--max-steps", min_v=1, max_v=16),
    _p("per_tool_concurrency", "Per-Tool Concurrency Limit", "Max parallel steps using the same tool.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 2, "--per-tool-conc", min_v=1, max_v=8),
    _p("per_target_concurrency", "Per-Target Concurrency Limit", "Max parallel operations against one host.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 2, "--per-target-conc", min_v=1, max_v=8),
    _p("network_request_budget", "Network Request Budget", "Cap on outbound network requests per workflow run.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 250, "--net-budget", min_v=1, max_v=10000),
    _p("request_rate_limit_rps", "Request Rate Limit (RPS)", "Polite rate ceiling per workflow.", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.TIMING, 5.0, "--rate-limit", min_v=0.1, max_v=100.0),
    _p("execution_timeout_seconds", "Workflow Execution Timeout (s)", "Hard timeout across entire workflow run.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 1800, "--exec-timeout", min_v=30, max_v=86400),
    _p("step_timeout_seconds", "Default Step Timeout (s)", "Per-step execution timeout.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 300, "--step-timeout", min_v=5, max_v=3600),
    _p("storage_budget_mb", "Artifact Storage Budget (MB)", "Workspace evidence & report disk quota.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 512, "--storage-mb", min_v=10, max_v=51200),
    _p("screenshot_budget", "Screenshot Budget Per Run", "Max screenshots forwarded to visual steps.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 25, "--screenshot-budget", min_v=0, max_v=500),
    _p("ocr_budget", "OCR Operations Budget", "Max OCR operations per workflow run.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 25, "--ocr-budget", min_v=0, max_v=500),
    _p("ai_inference_budget", "AI Inference Calls Budget", "Max local AI calls per workflow/session.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.ADVANCED, 20, "--ai-budget", min_v=0, max_v=500),
    _p("ai_context_max_tokens", "AI Bounded Context Max Tokens", "Token ceiling on structured evidence fed to AI.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.ADVANCED, 2048, "--ai-ctx-tokens", min_v=128, max_v=32768),
    _p("ai_output_max_tokens", "AI Max Output Tokens", "Response length cap per local AI assessment.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.ADVANCED, 512, "--ai-out-tokens", min_v=64, max_v=4096),
    _p("ai_timeout_seconds", "AI Inference Timeout (s)", "Timeout when probing or calling local AI server.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.ADVANCED, 15, "--ai-timeout", min_v=1, max_v=120),
    _p("external_provider_quota_budget", "External Provider Query Budget", "Max Stage 40 queries per workflow run.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.NETWORK, 50, "--ext-quota", min_v=0, max_v=1000),
    _p("freshness_ttl_seconds", "Evidence Reuse Freshness TTL (s)", "Window during which valid evidence can be reused safely.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 3600, "--freshness-ttl", min_v=0, max_v=604800),
    _p("retry_backoff_seconds", "Base Retry Backoff (s)", "Initial backoff delay before transient retry.", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.TIMING, 1.5, "--retry-backoff", min_v=0.1, max_v=60.0),
    _p("max_retries", "Max Transient Retries", "Maximum retry count for eligible transient failures.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 2, "--max-retries", min_v=0, max_v=5),
    _p("local_ai_endpoint", "Local AI HTTP Endpoint", "Loopback endpoint for local Ollama-compatible inference.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.ADVANCED, "http://127.0.0.1:11434", "--ai-endpoint"),
    _p("local_ai_model", "Selected Local AI Model", "Detected local model ID or 'auto'.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.ADVANCED, "auto", "--ai-model"),
    _p("default_report_format", "Default Report Output Format", "Default export format generated at workflow finish.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.OUTPUT, "json", "--report-format", allowed=["json", "markdown", "html", "csv", "burp_xml"]),
    _p("default_report_type", "Default Report Template Type", "Default Stage 49 report template generated.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.OUTPUT, "executive_intelligence", "--report-type", allowed=[
        "executive_intelligence", "technical_reconnaissance", "infrastructure_intelligence",
        "web_application_intelligence", "api_intelligence", "repository_metadata",
        "historical_change", "evidence_audit", "workflow_execution",
    ]),
]


def get_stage49_parameter_schema() -> ToolParameterSchema:
    params_dict = {d.parameter_id.split(".", 1)[1]: d for d in UNIFIED_WORKFLOW_PARAMETERS}
    b_cnt = sum(1 for d in UNIFIED_WORKFLOW_PARAMETERS if d.param_type == ParameterType.BOOLEAN)
    nb_cnt = len(UNIFIED_WORKFLOW_PARAMETERS) - b_cnt
    groups = sorted({d.group.value for d in UNIFIED_WORKFLOW_PARAMETERS})
    return ToolParameterSchema(
        tool_id="unified_workflow",
        tool_name="Unified Workflow Orchestrator, AI & Reporting (Stage 49)",
        version=STAGE49_VERSION,
        parameters=params_dict,
        groups=groups,
        total_parameters=len(UNIFIED_WORKFLOW_PARAMETERS),
        boolean_count=b_cnt,
        non_boolean_count=nb_cnt,
        supported_count=len(UNIFIED_WORKFLOW_PARAMETERS),
        unsupported_count=0,
    )


def resolve_workflow_config(
    *,
    profile: Optional[str] = None,
    template_defaults: Optional[Dict[str, Any]] = None,
    saved_user_config: Optional[Dict[str, Any]] = None,
    workflow_config: Optional[Dict[str, Any]] = None,
    step_overrides: Optional[Dict[str, Any]] = None,
    runtime_overrides: Optional[Dict[str, Any]] = None,
) -> Tuple[UnifiedWorkflowConfig, Dict[str, ResolvedParameterEntry], List[str]]:
    """
    Resolve configuration following strict precedence:
      builtin_default < template < saved_user_config < workflow_config < step_overrides < runtime_overrides

    Distinguishes: omitted, inherited, default, explicit_on, explicit_off, explicit_value, invalid.
    An explicit_off (False) in a higher or equal explicit layer is never silently flipped back to True by an inherited True.
    """
    schema = get_stage49_parameter_schema()
    warnings: List[str] = []
    entries: Dict[str, ResolvedParameterEntry] = {}
    resolved_vals: Dict[str, Any] = {}

    layers: List[Tuple[str, Dict[str, Any]]] = [
        ("template", template_defaults or {}),
        ("saved_user_config", saved_user_config or {}),
        ("workflow_config", workflow_config or {}),
        ("step_override", step_overrides or {}),
        ("runtime_override", runtime_overrides or {}),
    ]

    prof_name = "balanced_passive_orchestration"
    for lname, ldict in reversed(layers):
        cand = ldict.get("profile") or ldict.get("unified_workflow.profile")
        if isinstance(cand, str) and cand.strip():
            prof_name = cand.strip()
            break
    if profile and profile.strip():
        prof_name = profile.strip()
    if prof_name not in UNIFIED_WORKFLOW_PROFILES:
        warnings.append(f"Unknown workflow profile '{prof_name}'; falling back to 'balanced_passive_orchestration'.")
        prof_name = "balanced_passive_orchestration"
    profile_defaults = UNIFIED_WORKFLOW_PROFILES[prof_name]

    # Check unknown invalid keys across explicit layers
    known_keys = set(schema.parameters.keys()) | {f"unified_workflow.{k}" for k in schema.parameters.keys()} | {"profile"}
    for lname, ldict in layers:
        for k in ldict:
            if k not in known_keys:
                warnings.append(f"Ignored unsupported key '{k}' in {lname}.")
                entries[k] = ResolvedParameterEntry(key=k, value=ldict[k], origin=ConfigOrigin.INVALID, source_layer=lname, reason="Unsupported parameter")

    for key, pdef in schema.parameters.items():
        if key == "profile":
            resolved_vals["profile"] = prof_name
            entries["profile"] = ResolvedParameterEntry(key="profile", value=prof_name, origin=ConfigOrigin.EXPLICIT_VALUE if profile else ConfigOrigin.DEFAULT, source_layer="profile")
            continue

        if key in MANDATORY_STAGE49_GUARDS:
            for lname, ldict in layers:
                if ldict.get(key) is False or ldict.get(f"unified_workflow.{key}") is False:
                    raise ValueError(f"Mandatory safety guard '{key}' cannot be disabled (attempted in {lname}).")
            resolved_vals[key] = True
            entries[key] = ResolvedParameterEntry(key=key, value=True, origin=ConfigOrigin.EXPLICIT_ON, locked=True, source_layer="mandatory_guard")
            continue

        # Walk explicit precedence layers highest -> lowest, distinguishing omitted vs explicit ON/OFF vs inherited
        chosen_val = pdef.default
        chosen_origin = ConfigOrigin.DEFAULT
        chosen_layer = "system_default"
        matched = False

        # Highest explicit layers first (runtime -> step -> workflow -> saved -> template)
        for lname, ldict in reversed(layers):
            raw_key = key if key in ldict else (f"unified_workflow.{key}" if f"unified_workflow.{key}" in ldict else None)
            if raw_key is not None and ldict[raw_key] is not None:
                chosen_val = ldict[raw_key]
                chosen_layer = lname
                matched = True
                if pdef.param_type == ParameterType.BOOLEAN:
                    chosen_origin = ConfigOrigin.EXPLICIT_ON if bool(chosen_val) else ConfigOrigin.EXPLICIT_OFF
                elif lname in ("template", "saved_user_config"):
                    chosen_origin = ConfigOrigin.INHERITED
                else:
                    chosen_origin = ConfigOrigin.EXPLICIT_VALUE
                break

        if not matched and key in profile_defaults:
            chosen_val = profile_defaults[key]
            chosen_layer = f"profile:{prof_name}"
            chosen_origin = ConfigOrigin.INHERITED
            matched = True

        # Validate min/max & allowed enum safely
        if pdef.allowed_values and str(chosen_val) not in pdef.allowed_values:
            warnings.append(f"Invalid enum '{chosen_val}' for '{key}'; reverting to default '{pdef.default}'.")
            chosen_val = pdef.default
            chosen_origin = ConfigOrigin.INVALID
        elif pdef.min_value is not None and isinstance(chosen_val, (int, float)) and chosen_val < pdef.min_value:
            warnings.append(f"Value '{chosen_val}' for '{key}' below minimum {pdef.min_value}; clamped.")
            chosen_val = int(pdef.min_value) if pdef.param_type == ParameterType.INTEGER else float(pdef.min_value)
        elif pdef.max_value is not None and isinstance(chosen_val, (int, float)) and chosen_val > pdef.max_value:
            warnings.append(f"Value '{chosen_val}' for '{key}' above maximum {pdef.max_value}; clamped.")
            chosen_val = int(pdef.max_value) if pdef.param_type == ParameterType.INTEGER else float(pdef.max_value)

        resolved_vals[key] = bool(chosen_val) if pdef.param_type == ParameterType.BOOLEAN else chosen_val
        entries[key] = ResolvedParameterEntry(
            key=key,
            value=resolved_vals[key],
            origin=chosen_origin if matched else ConfigOrigin.OMITTED,
            locked=False,
            source_layer=chosen_layer,
        )

    cfg = UnifiedWorkflowConfig(**resolved_vals, resolved_entries=entries)
    return cfg, entries, warnings
