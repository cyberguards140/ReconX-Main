"""
Authoritative Parameter Catalogue for Nmap (v7.90+).
Discovered flags mapped to typed ParameterDefinitions with controls, serializations, and constraints.
Enforces ReconX pure reconnaissance boundary (no destructive exploit scripts).
"""

from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)


def get_nmap_schema() -> ToolParameterSchema:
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
            parameter_id=f"nmap.{param_id}",
            tool_id="nmap",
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
    add_p("target", "Target Host / Network", "Hostname, IP address, or CIDR network range to scan", "", ParameterType.POSITIONAL, ParameterControl.TEXT, ParameterGroup.TARGET, serialization=ParameterSerialization.POSITIONAL)
    add_p("input_file", "Target List File", "Input target specifications from file", "-iL", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.TARGET, conflicts=["target"])
    add_p("exclude", "Exclude Targets", "Comma-separated hosts/networks to exclude from scan", "--exclude", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET)

    # HOST DISCOVERY
    add_p("skip_ping", "Treat Hosts Online (-Pn)", "Treat all hosts as online -- skip ping discovery probes", "-Pn", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("ping_scan", "Ping Scan Only (-sn)", "Disable port scanning; host discovery only", "-sn", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH, conflicts=["skip_ping"])
    add_p("list_scan", "List Scan (-sL)", "Simply list targets to scan without sending packets", "-sL", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("no_dns", "Never Resolve DNS (-n)", "Disable reverse DNS resolution for speed", "-n", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("always_dns", "Always Resolve DNS (-R)", "Always resolve reverse DNS for all targets", "-R", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH, conflicts=["no_dns"])
    add_p("traceroute", "Trace Hop Path (--traceroute)", "Trace network hop path to each active host", "--traceroute", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # SCAN TECHNIQUES (default TCP Connect -sT works without root/CAP_NET_RAW)
    add_p("scan_type", "Scan Technique", "TCP/UDP scan technique (Connect, SYN, UDP, FIN, Null, Xmas)", "", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.PROBE, default="-sT", allowed_values=["-sT", "-sS", "-sU", "-sA", "-sW", "-sM", "-sN", "-sF", "-sX"])

    # PORT SPECIFICATION
    add_p("ports", "Port Specification (-p)", "Specify port ranges (e.g. '1-1000', '80,443', 'U:53,T:21-25')", "-p", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.PROBE, conflicts=["top_ports"])
    add_p("top_ports", "Top Ports (--top-ports)", "Scan N most common ports according to Nmap database", "--top-ports", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.PROBE, default=100, min_val=1, max_val=65535, conflicts=["ports"])
    add_p("fast_mode", "Fast Port Scan (-F)", "Scan fewer ports than default (top 100 ports)", "-F", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH, conflicts=["ports", "top_ports"])
    add_p("consecutive_ports", "Consecutive Order (-r)", "Scan ports sequentially rather than randomized", "-r", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # SERVICE / VERSION DETECTION
    add_p("version_detection", "Service Version Detection (-sV)", "Probe open ports to determine service and version info", "-sV", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("version_intensity", "Version Intensity (0-9)", "Intensity level for service version probes", "--version-intensity", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.PROBE, default=7, min_val=0, max_val=9, dependencies=["version_detection"])
    add_p("version_light", "Version Light", "Limit to most likely probes (intensity 2)", "--version-light", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH, dependencies=["version_detection"])
    add_p("version_all", "Version All (Try all probes)", "Try every single probe (intensity 9)", "--version-all", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH, dependencies=["version_detection"])

    # OS DETECTION
    add_p("os_detection", "OS Fingerprinting (-O)", "Enable TCP/IP stack OS fingerprinting", "-O", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("osscan_limit", "OS Scan Limit", "Limit OS detection to promising targets", "--osscan-limit", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH, dependencies=["os_detection"])
    add_p("osscan_guess", "Aggressive OS Guess", "Guess OS more aggressively when exact match fails", "--osscan-guess", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH, dependencies=["os_detection"])

    # SCRIPT SCAN (NSE) — strictly limited to safe pure-recon categories
    add_p("script_scan", "Default Script Scan (-sC)", "Run default safe reconnaissance NSE scripts", "-sC", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("script", "Custom Script Selection", "Allowed pure-recon script categories only: default, discovery, safe, version", "--script", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.PROBE, default="discovery,safe")

    # TIMING & PERFORMANCE
    add_p("timing", "Timing Template (-T0 to -T5)", "Set timing template (T0=paranoid, T1=sneaky, T2=polite, T3=normal, T4=aggressive, T5=insane)", "", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.TIMING, default="-T4", allowed_values=["-T0", "-T1", "-T2", "-T3", "-T4", "-T5"])
    add_p("min_rate", "Minimum Packet Rate", "Send packets no slower than N packets per second", "--min-rate", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, min_val=1, max_val=100000)
    add_p("max_rate", "Maximum Packet Rate", "Send packets no faster than N packets per second", "--max-rate", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, min_val=1, max_val=100000)
    add_p("max_retries", "Max Probe Retries", "Caps number of port scan probe retransmissions", "--max-retries", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=2, min_val=0, max_val=10)
    add_p("host_timeout", "Host Timeout", "Give up on target host after specified duration (e.g. 15m, 1h)", "--host-timeout", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TIMING)

    # OUTPUT & VERBOSITY
    add_p("output_xml", "XML Output File (-oX)", "Save scan results in XML format to designated file", "-oX", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.OUTPUT)
    add_p("output_normal", "Normal Output File (-oN)", "Save scan results in human-readable normal format", "-oN", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.OUTPUT)
    add_p("verbose", "Increase Verbosity (-v)", "Increase console output verbosity level", "-v", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("reason", "Display Port State Reason", "Display explanation why a port is marked open/closed", "--reason", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("open_only", "Only Show Open Ports (--open)", "Show only open (or possibly open) ports", "--open", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # MISCELLANEOUS
    add_p("ipv6", "Enable IPv6 Scanning (-6)", "Enable IPv6 address scanning", "-6", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_p("unprivileged", "Assume Unprivileged", "Force unprivileged mode (non-raw sockets)", "--unprivileged", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    # UNSUPPORTED / PROHIBITED (Architectural Enforcement)
    add_p("exploit_scripts", "Vulnerability Exploitation Scripts", "Execution of destructive vulnerability exploit payloads", "--script=exploit", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.PROBE, is_supported=False, unsupported_reason="Exploitation scripts violate ReconX pure reconnaissance architecture and non-destructive doctrine.")

    bool_c = sum(1 for p in params.values() if p.param_type == ParameterType.BOOLEAN)
    supp_c = sum(1 for p in params.values() if p.is_supported)
    unsupp_c = sum(1 for p in params.values() if not p.is_supported)
    groups = sorted(list({p.group.value for p in params.values()}))

    return ToolParameterSchema(
        tool_id="nmap",
        tool_name="Nmap",
        version="7.94",
        parameters=params,
        groups=groups,
        total_parameters=len(params),
        boolean_count=bool_c,
        non_boolean_count=len(params) - bool_c,
        supported_count=supp_c,
        unsupported_count=unsupp_c,
    )
