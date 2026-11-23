"""ReconX Stage 33 — JavaScript Endpoint Extraction Universal Parameter Catalogue.

Contains exhaustive parameter definitions for AST-based endpoint and reference extraction,
HTTP client pattern recognition, parameter discovery, and GraphQL/WebSocket intelligence.
"""

from __future__ import annotations

from typing import Any, Dict, List
from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)


def get_stage33_js_endpoints_catalogue() -> Dict[str, ToolParameterSchema]:
    """Return complete Stage 33 parameter schema catalogue for JavaScript endpoint extraction."""
    schemas: Dict[str, ToolParameterSchema] = {}

    # 1. Native ReconX JavaScript Endpoint Extraction Engine
    native_params: Dict[str, ParameterDefinition] = {}

    def add_np(param_id, name, desc, p_type, control, group, default=None, allowed=None, min_val=None, max_val=None):
        native_params[param_id] = ParameterDefinition(
            parameter_id=f"js_endpoints.native.{param_id}",
            tool_id="reconx_native_js_extractor",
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

    add_np("target", "Target Seed URL", "Base application seed URL, domain, or script path", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.TARGET)
    add_np("profile", "Configuration Profile", "Operational profile preset name", ParameterType.STRING, ParameterControl.DROPDOWN, ParameterGroup.GENERAL, default="comprehensive_endpoint_extraction", allowed=[
        "passive_endpoint_inventory", "standard_endpoint_extraction", "comprehensive_endpoint_extraction",
        "graphql_and_websocket_focused", "api_parameter_audit", "external_hosts_and_saas_audit",
        "historical_endpoint_tracking", "minimal_safe_extraction"
    ])
    add_np("max_scripts", "Maximum Scripts", "Maximum number of distinct scripts to analyze", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.DISCOVERY, default=500, min_val=1, max_val=5000)
    add_np("max_script_size_bytes", "Max Script Size", "Maximum byte limit per script to prevent parser exhaustion", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=5000000, min_val=1024, max_val=50000000)
    add_np("ast_max_depth", "Max AST Depth", "Maximum recursion depth for expression evaluation", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.DISCOVERY, default=50, min_val=10, max_val=200)
    add_np("ast_max_nodes", "Max AST Nodes", "Maximum token count to evaluate per script", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=50000, min_val=1000, max_val=500000)
    add_np("enable_constant_propagation", "Constant Propagation", "Resolve constant variables and static string concatenations", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_fetch_xhr", "Inspect Fetch & XHR", "Extract endpoints from fetch() and XMLHttpRequest.open() calls", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_axios_clients", "Inspect Axios & Client Libraries", "Extract endpoints from Axios, jQuery, Angular, Superagent, Ky, Got", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_graphql", "Discover GraphQL References", "Extract GraphQL endpoints and named query/mutation operations", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_websockets", "Discover WebSockets & EventSource", "Extract ws://, wss://, and EventSource real-time stream endpoints", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_parameters", "Extract Parameters & Placeholders", "Extract query parameter keys and path placeholders (:id, {id})", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_hosts", "Extract External Hosts & SaaS", "Discover third-party domains, CDN hosts, and external SaaS services", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=True)
    add_np("include_documentation_refs", "Extract API Docs & Schemas", "Detect Swagger, OpenAPI, and documentation URL paths", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_dynamic_unresolved", "Preserve Unresolved Expressions", "Preserve partially resolved expressions without inventing values", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("include_historical", "Compare Historical Archives", "Correlate endpoints with Stage 27 historical URL snapshots", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_np("verify_ssl", "Verify SSL/TLS", "Strictly enforce TLS certificate validation on script fetches", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False)
    add_np("allow_private_ips", "Allow Private IPs", "Permit reconnaissance against private RFC1918 addresses", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False)
    add_np("timeout", "HTTP Timeout (sec)", "Per-request socket connection timeout", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10.0, min_val=1.0, max_val=60.0)
    add_np("rate_limit", "Rate Limit (req/sec)", "Maximum HTTP requests per second", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=15, min_val=1, max_val=100)

    np_bools = sum(1 for p in native_params.values() if p.param_type == ParameterType.BOOLEAN)
    schemas["reconx_native_js_extractor"] = ToolParameterSchema(
        tool_id="reconx_native_js_extractor",
        tool_name="ReconX Native JS Endpoint & Reference Extractor",
        parameters=native_params,
        total_parameters=len(native_params),
        boolean_count=np_bools,
        non_boolean_count=len(native_params) - np_bools,
        supported_count=len(native_params),
    )

    # 2. Integrated Tool: JSLuice JS Reference Extractor
    jsluice_params: Dict[str, ParameterDefinition] = {}

    def add_jp(param_id, name, desc, flag, p_type, control, group, default=None, short_flag=None, serialization=ParameterSerialization.FLAG_VALUE_SPACE):
        jsluice_params[param_id] = ParameterDefinition(
            parameter_id=f"jsluice.{param_id}",
            tool_id="jsluice_extractor",
            name=name,
            description=desc,
            long_flag=flag,
            short_flag=short_flag,
            param_type=p_type,
            control=control,
            group=group,
            default=default,
            serialization=serialization,
            is_supported=True,
        )

    add_jp("url", "Target Script URL", "Direct URL to JavaScript file", "-url", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.TARGET)
    add_jp("extract_urls", "Extract URLs", "Extract URL references via Tree-sitter query patterns", "-urls", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_jp("extract_secrets", "Extract Secrets", "Scan for potential tokens and secrets", "-secrets", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_jp("concurrency", "Concurrency", "Number of concurrent parser routines", "-concurrency", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=5, short_flag="-c")

    jp_bools = sum(1 for p in jsluice_params.values() if p.param_type == ParameterType.BOOLEAN)
    schemas["jsluice_extractor"] = ToolParameterSchema(
        tool_id="jsluice_extractor",
        tool_name="JSLuice JavaScript Reference Extractor",
        parameters=jsluice_params,
        total_parameters=len(jsluice_params),
        boolean_count=jp_bools,
        non_boolean_count=len(jsluice_params) - jp_bools,
        supported_count=len(jsluice_params),
    )

    return schemas


STAGE33_PROFILES: Dict[str, Dict[str, Any]] = {
    "passive_endpoint_inventory": {
        "description": "Extracts statically declared endpoints from literal strings and fetch/XHR calls",
        "enable_constant_propagation": True,
        "include_fetch_xhr": True,
        "include_axios_clients": True,
        "include_graphql": False,
        "include_websockets": False,
        "include_parameters": True,
        "include_hosts": True,
        "include_documentation_refs": False,
        "include_dynamic_unresolved": False,
        "include_historical": False,
    },
    "standard_endpoint_extraction": {
        "description": "Standard extraction across fetch, axios, parameters, hosts, and GraphQL",
        "enable_constant_propagation": True,
        "include_fetch_xhr": True,
        "include_axios_clients": True,
        "include_graphql": True,
        "include_websockets": True,
        "include_parameters": True,
        "include_hosts": True,
        "include_documentation_refs": True,
        "include_dynamic_unresolved": True,
        "include_historical": False,
    },
    "comprehensive_endpoint_extraction": {
        "description": "Full multi-vector extraction across all AST callers, parameters, GraphQL, WebSockets, and historical archives",
        "enable_constant_propagation": True,
        "include_fetch_xhr": True,
        "include_axios_clients": True,
        "include_graphql": True,
        "include_websockets": True,
        "include_parameters": True,
        "include_hosts": True,
        "include_documentation_refs": True,
        "include_dynamic_unresolved": True,
        "include_historical": True,
    },
    "graphql_and_websocket_focused": {
        "description": "Targeted discovery of GraphQL operations, queries, mutations, and WebSocket/SSE channels",
        "enable_constant_propagation": True,
        "include_fetch_xhr": False,
        "include_axios_clients": False,
        "include_graphql": True,
        "include_websockets": True,
        "include_parameters": False,
        "include_hosts": True,
        "include_documentation_refs": False,
        "include_dynamic_unresolved": False,
        "include_historical": False,
    },
    "api_parameter_audit": {
        "description": "Specialized extraction of query parameter names, path parameters, and headers",
        "enable_constant_propagation": True,
        "include_fetch_xhr": True,
        "include_axios_clients": True,
        "include_graphql": False,
        "include_websockets": False,
        "include_parameters": True,
        "include_hosts": False,
        "include_documentation_refs": False,
        "include_dynamic_unresolved": True,
        "include_historical": False,
    },
    "external_hosts_and_saas_audit": {
        "description": "Specialized extraction of third-party domains, SaaS backends, and CDNs",
        "enable_constant_propagation": False,
        "include_fetch_xhr": False,
        "include_axios_clients": False,
        "include_graphql": False,
        "include_websockets": False,
        "include_parameters": False,
        "include_hosts": True,
        "include_documentation_refs": False,
        "include_dynamic_unresolved": False,
        "include_historical": False,
    },
    "historical_endpoint_tracking": {
        "description": "Compares extracted endpoints against Stage 27 historical URL archives",
        "enable_constant_propagation": True,
        "include_fetch_xhr": True,
        "include_axios_clients": True,
        "include_graphql": True,
        "include_websockets": True,
        "include_parameters": True,
        "include_hosts": True,
        "include_documentation_refs": True,
        "include_dynamic_unresolved": True,
        "include_historical": True,
    },
    "minimal_safe_extraction": {
        "description": "Low-overhead extraction strictly bounded to literal strings and safe constants",
        "enable_constant_propagation": False,
        "include_fetch_xhr": True,
        "include_axios_clients": False,
        "include_graphql": False,
        "include_websockets": False,
        "include_parameters": False,
        "include_hosts": True,
        "include_documentation_refs": False,
        "include_dynamic_unresolved": False,
        "include_historical": False,
    },
}
