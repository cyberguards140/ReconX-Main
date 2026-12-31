import logging
import os
import shutil
from datetime import datetime, timezone
from typing import Any

from reconx.core.tools.adapters import (
    DnsxAdapter,
    FfufAdapter,
    GauAdapter,
    GobusterAdapter,
    HttpxAdapter,
    KatanaAdapter,
    NaabuAdapter,
    NmapAdapter,
    NucleiAdapter,
    SubfinderAdapter,
)
from reconx.core.tools.base import BaseToolAdapter
from reconx.core.tools.definitions import (
    DashboardIntegrationStatus,
    ExecutableConfig,
    ExecutionReadinessStatus,
    HealthStatus,
    InstallationStatus,
    IntegrationStatus,
    ParameterCoverageStatus,
    ParameterRegistryReference,
    ToolDefinition,
    ToolHealthReport,
    VersionConfig,
    VersionStatus,
)
from reconx.core.tools.discovery import ExecutableDiscoveryService
from reconx.core.tools.health import ToolHealthManager
from reconx.core.tools.versioning import VersionDetectionService

logger = logging.getLogger("reconx.core.tools.registry")


TOOL_CAPABILITY_MATRIX: dict[str, dict[str, Any]] = {
    "subfinder": {
        "name": "Subfinder",
        "category": "discovery",
        "native_binary": "subfinder",
        "fallback_available": True,
        "fallback_type": "DNS brute-force & resolution",
        "fallback_capability": "reduced",
    },
    "dnsx": {
        "name": "Dnsx",
        "category": "dns",
        "native_binary": "dnsx",
        "fallback_available": True,
        "fallback_type": "Multi-record DNS resolver",
        "fallback_capability": "reduced",
    },
    "httpx": {
        "name": "HTTPX",
        "category": "http",
        "native_binary": "httpx",
        "fallback_available": True,
        "fallback_type": "Async HTTP/HTTPS prober",
        "fallback_capability": "reduced",
    },
    "nmap": {
        "name": "Nmap",
        "category": "portscan",
        "native_binary": "nmap",
        "fallback_available": False,
        "fallback_type": "None (external binary required)",
        "fallback_capability": "none",
    },
    "gobuster": {
        "name": "Gobuster",
        "category": "content_discovery",
        "native_binary": "gobuster",
        "fallback_available": False,
        "fallback_type": "None (external binary required)",
        "fallback_capability": "none",
    },
    "nuclei": {
        "name": "Nuclei (Retired)",
        "category": "retired",
        "native_binary": "nuclei",
        "fallback_available": False,
        "fallback_type": "None (retired from active execution)",
        "fallback_capability": "none",
    },
    "katana": {
        "name": "Katana",
        "category": "crawler",
        "native_binary": "katana",
        "fallback_available": False,
        "fallback_type": "None (external binary required)",
        "fallback_capability": "none",
    },
    "ffuf": {
        "name": "FFUF",
        "category": "content_discovery",
        "native_binary": "ffuf",
        "fallback_available": False,
        "fallback_type": "None (external binary required)",
        "fallback_capability": "none",
    },
    "gau": {
        "name": "GetAllUrls",
        "category": "content_discovery",
        "native_binary": "gau",
        "fallback_available": False,
        "fallback_type": "None (external binary required)",
        "fallback_capability": "none",
    },
}

FULL_TOOL_CATALOG: dict[str, dict[str, Any]] = {
    # 7 Level 5 Executable Adapters
    "subfinder": {
        "id": "subfinder",
        "name": "Subfinder",
        "category": "subdomain",
        "binary": "subfinder",
        "adapter_registered": True,
        "integration_level": "level_5_adapter",
        "execution_capability": "executable",
        "required_arguments": ["target"],
        "scope_requirements": ["domain", "subdomain"],
        "output_type": "subdomains",
        "risk_level": "safe",
        "description": "Fast passive subdomain enumeration tool by ProjectDiscovery",
        "install_command": "go install -v github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest",
        "documentation_url": "https://github.com/projectdiscovery/subfinder",
        "min_version": "2.16.0",
        "version_command": ["-version"],
        "parameter_registry_id": "subfinder_parameters",
        "total_parameters": 30,
    },
    "dnsx": {
        "id": "dnsx",
        "name": "Dnsx Resolver",
        "category": "dns",
        "binary": "dnsx",
        "adapter_registered": True,
        "integration_level": "level_5_adapter",
        "execution_capability": "executable",
        "required_arguments": ["target"],
        "scope_requirements": ["domain", "subdomain"],
        "output_type": "dns_records",
        "risk_level": "safe",
        "description": "Fast multi-purpose DNS toolkit by ProjectDiscovery",
        "install_command": "go install -v github.com/projectdiscovery/dnsx/cmd/dnsx@latest",
        "documentation_url": "https://github.com/projectdiscovery/dnsx",
        "min_version": "1.3.1",
        "version_command": ["-version"],
        "parameter_registry_id": "dnsx_parameters",
        "total_parameters": 40,
    },
    "httpx": {
        "id": "httpx",
        "name": "HTTPX",
        "category": "http",
        "binary": "httpx",
        "adapter_registered": True,
        "integration_level": "level_5_adapter",
        "execution_capability": "executable",
        "required_arguments": ["target"],
        "scope_requirements": ["domain", "subdomain", "url", "ip"],
        "output_type": "http_probes",
        "risk_level": "safe",
        "description": "Fast and multi-purpose HTTP probe by ProjectDiscovery",
        "install_command": "go install -v github.com/projectdiscovery/httpx/cmd/httpx@latest",
        "documentation_url": "https://github.com/projectdiscovery/httpx",
        "min_version": "1.12.0",
        "version_command": ["-version"],
        "parameter_registry_id": "httpx_parameters",
        "total_parameters": 41,
    },
    "nmap": {
        "id": "nmap",
        "name": "Nmap Port Scanner",
        "category": "portscan",
        "binary": "nmap",
        "adapter_registered": True,
        "integration_level": "level_5_adapter",
        "execution_capability": "executable",
        "required_arguments": ["target"],
        "scope_requirements": ["domain", "subdomain", "ip", "cidr"],
        "output_type": "open_ports",
        "risk_level": "active_network",
        "description": "Network exploration tool and security / port scanner",
        "install_command": "sudo apt-get install nmap",
        "documentation_url": "https://nmap.org/book/man.html",
        "min_version": "7.90",
        "version_command": ["--version"],
        "parameter_registry_id": "nmap_parameters",
        "total_parameters": 36,
    },
    "gobuster": {
        "id": "gobuster",
        "name": "Gobuster Directory Fuzzer",
        "category": "content_discovery",
        "binary": "gobuster",
        "adapter_registered": True,
        "integration_level": "level_5_adapter",
        "execution_capability": "executable",
        "required_arguments": ["target", "wordlist"],
        "scope_requirements": ["domain", "subdomain", "url"],
        "output_type": "discovered_paths",
        "risk_level": "safe",
        "description": "Directory/file, DNS and VHost busting tool written in Go",
        "install_command": "go install github.com/OJ/gobuster/v3@latest",
        "documentation_url": "https://github.com/OJ/gobuster",
        "min_version": "3.6",
        "version_command": ["version"],
        "parameter_registry_id": "gobuster_parameters",
        "total_parameters": 27,
    },
    "nuclei": {
        "id": "nuclei",
        "name": "Nuclei (Retired)",
        "category": "retired",
        "binary": "nuclei",
        "adapter_registered": True,
        "integration_level": "level_5_adapter",
        "execution_capability": "executable",
        "required_arguments": ["target"],
        "scope_requirements": ["domain", "subdomain", "url"],
        "output_type": "findings",
        "risk_level": "retired",
        "description": "Retired: Vulnerability scanners are prohibited in ReconX pure reconnaissance architecture.",
        "install_command": "",
        "documentation_url": "https://github.com/projectdiscovery/nuclei",
        "min_version": None,
        "version_command": ["-version"],
        "parameter_registry_id": "nuclei_parameters",
        "total_parameters": 0,
    },
    "katana": {
        "id": "katana",
        "name": "Katana Web Crawler",
        "category": "crawler",
        "binary": "katana",
        "adapter_registered": True,
        "integration_level": "level_5_adapter",
        "execution_capability": "executable",
        "required_arguments": ["target"],
        "scope_requirements": ["domain", "subdomain", "url"],
        "output_type": "crawled_urls",
        "risk_level": "safe",
        "description": "Next-generation crawling and spidering framework by ProjectDiscovery",
        "install_command": "go install github.com/projectdiscovery/katana/cmd/katana@latest",
        "documentation_url": "https://github.com/projectdiscovery/katana",
        "min_version": "1.7.0",
        "version_command": ["-version"],
        "parameter_registry_id": "katana_parameters",
        "total_parameters": 36,
    },
    # 16 Level 1 Roadmap Preview Entries
    "amass": {
        "id": "amass",
        "name": "Amass",
        "category": "subdomain",
        "binary": "amass",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["domain"],
        "output_type": "subdomains",
        "risk_level": "passive",
        "description": "In-depth attack surface mapping and asset discovery by OWASP",
        "install_command": "go install -v github.com/owasp-amass/amass/v4/...@master",
        "documentation_url": "https://github.com/owasp-amass/amass",
        "min_version": "4.2.0",
        "version_command": ["-version"],
        "parameter_registry_id": "amass_parameters",
        "total_parameters": 4,
    },
    "assetfinder": {
        "id": "assetfinder",
        "name": "Assetfinder",
        "category": "subdomain",
        "binary": "assetfinder",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["domain"],
        "output_type": "subdomains",
        "risk_level": "safe",
        "description": "Find domains and subdomains related to a given domain",
        "install_command": "go install github.com/tomnomnom/assetfinder@latest",
        "documentation_url": "https://github.com/tomnomnom/assetfinder",
        "min_version": "0.1.1",
        "version_command": ["--version"],
        "parameter_registry_id": "assetfinder_parameters",
        "total_parameters": 1,
    },
    "findomain": {
        "id": "findomain",
        "name": "Findomain",
        "category": "subdomain",
        "binary": "findomain",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["domain"],
        "output_type": "subdomains",
        "risk_level": "safe",
        "description": "Fast subdomain enumeration tool written in Rust",
        "install_command": "cargo install findomain",
        "documentation_url": "https://github.com/Findomain/Findomain",
        "min_version": "9.0.0",
        "version_command": ["--version"],
        "parameter_registry_id": "findomain_parameters",
        "total_parameters": 2,
    },
    "chaos": {
        "id": "chaos",
        "name": "Chaos Client",
        "category": "subdomain",
        "binary": "chaos",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["domain"],
        "output_type": "subdomains",
        "risk_level": "safe",
        "description": "Client to communicate with Chaos DNS dataset by ProjectDiscovery",
        "install_command": "go install -v github.com/projectdiscovery/chaos-client/cmd/chaos@latest",
        "documentation_url": "https://github.com/projectdiscovery/chaos-client",
        "min_version": "0.5.0",
        "version_command": ["-version"],
        "parameter_registry_id": "chaos_parameters",
        "total_parameters": 2,
    },
    "masscan": {
        "id": "masscan",
        "name": "Masscan",
        "category": "portscan",
        "binary": "masscan",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["ip", "cidr"],
        "output_type": "open_ports",
        "risk_level": "active_network",
        "description": "TCP port scanner, spews SYN packets asynchronously",
        "install_command": "sudo apt-get install masscan",
        "documentation_url": "https://github.com/robertdavidgraham/masscan",
        "min_version": "1.3.0",
        "version_command": ["--version"],
        "parameter_registry_id": "masscan_parameters",
        "total_parameters": 2,
    },
    "naabu": {
        "id": "naabu",
        "name": "Naabu",
        "category": "portscan",
        "binary": "naabu",
        "adapter_registered": True,
        "integration_level": "level_5_adapter",
        "execution_capability": "executable",
        "required_arguments": ["target"],
        "scope_requirements": ["domain", "ip", "cidr"],
        "output_type": "open_ports",
        "risk_level": "active_network",
        "description": "Fast and simple port scanner written in Go by ProjectDiscovery",
        "install_command": "go install -v github.com/projectdiscovery/naabu/v2/cmd/naabu@latest",
        "documentation_url": "https://github.com/projectdiscovery/naabu",
        "min_version": "2.3.0",
        "version_command": ["-version"],
        "parameter_registry_id": "naabu_parameters",
        "total_parameters": 31,
    },
    "theharvester": {
        "id": "theharvester",
        "name": "theHarvester",
        "category": "osint",
        "binary": "theHarvester",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["domain"],
        "output_type": "emails_hosts",
        "risk_level": "passive",
        "description": "E-mails, subdomains and names harvester",
        "install_command": "pip install theHarvester",
        "documentation_url": "https://github.com/laramies/theHarvester",
        "min_version": "4.4.0",
        "version_command": ["-h"],
        "parameter_registry_id": "theharvester_parameters",
        "total_parameters": 2,
    },
    "shodan": {
        "id": "shodan",
        "name": "Shodan CLI",
        "category": "osint",
        "binary": "shodan",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["ip", "domain"],
        "output_type": "host_intel",
        "risk_level": "passive",
        "description": "Command-line interface to the Shodan computer search engine",
        "install_command": "pip install shodan",
        "documentation_url": "https://cli.shodan.io/",
        "min_version": "1.30.0",
        "version_command": ["version"],
        "parameter_registry_id": "shodan_parameters",
        "total_parameters": 1,
    },
    "nikto": {
        "id": "nikto",
        "name": "Nikto (Retired)",
        "category": "retired",
        "binary": "nikto",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["url", "ip"],
        "output_type": "findings",
        "risk_level": "retired",
        "description": "Retired: Vulnerability scanners are prohibited in ReconX pure reconnaissance architecture.",
        "install_command": "",
        "documentation_url": "https://github.com/sullo/nikto",
        "min_version": None,
        "version_command": ["-Version"],
        "parameter_registry_id": "nikto_parameters",
        "total_parameters": 0,
    },
    "searchsploit": {
        "id": "searchsploit",
        "name": "Searchsploit (Retired)",
        "category": "retired",
        "binary": "searchsploit",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["software"],
        "output_type": "findings",
        "risk_level": "retired",
        "description": "Retired: Exploit search tools are prohibited in ReconX pure reconnaissance architecture.",
        "install_command": "",
        "documentation_url": "https://github.com/offensive-security/exploitdb",
        "min_version": None,
        "version_command": ["-h"],
        "parameter_registry_id": "searchsploit_parameters",
        "total_parameters": 0,
    },
    "vulners": {
        "id": "vulners",
        "name": "Vulners (Retired)",
        "category": "retired",
        "binary": "vulners-cli",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["software"],
        "output_type": "findings",
        "risk_level": "retired",
        "description": "Retired: Vulnerability database queries are prohibited in ReconX pure reconnaissance architecture.",
        "install_command": "",
        "documentation_url": "https://github.com/vulnersCom/vulners-cli",
        "min_version": None,
        "version_command": ["--version"],
        "parameter_registry_id": "vulners_parameters",
        "total_parameters": 0,
    },
    "sslscan": {
        "id": "sslscan",
        "name": "SSLScan TLS Prober",
        "category": "tls",
        "binary": "sslscan",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["domain", "ip"],
        "output_type": "tls_ciphers",
        "risk_level": "safe",
        "description": "Fast SSL/TLS cipher suite and certificate scanner",
        "install_command": "sudo apt-get install sslscan",
        "documentation_url": "https://github.com/rbsec/sslscan",
        "min_version": "2.0.0",
        "version_command": ["--version"],
        "parameter_registry_id": "sslscan_parameters",
        "total_parameters": 2,
    },
    "wpscan": {
        "id": "wpscan",
        "name": "WPScan (Retired)",
        "category": "retired",
        "binary": "wpscan",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["url"],
        "output_type": "findings",
        "risk_level": "retired",
        "description": "Retired: CMS vulnerability scanners are prohibited in ReconX pure reconnaissance architecture.",
        "install_command": "",
        "documentation_url": "https://github.com/wpscanteam/wpscan",
        "min_version": None,
        "version_command": ["--version"],
        "parameter_registry_id": "wpscan_parameters",
        "total_parameters": 0,
    },
    "ffuf": {
        "id": "ffuf",
        "name": "FFUF Fuzzer",
        "category": "content_discovery",
        "binary": "ffuf",
        "adapter_registered": True,
        "integration_level": "level_5_adapter",
        "execution_capability": "executable",
        "required_arguments": ["target", "wordlist"],
        "scope_requirements": ["url"],
        "output_type": "discovered_paths",
        "risk_level": "safe",
        "description": "Fast web fuzzer written in Go by joohoi",
        "install_command": "sudo apt-get install ffuf or go install github.com/ffuf/ffuf/v2@latest",
        "documentation_url": "https://github.com/ffuf/ffuf",
        "min_version": "2.1.0",
        "version_command": ["-V"],
        "parameter_registry_id": "ffuf_parameters",
        "total_parameters": 26,
    },
    "waybackurls": {
        "id": "waybackurls",
        "name": "Waybackurls",
        "category": "content_discovery",
        "binary": "waybackurls",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["domain"],
        "output_type": "historical_urls",
        "risk_level": "passive",
        "description": "Fetch all URLs that the Wayback Machine knows about for a domain",
        "install_command": "go install github.com/tomnomnom/waybackurls@latest",
        "documentation_url": "https://github.com/tomnomnom/waybackurls",
        "min_version": "0.1.0",
        "version_command": ["-h"],
        "parameter_registry_id": "waybackurls_parameters",
        "total_parameters": 1,
    },
    "gau": {
        "id": "gau",
        "name": "GetAllUrls (gau)",
        "category": "content_discovery",
        "binary": "gau",
        "adapter_registered": True,
        "integration_level": "level_5_adapter",
        "execution_capability": "executable",
        "required_arguments": ["target"],
        "scope_requirements": ["domain"],
        "output_type": "historical_urls",
        "risk_level": "passive",
        "description": "Fetch known URLs from AlienVault, Wayback Machine, and Common Crawl by Corben Leo",
        "install_command": "go install github.com/lc/gau/v2/cmd/gau@latest",
        "documentation_url": "https://github.com/lc/gau",
        "min_version": "2.2.0",
        "version_command": ["--version"],
        "parameter_registry_id": "gau_parameters",
        "total_parameters": 16,
    },
}


class ToolRegistry:
    """Universal registry for discovering, inspecting, and managing security tools."""

    def __init__(self):
        self._adapters: dict[str, BaseToolAdapter] = {}
        self._definitions: dict[str, ToolDefinition] = {}
        self._health_cache: dict[str, ToolHealthReport] = {}
        self._register_default_adapters()
        self._initialize_definitions()

    def _register_default_adapters(self) -> None:
        adapters: list[BaseToolAdapter] = [
            SubfinderAdapter(),
            DnsxAdapter(),
            HttpxAdapter(),
            NmapAdapter(),
            GobusterAdapter(),
            NucleiAdapter(),
            KatanaAdapter(),
            FfufAdapter(),
            GauAdapter(),
            NaabuAdapter(),
        ]
        for a in adapters:
            self.register_adapter(a)

    def _initialize_definitions(self) -> None:
        """Create structured ToolDefinition instances for all 23 catalogued tools."""
        from reconx.core.parameters.registry import parameter_registry

        for tool_id, cat in FULL_TOOL_CATALOG.items():
            adapter = self._adapters.get(tool_id)
            schema = parameter_registry.get_schema(tool_id)
            total_params = (
                schema.total_parameters
                if schema is not None
                else cat.get("total_parameters", 0)
            )
            param_defs = list(schema.parameters.values()) if schema is not None else []
            req_params = [p.name for p in param_defs if p.required]
            opt_params = [p.name for p in param_defs if not p.required]
            flags = [
                (p.long_flag or p.short_flag)
                for p in param_defs
                if p.is_supported and (p.long_flag or p.short_flag)
            ]
            param_ref = ParameterRegistryReference(
                registry_id=cat.get("parameter_registry_id", f"{tool_id}_parameters"),
                version="3.0.0",
                total_parameters=total_params,
                required_parameters=req_params or cat.get("required_arguments", ["target"]),
                optional_parameters=opt_params,
                supported_flags=flags,
            )

            defn = ToolDefinition(
                id=tool_id,
                name=cat["name"],
                category=cat["category"],
                description=cat["description"],
                license="MIT" if "projectdiscovery" in cat.get("install_command", "") or "ffuf" in tool_id or "gau" in tool_id else ("Apache 2.0" if "gobuster" in tool_id or "amass" in tool_id else "Open"),
                documentation_url=cat["documentation_url"],
                executable=ExecutableConfig(
                    name=cat["binary"],
                    detection_strategy="path_lookup",
                ),
                version_config=VersionConfig(
                    detection_command=cat.get("version_command", ["--version"]),
                    regex_pattern=r"(\d+(?:\.\d+)+)",
                    min_version=cat.get("min_version"),
                    timeout_seconds=2.0,
                ),
                capabilities=[cat.get("output_type", "findings")],
                output_formats=["json", "xml"] if tool_id == "nmap" else ["json", "text"],
                supported_platforms=["linux", "darwin", "windows"],
                adapter_class=adapter.__class__.__name__ if adapter else None,
                integration_level=cat["integration_level"],
                parameter_ref=param_ref,
                risk_level=cat["risk_level"],
                default_timeout=adapter.default_timeout if adapter else 300,
            )
            self._definitions[tool_id] = defn

    def register_adapter(self, adapter: BaseToolAdapter) -> None:
        self._adapters[adapter.id] = adapter
        logger.debug(f"Registered tool adapter: {adapter.id}")

    def get_adapter(self, tool_id: str) -> BaseToolAdapter | None:
        adapter = self._adapters.get(tool_id)
        if not adapter:
            if tool_id == "ffuf":
                adapter = FfufAdapter()
            elif tool_id == "gau":
                adapter = GauAdapter()
        if adapter:
            adapter.refresh_installation_status()
        return adapter

    @property
    def tool_definitions(self) -> dict[str, ToolDefinition]:
        return self._definitions

    def register_definition(self, definition: ToolDefinition) -> None:
        if definition.id in self._definitions:
            raise ValueError(f"Tool definition with ID '{definition.id}' is already registered")
        self._definitions[definition.id] = definition

    def get_tool_definition(self, tool_id: str) -> ToolDefinition | None:
        return self._definitions.get(tool_id)

    def check_health(
        self,
        tool_id: str,
        refresh: bool = False,
        custom_path: str | None = None,
    ) -> ToolHealthReport | None:
        """Evaluate the multi-dimensional health and execution readiness of a specific tool."""
        if not refresh and tool_id in self._health_cache:
            return self._health_cache[tool_id]

        defn = self._definitions.get(tool_id)
        if not defn:
            return None

        adapter = self.get_adapter(tool_id)
        report = ToolHealthManager.evaluate_tool_health(
            definition=defn,
            adapter_instance=adapter,
            custom_path=custom_path,
        )
        self._health_cache[tool_id] = report
        return report

    def check_all_health(self, refresh: bool = False) -> dict[str, ToolHealthReport]:
        """Run health checks across all registered tools."""
        results: dict[str, ToolHealthReport] = {}
        for tool_id in self._definitions:
            report = self.check_health(tool_id, refresh=refresh)
            if report:
                results[tool_id] = report
        return results

    def get_capability_matrix(self) -> dict[str, dict[str, Any]]:
        """Return runtime capability matrix reflecting native vs fallback capabilities."""
        matrix: dict[str, dict[str, Any]] = {}
        for tool_id, meta in TOOL_CAPABILITY_MATRIX.items():
            adapter = self.get_adapter(tool_id)
            installed = False
            path = None
            version = None
            if adapter:
                installed, path, version = adapter.refresh_installation_status()

            fallback_avail = meta["fallback_available"]
            exec_mode = "native" if installed else ("fallback" if fallback_avail else "unavailable")
            cap_level = "full" if installed else ("reduced" if fallback_avail else "none")

            matrix[tool_id] = {
                **meta,
                "tool": tool_id,
                "installed": installed,
                "native": installed,
                "fallback": fallback_avail,
                "capability": cap_level,
                "active_mode": exec_mode,
                "version": version,
                "executable_path": path,
                "last_verified": datetime.now(timezone.utc).isoformat(),
                "execution_mode": exec_mode,
                "capability_level": cap_level,
                "tested": True,
            }
        return matrix

    def list_tools(self, include_previews: bool = True) -> list[dict]:
        """Return catalog of all tools with live multi-dimensional health and status metadata."""
        catalog = []

        # 1. Registered Adapters (Level 5)
        for adapter in self._adapters.values():
            tool_id = adapter.id
            cat = FULL_TOOL_CATALOG.get(tool_id, {})
            meta = TOOL_CAPABILITY_MATRIX.get(tool_id, {})
            defn = self._definitions.get(tool_id)

            health = self.check_health(tool_id)
            installed = (health.installation_status == InstallationStatus.INSTALLED) if health else adapter.is_installed
            path = health.resolved_path if health else adapter.metadata.executable_path
            version = health.detected_version if health else adapter.metadata.version

            fallback_avail = meta.get("fallback_available", False)
            exec_mode = "native" if installed else ("fallback" if fallback_avail else "unavailable")
            cap_level = "full" if installed else ("reduced" if fallback_avail else "none")

            param_ref = defn.parameter_ref if defn else None

            catalog.append(
                {
                    "id": adapter.id,
                    "name": adapter.name,
                    "category": adapter.category,
                    "description": adapter.metadata.description,
                    "binary": adapter.metadata.binary,
                    "installed": installed,
                    "executable_path": path,
                    "version": version,
                    "install_command": adapter.metadata.install_command,
                    "documentation_url": adapter.metadata.documentation_url,
                    "risk_level": adapter.metadata.risk_level,
                    "default_timeout": adapter.default_timeout,
                    "status": "INSTALLED" if installed else "MISSING",
                    "execution_mode": exec_mode,
                    "capability_level": cap_level,
                    "fallback_available": fallback_avail,
                    "adapter_registered": True,
                    "integration_level": "level_5_adapter",
                    "execution_capability": "executable",
                    "required_arguments": cat.get("required_arguments", ["target"]),
                    "scope_requirements": cat.get("scope_requirements", ["domain"]),
                    "output_type": cat.get("output_type", "findings"),
                    # Stage 4 Enhanced Status Model
                    "installation_status": health.installation_status.value if health else ("installed" if installed else "missing"),
                    "version_status": health.version_status.value if health else ("compatible" if version else "unknown"),
                    "health_status": health.overall_health.value if health else "unknown",
                    "execution_readiness": health.execution_readiness.value if health else ("ready" if installed else "blocked"),
                    "integration_status": "complete" if tool_id != "nuclei" else "retired",
                    "is_retired": bool(getattr(adapter, "is_retired", False) or cat.get("category") == "retired"),
                    "policy_status": "retired" if (getattr(adapter, "is_retired", False) or cat.get("category") == "retired") else "active",
                    "parameter_coverage": "retired" if tool_id == "nuclei" else "partial",
                    "dashboard_integration": "complete" if tool_id == "nmap" else "partial",
                    "parameter_registry_id": param_ref.registry_id if param_ref else f"{tool_id}_parameters",
                    "total_parameters": param_ref.total_parameters if param_ref else cat.get("total_parameters", 0),
                    "last_checked": health.last_checked if health else datetime.now(timezone.utc).isoformat(),
                }
            )

        # 2. Preview Tools (Level 1)
        if include_previews:
            for tool_id, cat_info in FULL_TOOL_CATALOG.items():
                if tool_id in self._adapters:
                    continue

                defn = self._definitions.get(tool_id)
                health = self.check_health(tool_id)

                installed = (health.installation_status == InstallationStatus.INSTALLED) if health else False
                bin_path = health.resolved_path if health else shutil.which(cat_info["binary"])
                version = health.detected_version if health else None
                param_ref = defn.parameter_ref if defn else None

                catalog.append(
                    {
                        "id": tool_id,
                        "name": cat_info["name"],
                        "category": cat_info["category"],
                        "description": cat_info["description"],
                        "binary": cat_info["binary"],
                        "installed": installed or (bin_path is not None),
                        "executable_path": bin_path,
                        "version": version,
                        "install_command": cat_info["install_command"],
                        "documentation_url": cat_info["documentation_url"],
                        "risk_level": cat_info["risk_level"],
                        "default_timeout": 300,
                        "status": "INSTALLED" if (installed or bin_path) else "MISSING",
                        "execution_mode": "unavailable",
                        "capability_level": "none",
                        "fallback_available": False,
                        "adapter_registered": False,
                        "integration_level": "level_1_preview",
                        "execution_capability": "preview",
                        "required_arguments": cat_info.get("required_arguments", ["target"]),
                        "scope_requirements": cat_info.get("scope_requirements", ["domain"]),
                        "output_type": cat_info.get("output_type", "findings"),
                        # Stage 4 Enhanced Status Model
                        "installation_status": health.installation_status.value if health else ("installed" if bin_path else "missing"),
                        "version_status": health.version_status.value if health else "missing",
                        "health_status": health.overall_health.value if health else ("warning" if bin_path else "unhealthy"),
                        "execution_readiness": "requires_configuration" if (installed or bin_path) else "blocked",
                        "integration_status": "retired" if cat_info.get("category") == "retired" else "adapter_missing",
                        "is_retired": cat_info.get("category") == "retired",
                        "policy_status": "retired" if cat_info.get("category") == "retired" else "active",
                        "parameter_coverage": "retired" if cat_info.get("category") == "retired" else "unverified",
                        "dashboard_integration": "missing",
                        "parameter_registry_id": param_ref.registry_id if param_ref else f"{tool_id}_parameters",
                        "total_parameters": param_ref.total_parameters if param_ref else cat_info.get("total_parameters", 0),
                        "last_checked": health.last_checked if health else datetime.now(timezone.utc).isoformat(),
                    }
                )

        return catalog

    def get_full_catalog(self) -> dict[str, dict[str, Any]]:
        return FULL_TOOL_CATALOG

    def export_inventory(self) -> dict[str, Any]:
        """Export comprehensive machine-readable tool inventory."""
        tools = self.list_tools(include_previews=True)
        installed_count = sum(1 for t in tools if t.get("installed"))
        ready_count = sum(1 for t in tools if t.get("execution_readiness") == "ready")
        return {
            "version": "3.0.0",
            "schema_version": "3.0.0",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_tools": len(tools),
            "installed_tools": installed_count,
            "ready_tools": ready_count,
            "registered_adapters": len(self._adapters),
            "active_adapters": sum(
                1 for a in self._adapters.values() if not getattr(a, "is_retired", False)
            ),
            "retired_tools": sum(1 for t in tools if t.get("is_retired")),
            "tools": tools,
        }

    # ── Stage 42 Unified Tool Health, Compatibility & Update Extensions ────────────

    def get_unified_tool_inventory(
        self,
        *,
        category: str | None = None,
        tool_type: str | None = None,
        search: str | None = None,
    ) -> list[dict[str, Any]]:
        """Expose unified Stage 42 inventory across binaries, Stage 23 utilities & Stage 40/41 providers."""
        from reconx.core.tool_health.service import tool_health_service

        return [
            e.model_dump(mode="json")
            for e in tool_health_service.list_catalog(category=category, tool_type=tool_type, search=search)
        ]

    def run_stage42_health_audit(self, **kwargs) -> dict[str, Any]:
        """Run Stage 42 12-dimension health, discovery, compatibility, dependency & update audit."""
        from reconx.core.tool_health.service import tool_health_service

        return tool_health_service.run_health_audit(**kwargs).model_dump(mode="json")

    def check_parameter_compatibility(
        self,
        tool_id: str,
        options: dict[str, Any] | None = None,
        installed_version: str | None = None,
    ) -> dict[str, Any]:
        """Validate tool parameters against detected/installed binary version constraints."""
        from reconx.core.tool_health.service import tool_health_service

        return tool_health_service.check_parameter_compatibility(
            tool_id, options=options, installed_version=installed_version
        )

    def get_stage42_summary(self) -> dict[str, Any]:
        """Return latest persisted Stage 42 overview KPI counts."""
        from reconx.core.tool_health.service import tool_health_service

        return tool_health_service.dashboard_overview_summary()


# Global authoritative tool registry instance
tool_registry = ToolRegistry()
