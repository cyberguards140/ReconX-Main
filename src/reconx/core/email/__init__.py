"""
ReconX Stage 16 — Email Infrastructure Intelligence & Mail Security Posture Subsystem.
Authoritative models, engines, and services for MX, SPF, DMARC, DKIM, MTA-STS, TLS-RPT,
mail provider identification, security posture scoring, and configuration drift tracking.
"""

from __future__ import annotations

from reconx.core.email.dkim import DKIMSelectorDiscoveryEngine, dkim_selector_discovery_engine
from reconx.core.email.dmarc import DMARCAnalyzer, dmarc_analyzer
from reconx.core.email.history import EmailHistoryManager, email_history_manager
from reconx.core.email.models import (
    DKIMKeyInfo,
    DMARCAlignment,
    DMARCPolicyInfo,
    DMARCPolicyMode,
    EmailChangeRecord,
    EmailInfrastructureDossier,
    EmailPostureSummary,
    EmailQueryConfig,
    EmailSecurityFinding,
    FindingSeverity,
    MailProviderSignature,
    MailProviderType,
    MTASTSMode,
    MTASTSPolicyInfo,
    MXHostInfo,
    SMTPServerTelemetry,
    SPFMechanism,
    SPFPolicyInfo,
    SPFQualifier,
    TLSRPTReportInfo,
)
from reconx.core.email.mta_sts import MTASTSAnalyzer, mta_sts_analyzer
from reconx.core.email.mx import MXIntelligenceAnalyzer, mx_intelligence_analyzer
from reconx.core.email.posture import EmailPostureEvaluator, email_posture_evaluator
from reconx.core.email.providers import (
    DEFAULT_MAIL_PROVIDERS,
    MailProviderCatalogue,
    mail_provider_catalogue,
)
from reconx.core.email.relationships import EmailRelationshipBuilder, email_relationship_builder
from reconx.core.email.service import EmailIntelligenceService, email_intelligence_service
from reconx.core.email.smtp import SMTPTelemetryCollector, smtp_telemetry_collector

__all__ = [
    # Enums
    "SPFQualifier",
    "DMARCPolicyMode",
    "DMARCAlignment",
    "MTASTSMode",
    "FindingSeverity",
    "MailProviderType",
    # Models
    "MXHostInfo",
    "SPFMechanism",
    "SPFPolicyInfo",
    "DMARCPolicyInfo",
    "DKIMKeyInfo",
    "MTASTSPolicyInfo",
    "TLSRPTReportInfo",
    "SMTPServerTelemetry",
    "MailProviderSignature",
    "EmailSecurityFinding",
    "EmailPostureSummary",
    "EmailInfrastructureDossier",
    "EmailChangeRecord",
    "EmailQueryConfig",
    # Constants
    "DEFAULT_MAIL_PROVIDERS",
    # Classes
    "MXIntelligenceAnalyzer",
    "SPFAnalyzer",
    "DMARCAnalyzer",
    "DKIMSelectorDiscoveryEngine",
    "MTASTSAnalyzer",
    "SMTPTelemetryCollector",
    "MailProviderCatalogue",
    "EmailPostureEvaluator",
    "EmailRelationshipBuilder",
    "EmailHistoryManager",
    "EmailIntelligenceService",
    # Singletons
    "mx_intelligence_analyzer",
    "spf_analyzer",
    "dmarc_analyzer",
    "dkim_selector_discovery_engine",
    "mta_sts_analyzer",
    "smtp_telemetry_collector",
    "mail_provider_catalogue",
    "email_posture_evaluator",
    "email_relationship_builder",
    "email_history_manager",
    "email_intelligence_service",
]
