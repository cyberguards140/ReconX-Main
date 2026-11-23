"""
ReconX Stage 12 & 13 — DNS Intelligence, Resolution & Validation Subsystem.
"""

from reconx.core.dns.bulk import BulkResolutionEngine
from reconx.core.dns.caa import CAAAnalyzer, caa_analyzer
from reconx.core.dns.cache import CachedEntry, DNSCacheManager, dns_cache
from reconx.core.dns.classifier import DNSResponseClassifier, dns_classifier
from reconx.core.dns.cname import CNAMEChainAnalyzer, cname_analyzer
from reconx.core.dns.comparison import AnswerComparisonEngine, comparison_engine
from reconx.core.dns.confidence import (
    ResolutionConfidenceCalculator,
    confidence_calculator,
)
from reconx.core.dns.config_analyzer import (
    DNSConfigurationAnalyzer,
    dns_configuration_analyzer,
)
from reconx.core.dns.coordinator import (
    DNSResolutionCoordinator,
    dns_coordinator,
)
from reconx.core.dns.dnssec import DNSSECAnalyzer, dnssec_analyzer
from reconx.core.dns.email_intel import (
    EmailInfrastructureAnalyzer,
    email_infrastructure_analyzer,
)
from reconx.core.dns.history import (
    DNSChangeDetector,
    DNSHistoryManager,
    dns_history_manager,
)
from reconx.core.dns.hostname import HostnameNormalizer, hostname_normalizer
from reconx.core.dns.ip_validator import IPResolutionValidator, ip_validator
from reconx.core.dns.models import (
    AnswerComparisonClassification,
    BulkResolutionConfig,
    BulkResolutionSummary,
    CAAIntel,
    CNAMEChain,
    CNAMELink,
    DNSDiffResult,
    DNSDossier,
    DNSQueryConfig,
    DNSRecordType,
    DNSResolutionStatus,
    DNSResponseCode,
    DNSSECIntel,
    EmailInfrastructureIntel,
    IPResolutionState,
    IPValidationResult,
    NormalizedDNSRecord,
    NormalizedHostname,
    ResolutionConfidence,
    ResolutionMode,
    ResolutionResult,
    ResolverComparison,
    ResolverHealth,
    ResolverMetrics,
    ResolverSelectionPolicy,
    ReverseDNSIntel,
    ValidatedDNSResponse,
)
from reconx.core.dns.parsers import DNSRecordParser, dns_parser
from reconx.core.dns.relationships import (
    DNSRelationshipAnalyzer,
    dns_relationship_analyzer,
)
from reconx.core.dns.resolver_pool import (
    ResolverSelectionManager,
    resolver_selection_manager,
)
from reconx.core.dns.resolvers import ResolverManager, resolver_manager
from reconx.core.dns.reverse import ReverseDNSAnalyzer, reverse_dns_analyzer
from reconx.core.dns.service import (
    DNSIntelligenceService,
    dns_intelligence_service,
    dns_service,
)

__all__ = [
    # Enums
    "DNSRecordType",
    "DNSResponseCode",
    "DNSResolutionStatus",
    "IPResolutionState",
    "ResolverSelectionPolicy",
    "AnswerComparisonClassification",
    "ResolutionMode",
    # Models
    "NormalizedDNSRecord",
    "CNAMELink",
    "CNAMEChain",
    "EmailInfrastructureIntel",
    "DNSSECIntel",
    "CAAIntel",
    "ReverseDNSIntel",
    "ResolverHealth",
    "ResolverComparison",
    "DNSQueryConfig",
    "DNSDossier",
    "NormalizedHostname",
    "IPValidationResult",
    "ResolutionConfidence",
    "ValidatedDNSResponse",
    "ResolutionResult",
    "ResolverMetrics",
    "DNSDiffResult",
    "BulkResolutionConfig",
    "BulkResolutionSummary",
    # Classes & Singletons
    "DNSRecordParser",
    "dns_parser",
    "ResolverManager",
    "resolver_manager",
    "DNSCacheManager",
    "dns_cache",
    "CNAMEChainAnalyzer",
    "cname_analyzer",
    "EmailInfrastructureAnalyzer",
    "email_infrastructure_analyzer",
    "DNSSECAnalyzer",
    "dnssec_analyzer",
    "CAAAnalyzer",
    "caa_analyzer",
    "ReverseDNSAnalyzer",
    "reverse_dns_analyzer",
    "DNSRelationshipAnalyzer",
    "dns_relationship_analyzer",
    "DNSConfigurationAnalyzer",
    "dns_configuration_analyzer",
    "DNSIntelligenceService",
    "dns_intelligence_service",
    "dns_service",
    "HostnameNormalizer",
    "hostname_normalizer",
    "IPResolutionValidator",
    "ip_validator",
    "DNSResponseClassifier",
    "dns_classifier",
    "ResolverSelectionManager",
    "resolver_selection_manager",
    "AnswerComparisonEngine",
    "comparison_engine",
    "ResolutionConfidenceCalculator",
    "confidence_calculator",
    "DNSChangeDetector",
    "DNSHistoryManager",
    "dns_history_manager",
    "BulkResolutionEngine",
    "DNSResolutionCoordinator",
    "dns_coordinator",
]
