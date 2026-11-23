"""ReconX Stage 28 — Content Discovery Universal Parameter Catalogue.

Contains exhaustive parameter definitions for web content, directory, and resource
discovery tools (Gobuster, FFUF, Native Engine), with explicit boolean ON/OFF controls,
validation constraints, dependencies, and serialization rules.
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


def get_stage28_content_discovery_catalogue() -> Dict[str, ToolParameterSchema]:
    """Return complete Stage 28 parameter schema catalogue for content discovery tools."""
    schemas: Dict[str, ToolParameterSchema] = {}

    # 1. Gobuster Directory Enumeration Full Catalogue
    gobuster_params: Dict[str, ParameterDefinition] = {}

    def add_g(param_id, name, desc, long_flag, p_type, control, group, default=None, short_flag=None,
              serialization=ParameterSerialization.FLAG_VALUE_SPACE, allowed=None, min_val=None, max_val=None,
              deps=None, confs=None, supported=True, reason=None, secret=False):
        gobuster_params[param_id] = ParameterDefinition(
            parameter_id=f"content.gobuster.{param_id}",
            tool_id="gobuster",
            name=name,
            description=desc,
            long_flag=long_flag,
            short_flag=short_flag,
            param_type=p_type,
            control=control,
            group=group,
            default=default,
            allowed_values=allowed,
            min_value=min_val,
            max_value=max_val,
            serialization=serialization,
            dependencies=deps or [],
            conflicts=confs or [],
            is_supported=supported,
            unsupported_reason=reason,
            is_secret=secret,
        )

    add_g("url", "Target URL", "Target URL for directory discovery", "--url", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.TARGET, short_flag="-u")
    add_g("wordlist", "Wordlist File", "Path to dictionary wordlist for brute-forcing", "--wordlist", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.TARGET, short_flag="-w")
    add_g("extensions", "File Extensions", "File extensions to search for", "--extensions", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.DISCOVERY, short_flag="-x")
    add_g("status_codes", "Positive Status Codes", "Positive HTTP status codes", "--status-codes", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, short_flag="-s", default="200,204,301,302,307,401,403")
    add_g("status_codes_blacklist", "Negative Status Codes", "Status codes to ignore / blacklist", "--status-codes-blacklist", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, short_flag="-b", default="404")
    add_g("follow_redirect", "Follow Redirects", "Follow HTTP 3xx redirects", "--follow-redirect", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, short_flag="-r", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("add_slash", "Append Slash", "Append trailing slash (/) to each request", "--add-slash", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, short_flag="-f", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("discover_backup", "Discover Backups", "Search for backup files", "--discover-backup", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, short_flag="-d", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("expanded", "Expanded URL Mode", "Print full URLs", "--expanded", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-e", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("no_tls_validation", "Skip TLS Verification", "Skip TLS certificate validation", "--no-tls-validation", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, short_flag="-k", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("random_agent", "Random User-Agent", "Use random browser User-Agent header", "--random-agent", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("http_method", "HTTP Method", "HTTP request method", "--method", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.NETWORK, short_flag="-m", default="GET", allowed=["GET", "POST", "HEAD"])
    add_g("cookies", "HTTP Cookies", "Session cookies", "--cookies", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.AUTHENTICATION, short_flag="-c")
    add_g("useragent", "User-Agent String", "Custom User-Agent header", "--useragent", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.NETWORK, short_flag="-a", default="gobuster/3.6")
    add_g("headers", "Custom Headers", "Specify HTTP headers (repeatable)", "--headers", ParameterType.STRING_LIST, ParameterControl.REPEATABLE_INPUT, ParameterGroup.NETWORK, short_flag="-H", serialization=ParameterSerialization.REPEATED_FLAG)
    add_g("exclude_length", "Exclude Content Lengths", "Exclude content lengths (comma separated or ranges)", "--exclude-length", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER)
    add_g("hide_length", "Hide Content Length", "Hide response body length in output", "--hide-length", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("no_status", "Hide Status Codes", "Do not print status codes in output", "--no-status", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-n", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("no_canonicalize_headers", "No Canonicalize Headers", "Do not canonicalize HTTP header names", "--no-canonicalize-headers", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("pattern", "Replacement Pattern File", "File containing replacement patterns", "--pattern", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.DISCOVERY, short_flag="-p")
    add_g("threads", "Threads / Concurrency", "Number of concurrent threads", "--threads", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, short_flag="-t", default=25, min_val=1, max_val=200)
    add_g("delay", "Request Delay", "Time each thread waits between requests", "--delay", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TIMING)
    add_g("timeout", "Request Timeout", "HTTP request timeout duration", "--timeout", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TIMING, default="10s")
    add_g("retry", "Retry On Timeout", "Retry requests when request times out", "--retry", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("retry_attempts", "Retry Attempts", "Number of retry attempts", "--retry-attempts", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=3, min_val=1, max_val=10, deps=["retry"])
    add_g("wordlist_offset", "Wordlist Resume Offset", "Resume dictionary traversal from line offset position", "--wordlist-offset", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=0, min_val=0)
    add_g("debug", "Debug Output", "Enable debug output diagnostics", "--debug", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("no_error", "Suppress Errors", "Do not display request error messages", "--no-error", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("quiet", "Quiet Mode", "Suppress startup banner and non-result output", "--quiet", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-q", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("no_progress", "Disable Progress Bar", "Do not display interactive console progress bar", "--no-progress", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-z", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("no_color", "Disable Color", "Disable ANSI escape color output", "--no-color", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("verbose", "Verbose Output", "Display verbose error output", "--verbose", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-v", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_g("proxy", "HTTP Proxy", "Proxy to route requests through", "--proxy", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.NETWORK)
    add_g("output_file", "Output File", "Output file to save results to", "--output", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.OUTPUT, short_flag="-o")

    gb_bools = sum(1 for p in gobuster_params.values() if p.param_type == ParameterType.BOOLEAN)
    schemas["gobuster_content"] = ToolParameterSchema(
        tool_id="gobuster_content",
        tool_name="Gobuster Directory Enumeration",
        version="3.6",
        parameters=gobuster_params,
        groups=sorted(list({p.group.value for p in gobuster_params.values()})),
        total_parameters=len(gobuster_params),
        boolean_count=gb_bools,
        non_boolean_count=len(gobuster_params) - gb_bools,
        supported_count=len(gobuster_params),
        unsupported_count=0,
    )

    return schemas
