"""
Authoritative Parameter Catalogues for Preview & Retired Tools.
Provides strict schema representations for amass, assetfinder, findomain, chaos,
masscan, naabu, theharvester, shodan, sslscan, waybackurls, and retired tools.
"""

from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)


def create_retired_schema(tool_id: str, name: str, reason: str) -> ToolParameterSchema:
    return ToolParameterSchema(
        tool_id=tool_id,
        tool_name=name,
        version="retired",
        parameters={
            "prohibited": ParameterDefinition(
                parameter_id=f"{tool_id}.prohibited",
                tool_id=tool_id,
                name="Retired Tool",
                description=reason,
                param_type=ParameterType.BOOLEAN,
                control=ParameterControl.TOGGLE,
                group=ParameterGroup.GENERAL,
                default=False,
                is_supported=False,
                unsupported_reason=reason,
            )
        },
        groups=["general"],
        total_parameters=0,
        boolean_count=0,
        non_boolean_count=0,
        supported_count=0,
        unsupported_count=1,
        is_retired=True,
    )


def get_generic_preview_schema(tool_id: str, name: str, default_flags: list[tuple[str, str, ParameterType, ParameterControl, any]]) -> ToolParameterSchema:
    params: dict[str, ParameterDefinition] = {}
    for p_id, p_name, p_type, p_ctrl, p_def in default_flags:
        is_bool = (p_type == ParameterType.BOOLEAN)
        params[p_id] = ParameterDefinition(
            parameter_id=f"{tool_id}.{p_id}",
            tool_id=tool_id,
            name=p_name,
            description=f"{p_name} parameter for {name}",
            long_flag=f"--{p_id.replace('_', '-')}",
            param_type=p_type,
            control=p_ctrl,
            group=ParameterGroup.GENERAL,
            default=p_def,
            serialization=ParameterSerialization.BOOLEAN_SWITCH if is_bool else ParameterSerialization.FLAG_VALUE_SPACE,
            is_supported=True,
        )

    bool_c = sum(1 for p in params.values() if p.param_type == ParameterType.BOOLEAN)
    return ToolParameterSchema(
        tool_id=tool_id,
        tool_name=name,
        version="preview",
        parameters=params,
        groups=["general"],
        total_parameters=len(params),
        boolean_count=bool_c,
        non_boolean_count=len(params) - bool_c,
        supported_count=len(params),
        unsupported_count=0,
    )


def get_other_tool_schemas() -> dict[str, ToolParameterSchema]:
    schemas: dict[str, ToolParameterSchema] = {}

    # Retired Tools (Zero active parameters, explicit documented reason)
    schemas["nuclei"] = create_retired_schema("nuclei", "Nuclei (Retired)", "Vulnerability scanners are prohibited under ReconX pure reconnaissance architecture.")
    schemas["nikto"] = create_retired_schema("nikto", "Nikto (Retired)", "Web application vulnerability scanning is prohibited.")
    schemas["searchsploit"] = create_retired_schema("searchsploit", "Searchsploit (Retired)", "Exploit database search and payload inspection is prohibited.")
    schemas["vulners"] = create_retired_schema("vulners", "Vulners (Retired)", "Vulnerability intelligence probing is prohibited.")
    schemas["wpscan"] = create_retired_schema("wpscan", "WPScan (Retired)", "CMS vulnerability scanning is prohibited.")

    # Preview Tools
    schemas["amass"] = get_generic_preview_schema("amass", "OWASP Amass", [
        ("passive", "Passive Enumeration", ParameterType.BOOLEAN, ParameterControl.TOGGLE, True),
        ("active", "Active Enumeration", ParameterType.BOOLEAN, ParameterControl.TOGGLE, False),
        ("brute", "Brute Force Subdomains", ParameterType.BOOLEAN, ParameterControl.TOGGLE, False),
        ("timeout", "Timeout (min)", ParameterType.INTEGER, ParameterControl.NUMBER, 15),
    ])

    schemas["assetfinder"] = get_generic_preview_schema("assetfinder", "Assetfinder", [
        ("subs_only", "Subdomains Only", ParameterType.BOOLEAN, ParameterControl.TOGGLE, True),
    ])

    schemas["findomain"] = get_generic_preview_schema("findomain", "Findomain", [
        ("resolved", "Show Resolved Only", ParameterType.BOOLEAN, ParameterControl.TOGGLE, True),
        ("verbose", "Verbose Output", ParameterType.BOOLEAN, ParameterControl.TOGGLE, False),
    ])

    schemas["chaos"] = get_generic_preview_schema("chaos", "Chaos Client", [
        ("count", "Display Count Only", ParameterType.BOOLEAN, ParameterControl.TOGGLE, False),
        ("silent", "Silent Output", ParameterType.BOOLEAN, ParameterControl.TOGGLE, True),
    ])

    schemas["masscan"] = get_generic_preview_schema("masscan", "Masscan", [
        ("rate", "Packet Rate (packets/sec)", ParameterType.INTEGER, ParameterControl.NUMBER, 1000),
        ("ports", "Port Specification", ParameterType.STRING, ParameterControl.TEXT, "80,443,8080"),
    ])

    schemas["naabu"] = get_generic_preview_schema("naabu", "Naabu", [
        ("top_ports", "Top Ports", ParameterType.STRING, ParameterControl.DROPDOWN, "100"),
        ("silent", "Silent Output", ParameterType.BOOLEAN, ParameterControl.TOGGLE, True),
        ("passive", "Passive Port Scan", ParameterType.BOOLEAN, ParameterControl.TOGGLE, False),
    ])

    schemas["theharvester"] = get_generic_preview_schema("theharvester", "theHarvester", [
        ("limit", "Results Limit", ParameterType.INTEGER, ParameterControl.NUMBER, 500),
        ("sources", "Sources", ParameterType.STRING, ParameterControl.TEXT, "all"),
    ])

    schemas["shodan"] = get_generic_preview_schema("shodan", "Shodan CLI", [
        ("history", "Historical Data", ParameterType.BOOLEAN, ParameterControl.TOGGLE, False),
    ])

    schemas["sslscan"] = get_generic_preview_schema("sslscan", "SSLScan", [
        ("tlsall", "Check All TLS Versions", ParameterType.BOOLEAN, ParameterControl.TOGGLE, True),
        ("no_ciphersuites", "Do Not Check Ciphers", ParameterType.BOOLEAN, ParameterControl.TOGGLE, False),
    ])

    schemas["waybackurls"] = get_generic_preview_schema("waybackurls", "Waybackurls", [
        ("no_subs", "Don't Fetch Subdomains", ParameterType.BOOLEAN, ParameterControl.TOGGLE, False),
    ])

    return schemas
