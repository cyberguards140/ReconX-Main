"""
ReconX Stage 17 — Certificate Transparency, TLS Certificate Discovery & Certificate Intelligence Subsystem.
Authoritative models, engines, and services for X.509 normalization, CT log discovery,
SAN extraction, Certificate Authority identification, validity monitoring, TLS handshakes,
chain hierarchy analysis, certificate reuse detection, and temporal drift auditing.
"""

from __future__ import annotations

from reconx.core.certificates.ca import (
    DEFAULT_CA_SIGNATURES,
    CertificateAuthorityRegistry,
    ca_registry,
)
from reconx.core.certificates.chain import (
    CertificateChainAnalyzer,
    chain_analyzer,
)
from reconx.core.certificates.ct import (
    CertificateTransparencyEngine,
    ct_engine,
)
from reconx.core.certificates.history import (
    CertificateHistoryManager,
    cert_history_manager,
)
from reconx.core.certificates.models import (
    CertificateAuthoritySignature,
    CertificateChangeRecord,
    CertificateDossier,
    CertificateObservation,
    CertificateQueryConfig,
    CertificateRecord,
    CertificateReuseObservation,
    CertStatus,
    CTLogEntry,
    FindingSeverity,
    SANEntry,
    SANRelationship,
    SANType,
    TLSHandshakeTelemetry,
)
from reconx.core.certificates.observations import (
    CertificateObservationEngine,
    observation_engine,
)
from reconx.core.certificates.parser import (
    CertificateParser,
    certificate_parser,
)
from reconx.core.certificates.relationships import (
    CertificateRelationshipBuilder,
    cert_relationship_builder,
)
from reconx.core.certificates.reuse import (
    CertificateReuseAnalyzer,
    reuse_analyzer,
)
from reconx.core.certificates.san import (
    SANIntelligenceAnalyzer,
    san_analyzer,
)
from reconx.core.certificates.service import (
    CertificateIntelligenceService,
    certificate_service,
)
from reconx.core.certificates.tls import (
    TLSHandshakeCollector,
    tls_handshake_collector,
)
from reconx.core.certificates.validity import (
    CertificateValidityMonitor,
    validity_monitor,
)

__all__ = [
    # Enums
    "SANType",
    "SANRelationship",
    "CertStatus",
    "FindingSeverity",
    # Models
    "SANEntry",
    "CertificateRecord",
    "CTLogEntry",
    "CertificateAuthoritySignature",
    "TLSHandshakeTelemetry",
    "CertificateReuseObservation",
    "CertificateChangeRecord",
    "CertificateObservation",
    "CertificateDossier",
    "CertificateQueryConfig",
    # Constants
    "DEFAULT_CA_SIGNATURES",
    # Classes
    "CertificateParser",
    "CertificateTransparencyEngine",
    "SANIntelligenceAnalyzer",
    "CertificateAuthorityRegistry",
    "CertificateValidityMonitor",
    "TLSHandshakeCollector",
    "CertificateChainAnalyzer",
    "CertificateReuseAnalyzer",
    "CertificateHistoryManager",
    "CertificateObservationEngine",
    "CertificateRelationshipBuilder",
    "CertificateIntelligenceService",
    # Singletons
    "certificate_parser",
    "ct_engine",
    "san_analyzer",
    "ca_registry",
    "validity_monitor",
    "tls_handshake_collector",
    "chain_analyzer",
    "reuse_analyzer",
    "cert_history_manager",
    "observation_engine",
    "cert_relationship_builder",
    "certificate_service",
]
