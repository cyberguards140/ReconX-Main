"""ReconX Stage 31 — Web Asset Intelligence Universal Parameter Catalogue.

Contains exhaustive parameter definitions for web asset discovery, classification,
library fingerprinting, and dependency mapping tools with explicit boolean ON/OFF toggles.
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


def get_stage31_asset_catalogue() -> Dict[str, ToolParameterSchema]:
    """Return complete Stage 31 parameter schema catalogue for asset intelligence tools."""
    schemas: Dict[str, ToolParameterSchema] = {}

    # 1. Native ReconX Web Asset Intelligence Engine
    native_params: Dict[str, ParameterDefinition] = {}

    def add_np(param_id, name, desc, p_type, control, group, default=None, allowed=None, min_val=None, max_val=None):
        native_params[param_id] = ParameterDefinition(
            parameter_id=f"assets.native.{param_id}",
            tool_id="reconx_native_asset_engine",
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
    add_np("profile", "Configuration Profile", "Operational profile preset name", ParameterType.STRING, ParameterControl.DROPDOWN, ParameterGroup.GENERAL, default="comprehensive_asset_intelligence", allowed=["basic_asset_discovery", "javascript_asset_analysis", "css_dependency_analysis", "image_document_metadata", "third_party_library_identification", "asset_fingerprinting_duplicates", "cdn_hosting_correlation", "shared_asset_analysis", "historical_asset_comparison", "comprehensive_asset_intelligence"])
    add_np("max_depth", "Maximum Crawl Depth", "Maximum link recursion depth", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.DISCOVERY, default=3, min_val=1, max_val=10)
    add_np("max_assets", "Maximum Asset Budget", "Maximum number of distinct assets to inventory", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.DISCOVERY, default=1000, min_val=50, max_val=10000)
    add_np("include_js_analysis", "Include JavaScript Analysis", "Extract scripts, chunks, and dynamic imports", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_css_analysis", "Include CSS Analysis", "Extract fonts, background images, and @import rules", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_metadata", "Include Metadata Extraction", "Extract image dimensions, font faces, and module types", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_libraries", "Include Library Fingerprinting", "Identify third-party frameworks and version banners", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_fingerprints", "Calculate Cryptographic Hashes", "Calculate SHA-256 and normalized content hashes", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_duplicates", "Detect Duplicate & Shared Assets", "Group assets with identical hashes across URLs", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_cdn_correlation", "Correlate CDN Infrastructure", "Identify Cloudflare, CloudFront, Fastly, Akamai", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=True)
    add_np("include_historical", "Include Historical Archives", "Correlate with Wayback and Common Crawl asset URLs", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("concurrency", "Max Concurrency", "Concurrent workers for collection and parsing", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=5, min_val=1, max_val=25)
    add_np("rate_limit", "Rate Limit (req/sec)", "Maximum requests per second to protect target assets", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=15, min_val=1, max_val=100)
    add_np("timeout", "HTTP Timeout (sec)", "Per-request socket connection timeout", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10.0, min_val=1.0, max_val=60.0)
    add_np("max_resource_size", "Max Resource Size (bytes)", "Maximum byte limit per resource to prevent memory exhaustion", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=5000000, min_val=100000, max_val=50000000)
    add_np("verify_ssl", "Verify SSL/TLS", "Strictly enforce TLS certificate validation", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False)
    add_np("allow_private_ips", "Allow Private IPs", "Permit reconnaissance against private RFC1918 ranges", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False)

    np_bools = sum(1 for p in native_params.values() if p.param_type == ParameterType.BOOLEAN)
    schemas["reconx_native_asset_engine"] = ToolParameterSchema(
        tool_id="reconx_native_asset_engine",
        tool_name="ReconX Native Web Asset Intelligence Subsystem",
        version="3.0.0",
        parameters=native_params,
        groups=sorted(list({p.group.value for p in native_params.values()})),
        total_parameters=len(native_params),
        boolean_count=np_bools,
        non_boolean_count=len(native_params) - np_bools,
        supported_count=len(native_params),
        unsupported_count=0,
    )

    # 2. Katana Asset Mode
    katana_params: Dict[str, ParameterDefinition] = {}

    def add_kp(param_id, name, desc, long_flag, p_type, control, group, default=None, short_flag=None,
               serialization=ParameterSerialization.FLAG_VALUE_SPACE):
        katana_params[param_id] = ParameterDefinition(
            parameter_id=f"assets.katana.{param_id}",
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

    add_kp("url", "Target URL", "Target URL for asset discovery", "-u", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.TARGET)
    add_kp("depth", "Crawl Depth", "Link crawl recursion depth", "-depth", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.DISCOVERY, default=3, short_flag="-d")
    add_kp("js_crawl", "JavaScript Crawling", "Extract endpoints and scripts via JS AST parsing", "-js-crawl", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True, short_flag="-jc", serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_kp("extension_filter", "Extension Filter", "Comma-separated extensions to match (e.g. js,css,png)", "-ef", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, default="js,css,png,svg,woff2")
    add_kp("concurrency", "Concurrency", "Number of concurrent fetch routines", "-concurrency", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10, short_flag="-c")
    add_kp("rate_limit", "Rate Limit", "Maximum requests per second", "-rate-limit", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=20, short_flag="-rl")
    add_kp("timeout", "Timeout (sec)", "HTTP request timeout", "-timeout", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10)

    kp_bools = sum(1 for p in katana_params.values() if p.param_type == ParameterType.BOOLEAN)
    schemas["katana"] = ToolParameterSchema(
        tool_id="katana",
        tool_name="Katana Web Crawler (Asset Mode)",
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
