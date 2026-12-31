"""
Authoritative Parameter Catalogue for GetAllUrls (gau) (v2.2.4+).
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


def get_gau_schema() -> ToolParameterSchema:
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
            parameter_id=f"gau.{param_id}",
            tool_id="gau",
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

    # TARGET SPECIFICATION
    add_p("target", "Target Domain", "Domain to fetch cached archive URLs for", "", ParameterType.POSITIONAL, ParameterControl.TEXT, ParameterGroup.TARGET, serialization=ParameterSerialization.POSITIONAL)
    add_p("subs", "Include Subdomains", "Include subdomains of target domain in results (--subs)", "--subs", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # ARCHIVE PROVIDERS
    add_p("providers", "Archive Providers", "List of providers to use (wayback, commoncrawl, otx, urlscan)", "--providers", ParameterType.STRING_LIST, ParameterControl.REPEATABLE_INPUT, ParameterGroup.DISCOVERY, default=["wayback", "commoncrawl", "otx", "urlscan"], serialization=ParameterSerialization.COMMA_SEPARATED)
    add_p("blacklist", "Blacklisted Extensions", "List of extensions to skip (e.g. ttf,woff,svg,png,jpg)", "--blacklist", ParameterType.STRING_LIST, ParameterControl.REPEATABLE_INPUT, ParameterGroup.FILTER, default=["ttf", "woff", "svg", "png", "jpg"], serialization=ParameterSerialization.COMMA_SEPARATED)

    # FILTERING
    add_p("filter_params", "Filter Duplicate Parameters", "Remove different query parameters of the same endpoint (--fp)", "--fp", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("match_codes", "Match Status Codes", "List of HTTP status codes to match (e.g. 200,301)", "--mc", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER)
    add_p("filter_codes", "Filter Status Codes", "List of HTTP status codes to filter (e.g. 404,500)", "--fc", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER)
    add_p("from_date", "From Date (YYYYMM)", "Fetch archive URLs from specific date (e.g. 202301)", "--from", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TIMING)
    add_p("to_date", "To Date (YYYYMM)", "Fetch archive URLs up to specific date (e.g. 202611)", "--to", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TIMING)

    # TIMING & PERFORMANCE
    add_p("threads", "Threads / Workers", "Number of concurrent workers to spawn", "--threads", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=5, min_val=1, max_val=50)
    add_p("timeout", "HTTP Client Timeout", "Timeout in seconds for HTTP requests", "--timeout", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=45, min_val=5, max_val=180)
    add_p("retries", "Client Retries", "Number of retries upon network failure", "--retries", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=2, min_val=0, max_val=10)

    # NETWORK & PROXY
    add_p("proxy", "HTTP Proxy", "Proxy to route requests through", "--proxy", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.NETWORK)

    # OUTPUT
    add_p("json", "JSON Output", "Output URLs in JSON format", "--json", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("output_file", "Output File", "Filename to write results to", "-o", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.OUTPUT, short_flag="--o")
    add_p("verbose", "Verbose Output", "Display verbose debug output", "--verbose", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    bool_c = sum(1 for p in params.values() if p.param_type == ParameterType.BOOLEAN)
    supp_c = sum(1 for p in params.values() if p.is_supported)
    unsupp_c = sum(1 for p in params.values() if not p.is_supported)
    groups = sorted(list({p.group.value for p in params.values()}))

    return ToolParameterSchema(
        tool_id="gau",
        tool_name="GetAllUrls (gau)",
        version="2.2.4",
        parameters=params,
        groups=groups,
        total_parameters=len(params),
        boolean_count=bool_c,
        non_boolean_count=len(params) - bool_c,
        supported_count=supp_c,
        unsupported_count=unsupp_c,
    )
