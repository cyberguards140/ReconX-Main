"""ReconX Stage 34 — API Endpoint Intelligence Parameter Catalogue & Profiles.

Defines operational execution profiles, universal parameter schemas,
and explicit ON/OFF boolean toggle metadata for Stage 34.
"""

from __future__ import annotations

from typing import Any, Dict, List
from reconx.core.parameters.definitions import ParameterControl, ParameterType

STAGE34_PROFILES: Dict[str, Dict[str, Any]] = {
    "comprehensive_api_intelligence": {
        "description": "Comprehensive multi-source API endpoint discovery, method inference, grouping, and historical correlation",
        "enable_method_inference": True,
        "enable_grouping": True,
        "enable_validation": False,
        "include_js_endpoints": True,
        "include_crawl_urls": True,
        "include_historical_urls": True,
        "include_http_intel": True,
        "max_endpoints": 2500,
        "allow_private_ips": False,
    },
    "passive_api_discovery": {
        "description": "Strictly passive discovery using JS assets, archives, and crawl references without active probing",
        "enable_method_inference": True,
        "enable_grouping": True,
        "enable_validation": False,
        "include_js_endpoints": True,
        "include_crawl_urls": True,
        "include_historical_urls": True,
        "include_http_intel": False,
        "max_endpoints": 1000,
        "allow_private_ips": False,
    },
    "active_read_only_validation": {
        "description": "API discovery combined with safe read-only (GET/HEAD) endpoint reachability validation and Anti-SSRF gates",
        "enable_method_inference": True,
        "enable_grouping": True,
        "enable_validation": True,
        "include_js_endpoints": True,
        "include_crawl_urls": True,
        "include_historical_urls": True,
        "include_http_intel": True,
        "max_endpoints": 500,
        "allow_private_ips": False,
    },
    "rest_graphql_focused": {
        "description": "Focused extraction prioritizing RESTful APIs, GraphQL endpoints, and WebSockets",
        "enable_method_inference": True,
        "enable_grouping": True,
        "enable_validation": False,
        "include_js_endpoints": True,
        "include_crawl_urls": True,
        "include_historical_urls": False,
        "include_http_intel": True,
        "max_endpoints": 1500,
        "allow_private_ips": False,
    },
    "minimal_api_audit": {
        "description": "Fast lightweight audit targeting immediate application routes and endpoints",
        "enable_method_inference": False,
        "enable_grouping": True,
        "enable_validation": False,
        "include_js_endpoints": True,
        "include_crawl_urls": False,
        "include_historical_urls": False,
        "include_http_intel": False,
        "max_endpoints": 200,
        "allow_private_ips": False,
    },
}

STAGE34_PARAMETER_DEFINITIONS: List[Dict[str, Any]] = [
    {
        "name": "enable_method_inference",
        "cli_flag": "--method-inference/--no-method-inference",
        "param_type": ParameterType.BOOLEAN,
        "control": ParameterControl.TOGGLE,
        "default": True,
        "description": "Enable heuristic and RESTful HTTP method inference",
    },
    {
        "name": "enable_grouping",
        "cli_flag": "--grouping/--no-grouping",
        "param_type": ParameterType.BOOLEAN,
        "control": ParameterControl.TOGGLE,
        "default": True,
        "description": "Group endpoints into logical services by origin, version, and noun",
    },
    {
        "name": "enable_validation",
        "cli_flag": "--validate/--no-validate",
        "param_type": ParameterType.BOOLEAN,
        "control": ParameterControl.TOGGLE,
        "default": False,
        "description": "Enable safe read-only (GET/HEAD) network reachability validation",
    },
    {
        "name": "include_js_endpoints",
        "cli_flag": "--js-endpoints/--no-js-endpoints",
        "param_type": ParameterType.BOOLEAN,
        "control": ParameterControl.TOGGLE,
        "default": True,
        "description": "Ingest Stage 33 JavaScript endpoint extractions",
    },
    {
        "name": "include_crawl_urls",
        "cli_flag": "--crawl-urls/--no-crawl-urls",
        "param_type": ParameterType.BOOLEAN,
        "control": ParameterControl.TOGGLE,
        "default": True,
        "description": "Ingest Stage 25 crawler URLs",
    },
    {
        "name": "include_historical_urls",
        "cli_flag": "--historical-urls/--no-historical-urls",
        "param_type": ParameterType.BOOLEAN,
        "control": ParameterControl.TOGGLE,
        "default": True,
        "description": "Ingest Stage 27 archive historical URLs",
    },
    {
        "name": "include_http_intel",
        "cli_flag": "--http-intel/--no-http-intel",
        "param_type": ParameterType.BOOLEAN,
        "control": ParameterControl.TOGGLE,
        "default": True,
        "description": "Ingest Stage 24 HTTP response intelligence",
    },
    {
        "name": "allow_private_ips",
        "cli_flag": "--allow-private-ips/--no-allow-private-ips",
        "param_type": ParameterType.BOOLEAN,
        "control": ParameterControl.TOGGLE,
        "default": False,
        "description": "Permit private RFC1918 and loopback IPs (Anti-SSRF override)",
    },
    {
        "name": "max_endpoints",
        "cli_flag": "--max-endpoints",
        "param_type": ParameterType.INTEGER,
        "control": ParameterControl.NUMBER,
        "default": 2000,
        "description": "Maximum number of endpoints to discover and process",
    },
    {
        "name": "validation_timeout",
        "cli_flag": "--validation-timeout",
        "param_type": ParameterType.DECIMAL,
        "control": ParameterControl.NUMBER,
        "default": 3.0,
        "description": "Timeout in seconds for safe validation probes",
    },
]


def get_stage34_api_intelligence_catalogue() -> Dict[str, Any]:
    """Retrieve complete metadata catalogue for Stage 34."""
    return {
        "stage": 34,
        "name": "API Endpoint Intelligence",
        "total_profiles": len(STAGE34_PROFILES),
        "profiles": STAGE34_PROFILES,
        "total_parameters": len(STAGE34_PARAMETER_DEFINITIONS),
        "boolean_toggle_count": sum(1 for p in STAGE34_PARAMETER_DEFINITIONS if p["param_type"] == ParameterType.BOOLEAN),
        "parameters": STAGE34_PARAMETER_DEFINITIONS,
    }
