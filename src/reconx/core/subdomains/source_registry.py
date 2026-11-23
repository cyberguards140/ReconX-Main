"""
ReconX Stage 10 — Subdomain Source Registry & Health Management.
Catalogs all supported passive and active discovery sources, tracking health,
binary presence, credentials, rate limits, and reliability weights.
"""

from __future__ import annotations

import logging
import shutil
from typing import Sequence

from reconx.core.subdomains.models import (
    SubdomainSourceProfile,
    SubdomainSourceStatus,
    SubdomainSourceType,
)

logger = logging.getLogger("reconx.core.subdomains.source_registry")


class SubdomainSourceRegistry:
    """Authoritative registry of supported subdomain discovery sources."""

    def __init__(self) -> None:
        self._sources: dict[str, SubdomainSourceProfile] = {}
        self._register_default_sources()

    def _register_default_sources(self) -> None:
        """Register the built-in catalog of passive, active, CT, and tool sources."""
        raw_sources = [
            SubdomainSourceProfile(
                source_id="crtsh",
                name="Certificate Transparency (crt.sh)",
                source_type=SubdomainSourceType.CERTIFICATE_TRANSPARENCY,
                reliability_weight=0.90,
                is_passive=True,
                requires_auth=False,
                rate_limit_rpm=30,
                status=SubdomainSourceStatus.AVAILABLE,
                description="Queries public Certificate Transparency logs for issued TLS certificates",
            ),
            SubdomainSourceProfile(
                source_id="otx",
                name="AlienVault OTX Passive DNS",
                source_type=SubdomainSourceType.PASSIVE_DNS,
                reliability_weight=0.85,
                is_passive=True,
                requires_auth=False,
                rate_limit_rpm=60,
                status=SubdomainSourceStatus.AVAILABLE,
                description="Aggregates passive DNS resolutions from AlienVault threat intelligence",
            ),
            SubdomainSourceProfile(
                source_id="hackertarget",
                name="HackerTarget Host Search",
                source_type=SubdomainSourceType.PASSIVE_DNS,
                reliability_weight=0.80,
                is_passive=True,
                requires_auth=False,
                rate_limit_rpm=20,
                status=SubdomainSourceStatus.AVAILABLE,
                description="Public IP and DNS record mapping service",
            ),
            SubdomainSourceProfile(
                source_id="threatminer",
                name="ThreatMiner Passive DNS",
                source_type=SubdomainSourceType.PASSIVE_DNS,
                reliability_weight=0.80,
                is_passive=True,
                requires_auth=False,
                rate_limit_rpm=30,
                status=SubdomainSourceStatus.AVAILABLE,
                description="Mining threat intelligence and passive DNS records",
            ),
            SubdomainSourceProfile(
                source_id="historical_db",
                name="ReconX Local Database History",
                source_type=SubdomainSourceType.HISTORICAL_LOCAL,
                reliability_weight=0.95,
                is_passive=True,
                requires_auth=False,
                rate_limit_rpm=1000,
                status=SubdomainSourceStatus.AVAILABLE,
                description="Correlates assets previously discovered in local ReconX SQLite projects",
            ),
            SubdomainSourceProfile(
                source_id="active_wordlist",
                name="Controlled Active DNS Probing",
                source_type=SubdomainSourceType.ACTIVE_WORDLIST,
                reliability_weight=1.00,
                is_passive=False,
                requires_auth=False,
                rate_limit_rpm=1200,
                status=SubdomainSourceStatus.AVAILABLE,
                description="High-speed asynchronous DNS candidate validation using curated wordlists",
            ),
            SubdomainSourceProfile(
                source_id="subfinder",
                name="ProjectDiscovery Subfinder",
                source_type=SubdomainSourceType.PASSIVE_TOOL,
                reliability_weight=0.95,
                is_passive=True,
                requires_auth=False,
                rate_limit_rpm=120,
                status=self._check_binary("subfinder"),
                description="Fast passive subdomain enumeration tool running through Stage 6 execution framework",
                tool_id="subfinder",
            ),
            SubdomainSourceProfile(
                source_id="assetfinder",
                name="Assetfinder",
                source_type=SubdomainSourceType.PASSIVE_TOOL,
                reliability_weight=0.85,
                is_passive=True,
                requires_auth=False,
                rate_limit_rpm=120,
                status=self._check_binary("assetfinder"),
                description="Passive domain and asset reconnaissance tool by tomnomnom",
                tool_id="assetfinder",
            ),
            SubdomainSourceProfile(
                source_id="waybackurls",
                name="Wayback Machine URL Subdomains",
                source_type=SubdomainSourceType.SEARCH_ENGINE,
                reliability_weight=0.75,
                is_passive=True,
                requires_auth=False,
                rate_limit_rpm=60,
                status=self._check_binary("waybackurls"),
                description="Extracts subdomains from archived URLs via Wayback Machine",
                tool_id="waybackurls",
            ),
        ]

        for s in raw_sources:
            self._sources[s.source_id] = s

    @staticmethod
    def _check_binary(binary_name: str) -> SubdomainSourceStatus:
        """Verify if executable binary is present in system PATH."""
        if shutil.which(binary_name):
            return SubdomainSourceStatus.AVAILABLE
        return SubdomainSourceStatus.MISSING_BINARY

    def list_sources(self) -> list[SubdomainSourceProfile]:
        """Return all registered source profiles."""
        return list(self._sources.values())

    def get_source(self, source_id: str) -> SubdomainSourceProfile | None:
        """Retrieve a specific source profile by id."""
        return self._sources.get(source_id.lower().strip())

    def get_available_sources(self) -> list[SubdomainSourceProfile]:
        """Return all sources whose current status is AVAILABLE."""
        return [s for s in self._sources.values() if s.status == SubdomainSourceStatus.AVAILABLE]

    def get_passive_sources(self) -> list[SubdomainSourceProfile]:
        """Return all passive sources."""
        return [s for s in self._sources.values() if s.is_passive]

    def get_active_sources(self) -> list[SubdomainSourceProfile]:
        """Return all active sources."""
        return [s for s in self._sources.values() if not s.is_passive]

    def is_available(self, source_id: str) -> bool:
        """Check if source is registered and operational."""
        s = self.get_source(source_id)
        return s is not None and s.status == SubdomainSourceStatus.AVAILABLE


# Global singleton instance
subdomain_source_registry = SubdomainSourceRegistry()
