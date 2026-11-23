"""ReconX Stage 29 — Virtual Host Discovery Universal Parameter Catalogue.

Contains exhaustive parameter definitions for virtual host enumeration, host header
intelligence, and SNI analysis tools (Gobuster vhost mode, FFUF vhost mode, ReconX Native Prober),
with explicit boolean ON/OFF toggles, validation constraints, dependencies, and serialization rules.
"""

from __future__ import annotations

from typing import Dict, List
from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)


def get_stage29_vhost_catalogue() -> Dict[str, ToolParameterSchema]:
    """Return complete Stage 29 parameter schema catalogue for virtual host discovery tools."""
    schemas: Dict[str, ToolParameterSchema] = {}

    # 1. Gobuster VHOST Mode Catalogue
    gobuster_params: Dict[str, ParameterDefinition] = {}

    def add_gv(param_id, name, desc, long_flag, p_type, control, group, default=None, short_flag=None,
               serialization=ParameterSerialization.FLAG_VALUE_SPACE, allowed=None, min_val=None, max_val=None,
               deps=None, confs=None, supported=True, reason=None, secret=False):
        gobuster_params[param_id] = ParameterDefinition(
            parameter_id=f"vhost.gobuster.{param_id}",
            tool_id="gobuster",
            name=name,
            description=desc,
            long_flag=long_flag,
            short_flag=short_flag,
            param_type=p_type,
            control=control,
            group=group,
            default=default,
            allowed_values=allowed,
            min_value=min_val,
            max_value=max_val,
            serialization=serialization,
            dependencies=deps or [],
            conflicts=confs or [],
            is_supported=supported,
            unsupported_reason=reason,
            is_secret=secret,
        )

    add_gv("url", "Target Base URL", "Target URL to connect to (IP or domain)", "--url", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.TARGET, short_flag="-u")
    add_gv("domain", "Base Domain", "Base domain to append to wordlist words", "--domain", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, short_flag="-m")
    add_gv("wordlist", "Wordlist File", "Path to wordlist file for vhost candidates", "--wordlist", ParameterType.FILE, ParameterControl.PATH_INPUT, ParameterGroup.TARGET, short_flag="-w")
    add_gv("append_domain", "Append Domain", "Append the base domain to each wordlist entry", "--append-domain", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_gv("threads", "Concurrent Threads", "Number of concurrent threads", "--threads", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, short_flag="-t", default=10, min_val=1, max_val=100)
    add_gv("timeout", "HTTP Timeout", "HTTP timeout duration", "--timeout", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10, min_val=1, max_val=60)
    add_gv("retry", "Retry Attempts", "Number of retries on timeout", "--retry", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=2, min_val=0, max_val=5)
    add_gv("no_tls_validation", "Skip TLS Validation", "Skip TLS certificate validation", "--no-tls-validation", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, short_flag="-k", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_gv("useragent", "User-Agent Header", "Custom User-Agent string", "--useragent", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.NETWORK, short_flag="-a", default="gobuster/3.6")
    add_gv("cookies", "HTTP Cookies", "Cookies to send with requests", "--cookies", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.AUTHENTICATION, short_flag="-c")
    add_gv("headers", "Custom Headers", "Additional HTTP headers", "--headers", ParameterType.STRING_LIST, ParameterControl.REPEATABLE_INPUT, ParameterGroup.NETWORK, short_flag="-H", serialization=ParameterSerialization.REPEATED_FLAG)
    add_gv("exclude_length", "Exclude Length", "Exclude responses with specific content lengths", "--exclude-length", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER)
    add_gv("proxy", "HTTP Proxy", "Proxy server URL for requests", "--proxy", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.NETWORK, short_flag="-p")
    add_gv("verbose", "Verbose Output", "Enable verbose console logging", "--verbose", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, short_flag="-v", default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)

    gb_bools = sum(1 for p in gobuster_params.values() if p.param_type == ParameterType.BOOLEAN)
    schemas["gobuster_vhost"] = ToolParameterSchema(
        tool_id="gobuster_vhost",
        tool_name="Gobuster VHOST Mode",
        version="3.6",
        parameters=gobuster_params,
        groups=sorted(list({p.group.value for p in gobuster_params.values()})),
        total_parameters=len(gobuster_params),
        boolean_count=gb_bools,
        non_boolean_count=len(gobuster_params) - gb_bools,
        supported_count=len(gobuster_params),
        unsupported_count=0,
    )

    # 2. FFUF VHOST Mode Catalogue
    ffuf_params: Dict[str, ParameterDefinition] = {}

    def add_fv(param_id, name, desc, long_flag, p_type, control, group, default=None, short_flag=None,
               serialization=ParameterSerialization.FLAG_VALUE_SPACE, allowed=None, min_val=None, max_val=None,
               deps=None, confs=None, supported=True, reason=None, secret=False):
        ffuf_params[param_id] = ParameterDefinition(
            parameter_id=f"vhost.ffuf.{param_id}",
            tool_id="ffuf",
            name=name,
            description=desc,
            long_flag=long_flag,
            short_flag=short_flag,
            param_type=p_type,
            control=control,
            group=group,
            default=default,
            allowed_values=allowed,
            min_value=min_val,
            max_value=max_val,
            serialization=serialization,
            dependencies=deps or [],
            conflicts=confs or [],
            is_supported=supported,
            unsupported_reason=reason,
            is_secret=secret,
        )

    add_fv("url", "Target Base URL", "Target URL with IP or domain", "-u", ParameterType.URL, ParameterControl.URL_INPUT, ParameterGroup.TARGET)
    add_fv("wordlist", "Wordlist Specification", "Wordlist in format path:KEYWORD", "-w", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET)
    add_fv("host_header", "Host Header Fuzzing", "Host header template (e.g., Host: FUZZ.domain.com)", "-H", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.NETWORK, default="Host: FUZZ.domain.com")
    add_fv("threads", "Threads", "Number of concurrent threads", "-t", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=40, min_val=1, max_val=200)
    add_fv("rate", "Rate Limit (req/sec)", "Maximum requests per second", "-p", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=0, min_val=0, max_val=1000)
    add_fv("timeout", "Timeout (sec)", "HTTP timeout in seconds", "-timeout", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10, min_val=1, max_val=60)
    add_fv("filter_status", "Filter Status Codes", "Filter response status codes (e.g., 404,400)", "-fc", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, default="404")
    add_fv("filter_size", "Filter Response Size", "Filter response size in bytes (e.g., 1234)", "-fs", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER)
    add_fv("filter_words", "Filter Word Count", "Filter response word count (e.g., 42)", "-fw", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER)
    add_fv("filter_lines", "Filter Line Count", "Filter response line count (e.g., 10)", "-fl", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER)
    add_fv("filter_regex", "Filter Regexp", "Filter responses matching regex", "-fr", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER)
    add_fv("match_status", "Match Status Codes", "Match specific status codes", "-mc", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.FILTER, default="200,204,301,302,307,401,403")
    add_fv("auto_calibrate", "Auto Calibrate Filtering", "Automatically calibrate filtering using random requests", "-ac", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, default=True, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_fv("follow_redirects", "Follow Redirects", "Follow 3xx HTTP redirects", "-r", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_fv("ignore_body", "Ignore Response Body", "Do not read response body to conserve memory", "-ignore-body", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, default=False, serialization=ParameterSerialization.BOOLEAN_SWITCH)
    add_fv("sni", "TLS SNI Hostname", "TLS SNI extension value", "-sni", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.NETWORK)

    ffuf_bools = sum(1 for p in ffuf_params.values() if p.param_type == ParameterType.BOOLEAN)
    schemas["ffuf_vhost"] = ToolParameterSchema(
        tool_id="ffuf_vhost",
        tool_name="FFUF VHOST Mode",
        version="2.1",
        parameters=ffuf_params,
        groups=sorted(list({p.group.value for p in ffuf_params.values()})),
        total_parameters=len(ffuf_params),
        boolean_count=ffuf_bools,
        non_boolean_count=len(ffuf_params) - ffuf_bools,
        supported_count=len(ffuf_params),
        unsupported_count=0,
    )

    # 3. Native ReconX VHost & SNI Engine Catalogue
    native_params: Dict[str, ParameterDefinition] = {}

    def add_nv(param_id, name, desc, p_type, control, group, default=None, allowed=None, min_val=None, max_val=None):
        native_params[param_id] = ParameterDefinition(
            parameter_id=f"vhost.native.{param_id}",
            tool_id="reconx_native_vhost",
            name=name,
            description=desc,
            long_flag=f"--{param_id.replace('_', '-')}",
            param_type=p_type,
            control=control,
            group=group,
            default=default,
            allowed_values=allowed,
            min_value=min_val,
            max_value=max_val,
            serialization=ParameterSerialization.FLAG_VALUE_SPACE if p_type != ParameterType.BOOLEAN else ParameterSerialization.BOOLEAN_SWITCH,
            is_supported=True,
        )

    add_nv("target_ip", "Target IP Address", "Destination IPv4 or IPv6 address to connect to", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET)
    add_nv("discovery_mode", "Discovery Mode", "Virtual host discovery methodology", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.DISCOVERY, default="comprehensive", allowed=["dns_correlation", "http_host_header", "https_sni", "hybrid", "comprehensive"])
    add_nv("ports", "Target Ports", "Network ports to probe for virtual hosts", ParameterType.STRING_LIST, ParameterControl.TEXT, ParameterGroup.TARGET, default=["80", "443"])
    add_nv("concurrency", "Max Concurrency", "Maximum concurrent async probes", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=5, min_val=1, max_val=50)
    add_nv("rate_limit", "Rate Limit", "Maximum probes per second (0 for unlimited)", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10, min_val=0, max_val=100)
    add_nv("timeout_seconds", "Socket Timeout", "Connection and response timeout in seconds", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.TIMING, default=10.0, min_val=1.0, max_val=60.0)
    add_nv("verify_ssl", "Verify SSL/TLS", "Enforce certificate chain verification", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False)
    add_nv("follow_redirects", "Follow Redirects", "Follow HTTP 3xx redirection responses", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False)
    add_nv("allow_private_ips", "Allow Private IPs", "Permit probing of RFC 1918 private network ranges", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.NETWORK, default=False)
    add_nv("detect_cdn", "Detect CDN Fronting", "Identify edge CDN proxies and cloud fronting", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_nv("baseline_probing", "Differential Baseline", "Capture baseline responses using random/default host", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, default=True)
    add_nv("similarity_threshold", "Similarity Threshold", "Cosine/Levenstein threshold below which a response is distinct", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.FILTER, default=0.85, min_val=0.1, max_val=1.0)
    add_nv("max_candidates", "Max Candidates", "Maximum candidate hostnames to evaluate per run", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, default=500, min_val=1, max_val=5000)

    nv_bools = sum(1 for p in native_params.values() if p.param_type == ParameterType.BOOLEAN)
    schemas["reconx_native_vhost"] = ToolParameterSchema(
        tool_id="reconx_native_vhost",
        tool_name="ReconX Native Virtual Host Prober",
        version="3.0.0",
        parameters=native_params,
        groups=sorted(list({p.group.value for p in native_params.values()})),
        total_parameters=len(native_params),
        boolean_count=nv_bools,
        non_boolean_count=len(native_params) - nv_bools,
        supported_count=len(native_params),
        unsupported_count=0,
    )

    return schemas
