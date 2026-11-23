"""
ReconX Stage 23 — Comprehensive Network Tool Inventory & Execution Readiness.
Discovers and tracks installation paths, versions, execution readiness, and capabilities
for all adopted and evaluated network reconnaissance tools.
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
from typing import Dict, List, Optional

from reconx.core.network_config.models import (
    ExecutionReadiness,
    NetworkToolCategory,
    NetworkToolInventoryItem,
)

logger = logging.getLogger(__name__)


class NetworkToolInventory:
    """Authoritative inventory manager for network tools."""

    def __init__(self) -> None:
        self._inventory: Dict[str, NetworkToolInventoryItem] = {}
        self._initialize_inventory()
        self.refresh_environment()

    def _initialize_inventory(self) -> None:
        """Register the comprehensive network tool inventory."""
        # 1. Port Discovery Tools
        self._inventory["nmap"] = NetworkToolInventoryItem(
            tool_id="nmap",
            name="Nmap Network Mapper",
            category=NetworkToolCategory.PORT_DISCOVERY,
            discovery_method="SYSTEM_PATH",
            documentation_url="https://nmap.org/book/man.html",
            license="Nmap Public Source License (NPSL)",
            adapter_class="reconx.core.ports.nmap_prober.NmapPortProber",
            output_formats=["normal", "xml", "grepable"],
            compatibility_notes="Host OS nmap package with SYN, Connect, UDP, and service detection capabilities.",
        )
        self._inventory["naabu"] = NetworkToolInventoryItem(
            tool_id="naabu",
            name="ProjectDiscovery Naabu",
            category=NetworkToolCategory.PORT_DISCOVERY,
            discovery_method="GO_BIN_OR_LOCAL",
            documentation_url="https://github.com/projectdiscovery/naabu",
            license="MIT",
            adapter_class="reconx.core.ports.naabu_prober.NaabuPortProber",
            output_formats=["json", "text"],
            compatibility_notes="High-speed SYN/Connect scanner; falls back to Nmap/NativeSocket when binary is absent.",
        )
        self._inventory["rustscan"] = NetworkToolInventoryItem(
            tool_id="rustscan",
            name="RustScan Port Scanner",
            category=NetworkToolCategory.PORT_DISCOVERY,
            discovery_method="SYSTEM_PATH",
            documentation_url="https://github.com/RustScan/RustScan",
            license="GPL-3.0",
            adapter_class="reconx.core.ports.prober.RustScanAdapter",
            output_formats=["json", "text"],
            compatibility_notes="Asynchronous adaptive port scanner candidate; preview status.",
        )
        self._inventory["masscan"] = NetworkToolInventoryItem(
            tool_id="masscan",
            name="Masscan TCP Port Scanner",
            category=NetworkToolCategory.PORT_DISCOVERY,
            discovery_method="SYSTEM_PATH",
            documentation_url="https://github.com/robertdavidgraham/masscan",
            license="AGPL-3.0",
            adapter_class="reconx.core.ports.prober.MasscanAdapter",
            output_formats=["json", "text", "binary"],
            compatibility_notes="High-rate asynchronous port scanner candidate; preview status.",
        )
        self._inventory["native_socket"] = NetworkToolInventoryItem(
            tool_id="native_socket",
            name="ReconX Native Socket Prober",
            category=NetworkToolCategory.PORT_DISCOVERY,
            installed_version="3.0.0",
            executable_path="python:internal",
            discovery_method="BUILTIN_PYTHON",
            license="Proprietary / ReconX Core",
            adapter_class="reconx.core.ports.prober.NativeSocketProber",
            readiness=ExecutionReadiness.INSTALLED_ACTIVE,
            output_formats=["json"],
            compatibility_notes="Pure Python non-root TCP Connect prober with zero external runtime dependencies.",
        )

        # 2. Service & Version Detection Tools
        self._inventory["native_service"] = NetworkToolInventoryItem(
            tool_id="native_service",
            name="ReconX Native Service Recognizer",
            category=NetworkToolCategory.SERVICE_DETECTION,
            installed_version="3.0.0",
            executable_path="python:internal",
            discovery_method="BUILTIN_PYTHON",
            license="Proprietary / ReconX Core",
            adapter_class="reconx.core.services.service.ServiceIdentificationService",
            readiness=ExecutionReadiness.INSTALLED_ACTIVE,
            output_formats=["json"],
            compatibility_notes="Multi-protocol banner recognizer supporting HTTP, SSH, SMTP, DNS, TLS, Redis, MySQL, and generic services.",
        )
        self._inventory["native_banner"] = NetworkToolInventoryItem(
            tool_id="native_banner",
            name="ReconX Banner & Version Intelligence",
            category=NetworkToolCategory.VERSION_INTELLIGENCE,
            installed_version="3.0.0",
            executable_path="python:internal",
            discovery_method="BUILTIN_PYTHON",
            license="Proprietary / ReconX Core",
            adapter_class="reconx.core.versions.service.VersionIntelligenceService",
            readiness=ExecutionReadiness.INSTALLED_ACTIVE,
            output_formats=["json"],
            compatibility_notes="Regex fingerprint registry with CPE generation and version normalization.",
        )
        self._inventory["zgrab2"] = NetworkToolInventoryItem(
            tool_id="zgrab2",
            name="ZGrab2 Application Banner Grabber",
            category=NetworkToolCategory.SERVICE_DETECTION,
            discovery_method="SYSTEM_PATH",
            documentation_url="https://github.com/zmap/zgrab2",
            license="Apache-2.0",
            adapter_class="reconx.core.services.zgrab_detector.ZGrabServiceDetector",
            output_formats=["json"],
            compatibility_notes="Application layer handshake grabber; falls back to native protocol recognizer.",
        )

        # 3. TLS Intelligence Tools
        self._inventory["openssl"] = NetworkToolInventoryItem(
            tool_id="openssl",
            name="OpenSSL Cryptographic CLI",
            category=NetworkToolCategory.TLS_INTELLIGENCE,
            discovery_method="SYSTEM_PATH",
            documentation_url="https://www.openssl.org/docs/manmaster/man1/openssl-s_client.html",
            license="Apache-2.0",
            adapter_class="reconx.core.tls.adapters.openssl_adapter.OpenSSLAdapter",
            output_formats=["text"],
            compatibility_notes="Standard system TLS testing tool for certificate extraction, STARTTLS, and cipher verification.",
        )
        self._inventory["native_tls"] = NetworkToolInventoryItem(
            tool_id="native_tls",
            name="ReconX Native TLS Collector",
            category=NetworkToolCategory.TLS_INTELLIGENCE,
            installed_version="3.0.0",
            executable_path="python:internal",
            discovery_method="BUILTIN_PYTHON",
            license="Proprietary / ReconX Core",
            adapter_class="reconx.core.tls.collector.NativeTLSCollector",
            readiness=ExecutionReadiness.INSTALLED_ACTIVE,
            output_formats=["json"],
            compatibility_notes="Direct Python ssl.SSLSocket collector with ALPN, cipher suite, OCSP, and certificate chain parsing.",
        )
        self._inventory["sslscan"] = NetworkToolInventoryItem(
            tool_id="sslscan",
            name="SSLScan TLS Prober",
            category=NetworkToolCategory.TLS_INTELLIGENCE,
            discovery_method="SYSTEM_PATH",
            documentation_url="https://github.com/rbsec/sslscan",
            license="GPL-3.0",
            adapter_class="reconx.core.tls.adapters.sslscan_adapter.SSLScanAdapter",
            output_formats=["xml", "text"],
            compatibility_notes="TLS configuration and cipher suite scanner candidate; preview status.",
        )
        self._inventory["testssl"] = NetworkToolInventoryItem(
            tool_id="testssl",
            name="testssl.sh TLS Auditor",
            category=NetworkToolCategory.TLS_INTELLIGENCE,
            discovery_method="SYSTEM_PATH",
            documentation_url="https://testssl.sh/",
            license="GPL-2.0",
            adapter_class="reconx.core.tls.adapters.testssl_adapter.TestSSLAdapter",
            output_formats=["json", "html"],
            compatibility_notes="Deep TLS audit script candidate; preview status.",
        )
        self._inventory["tlsx"] = NetworkToolInventoryItem(
            tool_id="tlsx",
            name="ProjectDiscovery tlsx",
            category=NetworkToolCategory.TLS_INTELLIGENCE,
            discovery_method="GO_BIN_OR_LOCAL",
            documentation_url="https://github.com/projectdiscovery/tlsx",
            license="MIT",
            adapter_class="reconx.core.tls.adapters.tlsx_adapter.TLSXAdapter",
            output_formats=["json"],
            compatibility_notes="High-speed TLS data collection prober; preview status.",
        )

        # 4. DNS & Network Support Tools
        self._inventory["dnsx"] = NetworkToolInventoryItem(
            tool_id="dnsx",
            name="ProjectDiscovery dnsx",
            category=NetworkToolCategory.DNS_SUPPORT,
            discovery_method="LOCAL_BIN",
            documentation_url="https://github.com/projectdiscovery/dnsx",
            license="MIT",
            adapter_class="reconx.core.dns.bulk.BulkResolutionEngine",
            output_formats=["json", "text"],
            compatibility_notes="Fast multi-purpose DNS toolkit for resolution, wildcard filtering, and PTR lookups.",
        )
        self._inventory["httpx"] = NetworkToolInventoryItem(
            tool_id="httpx",
            name="ProjectDiscovery httpx",
            category=NetworkToolCategory.DNS_SUPPORT,
            discovery_method="GO_BIN",
            documentation_url="https://github.com/projectdiscovery/httpx",
            license="MIT",
            adapter_class="reconx.core.execution.adapter.UniversalToolAdapter",
            output_formats=["json", "text"],
            compatibility_notes="Fast and multi-purpose HTTP probe with TLS, title, tech-detect, and status capabilities.",
        )

    def refresh_environment(self) -> None:
        """Scan system PATH, ~/.local/bin, and ~/go/bin for installed executables and versions."""
        search_paths = [
            "/usr/bin",
            "/usr/local/bin",
            os.path.expanduser("~/.local/bin"),
            os.path.expanduser("~/go/bin"),
        ]

        for tool_id, item in self._inventory.items():
            if item.readiness == ExecutionReadiness.INSTALLED_ACTIVE and item.executable_path == "python:internal":
                continue

            # Look up binary on PATH or custom search paths
            bin_name = item.tool_id
            if bin_name == "testssl":
                bin_name = "testssl.sh"

            found_path = shutil.which(bin_name)
            if not found_path:
                for p in search_paths:
                    candidate = os.path.join(p, bin_name)
                    if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                        found_path = candidate
                        break

            if found_path:
                item.executable_path = found_path
                item.readiness = ExecutionReadiness.INSTALLED_ACTIVE
                # Detect version
                item.installed_version = self._detect_tool_version(found_path, tool_id)
            else:
                item.executable_path = None
                item.readiness = ExecutionReadiness.PREVIEW_FALLBACK if item.category in (
                    NetworkToolCategory.PORT_DISCOVERY,
                    NetworkToolCategory.TLS_INTELLIGENCE,
                ) else ExecutionReadiness.NOT_INSTALLED

    def _detect_tool_version(self, path: str, tool_id: str) -> str:
        """Execute version check for an installed binary."""
        try:
            flag = "--version"
            if tool_id == "openssl":
                flag = "version"
            elif tool_id in ("dnsx", "httpx", "naabu", "tlsx"):
                flag = "-version"

            res = subprocess.run(
                [path, flag],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=3.0,
            )
            out = res.stdout.strip()
            # Parse version string
            if "Nmap version" in out:
                # "Nmap version 7.94SVN ( https://nmap.org )"
                parts = out.split()
                if len(parts) >= 3:
                    return parts[2]
            elif "OpenSSL" in out:
                # "OpenSSL 3.0.13 30 Jan 2024"
                parts = out.split()
                if len(parts) >= 2:
                    return parts[1]
            elif "Current Version:" in out:
                # ProjectDiscovery format
                for line in out.splitlines():
                    if "Current Version:" in line:
                        return line.split("Current Version:")[-1].strip()
            # Fallback to first line
            first_line = out.splitlines()[0] if out.splitlines() else "detected"
            return first_line[:32]
        except Exception as e:
            logger.debug("Failed to detect version for %s: %s", tool_id, e)
            return "detected"

    def get_tool(self, tool_id: str) -> Optional[NetworkToolInventoryItem]:
        """Retrieve inventory record for a tool."""
        return self._inventory.get(tool_id)

    def list_tools(
        self,
        category: Optional[NetworkToolCategory] = None,
        installed_only: bool = False,
    ) -> List[NetworkToolInventoryItem]:
        """Return list of inventory tools matching filters."""
        tools = list(self._inventory.values())
        if category:
            tools = [t for t in tools if t.category == category]
        if installed_only:
            tools = [t for t in tools if t.readiness == ExecutionReadiness.INSTALLED_ACTIVE]
        return tools

    def get_execution_order_defaults(self) -> List[str]:
        """Return recommended default tool execution sequence for network workflows."""
        return [
            "nmap",             # Primary port discovery
            "native_socket",    # Non-root fallback / targeted verification
            "native_service",   # Multi-protocol service identification
            "native_banner",    # Software version & CPE fingerprinting
            "openssl",          # Standard TLS testing
            "native_tls",       # Detailed cryptographic profile & ALPN
            "dnsx",             # DNS / PTR validation
            "httpx",            # HTTP service and web header inspection
        ]


# Global singleton instance
network_tool_inventory = NetworkToolInventory()
