"""
Authoritative Parameter Catalogue for Subfinder (v2.16.0+).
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


def get_subfinder_schema() -> ToolParameterSchema:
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
            parameter_id=f"subfinder.{param_id}",
            tool_id="subfinder",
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
    add_p("domain", "Domain Target", "Domain to find subdomains for", "-d", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, short_flag="-domain")
    add_p("list", "Domain List File", "File containing list of domains for subdomain discovery", "-dL", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.TARGET, short_flag="-list", conflicts=["domain"])

    # DISCOVERY & SOURCES
    add_p("all", "Use All Sources", "Use all available sources for passive enumeration (slower, broader)", "-all", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("recursive", "Recursive Discovery", "Use only sources that can handle subdomains recursively", "-recursive", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("sources", "Specific Sources", "Comma-separated list of specific sources to use (e.g. crtsh,github)", "-s", ParameterType.STRING_LIST, ParameterControl.REPEATABLE_INPUT, ParameterGroup.DISCOVERY, short_flag="-sources", serialization=ParameterSerialization.COMMA_SEPARATED)
    add_p("exclude_sources", "Exclude Sources", "Sources to exclude from enumeration", "-es", ParameterType.STRING_LIST, ParameterControl.REPEATABLE_INPUT, ParameterGroup.DISCOVERY, short_flag="-exclude-sources", serialization=ParameterSerialization.COMMA_SEPARATED)

    # PROBE & RESOLUTION
    add_p("active", "Active Verification", "Verify and display active subdomains only via DNS", "-nW", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, short_flag="-active", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("ip", "Include IP Address", "Include host IP in output (active mode only)", "-oI", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, short_flag="-ip", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH, dependencies=["active"])
    add_p("resolvers", "Resolvers", "Comma-separated list of custom resolvers to use", "-r", ParameterType.STRING_LIST, ParameterControl.REPEATABLE_INPUT, ParameterGroup.NETWORK, serialization=ParameterSerialization.COMMA_SEPARATED)
    add_p("resolver_list", "Resolver List File", "File containing list of custom DNS resolvers", "-rL", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.NETWORK, short_flag="-rlist", conflicts=["resolvers"])

    # FILTERING
    add_p("match", "Match Filter", "Subdomain substrings or patterns to match", "-m", ParameterType.STRING_LIST, ParameterControl.REPEATABLE_INPUT, ParameterGroup.FILTER, short_flag="-match", serialization=ParameterSerialization.COMMA_SEPARATED)
    add_p("filter", "Filter / Exclude", "Subdomain substrings or patterns to exclude", "-f", ParameterType.STRING_LIST, ParameterControl.REPEATABLE_INPUT, ParameterGroup.FILTER, short_flag="-filter", serialization=ParameterSerialization.COMMA_SEPARATED)
    add_p("exclude_ip", "Exclude IP Match", "Exclude IPs from the list of returned domains", "-ei", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, short_flag="-exclude-ip", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("max_results", "Max Results Per Source", "Limit the number of results per source (0 = unlimited)", "-mr", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.FILTER, short_flag="-max-results", default=0, min_val=0, max_val=1000000)

    # TIMING & PERFORMANCE
    add_p("rate_limit", "Rate Limit (req/sec)", "Maximum number of HTTP requests to send per second globally", "-rl", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, short_flag="-rate-limit", default=0, min_val=0, max_val=1000)
    add_p("threads", "Threads / Concurrency", "Number of concurrent goroutines for resolving (-active only)", "-t", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10, min_val=1, max_val=200, dependencies=["active"])
    add_p("timeout", "HTTP Timeout (sec)", "Seconds to wait before passive HTTP request timeout", "-timeout", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=30, min_val=1, max_val=300)
    add_p("max_time", "Max Enumeration Time (min)", "Minutes to wait for total enumeration results", "-max-time", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10, min_val=1, max_val=120)

    # NETWORK & PROXY
    add_p("proxy", "HTTP Proxy", "HTTP or SOCKS5 proxy to route requests through", "-proxy", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.NETWORK)

    # OUTPUT
    add_p("silent", "Silent Output", "Display only discovered subdomains without banner or noise", "-silent", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("json", "JSON Output", "Write output in newline-delimited JSONL format", "-oJ", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-json", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("collect_sources", "Collect Sources in Output", "Include source name attribution in JSON output", "-cs", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-collect-sources", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH, dependencies=["json"])
    add_p("output_file", "Output File", "Path to save output results to", "-o", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.OUTPUT, short_flag="-output")
    add_p("no_color", "Disable Color", "Disable ANSI color formatting in output", "-nc", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-no-color", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("stats", "Show Statistics", "Report source discovery statistics in summary", "-stats", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # CONFIGURATION & GENERAL
    add_p("provider_config", "Provider Config File", "Path to provider API keys configuration file", "-pc", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.AUTHENTICATION, short_flag="-provider-config")
    add_p("config_file", "Custom Config File", "Path to subfinder configuration YAML", "-config", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.GENERAL)
    add_p("disable_update_check", "Disable Update Check", "Disable automatic phone-home update check", "-duc", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, short_flag="-disable-update-check", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("verbose", "Verbose Output", "Display detailed debug information", "-v", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # UNSUPPORTED FLAGS (Documented explicitly)
    add_p("update", "Self Update", "Update subfinder binary automatically", "-up", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, is_supported=False, unsupported_reason="Self-updating binaries violate ReconX immutable release baseline and packaging integrity.")

    bool_c = sum(1 for p in params.values() if p.param_type == ParameterType.BOOLEAN)
    supp_c = sum(1 for p in params.values() if p.is_supported)
    unsupp_c = sum(1 for p in params.values() if not p.is_supported)

    groups = sorted(list({p.group.value for p in params.values()}))

    return ToolParameterSchema(
        tool_id="subfinder",
        tool_name="Subfinder",
        version="2.16.0",
        parameters=params,
        groups=groups,
        total_parameters=len(params),
        boolean_count=bool_c,
        non_boolean_count=len(params) - bool_c,
        supported_count=supp_c,
        unsupported_count=unsupp_c,
    )
