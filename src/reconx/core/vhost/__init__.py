"""ReconX Stage 29 — Advanced Virtual Host Discovery, Host Header Intelligence & Web Hosting Relationship Mapping.

Provides comprehensive discovery of virtual hosts, differential Host-header response
fingerprinting, TLS SNI certificate inspection, shared IP correlation, CDN fronting
analysis, and Network Topology Graph integration.
"""

from reconx.core.vhost.candidates import VirtualHostCandidateManager
from reconx.core.vhost.catalogue import get_stage29_vhost_catalogue
from reconx.core.vhost.classifier import VirtualHostClassifier
from reconx.core.vhost.comparator import VirtualHostResponseComparator
from reconx.core.vhost.correlation import HostingDriftRecord, VirtualHostCorrelationEngine
from reconx.core.vhost.dns_correlator import DnsCorrelationRecord, VirtualHostDnsCorrelator
from reconx.core.vhost.graph import VirtualHostGraphAdapter
from reconx.core.vhost.models import (
    HostHeaderBehaviorType,
    HostHeaderObservation,
    SniObservation,
    TlsSniStatus,
    VirtualHostCandidate,
    VirtualHostCandidateSource,
    VirtualHostClassification,
    VirtualHostComparisonReport,
    VirtualHostComparisonStatus,
    VirtualHostDiscoveryConfig,
    VirtualHostDiscoveryMode,
    VirtualHostDiscoverySession,
    VirtualHostObservation,
    VirtualHostRelationship,
)
from reconx.core.vhost.prober import HostHeaderProber, TlsSniProber
from reconx.core.vhost.service import VirtualHostService, virtual_host_service

__all__ = [
    "VirtualHostCandidateManager",
    "get_stage29_vhost_catalogue",
    "VirtualHostClassifier",
    "VirtualHostResponseComparator",
    "HostingDriftRecord",
    "VirtualHostCorrelationEngine",
    "DnsCorrelationRecord",
    "VirtualHostDnsCorrelator",
    "VirtualHostGraphAdapter",
    "HostHeaderBehaviorType",
    "HostHeaderObservation",
    "SniObservation",
    "TlsSniStatus",
    "VirtualHostCandidate",
    "VirtualHostCandidateSource",
    "VirtualHostClassification",
    "VirtualHostComparisonReport",
    "VirtualHostComparisonStatus",
    "VirtualHostDiscoveryConfig",
    "VirtualHostDiscoveryMode",
    "VirtualHostDiscoverySession",
    "VirtualHostObservation",
    "VirtualHostRelationship",
    "HostHeaderProber",
    "TlsSniProber",
    "VirtualHostService",
    "virtual_host_service",
]
