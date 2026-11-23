"""
ReconX Stage 10 — Subdomain Collectors Package.
Exports collector implementations for Certificate Transparency, passive DNS,
external tool adapters, local database history, and active DNS wordlists.
"""

from reconx.core.subdomains.collectors.active_collector import ActiveWordlistCollector
from reconx.core.subdomains.collectors.base import BaseSubdomainCollector
from reconx.core.subdomains.collectors.ct import CertificateTransparencyCollector
from reconx.core.subdomains.collectors.historical_collector import (
    HistoricalAssetCollector,
)
from reconx.core.subdomains.collectors.passive_dns import PassiveDNSCollector
from reconx.core.subdomains.collectors.tool_collector import (
    UniversalToolSubdomainCollector,
)

__all__ = [
    "BaseSubdomainCollector",
    "CertificateTransparencyCollector",
    "PassiveDNSCollector",
    "UniversalToolSubdomainCollector",
    "HistoricalAssetCollector",
    "ActiveWordlistCollector",
]
