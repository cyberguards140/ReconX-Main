"""
ReconX Stage 39 — Complete Universal Parameter Catalogue (`infra_intel`), Profiles & Guards.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from reconx.core.infra_intel.models import (
    ClassificationPolicy,
    ConfigValueSource,
    ConflictingEvidencePolicy,
    DuplicateEvidencePolicy,
    InfraIntelConfig,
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


MANDATORY_SAFETY_GUARDS = {
    "redact_sensitive_headers",
    "redact_cookie_values",
    "redact_secrets",
    "redact_exports",
    "prevent_waf_bypass_probes",
    "read_only_validation_only",
}


def _b(
    pid: str,
    name: str,
    group: ParameterGroup,
    desc: str,
    default: bool,
    flag: str,
    *,
    guard: bool = False,
) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"infra_intel.{pid}",
        tool_id="infra_intel",
        name=name,
        long_flag=flag,
        param_type=ParameterType.BOOLEAN,
        control=ParameterControl.TOGGLE,
        serialization=ParameterSerialization.BOOLEAN_EXPLICIT_VALUE,
        group=group,
        description=desc + (" [Mandatory privacy/safety safeguard; cannot be disabled]" if guard else ""),
        default=default,
        is_supported=True,
    )


def _int(pid: str, name: str, group: ParameterGroup, desc: str, default: int, lo: float, hi: float, flag: str) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"infra_intel.{pid}",
        tool_id="infra_intel",
        name=name,
        long_flag=flag,
        param_type=ParameterType.INTEGER,
        control=ParameterControl.NUMBER,
        serialization=ParameterSerialization.FLAG_VALUE_SPACE,
        group=group,
        description=desc,
        default=default,
        min_value=lo,
        max_value=hi,
        is_supported=True,
    )


def _flt(pid: str, name: str, group: ParameterGroup, desc: str, default: float, lo: float, hi: float, flag: str) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"infra_intel.{pid}",
        tool_id="infra_intel",
        name=name,
        long_flag=flag,
        param_type=ParameterType.DECIMAL,
        control=ParameterControl.NUMBER,
        serialization=ParameterSerialization.FLAG_VALUE_SPACE,
        group=group,
        description=desc,
        default=default,
        min_value=lo,
        max_value=hi,
        is_supported=True,
    )


STAGE39_PROFILES: Dict[str, Dict[str, Any]] = {
    "passive_standard": {
        "description": "Balanced passive-first correlation across DNS, ASN/CIDR, HTTP headers, TLS & Stage 38.",
        "enable_infra_intelligence": True,
        "enable_cdn_identification": True,
        "enable_waf_identification": True,
        "enable_reverse_proxy_identification": True,
        "enable_hosting_identification": True,
        "enable_cloud_provider_identification": True,
        "enable_load_balancer_identification": True,
        "enable_origin_edge_classification": True,
        "enable_dns_classification": True,
        "enable_asn_classification": True,
        "enable_http_classification": True,
        "enable_tls_classification": True,
        "enable_historical_comparison": True,
        "enable_graph_integration": True,
        "enable_evidence_correlation": True,
        "enable_stage38_reuse": True,
        "enable_cloud_dataset_matching": True,
        "enable_optional_validation": False,
        "validation_scope_approved": False,
        "allow_validation_redirects": False,
        "allow_cancellation": True,
        "allow_custom_rules": True,
        "output_json": True,
        "output_markdown": True,
        "output_html": True,
        "output_csv": True,
        "include_evidence": True,
        "include_confidence": True,
        "include_graph": True,
        "include_historical_changes": True,
        "include_conflicts": True,
        "include_provenance": True,
        "classification_policy": "conservative_evidence_first",
        "min_confidence_threshold": 0.25,
    },
    "cdn_and_edge_audit": {
        "description": "Focused CDN, reverse proxy, CNAME chain, and TLS shared-edge analysis.",
        "enable_infra_intelligence": True,
        "enable_hosting_identification": False,
        "enable_waf_identification": False,
    },
    "waf_posture_passive": {
        "description": "Passive WAF product vs CDN-without-WAF differentiation from authorized HTTP & cookie evidence.",
        "enable_infra_intelligence": True,
        "enable_waf_identification": True,
        "enable_load_balancer_identification": False,
    },
    "hosting_and_origin_boundary": {
        "description": "Conservative origin-vs-edge classification separating AS operators from edge nodes.",
        "enable_infra_intelligence": True,
        "enable_origin_edge_classification": True,
        "enable_asn_classification": True,
        "enable_cloud_dataset_matching": True,
    },
    "strict_multi_source_only": {
        "description": "Requires higher confidence and strict conservative evidence thresholds.",
        "enable_infra_intelligence": True,
        "classification_policy": "multi_source_required_high_conf",
        "min_confidence_threshold": 0.70,
    },
    "bounded_active_optin": {
        "description": "Explicitly enables strictly bounded, SSRF-guarded, GET/HEAD-only validation on approved public scope.",
        "enable_infra_intelligence": True,
        "enable_optional_validation": True,
        "validation_scope_approved": True,
    },
}


def build_stage39_parameter_definitions() -> List[ParameterDefinition]:
    return [
        ParameterDefinition(
            parameter_id="infra_intel.profile",
            tool_id="infra_intel",
            name="Execution Profile",
            short_flag="-p",
            long_flag="--profile",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            serialization=ParameterSerialization.FLAG_VALUE_SPACE,
            group=ParameterGroup.GENERAL,
            description="Stage 39 infrastructure intelligence operating profile.",
            default="passive_standard",
            allowed_values=list(STAGE39_PROFILES.keys()),
            is_supported=True,
        ),
        # Classification toggles (15 booleans)
        _b("enable_infra_intelligence", "Enable Infrastructure Intelligence", ParameterGroup.DISCOVERY, "Master toggle for Stage 39 passive & bounded infrastructure analysis.", True, "--infra-intel"),
        _b("enable_cdn_identification", "Identify CDN Providers", ParameterGroup.DISCOVERY, "Identify Cloudflare, Akamai, Fastly, CloudFront, Azure Front Door, Imperva, Bunny CDN.", True, "--detect-cdn"),
        _b("enable_waf_identification", "Identify WAF Indicators", ParameterGroup.DISCOVERY, "Distinguish explicit WAF products, suspected WAFs, and CDN-without-WAF.", True, "--detect-waf"),
        _b("enable_reverse_proxy_identification", "Identify Reverse Proxies", ParameterGroup.DISCOVERY, "Correlate Nginx, HAProxy, Envoy, Traefik, Caddy, Varnish, ATS & Squid.", True, "--detect-proxy"),
        _b("enable_hosting_identification", "Identify Hosting Providers", ParameterGroup.DISCOVERY, "Classify DigitalOcean, Hetzner, OVHcloud, Vultr, Linode, Scaleway & managed hosts.", True, "--detect-hosting"),
        _b("enable_cloud_provider_identification", "Identify Cloud Platforms", ParameterGroup.DISCOVERY, "Classify AWS, Azure, GCP, Oracle Cloud & platform-as-a-service targets.", True, "--detect-cloud"),
        _b("enable_load_balancer_identification", "Identify Load Balancers", ParameterGroup.DISCOVERY, "Detect DNS distribution, Anycast, AWS ELB/ALB & Azure App Gateway signals.", True, "--detect-lb"),
        _b("enable_origin_edge_classification", "Classify Origin vs Edge", ParameterGroup.FILTER, "Maintain conservative Origin-vs-Edge boundary state without origin brute-forcing.", True, "--classify-origin-edge"),
        _b("enable_dns_classification", "Use DNS & CNAME Evidence", ParameterGroup.DISCOVERY, "Correlate Stage 12-13 A/AAAA/CNAME chains, NS, MX/TXT & TTL distributions.", True, "--use-dns"),
        _b("enable_asn_classification", "Use ASN & IP Ownership", ParameterGroup.DISCOVERY, "Correlate Stage 14 ASN, CIDR & RDAP network operator intelligence.", True, "--use-asn"),
        _b("enable_http_classification", "Use HTTP Response Headers", ParameterGroup.DISCOVERY, "Analyze Server, Via, Cache-Control, CF-Ray, X-Amz-Cf-Id & cookie names.", True, "--use-http"),
        _b("enable_tls_classification", "Use TLS & Cert Evidence", ParameterGroup.DISCOVERY, "Correlate certificate issuer, SAN spread, shared edge certs & ALPN.", True, "--use-tls"),
        _b("enable_historical_comparison", "Enable Historical Snapshots", ParameterGroup.OUTPUT, "Generate SHA-256 infrastructure snapshots & track provider/IP/CNAME/cert drift.", True, "--history"),
        _b("enable_graph_integration", "Project Into Stage 22 Graph", ParameterGroup.OUTPUT, "Store deduplicated typed nodes/edges into Stage 22 topology_service.", True, "--graph"),
        _b("enable_evidence_correlation", "Correlate Multi-Source Signals", ParameterGroup.ADVANCED, "Fuse DNS, ASN, HTTP, TLS, Stage 15 & Stage 38 signals without score inflation.", True, "--correlate-evidence"),
        # Evidence & Policy config
        _b("enable_stage38_reuse", "Reuse Stage 38 Detections", ParameterGroup.DISCOVERY, "Consume Stage 38 technology detections without duplicating records.", True, "--reuse-stage38"),
        _b("enable_cloud_dataset_matching", "Match Stage 15 Cloud IP Ranges", ParameterGroup.DISCOVERY, "Use longest-prefix Stage 15 curated CDN/Cloud CIDR matching.", True, "--cloud-datasets"),
        ParameterDefinition(
            parameter_id="infra_intel.signature_catalogue_path",
            tool_id="infra_intel",
            name="Signature Catalogue Path",
            long_flag="--signature-catalogue",
            param_type=ParameterType.FILE,
            control=ParameterControl.PATH_INPUT,
            group=ParameterGroup.GENERAL,
            description="Optional local JSON provider rule catalogue file path.",
            default=None,
            is_supported=True,
        ),
        _flt("min_confidence_threshold", "Minimum Confidence Threshold", ParameterGroup.FILTER, "Minimum confidence to retain in default query results.", 0.25, 0.0, 1.0, "--min-confidence"),
        _flt("dns_evidence_weight", "DNS & CNAME Weight", ParameterGroup.ADVANCED, "Weight factor applied to CNAME/NS DNS infrastructure evidence.", 0.90, 0.1, 1.0, "--weight-dns"),
        _flt("asn_evidence_weight", "ASN & CIDR Weight", ParameterGroup.ADVANCED, "Weight factor applied to official CIDR/ASN ownership evidence.", 0.92, 0.1, 1.0, "--weight-asn"),
        _flt("http_evidence_weight", "HTTP Header Weight", ParameterGroup.ADVANCED, "Weight factor applied to HTTP edge/WAF/proxy headers.", 0.85, 0.1, 1.0, "--weight-http"),
        _flt("tls_evidence_weight", "TLS & Cert Weight", ParameterGroup.ADVANCED, "Weight factor applied to TLS certificate & ALPN metadata.", 0.78, 0.1, 1.0, "--weight-tls"),
        ParameterDefinition(
            parameter_id="infra_intel.duplicate_evidence_policy",
            tool_id="infra_intel",
            name="Duplicate Evidence Policy",
            long_flag="--dup-policy",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.ADVANCED,
            description="Prevent duplicate rule+source signals from inflating confidence.",
            default="dedup_by_source_and_rule",
            allowed_values=[e.value for e in DuplicateEvidencePolicy],
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="infra_intel.conflicting_evidence_policy",
            tool_id="infra_intel",
            name="Conflicting Evidence Policy",
            long_flag="--conflict-policy",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.ADVANCED,
            description="Preserve contradicting provider or origin-vs-edge signals transparently.",
            default="preserve_conflicting_candidates",
            allowed_values=[e.value for e in ConflictingEvidencePolicy],
            is_supported=True,
        ),
        ParameterDefinition(
            parameter_id="infra_intel.classification_policy",
            tool_id="infra_intel",
            name="Classification Policy",
            long_flag="--classification-policy",
            param_type=ParameterType.ENUM,
            control=ParameterControl.DROPDOWN,
            group=ParameterGroup.FILTER,
            description="Conservative vs strict multi-source evidence qualification policy.",
            default="conservative_evidence_first",
            allowed_values=[e.value for e in ClassificationPolicy],
            is_supported=True,
        ),
        _int("historical_comparison_window_days", "History Window (days)", ParameterGroup.GENERAL, "Lookback window in days for infrastructure change comparison.", 90, 1, 3650, "--history-days"),
        # Optional bounded active validation (OFF by default)
        _b("enable_optional_validation", "Enable Bounded Active Validation", ParameterGroup.PROBE, "Explicit opt-in only: read-only GET/HEAD header verification when passive evidence is absent.", False, "--active-validate"),
        _b("validation_scope_approved", "Confirm Authorized Scope", ParameterGroup.PROBE, "Explicit authorization confirmation required before bounded validation runs.", False, "--scope-approved"),
        ParameterDefinition(
            parameter_id="infra_intel.allowed_validation_methods",
            tool_id="infra_intel",
            name="Allowed Validation Methods",
            long_flag="--validation-methods",
            param_type=ParameterType.STRING,
            control=ParameterControl.TEXT,
            group=ParameterGroup.PROBE,
            description="Safe read-only HTTP methods allowed during opt-in validation (HEAD or GET).",
            default="HEAD,GET",
            is_supported=True,
        ),
        _int("max_validation_requests", "Max Validation Requests", ParameterGroup.TIMING, "Strict request budget ceiling for opt-in validation.", 3, 1, 25, "--max-val-reqs"),
        _flt("validation_timeout_seconds", "Validation Timeout (sec)", ParameterGroup.TIMING, "Per-request timeout ceiling for opt-in validation.", 5.0, 0.5, 30.0, "--val-timeout"),
        _int("validation_concurrency", "Validation Concurrency", ParameterGroup.TIMING, "Maximum concurrent validation workers.", 2, 1, 8, "--val-concurrency"),
        _int("max_validation_response_bytes", "Max Validation Response Bytes", ParameterGroup.TIMING, "Maximum bytes read during opt-in GET/HEAD validation.", 65536, 1024, 524288, "--max-val-bytes"),
        _b("allow_validation_redirects", "Follow Same-Scope Redirects", ParameterGroup.PROBE, "Never follow unsafe cross-scope or private redirects during validation.", False, "--val-redirects"),
        _b("read_only_validation_only", "Read-Only Validation Guard", ParameterGroup.ADVANCED, "Guarantee opt-in validation uses strictly safe GET/HEAD reads.", True, "--readonly-validation", guard=True),
        # Resource limits
        _int("max_domains_processed", "Max Domains Processed", ParameterGroup.TIMING, "Upper bound on domains analyzed per session.", 500, 1, 10000, "--max-domains"),
        _int("max_dns_records", "Max DNS Records", ParameterGroup.TIMING, "Maximum DNS records processed per run.", 5000, 10, 50000, "--max-dns"),
        _int("max_cname_depth", "Max CNAME Chain Depth", ParameterGroup.TIMING, "Loop-safe maximum CNAME traversal hops.", 10, 1, 25, "--max-cname-depth"),
        _int("max_evidence_records", "Max Evidence Records", ParameterGroup.TIMING, "Cap on stored evidence records per session.", 2000, 10, 50000, "--max-evidence"),
        _int("max_graph_nodes", "Max Graph Nodes", ParameterGroup.OUTPUT, "Maximum Stage 22 topology nodes projected.", 400, 10, 5000, "--max-graph-nodes"),
        _int("max_graph_edges", "Max Graph Edges", ParameterGroup.OUTPUT, "Maximum Stage 22 topology edges projected.", 1200, 10, 10000, "--max-graph-edges"),
        _int("max_traversal_depth", "Max Graph Depth", ParameterGroup.OUTPUT, "Maximum traversal hops for neighborhood graph queries.", 4, 1, 8, "--max-depth"),
        _flt("processing_timeout_seconds", "Processing Timeout (sec)", ParameterGroup.TIMING, "Soft processing time budget.", 30.0, 1.0, 600.0, "--timeout"),
        _int("max_concurrency", "Max Concurrency", ParameterGroup.TIMING, "Bounded local correlation concurrency.", 4, 1, 32, "--concurrency"),
        _b("allow_cancellation", "Allow Cancellation", ParameterGroup.GENERAL, "Enable cooperative cancellation checkpoints during analysis.", True, "--allow-cancel"),
        _b("allow_custom_rules", "Evaluate Custom Rules", ParameterGroup.GENERAL, "Allow validated local user-imported provider rules.", True, "--custom-rules"),
        # Mandatory Privacy & Safety Guards (5 additional explicit mandatory flags)
        _b("redact_sensitive_headers", "Redact Sensitive Headers", ParameterGroup.ADVANCED, "Mask Authorization, Cookie, Set-Cookie & API keys in header evidence.", True, "--redact-headers", guard=True),
        _b("redact_cookie_values", "Redact Cookie Values", ParameterGroup.ADVANCED, "Inspect cookie names only; omit cookie values from storage & exports.", True, "--redact-cookies", guard=True),
        _b("redact_secrets", "Mandatory Secret Redaction", ParameterGroup.ADVANCED, "Strip JWTs, bearer tokens & credentials from all excerpts.", True, "--redact-secrets", guard=True),
        _b("redact_exports", "Redacted Export Output", ParameterGroup.ADVANCED, "Force redaction across JSON, Markdown, HTML & CSV reports.", True, "--redact-exports", guard=True),
        _b("prevent_waf_bypass_probes", "Block WAF Bypass & Origin Probing", ParameterGroup.ADVANCED, "Prohibit WAF evasion payloads, bypass attempts & unauthorized origin probing.", True, "--prevent-waf-bypass", guard=True),
        # Output Configuration (10 booleans)
        _b("output_json", "Enable JSON Export", ParameterGroup.OUTPUT, "Allow JSON infrastructure inventory serialization.", True, "--out-json"),
        _b("output_markdown", "Enable Markdown Export", ParameterGroup.OUTPUT, "Allow Markdown infrastructure reporting.", True, "--out-md"),
        _b("output_html", "Enable HTML Export", ParameterGroup.OUTPUT, "Allow HTML-escaped report rendering.", True, "--out-html"),
        _b("output_csv", "Enable CSV Export", ParameterGroup.OUTPUT, "Allow formula-safe CSV inventory export.", True, "--out-csv"),
        _b("include_evidence", "Include Evidence Records", ParameterGroup.OUTPUT, "Include supporting rule & observation provenance.", True, "--include-evidence"),
        _b("include_confidence", "Include Confidence Metadata", ParameterGroup.OUTPUT, "Include confidence band, score & explanation.", True, "--include-confidence"),
        _b("include_graph", "Include Graph Summary", ParameterGroup.OUTPUT, "Include Stage 22 graph metrics in reports.", True, "--include-graph"),
        _b("include_historical_changes", "Include Historical Changes", ParameterGroup.OUTPUT, "Include snapshot deltas in reports.", True, "--include-history"),
        _b("include_conflicts", "Include Conflicting Signals", ParameterGroup.OUTPUT, "Include conflicting evidence records transparently.", True, "--include-conflicts"),
        _b("include_provenance", "Include Stage Provenance", ParameterGroup.OUTPUT, "Include upstream stage attribution and ruleset version.", True, "--include-provenance"),
    ]


def get_stage39_parameter_schema() -> ToolParameterSchema:
    defs = build_stage39_parameter_definitions()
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
        tool_id="infra_intel",
        tool_name="WAF, CDN, Proxy & Hosting Intelligence",
        version="3.9.0",
        is_retired=False,
        parameters=pmap,
        groups=sorted(groups),
        total_parameters=len(pmap),
        boolean_count=bcnt,
        non_boolean_count=len(pmap) - bcnt,
        supported_count=scnt,
        unsupported_count=len(pmap) - scnt,
    )


def resolve_stage39_config(
    raw_config: Optional[InfraIntelConfig] = None,
    *,
    profile: Optional[str] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
) -> Tuple[InfraIntelConfig, Dict[str, ResolvedFlag], List[str]]:
    cfg = raw_config.model_copy(deep=True) if raw_config else InfraIntelConfig()
    prof_name = profile or cfg.profile or "passive_standard"
    if prof_name not in STAGE39_PROFILES:
        raise ValueError(f"Unknown Stage 39 profile '{prof_name}'. Available: {', '.join(STAGE39_PROFILES)}")

    prof_defaults = STAGE39_PROFILES[prof_name]
    std_defaults = STAGE39_PROFILES["passive_standard"]
    overrides = dict(explicit_overrides or {})
    warnings: List[str] = []
    resolved_flags: Dict[str, ResolvedFlag] = {}

    schema = get_stage39_parameter_schema()
    bool_fields = [k for k, p in schema.parameters.items() if p.param_type == ParameterType.BOOLEAN]

    for field in bool_fields:
        if field in overrides and overrides[field] is not None:
            requested = bool(overrides[field])
            if field in MANDATORY_SAFETY_GUARDS and requested is False:
                val = True
                src = ConfigValueSource.EXPLICITLY_ON
                warnings.append(f"Mandatory safety/privacy safeguard '{field}' cannot be disabled; enforced ON.")
            else:
                val = requested
                src = ConfigValueSource.EXPLICITLY_ON if val else ConfigValueSource.EXPLICITLY_OFF
        elif getattr(cfg, field, None) is not None:
            requested = bool(getattr(cfg, field))
            if field in MANDATORY_SAFETY_GUARDS and requested is False:
                val = True
                src = ConfigValueSource.EXPLICITLY_ON
                warnings.append(f"Mandatory safety/privacy safeguard '{field}' cannot be disabled; enforced ON.")
            else:
                val = requested
                src = ConfigValueSource.EXPLICITLY_ON if val else ConfigValueSource.EXPLICITLY_OFF
        else:
            default_bool = bool(prof_defaults.get(field, std_defaults.get(field, schema.parameters[field].default or False)))
            val = True if field in MANDATORY_SAFETY_GUARDS else default_bool
            src = ConfigValueSource.INHERITED_DEFAULT

        setattr(cfg, field, val)
        resolved_flags[field] = ResolvedFlag(param_id=f"infra_intel.{field}", value=val, source=src)

    cfg.profile = prof_name
    for key in ("classification_policy", "min_confidence_threshold"):
        if key not in overrides and key in prof_defaults:
            vp = prof_defaults[key]
            if key == "classification_policy":
                vp = ClassificationPolicy(vp)
            setattr(cfg, key, vp)

    for k, v in overrides.items():
        if k not in bool_fields and v is not None and hasattr(cfg, k):
            if k == "classification_policy":
                v = ClassificationPolicy(v)
            elif k == "duplicate_evidence_policy":
                v = DuplicateEvidencePolicy(v)
            elif k == "conflicting_evidence_policy":
                v = ConflictingEvidencePolicy(v)
            setattr(cfg, k, v)

    # Guard validation prerequisites: cannot run active validation without explicit scope approval
    if cfg.enable_optional_validation and not cfg.validation_scope_approved:
        cfg.enable_optional_validation = False
        warnings.append("Optional validation disabled because validation_scope_approved is False.")

    cfg.resolved_flags = resolved_flags
    return cfg, resolved_flags, warnings


def _register_stage39_subsystem() -> None:
    try:
        from reconx.core.parameters.registry import parameter_registry

        parameter_registry.register_subsystem_schema(get_stage39_parameter_schema())
    except Exception:
        pass


_register_stage39_subsystem()
