"""
ReconX Stage 23 — Complete Tool Argument and Parameter Catalogue for Network Reconnaissance.
Comprehensive, typed registry of all parameters, flags, types, defaults, constraints,
dependencies, conflicts, and boolean ON/OFF toggle classifications across network tools.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from reconx.core.network_config.models import (
    BooleanToggleMode,
    NetworkParameterDefinition,
    ParameterExposureStatus,
    SecurityLevel,
)


class NetworkParameterCatalogue:
    """Authoritative catalogue of parameters for network tools."""

    def __init__(self) -> None:
        self._parameters: Dict[str, NetworkParameterDefinition] = {}
        self._initialize_catalogue()

    def _initialize_catalogue(self) -> None:
        """Register typed parameter definitions across all adopted network tools."""
        def reg(p: NetworkParameterDefinition) -> None:
            self._parameters[p.parameter_id] = p

        # =========================================================================
        # 1. NMAP PARAMETERS (Authoritative 36 parameters matching Stage 5)
        # =========================================================================
        # TARGET SPECIFICATION
        reg(NetworkParameterDefinition(
            parameter_id="nmap.target",
            tool_id="nmap",
            argument="target",
            description="Target hostname, IPv4 address, IPv6 address, or CIDR network block",
            param_type="positional",
            serialization="POSITIONAL",
            required=True,
            security_level=SecurityLevel.SAFE,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.input_file",
            tool_id="nmap",
            argument="-iL",
            short_form="-iL",
            long_form="-iL",
            description="Input from list of hosts/networks file",
            param_type="file_path",
            serialization="FLAG_VALUE_SPACE",
            conflicts=["nmap.target"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.exclude_hosts",
            tool_id="nmap",
            argument="--exclude",
            long_form="--exclude",
            description="Exclude hosts/networks from scan",
            param_type="string_list",
            serialization="FLAG_VALUE_SPACE",
        ))

        # HOST DISCOVERY (PING) & BOOLEAN AUDIT
        reg(NetworkParameterDefinition(
            parameter_id="nmap.no_ping",
            tool_id="nmap",
            argument="-Pn",
            short_form="-Pn",
            description="Treat all hosts as online — skip host discovery ping",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.NEGATIVE_FLAG,
            omitted_behavior="PERFORM_PING_DISCOVERY",
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.ping_scan_only",
            tool_id="nmap",
            argument="-sn",
            short_form="-sn",
            description="Ping Scan — disable port scan",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
            conflicts=["nmap.syn_scan", "nmap.connect_scan", "nmap.service_version"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.tcp_syn_ping",
            tool_id="nmap",
            argument="-PS",
            short_form="-PS",
            description="TCP SYN Ping to specified ports",
            param_type="port_list",
            serialization="FLAG_VALUE_SPACE",
            default="80,443",
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.tcp_ack_ping",
            tool_id="nmap",
            argument="-PA",
            short_form="-PA",
            description="TCP ACK Ping to specified ports",
            param_type="port_list",
            serialization="FLAG_VALUE_SPACE",
            default="80,443",
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.udp_ping",
            tool_id="nmap",
            argument="-PU",
            short_form="-PU",
            description="UDP Ping to specified ports",
            param_type="port_list",
            serialization="FLAG_VALUE_SPACE",
            default="40125",
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.never_resolve_dns",
            tool_id="nmap",
            argument="-n",
            short_form="-n",
            description="Never do reverse DNS resolution on discovered IP addresses",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.NEGATIVE_FLAG,
            omitted_behavior="PERFORM_REVERSE_DNS",
        ))

        # SCAN TECHNIQUES
        reg(NetworkParameterDefinition(
            parameter_id="nmap.syn_scan",
            tool_id="nmap",
            argument="-sS",
            short_form="-sS",
            description="TCP SYN Stealth Scan",
            param_type="boolean",
            default=True,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
            conflicts=["nmap.connect_scan", "nmap.ping_scan_only"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.connect_scan",
            tool_id="nmap",
            argument="-sT",
            short_form="-sT",
            description="TCP Connect() Full Handshake Scan (non-root unprivileged safe)",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
            conflicts=["nmap.syn_scan", "nmap.ping_scan_only"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.udp_scan",
            tool_id="nmap",
            argument="-sU",
            short_form="-sU",
            description="UDP Port Scan for authorized services",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))

        # PORT SPECIFICATION
        reg(NetworkParameterDefinition(
            parameter_id="nmap.ports",
            tool_id="nmap",
            argument="-p",
            short_form="-p",
            description="Port range or list to scan (e.g. '80,443', '1-1000', 'U:53,T:80')",
            param_type="port_list",
            serialization="FLAG_VALUE_SPACE",
            default="1-1000",
            conflicts=["nmap.fast_scan", "nmap.top_ports"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.fast_scan",
            tool_id="nmap",
            argument="-F",
            short_form="-F",
            description="Fast scan mode — scan fewer ports (top 100) than default",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
            conflicts=["nmap.ports", "nmap.top_ports"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.top_ports",
            tool_id="nmap",
            argument="--top-ports",
            long_form="--top-ports",
            description="Scan <n> most common ports",
            param_type="integer",
            serialization="FLAG_VALUE_SPACE",
            default=1000,
            min_value=1,
            max_value=65535,
            conflicts=["nmap.ports", "nmap.fast_scan"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.scan_order_random",
            tool_id="nmap",
            argument="-r",
            short_form="-r",
            description="Scan ports consecutively instead of randomizing order",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))

        # SERVICE VERSION & OS DETECTION
        reg(NetworkParameterDefinition(
            parameter_id="nmap.service_version",
            tool_id="nmap",
            argument="-sV",
            short_form="-sV",
            description="Probe open ports to determine service and version info",
            param_type="boolean",
            default=True,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.version_intensity",
            tool_id="nmap",
            argument="--version-intensity",
            long_form="--version-intensity",
            description="Set version scan intensity from 0 (light) to 9 (try all probes)",
            param_type="integer",
            serialization="FLAG_VALUE_SPACE",
            default=7,
            min_value=0,
            max_value=9,
            dependencies=["nmap.service_version"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.version_light",
            tool_id="nmap",
            argument="--version-light",
            long_form="--version-light",
            description="Limit to most likely probes (intensity 2)",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
            dependencies=["nmap.service_version"],
            conflicts=["nmap.version_all"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.version_all",
            tool_id="nmap",
            argument="--version-all",
            long_form="--version-all",
            description="Try every single probe (intensity 9)",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
            dependencies=["nmap.service_version"],
            conflicts=["nmap.version_light"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.os_detection",
            tool_id="nmap",
            argument="-O",
            short_form="-O",
            description="Enable OS detection via TCP/IP stack fingerprinting",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))

        # SCRIPT SCAN (SAFE RECON SCRIPTS ONLY)
        reg(NetworkParameterDefinition(
            parameter_id="nmap.script_default",
            tool_id="nmap",
            argument="-sC",
            short_form="-sC",
            description="Equivalent to --script=default (safe discovery scripts only)",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.script",
            tool_id="nmap",
            argument="--script",
            long_form="--script",
            description="Comma-separated list of safe discovery scripts (e.g. 'banner,ssl-cert')",
            param_type="string_list",
            serialization="FLAG_VALUE_SPACE",
            default="banner",
        ))

        # TIMING & PERFORMANCE
        reg(NetworkParameterDefinition(
            parameter_id="nmap.timing",
            tool_id="nmap",
            argument="-T",
            short_form="-T",
            description="Timing template: T0 (paranoid) to T5 (insane)",
            param_type="enum",
            serialization="FLAG_VALUE_CONCAT",
            default="T4",
            allowed_values=["T0", "T1", "T2", "T3", "T4", "T5"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.min_rate",
            tool_id="nmap",
            argument="--min-rate",
            long_form="--min-rate",
            description="Send packets no slower than <number> per second",
            param_type="integer",
            serialization="FLAG_VALUE_SPACE",
            default=100,
            min_value=1,
            max_value=10000,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.max_rate",
            tool_id="nmap",
            argument="--max-rate",
            long_form="--max-rate",
            description="Send packets no faster than <number> per second",
            param_type="integer",
            serialization="FLAG_VALUE_SPACE",
            default=1000,
            min_value=1,
            max_value=50000,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.host_timeout",
            tool_id="nmap",
            argument="--host-timeout",
            long_form="--host-timeout",
            description="Give up on target host after this amount of time (e.g. 30m, 1h)",
            param_type="duration",
            serialization="FLAG_VALUE_SPACE",
            default="30m",
        ))

        # NETWORK & PROTOCOL
        reg(NetworkParameterDefinition(
            parameter_id="nmap.ipv6",
            tool_id="nmap",
            argument="-6",
            short_form="-6",
            description="Enable IPv6 scanning",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.source_port",
            tool_id="nmap",
            argument="-g",
            short_form="-g",
            long_form="--source-port",
            description="Use given port number as source port for probes",
            param_type="integer",
            serialization="FLAG_VALUE_SPACE",
            min_value=1,
            max_value=65535,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.interface",
            tool_id="nmap",
            argument="-e",
            short_form="-e",
            description="Specify network interface to use",
            param_type="string",
            serialization="FLAG_VALUE_SPACE",
        ))

        # OUTPUT
        reg(NetworkParameterDefinition(
            parameter_id="nmap.output_xml",
            tool_id="nmap",
            argument="-oX",
            short_form="-oX",
            description="Output scan in XML format to given filename",
            param_type="file_path",
            serialization="FLAG_VALUE_SPACE",
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.output_grepable",
            tool_id="nmap",
            argument="-oG",
            short_form="-oG",
            description="Output scan in grepable format to given filename",
            param_type="file_path",
            serialization="FLAG_VALUE_SPACE",
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.output_normal",
            tool_id="nmap",
            argument="-oN",
            short_form="-oN",
            description="Output scan in standard normal format to given filename",
            param_type="file_path",
            serialization="FLAG_VALUE_SPACE",
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.verbose",
            tool_id="nmap",
            argument="-v",
            short_form="-v",
            description="Increase verbosity level",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.open_only",
            tool_id="nmap",
            argument="--open",
            long_form="--open",
            description="Only show open (or possibly open) ports",
            param_type="boolean",
            default=True,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="nmap.packet_trace",
            tool_id="nmap",
            argument="--packet-trace",
            long_form="--packet-trace",
            description="Show all packets sent and received",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))

        # =========================================================================
        # 2. NAABU PARAMETERS (31 Parameters matching Stage 18/23)
        # =========================================================================
        reg(NetworkParameterDefinition(
            parameter_id="naabu.host",
            tool_id="naabu",
            argument="-host",
            description="Single host or IP address to scan ports for",
            param_type="positional",
            serialization="POSITIONAL",
            required=True,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="naabu.ports",
            tool_id="naabu",
            argument="-p",
            short_form="-p",
            long_form="-port",
            description="Ports to scan (e.g. '80,443', '1-1000')",
            param_type="port_list",
            serialization="FLAG_VALUE_SPACE",
            conflicts=["naabu.top_ports"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="naabu.top_ports",
            tool_id="naabu",
            argument="-tp",
            short_form="-tp",
            long_form="-top-ports",
            description="Scan top most common ports (100, 1000, full)",
            param_type="enum",
            serialization="FLAG_VALUE_SPACE",
            default="100",
            allowed_values=["100", "1000", "full"],
            conflicts=["naabu.ports"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="naabu.scan_type",
            tool_id="naabu",
            argument="-s",
            short_form="-s",
            long_form="-scan-type",
            description="Port scan technique: SYN (s) or Connect (c)",
            param_type="enum",
            serialization="FLAG_VALUE_SPACE",
            default="s",
            allowed_values=["s", "c"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="naabu.rate",
            tool_id="naabu",
            argument="-c",
            short_form="-c",
            long_form="-rate",
            description="Packets to send per second",
            param_type="integer",
            serialization="FLAG_VALUE_SPACE",
            default=1000,
            min_value=1,
            max_value=100000,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="naabu.threads",
            tool_id="naabu",
            argument="-threads",
            long_form="-threads",
            description="Number of concurrent worker threads",
            param_type="integer",
            serialization="FLAG_VALUE_SPACE",
            default=25,
            min_value=1,
            max_value=200,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="naabu.verify",
            tool_id="naabu",
            argument="-verify",
            long_form="-verify",
            description="Validate open ports with secondary TCP connect probe",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="naabu.passive",
            tool_id="naabu",
            argument="-passive",
            long_form="-passive",
            description="Display passive port discovery information from Shodan/Censys",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="naabu.json",
            tool_id="naabu",
            argument="-j",
            short_form="-j",
            long_form="-json",
            description="Emit newline-delimited JSON stream",
            param_type="boolean",
            default=True,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="naabu.silent",
            tool_id="naabu",
            argument="-silent",
            long_form="-silent",
            description="Display only discovered open ports in output",
            param_type="boolean",
            default=True,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))

        # =========================================================================
        # 3. OPENSSL PARAMETERS
        # =========================================================================
        reg(NetworkParameterDefinition(
            parameter_id="openssl.connect",
            tool_id="openssl",
            argument="-connect",
            long_form="-connect",
            description="Target host and port specification host:port",
            param_type="string",
            serialization="FLAG_VALUE_SPACE",
            required=True,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="openssl.servername",
            tool_id="openssl",
            argument="-servername",
            long_form="-servername",
            description="Set TLS Server Name Indication (SNI) extension",
            param_type="string",
            serialization="FLAG_VALUE_SPACE",
        ))
        reg(NetworkParameterDefinition(
            parameter_id="openssl.starttls",
            tool_id="openssl",
            argument="-starttls",
            long_form="-starttls",
            description="Send protocol-specific message to switch to TLS (smtp, pop3, imap, ftp, xmpp)",
            param_type="enum",
            serialization="FLAG_VALUE_SPACE",
            allowed_values=["smtp", "pop3", "imap", "ftp", "xmpp", "ldap", "postgres"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="openssl.tls1_3",
            tool_id="openssl",
            argument="-tls1_3",
            long_form="-tls1_3",
            description="Force TLS 1.3 protocol negotiation only",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
            conflicts=["openssl.tls1_2"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="openssl.tls1_2",
            tool_id="openssl",
            argument="-tls1_2",
            long_form="-tls1_2",
            description="Force TLS 1.2 protocol negotiation only",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
            conflicts=["openssl.tls1_3"],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="openssl.showcerts",
            tool_id="openssl",
            argument="-showcerts",
            long_form="-showcerts",
            description="Show the whole server certificate chain",
            param_type="boolean",
            default=True,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="openssl.alpn",
            tool_id="openssl",
            argument="-alpn",
            long_form="-alpn",
            description="ALPN protocol selection list (e.g. 'h2,http/1.1')",
            param_type="string",
            serialization="FLAG_VALUE_SPACE",
            default="h2,http/1.1",
        ))
        reg(NetworkParameterDefinition(
            parameter_id="openssl.brief",
            tool_id="openssl",
            argument="-brief",
            long_form="-brief",
            description="Send only brief cryptographic handshake details",
            param_type="boolean",
            default=True,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))

        # =========================================================================
        # 4. RECONX NATIVE COLLECTORS PARAMETERS
        # =========================================================================
        reg(NetworkParameterDefinition(
            parameter_id="native_socket.ports",
            tool_id="native_socket",
            argument="ports",
            description="List of port integers to probe",
            param_type="integer_list",
            serialization="FLAG_VALUE_SPACE",
            default=[80, 443, 8080],
        ))
        reg(NetworkParameterDefinition(
            parameter_id="native_socket.timeout_ms",
            tool_id="native_socket",
            argument="timeout_ms",
            description="Connection socket timeout in milliseconds",
            param_type="integer",
            serialization="FLAG_VALUE_SPACE",
            default=1500,
            min_value=100,
            max_value=30000,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="native_socket.allow_private",
            tool_id="native_socket",
            argument="allow_private",
            description="Authorize scanning RFC 1918 / loopback IP addresses",
            param_type="boolean",
            default=False,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))

        reg(NetworkParameterDefinition(
            parameter_id="native_tls.alpn",
            tool_id="native_tls",
            argument="test_alpn",
            description="Perform Application-Layer Protocol Negotiation (ALPN) probe",
            param_type="boolean",
            default=True,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="native_tls.ciphers",
            tool_id="native_tls",
            argument="test_ciphers",
            description="Test cipher suite negotiation details",
            param_type="boolean",
            default=True,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="native_tls.ocsp",
            tool_id="native_tls",
            argument="test_ocsp",
            description="Probe for OCSP stapling response in handshake",
            param_type="boolean",
            default=True,
            serialization="BOOLEAN_SWITCH",
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))

        # 5. DNSX Parameters (Integrated from Stage 5)
        try:
            from reconx.core.parameters.catalogues.dnsx import get_dnsx_schema
            dnsx_schema = get_dnsx_schema()
            for p_id, p_def in dnsx_schema.parameters.items():
                is_bool = (p_def.param_type.value == "boolean")
                reg(NetworkParameterDefinition(
                    parameter_id=f"dnsx.{p_id}",
                    tool_id="dnsx",
                    argument=p_def.long_flag or p_def.short_flag or p_id,
                    short_form=p_def.short_flag,
                    long_form=p_def.long_flag,
                    description=p_def.description,
                    param_type=p_def.param_type.value,
                    default=p_def.default,
                    allowed_values=p_def.allowed_values,
                    min_value=p_def.min_value,
                    max_value=p_def.max_value,
                    dependencies=p_def.dependencies,
                    conflicts=p_def.conflicts,
                    boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG if is_bool else BooleanToggleMode.NONE,
                ))
        except Exception:
            pass

        # 6. HTTPX Parameters (Integrated from Stage 5)
        try:
            from reconx.core.parameters.catalogues.httpx import get_httpx_schema
            httpx_schema = get_httpx_schema()
            for p_id, p_def in httpx_schema.parameters.items():
                is_bool = (p_def.param_type.value == "boolean")
                reg(NetworkParameterDefinition(
                    parameter_id=f"httpx.{p_id}",
                    tool_id="httpx",
                    argument=p_def.long_flag or p_def.short_flag or p_id,
                    short_form=p_def.short_flag,
                    long_form=p_def.long_flag,
                    description=p_def.description,
                    param_type=p_def.param_type.value,
                    default=p_def.default,
                    allowed_values=p_def.allowed_values,
                    min_value=p_def.min_value,
                    max_value=p_def.max_value,
                    dependencies=p_def.dependencies,
                    conflicts=p_def.conflicts,
                    boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG if is_bool else BooleanToggleMode.NONE,
                ))
        except Exception:
            pass

        # 7. Native Service & Banner Parameters
        reg(NetworkParameterDefinition(
            parameter_id="native_service.grab_banner",
            tool_id="native_service",
            argument="grab_banner",
            description="Extract raw application service response banners",
            param_type="boolean",
            default=True,
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="native_service.tls_autodetect",
            tool_id="native_service",
            argument="tls_autodetect",
            description="Automatically attempt TLS handshake when service is recognized as encrypted",
            param_type="boolean",
            default=True,
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="native_banner.cpe_matching",
            tool_id="native_banner",
            argument="cpe_matching",
            description="Generate Common Platform Enumeration (CPE 2.3) URI from banner fingerprint",
            param_type="boolean",
            default=True,
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))
        reg(NetworkParameterDefinition(
            parameter_id="native_banner.normalize_product",
            tool_id="native_banner",
            argument="normalize_product",
            description="Normalize product vendor and name against authoritative software dictionary",
            param_type="boolean",
            default=True,
            boolean_toggle_mode=BooleanToggleMode.POSITIVE_FLAG,
        ))

    def get_parameter(self, param_id: str) -> Optional[NetworkParameterDefinition]:
        """Retrieve a parameter definition by ID."""
        return self._parameters.get(param_id)

    def list_parameters_for_tool(self, tool_id: str) -> List[NetworkParameterDefinition]:
        """List all parameters registered for a specific network tool."""
        return [p for p in self._parameters.values() if p.tool_id == tool_id]

    def list_all_parameters(self) -> List[NetworkParameterDefinition]:
        """Return all catalogued network parameters."""
        return list(self._parameters.values())

    def audit_boolean_toggles(self) -> Dict[str, Any]:
        """Audit boolean ON/OFF toggles across network tools."""
        tool_audits: Dict[str, Dict[str, Any]] = {}
        for p in self._parameters.values():
            if p.param_type != "boolean":
                continue
            t = p.tool_id
            if t not in tool_audits:
                tool_audits[t] = {
                    "total_booleans": 0,
                    "positive_flags": 0,
                    "negative_flags": 0,
                    "explicit_values": 0,
                    "default_true": 0,
                    "default_false": 0,
                    "parameters": [],
                }
            tool_audits[t]["total_booleans"] += 1
            if p.boolean_toggle_mode == BooleanToggleMode.POSITIVE_FLAG:
                tool_audits[t]["positive_flags"] += 1
            elif p.boolean_toggle_mode == BooleanToggleMode.NEGATIVE_FLAG:
                tool_audits[t]["negative_flags"] += 1
            elif p.boolean_toggle_mode == BooleanToggleMode.EXPLICIT_VALUE:
                tool_audits[t]["explicit_values"] += 1

            if p.default is True:
                tool_audits[t]["default_true"] += 1
            else:
                tool_audits[t]["default_false"] += 1

            tool_audits[t]["parameters"].append({
                "id": p.parameter_id,
                "argument": p.argument,
                "default": p.default,
                "mode": p.boolean_toggle_mode.value,
                "omitted_behavior": p.omitted_behavior,
            })

        return tool_audits


# Global singleton instance
network_parameter_catalogue = NetworkParameterCatalogue()
