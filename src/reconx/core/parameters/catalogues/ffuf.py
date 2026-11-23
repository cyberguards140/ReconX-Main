"""
Authoritative Parameter Catalogue for FFUF (v2.1.0+).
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


def get_ffuf_schema() -> ToolParameterSchema:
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
            parameter_id=f"ffuf.{param_id}",
            tool_id="ffuf",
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

    # TARGET & WORDLIST
    add_p("url", "Target URL with FUZZ", "Target URL containing FUZZ keyword (e.g. https://example.com/FUZZ)", "-u", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.TARGET)
    add_p("wordlist", "Wordlist File", "Path to dictionary wordlist file for fuzzing", "-w", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.TARGET)

    # HTTP OPTIONS
    add_p("method", "HTTP Method", "HTTP method to use (GET, POST, PUT, DELETE, HEAD)", "-X", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.NETWORK, default="GET", allowed_values=["GET", "POST", "PUT", "DELETE", "HEAD", "OPTIONS"])
    add_p("headers", "Custom HTTP Headers", "Custom header 'Header: Value' format", "-H", ParameterType.STRING_LIST, ParameterControl.REPEATABLE_INPUT, ParameterGroup.NETWORK, serialization=ParameterSerialization.REPEATED_FLAG)
    add_p("cookies", "Cookie Data", "Cookie string ('NAME1=VALUE1; NAME2=VALUE2')", "-b", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.AUTHENTICATION)
    add_p("follow_redirects", "Follow Redirects", "Follow HTTP redirects", "-r", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("recursion", "Recursive Fuzzing", "Scan recursively (URL must end in /FUZZ)", "-recursion", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("recursion_depth", "Max Recursion Depth", "Maximum recursion depth limit", "-recursion-depth", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.DISCOVERY, default=2, min_val=0, max_val=10, dependencies=["recursion"])
    add_p("extensions", "Extensions List", "Comma-separated extensions to append to FUZZ keyword", "-e", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.DISCOVERY)

    # MATCHERS & FILTERS
    add_p("match_codes", "Match Status Codes", "Match HTTP status codes or ranges (e.g. 200,301,302,403)", "-mc", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, default="200,301,302,307,401,403")
    add_p("filter_codes", "Filter Status Codes", "Filter HTTP status codes from response (e.g. 404,500)", "-fc", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, default="404")
    add_p("filter_size", "Filter Response Size", "Filter HTTP response size or ranges (e.g. 42,0-100)", "-fs", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER)
    add_p("filter_words", "Filter Word Count", "Filter response word counts or ranges", "-fw", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER)
    add_p("filter_lines", "Filter Line Count", "Filter response line counts or ranges", "-fl", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER)
    add_p("auto_calibration", "Auto Calibrate Filtering", "Automatically calibrate filtering options (-ac)", "-ac", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # TIMING & PERFORMANCE
    add_p("threads", "Threads / Concurrency", "Number of concurrent threads", "-t", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=40, min_val=1, max_val=200)
    add_p("delay", "Request Delay (sec)", "Seconds of delay between requests (e.g. 0.1)", "-p", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TIMING)
    add_p("rate", "Rate Limit (req/sec)", "Max requests per second (0 = unlimited)", "-rate", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=0, min_val=0, max_val=2000)
    add_p("timeout", "Request Timeout (sec)", "HTTP request timeout in seconds", "-timeout", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10, min_val=1, max_val=60)
    add_p("stop_on_errors", "Stop On Error Spikes (-sf)", "Stop when > 95% of responses return 403 Forbidden", "-sf", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # NETWORK & PROXY
    add_p("proxy", "HTTP Proxy", "Proxy URL (SOCKS5 or HTTP)", "-x", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.NETWORK)

    # OUTPUT
    add_p("json", "JSON Output", "Output results in JSON format", "-json", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("output_file", "Output File", "Path to save results to", "-o", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.OUTPUT)
    add_p("silent", "Silent Output", "Do not print banner or non-match details", "-s", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("verbose", "Verbose Output", "Display full URL and redirect locations", "-v", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # UNSUPPORTED / PROHIBITED
    add_p("input_cmd", "Shell Input Command", "Execute arbitrary local shell command producing wordlist", "-input-cmd", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, is_supported=False, unsupported_reason="Executing dynamic host shell commands violates ReconX command injection prevention boundaries.")

    bool_c = sum(1 for p in params.values() if p.param_type == ParameterType.BOOLEAN)
    supp_c = sum(1 for p in params.values() if p.is_supported)
    unsupp_c = sum(1 for p in params.values() if not p.is_supported)
    groups = sorted(list({p.group.value for p in params.values()}))

    return ToolParameterSchema(
        tool_id="ffuf",
        tool_name="FFUF Fuzzer",
        version="2.1.0",
        parameters=params,
        groups=groups,
        total_parameters=len(params),
        boolean_count=bool_c,
        non_boolean_count=len(params) - bool_c,
        supported_count=supp_c,
        unsupported_count=unsupp_c,
    )
