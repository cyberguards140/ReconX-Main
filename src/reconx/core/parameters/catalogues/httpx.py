"""
Authoritative Parameter Catalogue for httpx (v1.12.0+).
Discovered flags mapped to typed ParameterDefinitions with controls, serializations, and constraints.
"""

from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)


def get_httpx_schema() -> ToolParameterSchema:
    params: dict[str, ParameterDefinition] = {}

    def add_p(
        param_id: str,
        name: str,
        desc: str,
        long_flag: str,
        param_type: ParameterType,
        control: ParameterControl,
        group: ParameterGroup,
        default: any = None,
        short_flag: str | None = None,
        serialization: ParameterSerialization = ParameterSerialization.FLAG_VALUE_SPACE,
        allowed_values: list[str] | None = None,
        min_val: float | None = None,
        max_val: float | None = None,
        pattern: str | None = None,
        dependencies: list[str] | None = None,
        conflicts: list[str] | None = None,
        is_supported: bool = True,
        unsupported_reason: str | None = None,
    ):
        params[param_id] = ParameterDefinition(
            parameter_id=f"httpx.{param_id}",
            tool_id="httpx",
            name=name,
            description=desc,
            long_flag=long_flag,
            short_flag=short_flag,
            param_type=param_type,
            control=control,
            group=group,
            default=default,
            allowed_values=allowed_values,
            min_value=min_val,
            max_value=max_val,
            pattern=pattern,
            serialization=serialization,
            dependencies=dependencies or [],
            conflicts=conflicts or [],
            is_supported=is_supported,
            unsupported_reason=unsupported_reason,
        )

    # TARGET / INPUT
    add_p("target", "Target Host", "Single host or URL to probe", "-u", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, short_flag="-target")
    add_p("list", "Target List File", "File containing list of hosts to probe", "-l", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.TARGET, short_flag="-list", conflicts=["target"])

    # PROBES (All explicit boolean toggles)
    add_p("status_code", "Probe Status Code", "Display HTTP response status code", "-sc", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, short_flag="-status-code", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("content_length", "Probe Content Length", "Display HTTP response body size / content length", "-cl", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, short_flag="-content-length", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("content_type", "Probe Content Type", "Display response MIME content type", "-ct", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, short_flag="-content-type", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("title", "Probe Page Title", "Extract and display HTML page title", "-title", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("tech_detect", "Technology Detection", "Identify web frameworks, CMS, and technologies (Wappalyzer)", "-td", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, short_flag="-tech-detect", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("web_server", "Probe Web Server", "Display Server header banner", "-server", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, short_flag="-web-server", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("ip", "Probe Host IP", "Display resolved IP address", "-ip", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("cname", "Probe CNAME", "Display canonical name record", "-cname", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("asn", "Probe ASN", "Display Autonomous System Number details", "-asn", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("cdn", "Probe CDN / WAF", "Detect CDN and WAF providers", "-cdn", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("response_time", "Probe Response Time", "Display server response round-trip time", "-rt", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, short_flag="-response-time", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("favicon", "Favicon Hash", "Calculate and match MMH3 favicon hash", "-favicon", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("jarm", "JARM Fingerprint", "Compute cryptographic JARM TLS fingerprint", "-jarm", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("location", "Redirect Location", "Display target redirect URL", "-location", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("websocket", "Detect WebSocket", "Detect active WebSocket endpoints", "-ws", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, short_flag="-websocket", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # REDIRECTION & PROTOCOLS
    add_p("follow_redirects", "Follow Redirects", "Follow HTTP 3xx redirect chains", "-fr", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, short_flag="-follow-redirects", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("max_redirects", "Max Redirects", "Maximum number of redirects to follow", "-maxr", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.NETWORK, short_flag="-max-redirects", default=10, min_val=1, max_val=50, dependencies=["follow_redirects"])
    add_p("follow_host_redirects", "Follow Same-Host Redirects Only", "Restrict redirect following to same origin/host", "-fhr", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, short_flag="-follow-host-redirects", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH, dependencies=["follow_redirects"])
    add_p("no_fallback", "No Protocol Fallback", "Probe both HTTPS and HTTP explicitly", "-nf", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, short_flag="-no-fallback", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("random_agent", "Random User-Agent", "Rotate realistic modern browser User-Agent headers", "-random-agent", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("custom_headers", "Custom Headers", "Additional HTTP headers in 'Header: Value' format", "-H", ParameterType.STRING_LIST, ParameterControl.REPEATABLE_INPUT, ParameterGroup.NETWORK, short_flag="-header", serialization=ParameterSerialization.REPEATED_FLAG)
    add_p("http_method", "HTTP Method", "Request method to probe (GET, HEAD, POST, OPTIONS)", "-x", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.NETWORK, default="GET", allowed_values=["GET", "HEAD", "POST", "OPTIONS"])
    add_p("proxy", "HTTP / SOCKS Proxy", "Proxy to route requests through (e.g. http://127.0.0.1:8080)", "-http-proxy", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.NETWORK, short_flag="-proxy")

    # MATCHERS & FILTERS
    add_p("match_codes", "Match Status Codes", "Filter response with specified status codes (e.g. 200,301,302)", "-mc", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, short_flag="-match-code")
    add_p("filter_codes", "Filter Status Codes", "Ignore responses with specified status codes (e.g. 404,500)", "-fc", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, short_flag="-filter-code")
    add_p("match_string", "Match Body String", "Only include responses containing specific substring", "-ms", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, short_flag="-match-string")
    add_p("match_regex", "Match Regex Pattern", "Only include responses matching regular expression", "-mr", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, short_flag="-match-regex")

    # TIMING & RATE LIMITING
    add_p("threads", "Threads / Concurrency", "Number of concurrent threads", "-t", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, short_flag="-threads", default=50, min_val=1, max_val=500)
    add_p("rate_limit", "Rate Limit (req/sec)", "Maximum number of HTTP requests to send per second", "-rl", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, short_flag="-rate-limit", default=150, min_val=1, max_val=2000)
    add_p("timeout", "Timeout (sec)", "HTTP probe request timeout in seconds", "-timeout", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10, min_val=1, max_val=120)
    add_p("retries", "Retry Attempts", "Number of retries upon network failure", "-retries", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=1, min_val=0, max_val=5)

    # OUTPUT & DEBUG
    add_p("json", "JSON Output", "Write output in JSONL format", "-j", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-json", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("silent", "Silent Output", "Display only results in stdout", "-silent", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("no_color", "Disable Color", "Disable ANSI colors in output", "-nc", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-no-color", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("output_file", "Output File", "Path to save results to", "-o", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.OUTPUT, short_flag="-output")
    add_p("stats", "Display Stats", "Display live scan statistics", "-stats", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("verbose", "Verbose Output", "Display verbose debug logging", "-v", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-verbose", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # UNSUPPORTED (Explicitly Documented)
    add_p("update", "Self Update", "Update binary automatically", "-up", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, is_supported=False, unsupported_reason="Self-updating binaries violate ReconX immutable release baseline.")
    add_p("dashboard_upload", "PDCP Cloud Upload", "Upload scan results to third-party ProjectDiscovery Cloud", "-pd", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, is_supported=False, unsupported_reason="External SaaS uploads violate local-first security doctrine.")

    bool_c = sum(1 for p in params.values() if p.param_type == ParameterType.BOOLEAN)
    supp_c = sum(1 for p in params.values() if p.is_supported)
    unsupp_c = sum(1 for p in params.values() if not p.is_supported)
    groups = sorted(list({p.group.value for p in params.values()}))

    return ToolParameterSchema(
        tool_id="httpx",
        tool_name="httpx",
        version="1.12.0",
        parameters=params,
        groups=groups,
        total_parameters=len(params),
        boolean_count=bool_c,
        non_boolean_count=len(params) - bool_c,
        supported_count=supp_c,
        unsupported_count=unsupp_c,
    )
