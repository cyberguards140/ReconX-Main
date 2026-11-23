"""ReconX Stage 30 — Web Application Structure Mapping Universal Parameter Catalogue.

Contains exhaustive parameter definitions for application structure mapping tools
(Katana crawler mode, HTTPX probing mode, ReconX Native Application Mapper),
with explicit boolean ON/OFF toggles, validation constraints, dependencies, and serialization rules.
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


def get_stage30_app_structure_catalogue() -> Dict[str, ToolParameterSchema]:
    """Return complete Stage 30 parameter schema catalogue for application mapping tools."""
    schemas: Dict[str, ToolParameterSchema] = {}

    # 1. Native ReconX Application Structure Engine Catalogue
    native_params: Dict[str, ParameterDefinition] = {}

    def add_np(param_id, name, desc, p_type, control, group, default=None, allowed=None, min_val=None, max_val=None):
        native_params[param_id] = ParameterDefinition(
            parameter_id=f"app_structure.native.{param_id}",
            tool_id="reconx_native_app_mapper",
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

    add_np("target", "Target Application URL", "Seed URL or base domain of the target application", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.TARGET)
    add_np("max_depth", "Maximum Crawl Depth", "Maximum hierarchy depth to traverse from root", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.DISCOVERY, default=3, min_val=1, max_val=10)
    add_np("max_pages", "Maximum Pages", "Maximum number of distinct application pages to index", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.DISCOVERY, default=200, min_val=10, max_val=5000)
    add_np("max_resources", "Maximum Resources", "Maximum number of static resources to correlate", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.DISCOVERY, default=500, min_val=20, max_val=10000)
    add_np("include_js_analysis", "Include JavaScript Analysis", "Extract scripts, chunks, and dynamic imports", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_routes", "Include Client-Side Routes", "Extract frontend SPA router patterns and parameters", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_apis", "Include API References", "Extract REST, GraphQL, and WebSocket API references", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_forms", "Include Form Metadata", "Catalog HTML forms, actions, and inputs without submission", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_historical", "Include Historical Archives", "Correlate with Wayback/Common Crawl historical records", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("concurrency", "Max Concurrency", "Concurrent workers for collection and parsing", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=5, min_val=1, max_val=25)
    add_np("rate_limit", "Rate Limit (req/sec)", "Maximum requests per second to avoid target impact", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10, min_val=1, max_val=100)
    add_np("timeout", "HTTP Timeout (sec)", "Per-request socket connection timeout", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10.0, min_val=1.0, max_val=60.0)
    add_np("verify_ssl", "Verify SSL/TLS", "Strictly enforce TLS certificate validation", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False)
    add_np("allow_private_ips", "Allow Private IPs", "Permit reconnaissance against private RFC1918 ranges", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False)

    np_bools = sum(1 for p in native_params.values() if p.param_type == ParameterType.BOOLEAN)
    schemas["reconx_native_app_mapper"] = ToolParameterSchema(
        tool_id="reconx_native_app_mapper",
        tool_name="ReconX Native Web Application Structure Mapper",
        version="3.0.0",
        parameters=native_params,
        groups=sorted(list({p.group.value for p in native_params.values()})),
        total_parameters=len(native_params),
        boolean_count=np_bools,
        non_boolean_count=len(native_params) - np_bools,
        supported_count=len(native_params),
        unsupported_count=0,
    )

    # 2. Katana Application Structure Mode Catalogue
    katana_params: Dict[str, ParameterDefinition] = {}

    def add_kp(param_id, name, desc, long_flag, p_type, control, group, default=None, short_flag=None,
               serialization=ParameterSerialization.FLAG_VALUE_SPACE):
        katana_params[param_id] = ParameterDefinition(
            parameter_id=f"app_structure.katana.{param_id}",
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

    add_kp("url", "Target URL", "Target URL for crawling and endpoint discovery", "-u", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.TARGET)
    add_kp("depth", "Maximum Crawl Depth", "Maximum link recursion depth", "-depth", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.DISCOVERY, default=3, short_flag="-d")
    add_kp("js_crawl", "JavaScript Crawling", "Enable JavaScript parsing and endpoint extraction", "-js-crawl", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True, short_flag="-jc", serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_kp("automatic_form_fill", "Automatic Form Fill", "Enable automatic safe form value generation", "-aff", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_kp("form_extraction", "Extract HTML Forms", "Extract form targets and input metadata", "-form-extraction", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True, short_flag="-fx", serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_kp("concurrency", "Concurrency", "Number of concurrent fetch routines", "-concurrency", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10, short_flag="-c")
    add_kp("rate_limit", "Rate Limit", "Maximum requests per second", "-rate-limit", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=15, short_flag="-rl")
    add_kp("timeout", "Timeout (sec)", "HTTP timeout in seconds", "-timeout", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10)
    add_kp("no_sandbox", "Disable Browser Sandbox", "Run headless browser without sandbox if dynamic", "-no-sandbox", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_kp("headless", "Headless Browser Mode", "Enable headless browser for dynamic rendering", "-headless", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, default=False, short_flag="-hl", serialization=ParameterSerialization.BOOLEAN_SWITCH)

    kp_bools = sum(1 for p in katana_params.values() if p.param_type == ParameterType.BOOLEAN)
    schemas["katana_app_mode"] = ToolParameterSchema(
        tool_id="katana_app_mode",
        tool_name="Katana Application Structure Crawler",
        version="1.7.0",
        parameters=katana_params,
        groups=sorted(list({p.group.value for p in katana_params.values()})),
        total_parameters=len(katana_params),
        boolean_count=kp_bools,
        non_boolean_count=len(katana_params) - kp_bools,
        supported_count=len(katana_params),
        unsupported_count=0,
    )

    return schemas
