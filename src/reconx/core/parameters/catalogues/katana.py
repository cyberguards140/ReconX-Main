"""
Authoritative Parameter Catalogue for Katana (v1.7.0+).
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


def get_katana_schema() -> ToolParameterSchema:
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
            parameter_id=f"katana.{param_id}",
            tool_id="katana",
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
    add_p("url", "Target URL", "Root URL or target host to crawl", "-u", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.TARGET, short_flag="-list")

    # CRAWLING CONFIGURATION
    add_p("depth", "Crawl Depth", "Maximum link crawling depth", "-d", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.DISCOVERY, short_flag="-depth", default=3, min_val=1, max_val=10)
    add_p("js_crawl", "JavaScript Endpoint Crawling", "Parse and extract hidden endpoints from JavaScript files", "-jc", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, short_flag="-js-crawl", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("jsluice", "JSLuice Deep JS Parsing", "Enable deep jsluice AST parsing in JavaScript files (memory intensive)", "-jsl", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, short_flag="-jsluice", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("known_files", "Known Files Crawling", "Crawl standard files (robots.txt, sitemap.xml, all)", "-kf", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.DISCOVERY, short_flag="-known-files", default="all", allowed_values=["all", "robotstxt", "sitemapxml"])
    add_p("form_extraction", "Form Extraction", "Extract HTML form, input, textarea, and select elements", "-fx", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, short_flag="-form-extraction", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("tech_detect", "Technology Detection", "Identify web technologies during crawl", "-td", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, short_flag="-tech-detect", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("crawl_duration", "Max Crawl Duration", "Maximum crawl duration (e.g. 5m, 1h)", "-ct", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TIMING, short_flag="-crawl-duration", default="10m")
    add_p("strategy", "Crawl Strategy", "Graph visit strategy (depth-first or breadth-first)", "-s", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.DISCOVERY, short_flag="-strategy", default="depth-first", allowed_values=["depth-first", "breadth-first"])
    add_p("path_climb", "Path Climbing", "Automatically crawl parent directory paths", "-pc", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, short_flag="-path-climb", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("ignore_query_params", "Ignore Query Params", "Ignore crawling same path with differing query parameters", "-iqp", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, short_flag="-ignore-query-params", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("filter_similar", "Filter Similar URLs", "Filter out URLs with similar dynamic structural patterns", "-fsu", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, short_flag="-filter-similar", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("disable_redirects", "Disable Redirects", "Disable following HTTP redirect responses", "-dr", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, short_flag="-disable-redirects", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("max_domain_pages", "Max Pages Per Domain", "Maximum number of pages to crawl per domain (0 = unlimited)", "-mdp", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.FILTER, short_flag="-max-domain-pages", default=0, min_val=0, max_val=100000)

    # HEADLESS BROWSER CRAWLING
    add_p("headless", "Headless Browser Mode", "Execute JavaScript via headless Chrome browser", "-hl", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, short_flag="-headless", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("system_chrome", "Use System Chrome", "Use host-installed Chrome instead of Katana-managed browser", "-sc", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, short_flag="-system-chrome", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH, dependencies=["headless"])
    add_p("no_sandbox", "No Sandbox Flag", "Start headless Chrome with --no-sandbox flag", "-nos", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, short_flag="-no-sandbox", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH, dependencies=["headless"])
    add_p("xhr_extraction", "Extract XHR Requests", "Extract AJAX/XHR API request URLs during headless execution", "-xhr", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, short_flag="-xhr-extraction", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH, dependencies=["headless"])

    # TIMING & PERFORMANCE
    add_p("concurrency", "Concurrency / Fetchers", "Number of concurrent fetchers to use", "-c", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, short_flag="-concurrency", default=10, min_val=1, max_val=100)
    add_p("parallelism", "Parallelism", "Number of concurrent input items to process", "-p", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, short_flag="-parallelism", default=10, min_val=1, max_val=100)
    add_p("rate_limit", "Rate Limit (req/sec)", "Maximum requests to send per second", "-rl", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, short_flag="-rate-limit", default=150, min_val=1, max_val=1000)
    add_p("timeout", "Request Timeout (sec)", "Seconds to wait before request timeout", "-timeout", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10, min_val=1, max_val=60)
    add_p("retry", "Retry Count", "Number of times to retry a failed request", "-retry", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=1, min_val=0, max_val=5)

    # NETWORK & PROXY
    add_p("proxy", "HTTP Proxy", "HTTP or SOCKS5 proxy to route crawl traffic through", "-proxy", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.NETWORK)
    add_p("custom_headers", "Custom Headers", "HTTP headers in 'Header: Value' format", "-H", ParameterType.STRING_LIST, ParameterControl.REPEATABLE_INPUT, ParameterGroup.NETWORK, short_flag="-headers", serialization=ParameterSerialization.REPEATED_FLAG)

    # OUTPUT & FORMATTING
    add_p("json", "JSONL Output", "Output discovered URLs in JSONL format", "-j", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-jsonl", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("omit_raw", "Omit Raw Responses", "Omit raw HTTP response payloads from JSONL", "-or", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-omit-raw", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH, dependencies=["json"])
    add_p("omit_body", "Omit Response Body", "Omit response body from JSONL output", "-ob", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-omit-body", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH, dependencies=["json"])
    add_p("output_file", "Output File", "Path to save results to", "-o", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.OUTPUT, short_flag="-output")
    add_p("silent", "Silent Output", "Display output only without banner or logs", "-silent", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("no_color", "Disable Color", "Disable ANSI color formatting in output", "-nc", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-no-color", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("verbose", "Verbose Output", "Display verbose crawling logs", "-v", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-verbose", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("disable_update_check", "Disable Update Check", "Disable automatic phone-home check", "-duc", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, short_flag="-disable-update-check", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # UNSUPPORTED / PROHIBITED (Architectural Enforcement)
    add_p("update", "Self Update", "Update binary automatically", "-up", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, is_supported=False, unsupported_reason="Self-updating binaries violate ReconX immutable release baseline.")
    add_p("captcha_solver", "Third-Party CAPTCHA Solver", "Automated CAPTCHA bypass integration", "-csp", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.ADVANCED, is_supported=False, unsupported_reason="Solving or bypassing CAPTCHAs is strictly prohibited by security guidelines.")
    add_p("validate_secrets", "Validate Secrets Against External Providers", "Live external API key test calls", "-kb-validate-secrets", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, is_supported=False, unsupported_reason="Sending discovered tokens to third-party endpoints violates execution scope boundaries.")

    bool_c = sum(1 for p in params.values() if p.param_type == ParameterType.BOOLEAN)
    supp_c = sum(1 for p in params.values() if p.is_supported)
    unsupp_c = sum(1 for p in params.values() if not p.is_supported)
    groups = sorted(list({p.group.value for p in params.values()}))

    return ToolParameterSchema(
        tool_id="katana",
        tool_name="Katana",
        version="1.7.0",
        parameters=params,
        groups=groups,
        total_parameters=len(params),
        boolean_count=bool_c,
        non_boolean_count=len(params) - bool_c,
        supported_count=supp_c,
        unsupported_count=unsupp_c,
    )
