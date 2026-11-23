"""
Authoritative Parameter Catalogue for Gobuster (v3.6+).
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


def get_gobuster_schema() -> ToolParameterSchema:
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
        is_secret: bool = False,
    ):
        params[param_id] = ParameterDefinition(
            parameter_id=f"gobuster.{param_id}",
            tool_id="gobuster",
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
            is_secret=is_secret,
        )

    # SUBCOMMAND / MODE
    add_p("mode", "Gobuster Mode", "Enumeration mode (dir, dns, fuzz, vhost, s3)", "dir", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.GENERAL, default="dir", allowed_values=["dir", "dns", "fuzz", "vhost", "s3"], serialization=ParameterSerialization.POSITIONAL)

    # TARGET & WORDLIST
    add_p("url", "Target URL", "Target URL for directory discovery", "--url", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.TARGET, short_flag="-u")
    add_p("wordlist", "Wordlist File", "Path to dictionary wordlist for brute-forcing", "--wordlist", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.TARGET, short_flag="-w")

    # PROBE & DISCOVERY OPTIONS
    add_p("extensions", "File Extensions", "File extensions to search for (e.g. 'php,html,js,txt')", "--extensions", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.DISCOVERY, short_flag="-x")
    add_p("status_codes", "Positive Status Codes", "Positive HTTP status codes (e.g. '200,204,301,302,307,401,403')", "--status-codes", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, short_flag="-s", default="200,204,301,302,307,401,403")
    add_p("status_codes_blacklist", "Negative Status Codes", "Status codes to ignore / blacklist", "--status-codes-blacklist", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, short_flag="-b", default="404")
    add_p("follow_redirect", "Follow Redirects", "Follow HTTP 3xx redirects", "--follow-redirect", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, short_flag="-r", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("add_slash", "Append Slash", "Append trailing slash (/) to each request", "--add-slash", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, short_flag="-f", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("discover_backup", "Discover Backups", "Search for backup files by appending common backup extensions (.bak, .old)", "--discover-backup", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, short_flag="-d", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("expanded", "Expanded URL Mode", "Print full URLs instead of relative paths", "--expanded", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-e", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("no_tls_validation", "Skip TLS Verification", "Skip TLS certificate validation (for self-signed certs)", "--no-tls-validation", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, short_flag="-k", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("random_agent", "Random User-Agent", "Use random browser User-Agent header", "--random-agent", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("http_method", "HTTP Method", "HTTP request method to use (GET, POST, HEAD)", "--method", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.NETWORK, short_flag="-m", default="GET", allowed_values=["GET", "POST", "HEAD"])
    add_p("cookies", "HTTP Cookies", "Session cookies to send with requests", "--cookies", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.AUTHENTICATION, short_flag="-c")
    add_p("username", "Basic Auth Username", "Username for HTTP Basic Authentication", "--username", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.AUTHENTICATION, short_flag="-U")
    add_p("password", "Basic Auth Password", "Password for HTTP Basic Authentication", "--password", ParameterType.SECRET, ParameterControl.MASKED_INPUT, ParameterGroup.AUTHENTICATION, short_flag="-P", is_secret=True, dependencies=["username"])

    # TIMING & PERFORMANCE
    add_p("threads", "Threads / Concurrency", "Number of concurrent threads", "--threads", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, short_flag="-t", default=25, min_val=1, max_val=200)
    add_p("delay", "Request Delay", "Time each thread waits between requests (e.g. 100ms, 1s)", "--delay", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TIMING)
    add_p("timeout", "Request Timeout", "HTTP request timeout duration (e.g. 10s)", "--timeout", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TIMING, default="10s")
    add_p("retry", "Retry On Timeout", "Retry requests when request times out", "--retry", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("retry_attempts", "Retry Attempts", "Number of times to retry a timed out request", "--retry-attempts", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=3, min_val=1, max_val=10, dependencies=["retry"])

    # NETWORK & PROXY
    add_p("proxy", "HTTP Proxy", "Proxy to route requests through (e.g. http://127.0.0.1:8080)", "--proxy", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.NETWORK)

    # OUTPUT & CONSOLE
    add_p("output_file", "Output File", "Output file to save results to", "--output", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.OUTPUT, short_flag="-o")
    add_p("quiet", "Quiet Mode", "Suppress startup banner and non-result output", "--quiet", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-q", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("no_progress", "Disable Progress Bar", "Do not display interactive console progress bar", "--no-progress", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-z", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("no_color", "Disable Color", "Disable ANSI escape color output", "--no-color", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("verbose", "Verbose Output", "Display verbose error output", "--verbose", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-v", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    bool_c = sum(1 for p in params.values() if p.param_type == ParameterType.BOOLEAN)
    supp_c = sum(1 for p in params.values() if p.is_supported)
    unsupp_c = sum(1 for p in params.values() if not p.is_supported)
    groups = sorted(list({p.group.value for p in params.values()}))

    return ToolParameterSchema(
        tool_id="gobuster",
        tool_name="Gobuster",
        version="3.6",
        parameters=params,
        groups=groups,
        total_parameters=len(params),
        boolean_count=bool_c,
        non_boolean_count=len(params) - bool_c,
        supported_count=supp_c,
        unsupported_count=unsupp_c,
    )
