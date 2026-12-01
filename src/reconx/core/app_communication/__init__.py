"""
ReconX Stage 37 — Frontend <-> Backend API Relationship Mapping & Application Communication Intelligence.
"""

from reconx.core.app_communication.catalogue import (
    MANDATORY_PRIVACY_FLAGS,
    STAGE37_PROFILES,
    build_stage37_parameter_definitions,
    get_stage37_parameter_schema,
    resolve_stage37_config,
)
from reconx.core.app_communication.exporter import CommunicationExporter
from reconx.core.app_communication.graph import CommunicationGraphAdapter
from reconx.core.app_communication.history import CommunicationHistoryTracker
from reconx.core.app_communication.ingestion import StageCommunicationIngestor
from reconx.core.app_communication.matcher import CommunicationRelationshipMatcher
from reconx.core.app_communication.models import (
    AmbiguousHandlingPolicy,
    AppCommConfig,
    AppCommSession,
    ApplicationApiGroupAssociation,
    ApplicationCommunicationRelationship,
    ApplicationIdentity,
    CommunicationChangeRecord,
    CommunicationChangeType,
    CommunicationDiffReport,
    CommunicationDirection,
    CommunicationSnapshot,
    ConfigValueSource,
    DuplicateRelationshipPolicy,
    DynamicReferenceClassification,
    EndpointMatchingPolicy,
    EvidenceState,
    FrontendApiCallSiteRecord,
    FrontendApiClientRecord,
    FrontendAssetIdentity,
    FrontendParameterFlowRecord,
    PageIdentity,
    PossibleExplanation,
    ProtocolType,
    RelationshipClassification,
    RelationshipState,
    ResolvedFlag,
    ServiceCategory,
    UnmatchedKind,
    UnmatchedOrOrphanRecord,
)
from reconx.core.app_communication.persistence import AppCommunicationRepository
from reconx.core.app_communication.service import AppCommunicationService, app_comm_service

__all__ = [
    "AmbiguousHandlingPolicy",
    "AppCommConfig",
    "AppCommSession",
    "AppCommunicationRepository",
    "AppCommunicationService",
    "ApplicationApiGroupAssociation",
    "ApplicationCommunicationRelationship",
    "ApplicationIdentity",
    "CommunicationChangeRecord",
    "CommunicationChangeType",
    "CommunicationDiffReport",
    "CommunicationDirection",
    "CommunicationExporter",
    "CommunicationGraphAdapter",
    "CommunicationHistoryTracker",
    "CommunicationSnapshot",
    "ConfigValueSource",
    "DuplicateRelationshipPolicy",
    "DynamicReferenceClassification",
    "EndpointMatchingPolicy",
    "EvidenceState",
    "FrontendApiCallSiteRecord",
    "FrontendApiClientRecord",
    "FrontendAssetIdentity",
    "FrontendParameterFlowRecord",
    "MANDATORY_PRIVACY_FLAGS",
    "PageIdentity",
    "PossibleExplanation",
    "ProtocolType",
    "RelationshipClassification",
    "RelationshipState",
    "ResolvedFlag",
    "STAGE37_PROFILES",
    "ServiceCategory",
    "StageCommunicationIngestor",
    "CommunicationRelationshipMatcher",
    "UnmatchedKind",
    "UnmatchedOrOrphanRecord",
    "app_comm_service",
    "build_stage37_parameter_definitions",
    "get_stage37_parameter_schema",
    "resolve_stage37_config",
]
