"""ReconX Stage 32 — JavaScript Discovery Universal Parameter Catalogue.

Contains exhaustive parameter definitions for deep JavaScript asset discovery,
inventory gathering, inline script auditing, and manifest parsing with explicit boolean ON/OFF toggles.
"""

from __future__ import annotations

from typing import Dict, List
from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)


def get_stage32_js_discovery_catalogue() -> Dict[str, ToolParameterSchema]:
    """Return complete Stage 32 parameter schema catalogue for JavaScript discovery tools."""
    schemas: Dict[str, ToolParameterSchema] = {}

    # 1. Native ReconX JavaScript Discovery & Inventory Engine
    native_params: Dict[str, ParameterDefinition] = {}

    def add_np(param_id, name, desc, p_type, control, group, default=None, allowed=None, min_val=None, max_val=None):
        native_params[param_id] = ParameterDefinition(
            parameter_id=f"js_discovery.native.{param_id}",
            tool_id="reconx_native_js_discovery",
            name=name,
            description=desc,
            long_flag=f"--{param_id.replace('_', '-')}",
            param_type=p_type,
            control=control,
            group=group,
            default=default,
            allowed_values=allowed,
            min_value=min_val,
            max_value=max_val,
            serialization=ParameterSerialization.FLAG_VALUE_SPACE if p_type != ParameterType.BOOLEAN else ParameterSerialization.BOOLEAN_SWITCH,
            is_supported=True,
        )

    add_np("target", "Target Application URL", "Seed URL or base application origin", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.TARGET)
    add_np("profile", "Configuration Profile", "Operational profile preset name", ParameterType.STRING, ParameterControl.DROPDOWN, ParameterGroup.GENERAL, default="comprehensive_js_intelligence", allowed=[
        "passive_html_script_discovery", "inline_script_auditing", "es_module_import_mapping",
        "bundle_chunk_inventory", "build_manifest_intelligence", "worker_serviceworker_mapping",
        "sourcemap_reference_audit", "third_party_js_dependency_mapping",
        "historical_js_differential_tracking", "comprehensive_js_intelligence"
    ])
    add_np("max_scripts", "Maximum Scripts", "Maximum number of distinct scripts to inventory", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.DISCOVERY, default=500, min_val=10, max_val=5000)
    add_np("max_individual_size_bytes", "Max Individual Script Size (bytes)", "Maximum byte limit per script to prevent parser exhaustion", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=5000000, min_val=50000, max_val=50000000)
    add_np("max_total_collection_bytes", "Max Total Collection Size (bytes)", "Maximum total byte budget for script collection", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=25000000, min_val=100000, max_val=100000000)
    add_np("include_inline", "Include Inline Scripts", "Extract and inventory inline script blocks with hashes", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_modules", "Include ES Modules & Preloads", "Extract modulepreloads, preloads, and import maps", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_manifests", "Include Build Manifests", "Inspect Webpack, Vite, Next.js, Nuxt build manifests", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_workers", "Include Workers & Service Workers", "Identify dedicated Web Workers and Service Worker scripts", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_sourcemaps", "Audit Source Map References", "Record sourceMappingURL comments without downloading code", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_libraries", "Fingerprint Third-Party Libraries", "Identify client frameworks, versions, and license banners", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_cdn_correlation", "Correlate CDN Infrastructure", "Identify Cloudflare, CloudFront, jsDelivr, unpkg", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=True)
    add_np("include_historical", "Include Historical Archives", "Correlate with Wayback and Common Crawl archived scripts", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("concurrency", "Max Concurrency", "Concurrent workers for script collection and analysis", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=5, min_val=1, max_val=25)
    add_np("rate_limit", "Rate Limit (req/sec)", "Maximum requests per second to protect target servers", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=15, min_val=1, max_val=100)
    add_np("timeout", "HTTP Timeout (sec)", "Per-request socket connection timeout", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10.0, min_val=1.0, max_val=60.0)
    add_np("verify_ssl", "Verify SSL/TLS", "Strictly enforce TLS certificate validation", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False)
    add_np("allow_private_ips", "Allow Private IPs", "Permit reconnaissance against private RFC1918 ranges", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False)

    np_bools = sum(1 for p in native_params.values() if p.param_type == ParameterType.BOOLEAN)
    schemas["reconx_native_js_discovery"] = ToolParameterSchema(
        tool_id="reconx_native_js_discovery",
        tool_name="ReconX Native JavaScript Asset Discovery Engine",
        version="3.0.0",
        parameters=native_params,
        groups=sorted(list({p.group.value for p in native_params.values()})),
        total_parameters=len(native_params),
        boolean_count=np_bools,
        non_boolean_count=len(native_params) - np_bools,
        supported_count=len(native_params),
        unsupported_count=0,
    )

    # 2. Katana JavaScript Mode Catalogue
    katana_params: Dict[str, ParameterDefinition] = {}

    def add_kp(param_id, name, desc, long_flag, p_type, control, group, default=None, short_flag=None,
               serialization=ParameterSerialization.FLAG_VALUE_SPACE):
        katana_params[param_id] = ParameterDefinition(
            parameter_id=f"js_discovery.katana.{param_id}",
            tool_id="katana",
            name=name,
            description=desc,
            long_flag=long_flag,
            short_flag=short_flag,
            param_type=p_type,
            control=control,
            group=group,
            default=default,
            serialization=serialization,
            is_supported=True,
        )

    add_kp("url", "Target URL", "Target URL for JavaScript discovery", "-u", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.TARGET)
    add_kp("depth", "Crawl Depth", "Link crawl recursion depth", "-depth", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.DISCOVERY, default=3, short_flag="-d")
    add_kp("js_crawl", "JavaScript Crawling", "Extract endpoints and scripts via JS AST parsing", "-js-crawl", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True, short_flag="-jc", serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_kp("jsluice", "JSLuice Parsing", "Use JSLuice pattern matching for deep JS inspection", "-jsluice", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_kp("concurrency", "Concurrency", "Number of concurrent fetch routines", "-concurrency", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10, short_flag="-c")
    add_kp("rate_limit", "Rate Limit", "Maximum requests per second", "-rate-limit", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=20, short_flag="-rl")
    add_kp("timeout", "Timeout (sec)", "HTTP request timeout", "-timeout", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10)

    kp_bools = sum(1 for p in katana_params.values() if p.param_type == ParameterType.BOOLEAN)
    schemas["katana"] = ToolParameterSchema(
        tool_id="katana",
        tool_name="Katana Web Crawler (JS Discovery Mode)",
        version="1.1.0",
        parameters=katana_params,
        groups=sorted(list({p.group.value for p in katana_params.values()})),
        total_parameters=len(katana_params),
        boolean_count=kp_bools,
        non_boolean_count=len(katana_params) - kp_bools,
        supported_count=len(katana_params),
        unsupported_count=0,
    )

    return schemas
