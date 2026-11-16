import logging
from datetime import datetime, timezone
from typing import Any

from reconx.core.tools.adapters import (
    DnsxAdapter,
    GobusterAdapter,
    HttpxAdapter,
    KatanaAdapter,
    NmapAdapter,
    NucleiAdapter,
    SubfinderAdapter,
)
from reconx.core.tools.base import BaseToolAdapter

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
        "risk_level": "medium",
        "description": "Network exploration tool and security / port scanner",
        "install_command": "sudo apt install nmap",
        "documentation_url": "https://nmap.org",
    },
    "gobuster": {
        "id": "gobuster",
        "name": "Gobuster Directory Fuzzer",
        "category": "content_discovery",
        "binary": "gobuster",
        "adapter_registered": True,
        "integration_level": "level_5_adapter",
        "execution_capability": "executable",
        "required_arguments": ["target"],
        "scope_requirements": ["url", "domain", "subdomain"],
        "output_type": "endpoints",
        "risk_level": "medium",
        "description": "Directory/file & DNS busting tool written in Go",
        "install_command": "go install github.com/OJ/gobuster/v3@latest",
        "documentation_url": "https://github.com/OJ/gobuster",
    },
    "nuclei": {
        "id": "nuclei",
        "name": "Nuclei (Retired)",
        "category": "retired",
        "binary": "nuclei",
        "adapter_registered": True,
        "integration_level": "retired",
        "execution_capability": "retired",
        "required_arguments": ["target"],
        "scope_requirements": ["domain", "url"],
        "output_type": "none",
        "risk_level": "retired",
        "description": "Retired from ReconX: vulnerability scanners and exploit tools are excluded from pure reconnaissance platform.",
        "install_command": "none (retired)",
        "documentation_url": "https://github.com/projectdiscovery/nuclei",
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
        "scope_requirements": ["url", "domain", "subdomain"],
        "output_type": "endpoints",
        "risk_level": "safe",
        "description": "Next-generation crawling and spidering framework",
        "install_command": "go install github.com/projectdiscovery/katana/cmd/katana@latest",
        "documentation_url": "https://github.com/projectdiscovery/katana",
    },
    # 16 Level 1 Roadmap Preview Specifications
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
        "risk_level": "safe",
        "description": "In-depth Attack Surface Mapping and Asset Discovery by OWASP",
        "install_command": "go install -v github.com/owasp-amass/amass/v4/...@master",
        "documentation_url": "https://github.com/owasp-amass/amass",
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
        "description": "The fastest and cross-platform subdomain enumerator",
        "install_command": "cargo install findomain",
        "documentation_url": "https://github.com/Findomain/Findomain",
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
        "description": "ProjectDiscovery Chaos API client for active bug bounty data",
        "install_command": "go install -v github.com/projectdiscovery/chaos-client/cmd/chaos@latest",
        "documentation_url": "https://github.com/projectdiscovery/chaos-client",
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
        "risk_level": "high",
        "description": "TCP port scanner, spews SYN packets asynchronously",
        "install_command": "sudo apt install masscan",
        "documentation_url": "https://github.com/robertdavidgraham/masscan",
    },
    "naabu": {
        "id": "naabu",
        "name": "Naabu",
        "category": "portscan",
        "binary": "naabu",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["domain", "ip"],
        "output_type": "open_ports",
        "risk_level": "medium",
        "description": "Fast port scanner written in Go with SYN/CONNECT scan",
        "install_command": "go install -v github.com/projectdiscovery/naabu/v2/cmd/naabu@latest",
        "documentation_url": "https://github.com/projectdiscovery/naabu",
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
        "output_type": "osint_emails_subdomains",
        "risk_level": "safe",
        "description": "E-mails, subdomains and names Harvester",
        "install_command": "pip install theHarvester",
        "documentation_url": "https://github.com/laramies/theHarvester",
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
        "output_type": "host_intelligence",
        "risk_level": "safe",
        "description": "Command-line interface to the Shodan search engine",
        "install_command": "pip install shodan",
        "documentation_url": "https://cli.shodan.io",
    },
    "nikto": {
        "id": "nikto",
        "name": "Nikto (Retired)",
        "category": "retired",
        "binary": "nikto",
        "adapter_registered": False,
        "integration_level": "retired",
        "execution_capability": "retired",
        "required_arguments": ["target"],
        "scope_requirements": ["url"],
        "output_type": "none",
        "risk_level": "retired",
        "description": "Retired from ReconX: web vulnerability scanners are excluded from pure reconnaissance platform.",
        "install_command": "none (retired)",
        "documentation_url": "https://cirt.net/Nikto2",
    },
    "searchsploit": {
        "id": "searchsploit",
        "name": "Searchsploit (Retired)",
        "category": "retired",
        "binary": "searchsploit",
        "adapter_registered": False,
        "integration_level": "retired",
        "execution_capability": "retired",
        "required_arguments": ["target"],
        "scope_requirements": ["service_string"],
        "output_type": "none",
        "risk_level": "retired",
        "description": "Retired from ReconX: exploit search tools are excluded from pure reconnaissance platform.",
        "install_command": "none (retired)",
        "documentation_url": "https://www.exploit-db.com/searchsploit",
    },
    "vulners": {
        "id": "vulners",
        "name": "Vulners (Retired)",
        "category": "retired",
        "binary": "vulners-cli",
        "adapter_registered": False,
        "integration_level": "retired",
        "execution_capability": "retired",
        "required_arguments": ["target"],
        "scope_requirements": ["software_version"],
        "output_type": "none",
        "risk_level": "retired",
        "description": "Retired from ReconX: vulnerability scoring engines are excluded from pure reconnaissance platform.",
        "install_command": "none (retired)",
        "documentation_url": "https://vulners.com",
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
        "scope_requirements": ["domain", "url", "ip"],
        "output_type": "tls_ciphers",
        "risk_level": "safe",
        "description": "Tests SSL/TLS enabled services to discover supported cipher suites and certificates",
        "install_command": "sudo apt install sslscan",
        "documentation_url": "https://github.com/rbsec/sslscan",
    },
    "wpscan": {
        "id": "wpscan",
        "name": "WPScan (Retired)",
        "category": "retired",
        "binary": "wpscan",
        "adapter_registered": False,
        "integration_level": "retired",
        "execution_capability": "retired",
        "required_arguments": ["target"],
        "scope_requirements": ["url"],
        "output_type": "none",
        "risk_level": "retired",
        "description": "Retired from ReconX: vulnerability scanners are excluded from pure reconnaissance platform.",
        "install_command": "none (retired)",
        "documentation_url": "https://wpscan.com/wordpress-security-scanner",
    },
    "ffuf": {
        "id": "ffuf",
        "name": "FFUF Fuzzer",
        "category": "content_discovery",
        "binary": "ffuf",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["url"],
        "output_type": "endpoints",
        "risk_level": "medium",
        "description": "Fast web fuzzer written in Go",
        "install_command": "go install github.com/ffuf/ffuf/v2@latest",
        "documentation_url": "https://github.com/ffuf/ffuf",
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
        "output_type": "historical_endpoints",
        "risk_level": "safe",
        "description": "Fetch known URLs from the Wayback Machine for a domain",
        "install_command": "go install github.com/tomnomnom/waybackurls@latest",
        "documentation_url": "https://github.com/tomnomnom/waybackurls",
    },
    "gau": {
        "id": "gau",
        "name": "GetAllUrls (gau)",
        "category": "content_discovery",
        "binary": "gau",
        "adapter_registered": False,
        "integration_level": "level_1_preview",
        "execution_capability": "preview",
        "required_arguments": ["target"],
        "scope_requirements": ["domain"],
        "output_type": "historical_endpoints",
        "risk_level": "safe",
        "description": "Fetch known URLs from AlienVault's OTX, Wayback Machine, and Common Crawl",
        "install_command": "go install github.com/lc/gau/v2/cmd/gau@latest",
        "documentation_url": "https://github.com/lc/gau",
    },
}


class ToolRegistry:
    """Central registry for discovering, inspecting, and managing security tools."""

    def __init__(self):
        self._adapters: dict[str, BaseToolAdapter] = {}
        self._register_default_adapters()

    def _register_default_adapters(self) -> None:
        adapters: list[BaseToolAdapter] = [
            SubfinderAdapter(),
            DnsxAdapter(),
            HttpxAdapter(),
            NmapAdapter(),
            GobusterAdapter(),
            NucleiAdapter(),
            KatanaAdapter(),
        ]
        for a in adapters:
            self.register_adapter(a)

    def register_adapter(self, adapter: BaseToolAdapter) -> None:
        self._adapters[adapter.id] = adapter
        logger.debug(f"Registered tool adapter: {adapter.id}")

    def get_adapter(self, tool_id: str) -> BaseToolAdapter | None:
        return self._adapters.get(tool_id)

    def get_capability_matrix(self) -> dict[str, dict[str, Any]]:
        """Return runtime capability matrix reflecting native vs fallback capabilities."""
        matrix: dict[str, dict[str, Any]] = {}
        for tool_id, meta in TOOL_CAPABILITY_MATRIX.items():
            adapter = self.get_adapter(tool_id)
            installed = False
            if adapter:
                installed, _, _ = adapter.refresh_installation_status()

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
                "version": (adapter.metadata.version if adapter and installed else None),
                "last_verified": datetime.now(timezone.utc).isoformat(),
                "execution_mode": exec_mode,
                "capability_level": cap_level,
                "tested": True,
            }
        return matrix

    def list_tools(self, include_previews: bool = True) -> list[dict]:
        """Return catalog of all tools with live installation health status."""
        import shutil
        catalog = []
        for adapter in self._adapters.values():
            installed, path, version = adapter.refresh_installation_status()
            meta = TOOL_CAPABILITY_MATRIX.get(adapter.id, {})
            cat = FULL_TOOL_CATALOG.get(adapter.id, {})
            fallback_avail = meta.get("fallback_available", False)
            exec_mode = "native" if installed else ("fallback" if fallback_avail else "unavailable")
            cap_level = "full" if installed else ("reduced" if fallback_avail else "none")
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
                }
            )

        if include_previews:
            for tool_id, cat_info in FULL_TOOL_CATALOG.items():
                if tool_id in self._adapters:
                    continue
                bin_path = shutil.which(cat_info["binary"])
                installed = bin_path is not None
                catalog.append(
                    {
                        "id": tool_id,
                        "name": cat_info["name"],
                        "category": cat_info["category"],
                        "description": cat_info["description"],
                        "binary": cat_info["binary"],
                        "installed": installed,
                        "executable_path": bin_path,
                        "version": None,
                        "install_command": cat_info["install_command"],
                        "documentation_url": cat_info["documentation_url"],
                        "risk_level": cat_info["risk_level"],
                        "default_timeout": 300,
                        "status": "INSTALLED" if installed else "MISSING",
                        "execution_mode": "unavailable",
                        "capability_level": "none",
                        "fallback_available": False,
                        "adapter_registered": False,
                        "integration_level": "level_1_preview",
                        "execution_capability": "preview",
                        "required_arguments": cat_info.get("required_arguments", ["target"]),
                        "scope_requirements": cat_info.get("scope_requirements", ["domain"]),
                        "output_type": cat_info.get("output_type", "findings"),
                    }
                )
        return catalog

    def get_full_catalog(self) -> dict[str, dict[str, Any]]:
        return FULL_TOOL_CATALOG


# Global tool registry instance
tool_registry = ToolRegistry()
