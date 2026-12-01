"""
ReconX Stage 42 — Unified Tool Inventory Catalogue, Compatibility Metadata & 50-Parameter Schema.

Aggregates Stage 4 ToolRegistry, Stage 23 NetworkToolInventory, host supporting utilities,
and Stage 40/41 ExternalProviderRegistry cleanly into one canonical view WITHOUT creating a
competing tool registry.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)
from reconx.core.tool_health.models import (
    ConfigValueSource,
    ResolvedConfigFlag,
    ToolCatalogEntry,
    ToolCategory,
    ToolHealthConfig,
    ToolType,
)

MANDATORY_TOOL_HEALTH_GUARDS = {
    "forbid_auto_update_or_install",
    "forbid_arbitrary_command_exec",
    "validate_executable_paths",
    "redact_credentials_and_env",
    "validate_provider_urls_ssrf",
}

STAGE42_PROFILES: Dict[str, Dict[str, Any]] = {
    "quick_local_health": {
        "description": "Fast local executable discovery, identity/version verification, 12-dimension health evaluation, adapter & dependency checks (offline, zero external calls).",
        "overrides": {
            "enable_multi_version_discovery": True,
            "enable_version_detection": True,
            "enable_functional_checks": True,
            "enable_adapter_compatibility": True,
            "enable_parameter_version_checks": True,
            "enable_dependency_audit": True,
            "enable_provider_health_check": True,
            "probe_external_provider_live": False,
            "enable_update_intelligence": False,
            "confirm_external_release_lookup": False,
        },
    },
    "deep_diagnostic_audit": {
        "description": "Exhaustive multi-path discovery, harmless diagnostic commands across all tools, full capability matrix, dependency audit & history diffing.",
        "overrides": {
            "respect_check_cache": False,
            "enable_multi_version_discovery": True,
            "enable_functional_checks": True,
            "enable_capability_matrix": True,
            "enable_history_tracking": True,
            "probe_external_provider_live": False,
            "enable_update_intelligence": False,
        },
    },
    "provider_and_update_optin": {
        "description": "Includes consented Stage 40 provider checks and official GitHub/PyPI release update checks (guidance only, never auto-updates).",
        "overrides": {
            "enable_provider_health_check": True,
            "probe_external_provider_live": True,
            "enable_update_intelligence": True,
            "confirm_external_release_lookup": True,
            "enable_advisory_collection": True,
            "enable_lifecycle_context": True,
        },
    },
    "compatibility_gate_strict": {
        "description": "Strict pre-execution compatibility gate blocking outdated, identity-mismatched, or version-gated parameter configurations.",
        "overrides": {
            "strict_compatibility_gate": True,
            "block_incompatible_execution": True,
            "require_executable_identity": True,
            "allow_ambiguous_executable": False,
            "enable_parameter_version_checks": True,
        },
    },
    "dry_run_plan_only": {
        "description": "Plans discovery search paths, diagnostic checks, and provider health checks without spawning subprocesses or outbound requests.",
        "overrides": {
            "enable_functional_checks": False,
            "probe_external_provider_live": False,
            "enable_update_intelligence": False,
        },
    },
}

_BINARY_CATEGORY_MAP: Dict[str, ToolCategory] = {
    "subfinder": ToolCategory.DOMAIN_DISCOVERY,
    "amass": ToolCategory.DOMAIN_DISCOVERY,
    "assetfinder": ToolCategory.DOMAIN_DISCOVERY,
    "findomain": ToolCategory.DOMAIN_DISCOVERY,
    "chaos": ToolCategory.DOMAIN_DISCOVERY,
    "dnsx": ToolCategory.DNS_INTELLIGENCE,
    "nmap": ToolCategory.PORT_SCANNING,
    "masscan": ToolCategory.PORT_SCANNING,
    "naabu": ToolCategory.PORT_SCANNING,
    "rustscan": ToolCategory.PORT_SCANNING,
    "httpx": ToolCategory.HTTP_WEB,
    "katana": ToolCategory.CRAWLING_URL,
    "gobuster": ToolCategory.CONTENT_DISCOVERY,
    "ffuf": ToolCategory.CONTENT_DISCOVERY,
    "gau": ToolCategory.CONTENT_DISCOVERY,
    "waybackurls": ToolCategory.CONTENT_DISCOVERY,
    "sslscan": ToolCategory.TLS_CERTIFICATE,
    "openssl": ToolCategory.TLS_CERTIFICATE,
    "testssl": ToolCategory.TLS_CERTIFICATE,
    "tlsx": ToolCategory.TLS_CERTIFICATE,
    "zgrab2": ToolCategory.SERVICE_IDENTIFICATION,
    "theharvester": ToolCategory.EXTERNAL_PROVIDER,
    "shodan": ToolCategory.EXTERNAL_PROVIDER,
    "nuclei": ToolCategory.SUPPORTING_UTILITY,
    "nikto": ToolCategory.SUPPORTING_UTILITY,
    "searchsploit": ToolCategory.SUPPORTING_UTILITY,
    "vulners": ToolCategory.SUPPORTING_UTILITY,
    "wpscan": ToolCategory.TECH_FINGERPRINTING,
}

# Exact verified release repositories/packages & version/identity compatibility metadata
_TOOL_COMPAT_SPECS: Dict[str, Dict[str, Any]] = {
    "subfinder": {
        "vendor": "ProjectDiscovery",
        "repo": "https://github.com/projectdiscovery/subfinder",
        "version_flags": ["-version"],
        "version_regex": r"v?(\d+\.\d+\.\d+)",
        "identity_marker": "subfinder|projectdiscovery|current version",
        "diagnostic_args": ["-version"],
        "min_supported": "2.6.0",
        "max_tested": "2.16.0",
        "known_incompatible": ["<2.5.0"],
        "deprecated_args": {"-oJ": "Replaced by -oJ -> -json in v2.6+"},
        "changed_args": {"-silent": "Supported across v2.5–2.16+"},
        "release_source": "github_releases",
        "release_id": "projectdiscovery/subfinder",
        "lifecycle_id": None,
        "required_deps": ["pkg:pydantic", "pkg:dnspython"],
    },
    "dnsx": {
        "vendor": "ProjectDiscovery",
        "repo": "https://github.com/projectdiscovery/dnsx",
        "version_flags": ["-version"],
        "version_regex": r"v?(\d+\.\d+\.\d+)",
        "identity_marker": "dnsx|projectdiscovery|current version",
        "diagnostic_args": ["-version"],
        "min_supported": "1.1.4",
        "max_tested": "1.3.1",
        "known_incompatible": ["<1.1.0"],
        "deprecated_args": {},
        "release_source": "github_releases",
        "release_id": "projectdiscovery/dnsx",
        "required_deps": ["pkg:dnspython"],
    },
    "httpx": {
        "vendor": "ProjectDiscovery",
        "repo": "https://github.com/projectdiscovery/httpx",
        "version_flags": ["-version"],
        "version_regex": r"(?:Current Version:\s*v?|httpx\s+v?)(\d+\.\d+\.\d+)",
        "identity_marker": "projectdiscovery|current version",
        "not_identity_marker": "Usage: httpx \\[OPTIONS\\] URL",
        "diagnostic_args": ["-version"],
        "min_supported": "1.6.0",
        "max_tested": "1.12.0",
        "known_incompatible": ["python-httpx-cli"],
        "changed_args": {"-title": "Supported PD httpx >=1.3", "-tech-detect": "PD httpx >=1.4 (-td)"},
        "release_source": "github_releases",
        "release_id": "projectdiscovery/httpx",
        "required_deps": ["pkg:httpx"],
    },
    "nmap": {
        "vendor": "Nmap Project",
        "repo": "https://github.com/nmap/nmap",
        "version_flags": ["--version"],
        "version_regex": r"Nmap version\s+(\d+\.\d+)",
        "identity_marker": "Nmap version",
        "diagnostic_args": ["--version"],
        "min_supported": "7.80",
        "max_tested": "7.95",
        "known_incompatible": ["<7.60"],
        "deprecated_args": {"-P0": "Deprecated alias; use -Pn cleanly"},
        "changed_args": {"-oX": "XML output schema stable 1.05"},
        "release_source": "github_releases",
        "release_id": "nmap/nmap",
        "required_deps": [],
    },
    "gobuster": {
        "vendor": "OJ Reeves / Gobuster",
        "repo": "https://github.com/OJ/gobuster",
        "version_flags": ["version"],
        "version_regex": r"v?(\d+\.\d+(?:\.\d+)?)",
        "identity_marker": "Gobuster|\\d+\\.\\d+",
        "diagnostic_args": ["version"],
        "min_supported": "3.5.0",
        "max_tested": "3.6.0",
        "known_incompatible": ["<3.0.0"],
        "changed_args": {"dir": "Subcommand required since v3.0"},
        "release_source": "github_releases",
        "release_id": "OJ/gobuster",
        "required_deps": [],
    },
    "katana": {
        "vendor": "ProjectDiscovery",
        "repo": "https://github.com/projectdiscovery/katana",
        "version_flags": ["-version"],
        "version_regex": r"v?(\d+\.\d+\.\d+)",
        "identity_marker": "katana|projectdiscovery|current version",
        "diagnostic_args": ["-version"],
        "min_supported": "1.0.5",
        "max_tested": "1.7.0",
        "known_incompatible": ["<1.0.0"],
        "release_source": "github_releases",
        "release_id": "projectdiscovery/katana",
        "required_deps": ["pkg:httpx"],
    },
    "ffuf": {
        "vendor": "ffuf / Joona Hoikkala",
        "repo": "https://github.com/ffuf/ffuf",
        "version_flags": ["-V"],
        "version_regex": r"ffuf version:\s*v?(\d+\.\d+\.\d+)",
        "identity_marker": "ffuf version",
        "diagnostic_args": ["-V"],
        "min_supported": "2.0.0",
        "max_tested": "2.1.0",
        "known_incompatible": ["<1.3.0"],
        "release_source": "github_releases",
        "release_id": "ffuf/ffuf",
    },
    "gau": {
        "vendor": "Corben Leo / lc",
        "repo": "https://github.com/lc/gau",
        "version_flags": ["--version"],
        "version_regex": r"v?(\d+\.\d+\.\d+)",
        "identity_marker": "gau|\\d+\\.\\d+",
        "diagnostic_args": ["--version"],
        "min_supported": "2.1.0",
        "max_tested": "2.2.4",
        "known_incompatible": ["<2.0.0"],
        "release_source": "github_releases",
        "release_id": "lc/gau",
    },
    "naabu": {
        "vendor": "ProjectDiscovery",
        "repo": "https://github.com/projectdiscovery/naabu",
        "version_flags": ["-version"],
        "version_regex": r"v?(\d+\.\d+\.\d+)",
        "identity_marker": "naabu|projectdiscovery|current version",
        "diagnostic_args": ["-version"],
        "min_supported": "2.1.0",
        "max_tested": "2.3.5",
        "release_source": "github_releases",
        "release_id": "projectdiscovery/naabu",
    },
    "openssl": {
        "vendor": "OpenSSL Project",
        "repo": "https://github.com/openssl/openssl",
        "version_flags": ["version"],
        "version_regex": r"OpenSSL\s+(\d+\.\d+\.\d+[a-z]?)",
        "identity_marker": "OpenSSL",
        "diagnostic_args": ["version"],
        "min_supported": "1.1.1",
        "max_tested": "3.5.0",
        "release_source": "github_releases",
        "release_id": "openssl/openssl",
    },
    "rustscan": {
        "vendor": "Bee / RustScan",
        "repo": "https://github.com/bee-san/RustScan",
        "version_flags": ["--version"],
        "version_regex": r"rustscan\s+v?(\d+\.\d+\.\d+)",
        "diagnostic_args": ["--version"],
        "min_supported": "2.0.0",
        "release_source": "github_releases",
        "release_id": "bee-san/RustScan",
    },
    "zgrab2": {
        "vendor": "ZMap / Censys",
        "repo": "https://github.com/zmap/zgrab2",
        "version_flags": ["--help"],
        "diagnostic_args": ["--help"],
        "release_source": "github_releases",
        "release_id": "zmap/zgrab2",
    },
    "testssl": {
        "vendor": "Dirk Wetter",
        "repo": "https://github.com/testssl/testssl.sh",
        "version_flags": ["--version"],
        "diagnostic_args": ["--version"],
        "release_source": "github_releases",
        "release_id": "testssl/testssl.sh",
    },
    "tlsx": {
        "vendor": "ProjectDiscovery",
        "repo": "https://github.com/projectdiscovery/tlsx",
        "version_flags": ["-version"],
        "diagnostic_args": ["-version"],
        "min_supported": "1.1.0",
        "release_source": "github_releases",
        "release_id": "projectdiscovery/tlsx",
    },
    "amass": {
        "vendor": "OWASP Amass",
        "repo": "https://github.com/owasp-amass/amass",
        "version_flags": ["-version"],
        "diagnostic_args": ["-version"],
        "min_supported": "4.0.0",
        "release_source": "github_releases",
        "release_id": "owasp-amass/amass",
    },
    "findomain": {
        "vendor": "Eduard Tolosa / Findomain",
        "repo": "https://github.com/Findomain/Findomain",
        "version_flags": ["--version"],
        "diagnostic_args": ["--version"],
        "release_source": "github_releases",
        "release_id": "Findomain/Findomain",
    },
    "chaos": {
        "vendor": "ProjectDiscovery",
        "repo": "https://github.com/projectdiscovery/chaos-client",
        "version_flags": ["-version"],
        "diagnostic_args": ["-version"],
        "release_source": "github_releases",
        "release_id": "projectdiscovery/chaos-client",
    },
    "theharvester": {
        "vendor": "Laramies / Christian Martorella",
        "repo": "https://github.com/laramies/theHarvester",
        "version_flags": ["-h"],
        "diagnostic_args": ["-h"],
        "release_source": "pypi_json",
        "release_id": "theHarvester",
    },
    "shodan": {
        "vendor": "Shodan",
        "repo": "https://github.com/achillean/shodan-python",
        "version_flags": ["version"],
        "diagnostic_args": ["version"],
        "release_source": "pypi_json",
        "release_id": "shodan",
    },
}


class ToolInventoryCatalogue:
    """Unified read-only view reconciling Stage 4 ToolRegistry, Stage 23 NetworkToolInventory,
    supporting host tools, and Stage 40/41 ExternalProviderRegistry."""

    def __init__(self) -> None:
        self._entries: Dict[str, ToolCatalogEntry] = {}
        self._load_all()

    def _load_all(self) -> None:
        self._entries.clear()
        self._load_stage4_binary_tools()
        self._load_stage23_additions()
        self._load_supporting_utilities()
        self._load_stage40_41_providers()

    def _load_stage4_binary_tools(self) -> None:
        from reconx.core.tools.registry import FULL_TOOL_CATALOG, tool_registry

        for tid, cat in FULL_TOOL_CATALOG.items():
            spec = _TOOL_COMPAT_SPECS.get(tid, {})
            adapter = tool_registry._adapters.get(tid) or (tool_registry.get_adapter(tid) if tid in ("ffuf", "gau") else None)
            retired = (cat.get("category") == "retired") or (cat.get("risk_level") == "retired")
            t_cat = _BINARY_CATEGORY_MAP.get(tid, ToolCategory.SUPPORTING_UTILITY)
            defn = tool_registry.get_tool_definition(tid)
            caps = list(defn.capabilities) if defn else [cat.get("output_type", "findings")]
            self._entries[tid] = ToolCatalogEntry(
                tool_id=tid,
                display_name=cat["name"],
                category=t_cat,
                tool_type=ToolType.RETIRED_TOOL if retired else ToolType.EXTERNAL_BINARY,
                vendor=spec.get("vendor", "External Open-Source"),
                official_website=cat.get("documentation_url", ""),
                documentation_url=cat.get("documentation_url", ""),
                source_repo=spec.get("repo", cat.get("documentation_url")),
                install_method="go_install" if "go install" in cat.get("install_command", "") else (
                    "pip" if "pip install" in cat.get("install_command", "") else (
                        "cargo" if "cargo install" in cat.get("install_command", "") else "system_package"
                    )
                ),
                install_guidance=cat.get("install_command", ""),
                executable_name=cat.get("binary"),
                expected_paths=["~/.local/bin", "~/go/bin", "/usr/local/bin", "/usr/bin", "/bin"],
                version_flags=spec.get("version_flags", cat.get("version_command", ["--version"])),
                version_regex=spec.get("version_regex", r"(\d+\.\d+(?:\.\d+)?)"),
                identity_marker=spec.get("identity_marker"),
                not_identity_marker=spec.get("not_identity_marker"),
                version_detection_method="cli_version_flag",
                diagnostic_args=spec.get("diagnostic_args", cat.get("version_command", ["--version"])),
                adapter_id=adapter.__class__.__name__ if adapter else None,
                adapter_implemented=(adapter is not None),
                parameter_registry_id=tid,
                required_dependencies=list(spec.get("required_deps", [])),
                optional_dependencies=[],
                supported_platforms=["linux", "darwin", "windows"],
                supported_capabilities=caps,
                min_supported_version=spec.get("min_supported", cat.get("min_version")),
                max_tested_version=spec.get("max_tested"),
                known_incompatible_versions=list(spec.get("known_incompatible", [])),
                deprecated_args=dict(spec.get("deprecated_args", {})),
                changed_args=dict(spec.get("changed_args", {})),
                release_source_type=spec.get("release_source"),
                release_identifier=spec.get("release_id"),
                lifecycle_product_id=spec.get("lifecycle_id"),
                retired=retired,
                policy_disabled_reason="Retired under ReconX non-vulnerability pure-recon policy." if retired else None,
                registration_status="retired" if retired else ("adapter_registered" if adapter else "preview_registered"),
            )

    def _load_stage23_additions(self) -> None:
        from reconx.core.network_config.inventory import network_tool_inventory

        for item in network_tool_inventory.list_tools():
            tid = item.tool_id
            if tid in self._entries:
                # Enrich existing entry with Stage 23 fallback/adapter notes
                ent = self._entries[tid]
                if "network_fallback" not in ent.supported_capabilities and "native" in str(item.adapter_class).lower():
                    ent.supported_capabilities.append("network_fallback")
                continue
            is_builtin = item.discovery_method == "BUILTIN_PYTHON"
            spec = _TOOL_COMPAT_SPECS.get(tid, {})
            t_cat = _BINARY_CATEGORY_MAP.get(tid, ToolCategory.TLS_CERTIFICATE if "tls" in tid or tid in ("openssl", "testssl", "tlsx") else ToolCategory.PORT_SCANNING)
            self._entries[tid] = ToolCatalogEntry(
                tool_id=tid,
                display_name=item.name,
                category=t_cat,
                tool_type=ToolType.NATIVE_BUILTIN if is_builtin else ToolType.EXTERNAL_BINARY,
                vendor=spec.get("vendor", "ReconX Core" if is_builtin else "Open-Source"),
                official_website=item.documentation_url or "",
                documentation_url=item.documentation_url or "",
                source_repo=spec.get("repo"),
                install_method="builtin_python" if is_builtin else "system_package",
                install_guidance="Built into ReconX Python runtime" if is_builtin else f"Install {tid} via OS/Go package manager",
                executable_name=None if is_builtin else ("testssl.sh" if tid == "testssl" else tid),
                expected_paths=[] if is_builtin else ["/usr/bin", "/usr/local/bin", "~/go/bin", "~/.local/bin"],
                version_flags=[] if is_builtin else spec.get("version_flags", ["--version"]),
                version_regex=spec.get("version_regex", r"(\d+\.\d+(?:\.\d+)?)"),
                identity_marker=spec.get("identity_marker"),
                version_detection_method="builtin_module" if is_builtin else "cli_version_flag",
                diagnostic_args=[] if is_builtin else spec.get("diagnostic_args", ["--version"]),
                adapter_id=item.adapter_class,
                adapter_implemented=True,
                parameter_registry_id=tid if tid in ("nmap", "naabu", "masscan", "dnsx", "httpx") else None,
                supported_capabilities=list(item.output_formats) or ["network_probe"],
                min_supported_version=spec.get("min_supported"),
                max_tested_version=spec.get("max_tested"),
                release_source_type=spec.get("release_source"),
                release_identifier=spec.get("release_id"),
                registration_status="stage23_registered",
            )

    def _load_supporting_utilities(self) -> None:
        utilities = [
            ToolCatalogEntry(
                tool_id="python3",
                display_name="Python 3 Runtime",
                category=ToolCategory.SUPPORTING_UTILITY,
                tool_type=ToolType.SUPPORTING_UTILITY,
                vendor="Python Software Foundation",
                official_website="https://www.python.org/",
                documentation_url="https://docs.python.org/3/",
                source_repo="https://github.com/python/cpython",
                install_method="system_python",
                install_guidance="Install Python >= 3.10 via OS package manager or pyenv",
                executable_name="python3",
                expected_paths=["/data/home/.venv/bin", "/usr/bin", "/usr/local/bin"],
                version_flags=["--version"],
                version_regex=r"Python\s+(\d+\.\d+\.\d+)",
                identity_marker="Python",
                diagnostic_args=["--version"],
                adapter_id="core.runtime.python",
                adapter_implemented=True,
                required_dependencies=["pkg:pydantic", "pkg:sqlalchemy", "pkg:fastapi", "pkg:typer"],
                supported_capabilities=["async_runtime", "fallback_engines", "cli_host"],
                min_supported_version="3.10.0",
                max_tested_version="3.13.5",
                release_source_type="python_devguide",
                release_identifier="python",
                lifecycle_product_id="python",
            ),
            ToolCatalogEntry(
                tool_id="git",
                display_name="Git VCS",
                category=ToolCategory.REPOSITORY_METADATA,
                tool_type=ToolType.SUPPORTING_UTILITY,
                vendor="Git / Software Freedom Conservancy",
                official_website="https://git-scm.com/",
                documentation_url="https://git-scm.com/doc",
                source_repo="https://github.com/git/git",
                install_method="system_package",
                install_guidance="sudo apt-get install git",
                executable_name="git",
                expected_paths=["/usr/bin", "/usr/local/bin"],
                version_flags=["--version"],
                version_regex=r"git version\s+(\d+\.\d+\.\d+)",
                identity_marker="git version",
                diagnostic_args=["--version"],
                adapter_implemented=True,
                supported_capabilities=["repo_metadata", "doctor_check"],
                min_supported_version="2.25.0",
                release_source_type="github_releases",
                release_identifier="git/git",
            ),
            ToolCatalogEntry(
                tool_id="curl",
                display_name="cURL Transfer Utility",
                category=ToolCategory.SUPPORTING_UTILITY,
                tool_type=ToolType.SUPPORTING_UTILITY,
                vendor="Daniel Stenberg / cURL",
                official_website="https://curl.se/",
                documentation_url="https://curl.se/docs/",
                source_repo="https://github.com/curl/curl",
                install_method="system_package",
                install_guidance="sudo apt-get install curl",
                executable_name="curl",
                expected_paths=["/usr/bin", "/usr/local/bin"],
                version_flags=["--version"],
                version_regex=r"curl\s+(\d+\.\d+\.\d+)",
                identity_marker="curl ",
                diagnostic_args=["--version"],
                adapter_implemented=True,
                supported_capabilities=["http_diagnostic"],
                min_supported_version="7.68.0",
                release_source_type="github_releases",
                release_identifier="curl/curl",
            ),
            ToolCatalogEntry(
                tool_id="node",
                display_name="Node.js Runtime (UI/JS Linting)",
                category=ToolCategory.JS_FRONTEND,
                tool_type=ToolType.SUPPORTING_UTILITY,
                vendor="OpenJS Foundation",
                official_website="https://nodejs.org/",
                documentation_url="https://nodejs.org/docs/latest/api/",
                source_repo="https://github.com/nodejs/node",
                install_method="system_package",
                install_guidance="Install Node.js LTS from https://nodejs.org/",
                executable_name="node",
                expected_paths=["/usr/bin", "/usr/local/bin", "~/.nvm"],
                version_flags=["--version"],
                version_regex=r"v?(\d+\.\d+\.\d+)",
                identity_marker=r"v\d+\.",
                diagnostic_args=["--version"],
                adapter_implemented=True,
                supported_capabilities=["dashboard_js_syntax_check", "js_ast_support"],
                min_supported_version="18.0.0",
                max_tested_version="22.14.0",
                release_source_type="nodejs_dist",
                release_identifier="nodejs",
                lifecycle_product_id="nodejs",
            ),
            ToolCatalogEntry(
                tool_id="alembic",
                display_name="Alembic Schema Migrator",
                category=ToolCategory.REPORTING_EVIDENCE,
                tool_type=ToolType.PYTHON_CLI,
                vendor="SQLAlchemy",
                official_website="https://alembic.sqlalchemy.org/",
                documentation_url="https://alembic.sqlalchemy.org/en/latest/",
                source_repo="https://github.com/sqlalchemy/alembic",
                install_method="pip",
                install_guidance="pip install alembic",
                executable_name="alembic",
                expected_paths=["/data/home/.venv/bin", "~/.local/bin"],
                version_flags=["--version"],
                version_regex=r"alembic\s+(\d+\.\d+\.\d+)",
                identity_marker="alembic",
                diagnostic_args=["--version"],
                adapter_implemented=True,
                required_dependencies=["pkg:sqlalchemy"],
                supported_capabilities=["sqlite_schema_migrations"],
                min_supported_version="1.12.0",
                release_source_type="pypi_json",
                release_identifier="alembic",
            ),
        ]
        for u in utilities:
            if u.tool_id not in self._entries:
                self._entries[u.tool_id] = u

    def _load_stage40_41_providers(self) -> None:
        from reconx.core.external_intel.service import external_intel_service
        from reconx.core.tech_lifecycle.providers import register_stage41_lifecycle_providers

        reg = external_intel_service.registry
        register_stage41_lifecycle_providers(reg)
        for prof in reg.list_profiles():
            pid = prof.provider_id
            key = f"provider:{pid}" if pid in self._entries else pid
            adapter = reg.get_adapter(pid)
            self._entries[key] = ToolCatalogEntry(
                tool_id=key,
                display_name=prof.display_name,
                category=ToolCategory.EXTERNAL_PROVIDER,
                tool_type=ToolType.EXTERNAL_PROVIDER,
                vendor=prof.vendor or prof.display_name,
                official_website=prof.documentation_url or prof.base_url or "",
                documentation_url=prof.documentation_url or "",
                source_repo=prof.documentation_url,
                install_method="builtin_external_provider",
                install_guidance="Built into ReconX Stage 40 ExternalProviderRegistry (enable + configure API key if required)",
                executable_name=None,
                expected_paths=[],
                version_flags=[],
                version_detection_method="provider_metadata",
                diagnostic_args=[],
                adapter_id=adapter.__class__.__name__ if adapter else None,
                adapter_implemented=(adapter is not None),
                parameter_registry_id="external_intel",
                supported_capabilities=[c.query_type.value for c in prof.capabilities] if prof.capabilities else ["passive_enrichment"],
                registration_status="stage40_provider_registered",
            )

    def refresh_from_registries(self) -> None:
        self._load_all()

    def list_entries(
        self,
        *,
        category: Optional[str] = None,
        tool_type: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[ToolCatalogEntry]:
        items = list(self._entries.values())
        if category:
            items = [e for e in items if e.category.value == category]
        if tool_type:
            items = [e for e in items if e.tool_type.value == tool_type]
        if search:
            q = search.strip().lower()
            items = [
                e for e in items
                if q in e.tool_id.lower() or q in e.display_name.lower() or q in e.vendor.lower()
            ]
        return sorted(items, key=lambda x: x.tool_id)

    def get_entry(self, tool_id: str) -> Optional[ToolCatalogEntry]:
        return self._entries.get(tool_id) or self._entries.get(f"provider:{tool_id}")


# ── Universal Parameter Registry Integration (50 Parameters: 36 Boolean / 14 Non-Boolean) ───────────

def _b(pid: str, name: str, grp: ParameterGroup, desc: str, default: bool, flag: str, *, guard: bool = False) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"tool_health.{pid}",
        tool_id="tool_health",
        name=name,
        long_flag=flag,
        param_type=ParameterType.BOOLEAN,
        control=ParameterControl.TOGGLE,
        serialization=ParameterSerialization.BOOLEAN_EXPLICIT_VALUE,
        group=grp,
        description=desc + (" [Mandatory Stage 42 safeguard; cannot be disabled]" if guard else ""),
        default=default,
        is_supported=True,
    )


def _i(pid: str, name: str, grp: ParameterGroup, desc: str, default: int, lo: float, hi: float, flag: str) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"tool_health.{pid}",
        tool_id="tool_health",
        name=name,
        long_flag=flag,
        param_type=ParameterType.INTEGER,
        control=ParameterControl.NUMBER,
        serialization=ParameterSerialization.FLAG_VALUE_SPACE,
        group=grp,
        description=desc,
        default=default,
        min_value=lo,
        max_value=hi,
        is_supported=True,
    )


def _f(pid: str, name: str, grp: ParameterGroup, desc: str, default: float, lo: float, hi: float, flag: str) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"tool_health.{pid}",
        tool_id="tool_health",
        name=name,
        long_flag=flag,
        param_type=ParameterType.DECIMAL,
        control=ParameterControl.NUMBER,
        serialization=ParameterSerialization.FLAG_VALUE_SPACE,
        group=grp,
        description=desc,
        default=default,
        min_value=lo,
        max_value=hi,
        is_supported=True,
    )


def _s(pid: str, name: str, grp: ParameterGroup, desc: str, default: Optional[str], flag: str, *, allowed: Optional[List[str]] = None) -> ParameterDefinition:
    return ParameterDefinition(
        parameter_id=f"tool_health.{pid}",
        tool_id="tool_health",
        name=name,
        long_flag=flag,
        param_type=ParameterType.ENUM if allowed else ParameterType.STRING,
        control=ParameterControl.DROPDOWN if allowed else ParameterControl.TEXT,
        serialization=ParameterSerialization.FLAG_VALUE_SPACE,
        group=grp,
        description=desc,
        default=default,
        allowed_values=allowed,
        is_supported=True,
    )


def get_stage42_parameter_schema() -> ToolParameterSchema:
    G = ParameterGroup
    params: List[ParameterDefinition] = [
        _s("profile", "Execution Profile", G.GENERAL, "Stage 42 diagnostic profile.", "quick_local_health", "--profile", allowed=list(STAGE42_PROFILES.keys())),
        _s("selected_tool_ids", "Target Tool IDs Filter", G.FILTER, "Comma-separated tool IDs to inspect.", None, "--tools"),
        _s("selected_categories", "Categories Filter", G.FILTER, "Comma-separated subset of 17 tool categories.", None, "--categories"),
        _s("platform_filter", "Platform Filter", G.FILTER, "Platform compatibility target override.", None, "--platform", allowed=["linux", "darwin", "windows"]),
        _s("release_channel_filter", "Release Channel Filter", G.FILTER, "Preferred upstream release channel.", "stable", "--channel", allowed=["stable", "lts", "rc", "beta", "all"]),
        _s("dependency_policy", "Dependency Policy", G.FILTER, "How missing optional vs required dependencies impact status.", "warn_optional_block_required", "--dep-policy", allowed=["warn_optional_block_required", "strict_block_any", "informational_only"]),
        _s("path_resolution_policy", "Executable Resolution Policy", G.DISCOVERY, "Precedence rule when multiple candidate binaries exist.", "configured_then_go_then_path", "--path-policy", allowed=["configured_then_go_then_path", "strict_explicit_only", "path_first"]),
        _s("custom_discovery_paths", "Custom Discovery Search Paths", G.DISCOVERY, "Comma-separated extra bin directories.", None, "--search-paths"),
        _b("enable_tool_health", "Enable Stage 42 Tool Health Engine", G.GENERAL, "Master switch for Stage 42 tool intelligence.", True, "--tool-health"),
        _b("include_binary_tools", "Include External Binary Scanners", G.FILTER, "Include Stage 4 & Stage 23 external CLI binaries.", True, "--inc-binaries"),
        _b("include_network_utilities", "Include Native/Network Utilities", G.FILTER, "Include TLS/port native & utility tools.", True, "--inc-network"),
        _b("include_supporting_utilities", "Include Supporting Runtimes", G.FILTER, "Include python3, git, curl, node & alembic.", True, "--inc-support"),
        _b("include_external_providers", "Include Stage 40/41 Providers", G.FILTER, "Include all registered external API providers.", True, "--inc-providers"),
        _b("include_retired_tools", "Include Retired Policy Tools", G.FILTER, "Include retired scanners explicitly labeled disabled_by_policy.", True, "--inc-retired"),
        _b("enable_multi_version_discovery", "Discover All Version Candidates", G.DISCOVERY, "Locate every candidate path rather than stopping at first hit.", True, "--multi-discovery"),
        _b("prefer_custom_then_path", "Prefer User-Configured Executable Path", G.DISCOVERY, "Honor saved th_config_settings binary path ahead of system PATH.", True, "--prefer-custom"),
        _b("require_executable_identity", "Verify Tool Identity Signature", G.PROBE, "Detect wrong binaries sharing the same name (e.g. python httpx CLI vs PD httpx).", True, "--verify-identity"),
        _b("allow_ambiguous_executable", "Allow Multiple Unselected Binaries Without Warning", G.DISCOVERY, "Suppress multi-version ambiguity warning when ON.", False, "--allow-ambiguous"),
        _b("enable_version_detection", "Detect & Normalize Installed Versions", G.PROBE, "Run safe per-tool version checks cleanly.", True, "--detect-versions"),
        _b("enable_functional_checks", "Run Harmless Functional Health Checks", G.PROBE, "Execute safe help/version checks without target arguments.", True, "--func-checks"),
        _b("enable_adapter_compatibility", "Evaluate Adapter Compatibility", G.PROBE, "Check installed version against min/max adapter compatibility.", True, "--compat-check"),
        _b("enable_parameter_version_checks", "Enforce Version-Specific Parameter Rules", G.PROBE, "Detect incompatible/deprecated flags against installed tool versions.", True, "--param-compat"),
        _b("enable_capability_matrix", "Evaluate Distinguishable Capabilities", G.PROBE, "Track tool-supports vs adapter-implements vs executable readiness.", True, "--cap-matrix"),
        _b("enable_dependency_audit", "Audit Runtime & Package Dependencies", G.PROBE, "Inspect Python packages, binaries, CA bundle, wordlists & credentials.", True, "--dep-audit"),
        _b("enable_provider_health_check", "Audit Stage 40 External Providers", G.PROBE, "Evaluate provider auth state, quotas, errors & reachability.", True, "--provider-health"),
        _b("probe_external_provider_live", "Permit Live Provider Ping (Opt-In)", G.ADVANCED, "Allow passive provider connectivity check when explicitly opted in.", False, "--probe-live-providers"),
        _b("enable_update_intelligence", "Enable Update Availability Lookups (Opt-In)", G.ADVANCED, "Check official GitHub/PyPI feeds (guidance only, zero auto-updates).", False, "--check-updates"),
        _b("confirm_external_release_lookup", "Confirm External Release Feed Query", G.ADVANCED, "Explicit operator confirmation before contacting external release APIs.", False, "--confirm-release-lookup"),
        _b("enable_advisory_collection", "Collect Release Advisories (Non-Target)", G.PROBE, "Surface breaking-change & tool security advisories cleanly isolated from target findings.", True, "--advisories"),
        _b("enable_lifecycle_context", "Attach Stage 41 Lifecycle Context", G.PROBE, "Correlate runtime/tool versions with Stage 41 lifecycle status separately from updates.", True, "--lifecycle-context"),
        _b("enable_history_tracking", "Track Longitudinal Health History & Deltas", G.PROBE, "Compute SHA-256 deltas & distinguish missing vs permission vs disabled states.", True, "--history"),
        _b("preserve_temporary_failures", "Preserve Temporary Failure States", G.ADVANCED, "Record transient/timeout errors separately from confirmed uninstall.", True, "--preserve-temp"),
        _b("strict_compatibility_gate", "Strict Compatibility Gate Mode", G.ADVANCED, "Fail readiness if version is outdated or incompatible.", False, "--strict-compat"),
        _b("block_incompatible_execution", "Block Execution When Adapter Incompatible", G.ADVANCED, "Prevent execution service from launching incompatible tool builds.", True, "--block-incompat"),
        _b("respect_check_cache", "Respect Cached Diagnostic TTL", G.TIMING, "Reuse recent health results inside cache retention window.", True, "--use-cache"),
        _b("enable_cancellation", "Allow Graceful Check Cancellation", G.TIMING, "Honor mid-run cancellation checkpoints cleanly.", True, "--allow-cancel"),
        _b("forbid_auto_update_or_install", "Forbid Automatic Installation & Upgrades", G.ADVANCED, "Never download binaries, upgrade packages, or modify PATH.", True, "--guard-no-autoupdate", guard=True),
        _b("forbid_arbitrary_command_exec", "Forbid Arbitrary Command Execution", G.ADVANCED, "Restrict execution strictly to allowlisted tool IDs & harmless checks.", True, "--guard-no-exec", guard=True),
        _b("validate_executable_paths", "Enforce Executable Path & Symlink Validation", G.ADVANCED, "Reject relative, metacharacter, traversal & non-regular files.", True, "--guard-path-check", guard=True),
        _b("redact_credentials_and_env", "Redact Credentials & Sensitive Env Vars", G.ADVANCED, "Scrub API tokens, headers, and secrets across logs, DB & exports.", True, "--guard-redact", guard=True),
        _b("validate_provider_urls_ssrf", "Enforce Outbound SSRF Allowlists", G.ADVANCED, "Allow only HTTPS official release/provider endpoints.", True, "--guard-ssrf", guard=True),
        _b("output_json", "Include JSON Export Format", G.OUTPUT, "Enable machine-readable JSON reporting.", True, "--out-json"),
        _b("output_markdown", "Include Markdown Export Format", G.OUTPUT, "Enable Markdown diagnostic reporting.", True, "--out-md"),
        _b("output_html", "Include Escaped HTML Export Format", G.OUTPUT, "Enable sanitized HTML health reports.", True, "--out-html"),
        _b("include_remediation", "Include Safe Manual Remediation Guidance", G.OUTPUT, "Embed install/upgrade commands and official docs in reports.", True, "--include-remediation"),
        _b("include_evidence", "Include Redacted Raw Evidence Excerpts", G.OUTPUT, "Embed bounded stdout/stderr version excerpts with SHA-256 digests.", True, "--include-evidence"),
        _f("check_timeout_seconds", "Diagnostic Command Timeout (sec)", G.TIMING, "Hard timeout per subprocess version/health command.", 3.0, 0.5, 30.0, "--timeout"),
        _i("check_interval_seconds", "Recommended Check Interval (sec)", G.TIMING, "Polling interval guidance for scheduled health audits.", 3600, 60, 604800, "--interval"),
        _i("cache_retention_seconds", "Health Cache Retention TTL (sec)", G.TIMING, "TTL in seconds before cached checks expire.", 3600, 0, 86400, "--cache-ttl"),
        _i("max_concurrency", "Max Concurrent Tool Checks", G.TIMING, "Bounded parallel workers across local checks.", 4, 1, 16, "--concurrency"),
        _i("retry_count", "Transient Provider Retry Count", G.TIMING, "Retries on transient provider timeouts.", 1, 0, 5, "--retries"),
        _i("max_output_bytes", "Max Captured Diagnostic Output Bytes", G.TIMING, "Hard cap on captured stdout/stderr evidence.", 16384, 512, 131072, "--max-bytes"),
    ]
    pmap = {p.parameter_id.split(".", 1)[1]: p for p in params}
    bcnt = sum(1 for p in pmap.values() if p.param_type == ParameterType.BOOLEAN)
    scnt = sum(1 for p in pmap.values() if p.is_supported)
    return ToolParameterSchema(
        tool_id="tool_health",
        tool_name="External Tool Health, Compatibility & Update Intelligence (Stage 42)",
        version="4.2.0",
        is_retired=False,
        parameters=pmap,
        groups=sorted({p.group.value for p in pmap.values()}),
        total_parameters=len(pmap),
        boolean_count=bcnt,
        non_boolean_count=len(pmap) - bcnt,
        supported_count=scnt,
        unsupported_count=len(pmap) - scnt,
    )


def resolve_stage42_config(
    *,
    profile: Optional[str] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
) -> Tuple[ToolHealthConfig, Dict[str, ResolvedConfigFlag], List[str]]:
    """Resolve Stage 42 configuration preserving omitted vs default vs explicit ON/OFF & mandatory guards."""
    schema = get_stage42_parameter_schema()
    explicit = dict(explicit_overrides or {})
    chosen_profile = str(explicit.get("profile") or profile or "quick_local_health")
    if chosen_profile not in STAGE42_PROFILES:
        chosen_profile = "quick_local_health"

    prof_ov = STAGE42_PROFILES[chosen_profile].get("overrides", {})
    raw_cfg: Dict[str, Any] = {}
    flags: Dict[str, ResolvedConfigFlag] = {}
    warnings: List[str] = []

    for pid, pdef in schema.parameters.items():
        if pid in explicit and explicit[pid] is not None:
            val = explicit[pid]
            src = (
                ConfigValueSource.EXPLICITLY_ON
                if (pdef.param_type == ParameterType.BOOLEAN and bool(val) is True)
                else (
                    ConfigValueSource.EXPLICITLY_OFF
                    if (pdef.param_type == ParameterType.BOOLEAN and bool(val) is False)
                    else ConfigValueSource.INHERITED_DEFAULT
                )
            )
        elif pid in prof_ov:
            val = prof_ov[pid]
            src = ConfigValueSource.INHERITED_DEFAULT
        elif pdef.default is not None:
            val = pdef.default
            src = ConfigValueSource.INHERITED_DEFAULT
        else:
            val = None
            src = ConfigValueSource.NOT_PROVIDED

        if pid in MANDATORY_TOOL_HEALTH_GUARDS and val is not True:
            warnings.append(f"Mandatory Stage 42 safety guard '{pid}' cannot be disabled; forced ON.")
            val = True
            src = ConfigValueSource.EXPLICITLY_ON

        if pid in ToolHealthConfig.model_fields:
            raw_cfg[pid] = val
        flags[pid] = ResolvedConfigFlag(param_id=pid, value=val, source=src)

    raw_cfg["profile"] = chosen_profile
    raw_cfg["resolved_flags"] = flags
    cfg = ToolHealthConfig(**raw_cfg)
    if cfg.enable_update_intelligence and not cfg.confirm_external_release_lookup:
        cfg.enable_update_intelligence = False
        warnings.append(
            "External release update lookups disabled because `confirm_external_release_lookup=True` was not confirmed."
        )
    return cfg, flags, warnings
