"""
Authoritative Parameter Catalogue for ProjectDiscovery Naabu (v2.3+).
Mapped to typed ParameterDefinitions with controls, serialization, and constraints.
Enforces ReconX pure reconnaissance boundary (non-destructive port discovery).
"""

from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)


def get_naabu_schema() -> ToolParameterSchema:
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
            parameter_id=f"naabu.{param_id}",
            tool_id="naabu",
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
    add_p("host", "Target Host", "Single host or IP address to scan ports for", "-host", ParameterType.POSITIONAL, ParameterControl.TEXT, ParameterGroup.TARGET, serialization=ParameterSerialization.POSITIONAL)
    add_p("list", "Target List File", "List of target hosts/domains to scan", "-list", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.TARGET, short_flag="-l", conflicts=["host"])
    add_p("exclude_hosts", "Exclude Hosts", "Comma-separated list of hosts to exclude from scan", "-exclude-hosts", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, short_flag="-eh")

    # PORT SPECIFICATION
    add_p("ports", "Port Specification (-p)", "Ports to scan (e.g. '80,443', '1-1000')", "-port", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.PROBE, short_flag="-p", conflicts=["top_ports"])
    add_p("top_ports", "Top Ports (-tp)", "Scan top most common ports (100, 1000, full)", "-top-ports", ParameterType.STRING, ParameterControl.DROPDOWN, ParameterGroup.PROBE, short_flag="-tp", default="100", allowed_values=["100", "1000", "full"], conflicts=["ports"])
    add_p("exclude_ports", "Exclude Ports (-ep)", "Ports to exclude from the scan", "-exclude-ports", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.PROBE, short_flag="-ep")
    add_p("ports_file", "Ports List File", "File containing list of ports to scan", "-ports-file", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.PROBE, conflicts=["ports", "top_ports"])

    # SCAN TECHNIQUES & MODES
    add_p("scan_type", "Scan Type (-s)", "Port scan technique: SYN (s) or Connect (c)", "-scan-type", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.PROBE, short_flag="-s", default="s", allowed_values=["s", "c"])
    add_p("source_ip", "Source IP Address", "Source IP address for outgoing probe packets", "-source-ip", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.NETWORK)
    add_p("source_port", "Source Port", "Source port for outgoing probe packets", "-source-port", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.NETWORK)
    add_p("interface", "Network Interface (-i)", "Network interface to use for scan", "-interface", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.NETWORK, short_flag="-i")

    # HOST DISCOVERY & VERIFICATION
    add_p("host_discovery", "Host Discovery Only (-sn)", "Perform host discovery only without port scan", "-host-discovery", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, short_flag="-sn", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("ping", "Ping Host Discovery", "Ping target hosts before scanning", "-ping", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("verify", "Verify Open Ports", "Validate open ports with secondary TCP connect probe", "-verify", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("passive", "Passive Port Scan", "Display passive port discovery information", "-passive", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # TIMING & RATE LIMITS
    add_p("rate", "Packet Rate (-rate)", "Packets to send per second", "-rate", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, short_flag="-c", default=1000, min_val=1, max_val=100000)
    add_p("threads", "Worker Threads", "Number of concurrent worker threads", "-threads", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=25, min_val=1, max_val=200)
    add_p("timeout", "Probe Timeout (ms)", "Timeout in milliseconds for each port probe", "-timeout", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=1000, min_val=100, max_val=30000)
    add_p("retries", "Probe Retries", "Number of retries for port scan probe", "-retries", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=1, min_val=0, max_val=10)
    add_p("warm_up_time", "Warm Up Time", "Time to wait in seconds before scanning", "-warm-up-time", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=2, min_val=0, max_val=60)
    add_p("delay", "Probe Delay", "Duration delay between probe packets (e.g. 50ms, 1s)", "-delay", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TIMING)

    # NETWORK & RESOLVER
    add_p("resolvers", "Resolvers File (-r)", "Custom DNS resolvers list file", "-resolvers", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.NETWORK, short_flag="-r")
    add_p("proxy", "SOCKS5 Proxy", "SOCKS5 proxy server for port scanning", "-proxy", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.NETWORK)
    add_p("ipv4", "IPv4 Only", "Scan only IPv4 addresses", "-ipv4", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("ipv6", "IPv6 Only", "Scan only IPv6 addresses", "-ipv6", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH, conflicts=["ipv4"])

    # OUTPUT & TELEMETRY
    add_p("json", "JSON Output (-json)", "Emit newline-delimited JSON stream", "-json", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-j", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("output", "Output File (-o)", "Save results to designated output file", "-output", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.OUTPUT, short_flag="-o")
    add_p("silent", "Silent Mode", "Display only discovered open ports in output", "-silent", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("verbose", "Verbose Output (-v)", "Display verbose operational output", "-verbose", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-v", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("no_color", "Disable Colored Output", "Disable ANSI colored terminal output", "-no-color", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-nc", default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # ARCHITECTURAL RESTRICTIONS
    add_p("exploit", "Exploitation Payloads", "Exploitation payloads are prohibited under ReconX pure reconnaissance charter", "--exploit", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, is_supported=False, unsupported_reason="Exploitation payloads violate ReconX pure reconnaissance charter.")

    bool_c = sum(1 for p in params.values() if p.param_type == ParameterType.BOOLEAN)
    supp_c = sum(1 for p in params.values() if p.is_supported)
    unsupp_c = sum(1 for p in params.values() if not p.is_supported)
    groups = sorted(list({p.group.value for p in params.values()}))

    return ToolParameterSchema(
        tool_id="naabu",
        tool_name="Naabu",
        version="2.3.1",
        parameters=params,
        groups=groups,
        total_parameters=len(params),
        boolean_count=bool_c,
        non_boolean_count=len(params) - bool_c,
        supported_count=supp_c,
        unsupported_count=unsupp_c,
    )
