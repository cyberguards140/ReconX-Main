"""
ReconX Stage 19 — Service Identification, Protocol Recognition & Network Service Classification.
Exposes public models, protocol catalogue, probers, correlation, history, and master service.
"""

from reconx.core.services.catalogue import ProtocolCatalogueRegistry
from reconx.core.services.correlation import ServiceCorrelator
from reconx.core.services.history import ServiceHistoryTracker
from reconx.core.services.models import (
    HostServiceDossier,
    MultiSourceServiceComparison,
    ProtocolEntry,
    RecognitionMethod,
    ServiceConfidence,
    ServiceIdentificationPlan,
    ServiceObservation,
    ServiceState,
    ServiceTransition,
)
from reconx.core.services.nmap_detector import NmapServiceDetector
from reconx.core.services.normalizer import ServiceNormalizer, ServiceScopeValidator
from reconx.core.services.planner import ServiceDiscoveryPlanner
from reconx.core.services.recognizers import NativeServiceProber
from reconx.core.services.relationships import ServiceRelationshipBuilder
from reconx.core.services.service import (
    ServiceIdentificationService,
    service_identification_service,
)
from reconx.core.services.tls import ServiceTLSProber, ServiceTLSResult
from reconx.core.services.zgrab_detector import ZGrabServiceDetector

__all__ = [
    "ServiceIdentificationService",
    "service_identification_service",
    "ServiceObservation",
    "HostServiceDossier",
    "ServiceIdentificationPlan",
    "MultiSourceServiceComparison",
    "ServiceTransition",
    "ServiceState",
    "ServiceConfidence",
    "RecognitionMethod",
    "ProtocolEntry",
    "ProtocolCatalogueRegistry",
    "NativeServiceProber",
    "NmapServiceDetector",
    "ZGrabServiceDetector",
    "ServiceNormalizer",
    "ServiceScopeValidator",
    "ServiceDiscoveryPlanner",
    "ServiceCorrelator",
    "ServiceHistoryTracker",
    "ServiceRelationshipBuilder",
    "ServiceTLSProber",
    "ServiceTLSResult",
]
