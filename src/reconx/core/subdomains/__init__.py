"""
ReconX Stage 10 — Advanced Subdomain Enumeration & Multi-Source Discovery Subsystem.
Central package providing multi-source passive and active enumeration, source registry,
DNS validation, wildcard correlation, confidence scoring, and telemetry.
"""

from reconx.core.subdomains.aggregator import SubdomainAggregator, subdomain_aggregator
from reconx.core.subdomains.collectors import (
    ActiveWordlistCollector,
    BaseSubdomainCollector,
    CertificateTransparencyCollector,
    HistoricalAssetCollector,
    PassiveDNSCollector,
    UniversalToolSubdomainCollector,
)
from reconx.core.subdomains.confidence import ConfidenceScorer, confidence_scorer
from reconx.core.subdomains.coordinator import (
    SubdomainEnumerationCoordinator,
    subdomain_coordinator,
)
from reconx.core.subdomains.dns_validator import (
    SubdomainDNSValidator,
    subdomain_dns_validator,
)
from reconx.core.subdomains.models import (
    DiscoveredSubdomainRecord,
    EnumerationPlan,
    EnumerationStatistics,
    RawSubdomainFinding,
    SubdomainEnumerationResult,
    SubdomainSourceProfile,
    SubdomainSourceStatus,
    SubdomainSourceType,
)
from reconx.core.subdomains.source_registry import (
    SubdomainSourceRegistry,
    subdomain_source_registry,
)

__all__ = [
    # Models
    "SubdomainSourceType",
    "SubdomainSourceStatus",
    "SubdomainSourceProfile",
    "RawSubdomainFinding",
    "DiscoveredSubdomainRecord",
    "EnumerationPlan",
    "EnumerationStatistics",
    "SubdomainEnumerationResult",
    # Collectors
    "BaseSubdomainCollector",
    "CertificateTransparencyCollector",
    "PassiveDNSCollector",
    "UniversalToolSubdomainCollector",
    "HistoricalAssetCollector",
    "ActiveWordlistCollector",
    # Engines & Singletons
    "SubdomainSourceRegistry",
    "subdomain_source_registry",
    "SubdomainAggregator",
    "subdomain_aggregator",
    "SubdomainDNSValidator",
    "subdomain_dns_validator",
    "ConfidenceScorer",
    "confidence_scorer",
    "SubdomainEnumerationCoordinator",
    "subdomain_coordinator",
]
