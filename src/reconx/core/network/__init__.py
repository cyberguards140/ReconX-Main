"""
ReconX Stage 14 — IP Address, ASN, CIDR & Network Ownership Intelligence Subsystem.
"""

from reconx.core.network.asn import ASNIntelligenceService, asn_service
from reconx.core.network.cidr import CIDRService, cidr_service
from reconx.core.network.geo import IPGeolocationService, geo_service
from reconx.core.network.history import NetworkHistoryManager, network_history_manager
from reconx.core.network.models import (
    ASNInfo,
    CIDRInfo,
    IPGeolocationInfo,
    IPNetworkDossier,
    IPScopeCategory,
    IPVersion,
    NetworkChangeRecord,
    NetworkProviderInfo,
    NetworkProviderType,
    NetworkQueryConfig,
    NormalizedIPAddress,
    RDAPNetworkInfo,
    RDAPStatus,
    RouteStatus,
    RoutingIntelligence,
)
from reconx.core.network.normalizer import IPNormalizer, ip_normalizer
from reconx.core.network.provider import (
    NetworkOrganizationResolver,
    provider_resolver,
)
from reconx.core.network.rdap import RDAPClient, rdap_client
from reconx.core.network.relationships import (
    NetworkRelationshipAnalyzer,
    network_relationship_analyzer,
)
from reconx.core.network.service import (
    NetworkIntelligenceService,
    network_service,
)

__all__ = [
    # Enums
    "IPVersion",
    "IPScopeCategory",
    "NetworkProviderType",
    "RDAPStatus",
    "RouteStatus",
    # Models
    "NormalizedIPAddress",
    "CIDRInfo",
    "ASNInfo",
    "RDAPNetworkInfo",
    "RoutingIntelligence",
    "NetworkProviderInfo",
    "IPGeolocationInfo",
    "NetworkChangeRecord",
    "IPNetworkDossier",
    "NetworkQueryConfig",
    # Services & Singletons
    "IPNormalizer",
    "ip_normalizer",
    "CIDRService",
    "cidr_service",
    "ASNIntelligenceService",
    "asn_service",
    "RDAPClient",
    "rdap_client",
    "RoutingIntelligenceCollector",
    "routing_collector",
    "NetworkOrganizationResolver",
    "provider_resolver",
    "IPGeolocationService",
    "geo_service",
    "NetworkRelationshipAnalyzer",
    "network_relationship_analyzer",
    "NetworkHistoryManager",
    "network_history_manager",
    "NetworkIntelligenceService",
    "network_service",
]
