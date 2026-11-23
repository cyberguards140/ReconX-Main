"""
Authoritative Parameter Catalogue for dnsx (v1.3.1+).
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


def get_dnsx_schema() -> ToolParameterSchema:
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
            parameter_id=f"dnsx.{param_id}",
            tool_id="dnsx",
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

    # INPUT / TARGET
    add_p("domain", "Domain Target", "Domain to bruteforce or resolve", "-d", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, short_flag="-domain")
    add_p("list", "Input List File", "List of subdomains/hosts to resolve from file", "-l", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.TARGET, short_flag="-list", conflicts=["domain"])
    add_p("wordlist", "Bruteforce Wordlist", "List of words to bruteforce", "-w", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.TARGET, short_flag="-wordlist")

    # QUERY RECORD TYPES (All boolean switches)
    add_p("recon", "Query All Records (-recon)", "Query all DNS records (a, aaaa, cname, ns, txt, srv, ptr, mx, soa, axfr, caa)", "-recon", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, short_flag="-all", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("query_a", "Query A Record", "Query IPv4 A record", "-a", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("query_aaaa", "Query AAAA Record", "Query IPv6 AAAA record", "-aaaa", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("query_cname", "Query CNAME Record", "Query Canonical Name (CNAME) record", "-cname", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("query_ns", "Query NS Record", "Query Name Server (NS) records", "-ns", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("query_txt", "Query TXT Record", "Query TXT records (SPF, DKIM, verification)", "-txt", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("query_srv", "Query SRV Record", "Query Service (SRV) records", "-srv", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("query_ptr", "Query PTR Record", "Query Pointer (PTR) reverse DNS record", "-ptr", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("query_mx", "Query MX Record", "Query Mail Exchange (MX) records", "-mx", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("query_soa", "Query SOA Record", "Query Start of Authority (SOA) record", "-soa", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("query_any", "Query ANY Record", "Query ANY record (where supported by nameserver)", "-any", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("query_axfr", "Query AXFR (Zone Transfer)", "Attempt DNS Zone Transfer (AXFR)", "-axfr", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("query_caa", "Query CAA Record", "Query Certification Authority Authorization (CAA) record", "-caa", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # PROBES & ENRICHMENT
    add_p("cdn", "Identify CDN", "Display CDN provider name if hosted behind CDN", "-cdn", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("asn", "Display ASN Info", "Display host Autonomous System Number (ASN) details", "-asn", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # FILTERING & WILDCARDS
    add_p("response", "Display Response", "Display complete DNS response in output", "-re", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, short_flag="-resp", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("response_only", "Display Response Only", "Display only resolved IP / response value", "-ro", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, short_flag="-resp-only", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("rcode", "Filter RCODE", "Filter results by DNS status code (e.g. noerror, servfail, nxdomain)", "-rc", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, short_flag="-rcode")
    add_p("auto_wildcard", "Auto Wildcard Filter", "Automatically detect and filter wildcard DNS records", "-auto-wildcard", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("wildcard_threshold", "Wildcard Threshold", "Threshold of identical answers before domain is treated as wildcard", "-wt", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.FILTER, short_flag="-wildcard-threshold", default=5, min_val=1, max_val=20)
    add_p("wildcard_domain", "Manual Wildcard Domain", "Explicit domain name for manual wildcard comparison", "-wd", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, short_flag="-wildcard-domain", conflicts=["auto_wildcard"])

    # TIMING & PERFORMANCE
    add_p("threads", "Threads / Concurrency", "Number of concurrent worker threads", "-t", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, short_flag="-threads", default=100, min_val=1, max_val=500)
    add_p("rate_limit", "Rate Limit (req/sec)", "Number of DNS requests per second (-1 = unlimited)", "-rl", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, short_flag="-rate-limit", default=-1, min_val=-1, max_val=5000)
    add_p("retry", "Retry Attempts", "Number of DNS retry attempts upon failure", "-retry", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=2, min_val=1, max_val=5)
    add_p("timeout", "Query Timeout (sec)", "Seconds to wait for a DNS response", "-timeout", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=3, min_val=1, max_val=30)

    # NETWORK & RESOLVERS
    add_p("resolver", "Custom Resolvers", "List of resolvers to use (IP or file path)", "-r", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.NETWORK, short_flag="-resolver")
    add_p("hostsfile", "Use System Hostsfile", "Respect local /etc/hosts entries", "-hf", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, short_flag="-hostsfile", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("proxy", "Proxy", "SOCKS5 or HTTP proxy URL", "-proxy", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.NETWORK)

    # OUTPUT
    add_p("json", "JSON Output", "Output results in JSONL format", "-j", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-json", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("omit_raw", "Omit Raw DNS", "Omit bulky raw DNS response bytes from JSONL", "-omit-raw", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-or", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH, dependencies=["json"])
    add_p("silent", "Silent Output", "Display only results without startup banner", "-silent", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("no_color", "Disable Color", "Disable ANSI color formatting", "-nc", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-no-color", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("output_file", "Output File", "Path to save output results to", "-o", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.OUTPUT, short_flag="-output")
    add_p("stats", "Show Statistics", "Display live scan statistics", "-stats", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("verbose", "Verbose Output", "Display verbose debug logging", "-v", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-verbose", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # GENERAL & UNSUPPORTED
    add_p("disable_update_check", "Disable Update Check", "Disable automatic phone-home update check", "-duc", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, short_flag="-disable-update-check", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("update", "Self Update", "Update dnsx binary automatically", "-up", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, is_supported=False, unsupported_reason="Self-updating binaries violate ReconX immutable release baseline.")

    bool_c = sum(1 for p in params.values() if p.param_type == ParameterType.BOOLEAN)
    supp_c = sum(1 for p in params.values() if p.is_supported)
    unsupp_c = sum(1 for p in params.values() if not p.is_supported)
    groups = sorted(list({p.group.value for p in params.values()}))

    return ToolParameterSchema(
        tool_id="dnsx",
        tool_name="dnsx",
        version="1.3.1",
        parameters=params,
        groups=groups,
        total_parameters=len(params),
        boolean_count=bool_c,
        non_boolean_count=len(params) - bool_c,
        supported_count=supp_c,
        unsupported_count=unsupp_c,
    )
