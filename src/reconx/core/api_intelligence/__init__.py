"""ReconX Stage 34 — API Endpoint Intelligence Subsystem.

Exports data models, canonical normalizer, method inference engine,
service grouping manager, safe read-only validator, and the central singleton service.
"""

from reconx.core.api_intelligence.catalogue import (
    STAGE34_PARAMETER_DEFINITIONS,
    STAGE34_PROFILES,
    get_stage34_api_intelligence_catalogue,
)
from reconx.core.api_intelligence.grouping import EndpointGroupManager
from reconx.core.api_intelligence.history import ApiTemporalDiffTracker
from reconx.core.api_intelligence.methods import MethodInferenceEngine
from reconx.core.api_intelligence.models import (
    ApiEndpoint,
    ApiEndpointCategory,
    ApiEndpointDiff,
    ApiEndpointGroup,
    ApiIntelligenceConfig,
    ApiIntelligenceSession,
    ApiParameter,
    ApiStyle,
    MethodDeclaration,
    ParameterLocation,
    ResolutionFidelity,
    ScopeBoundary,
    ValidationStatus,
)
from reconx.core.api_intelligence.normalizer import CanonicalEndpointNormalizer
from reconx.core.api_intelligence.service import (
    ApiIntelligenceService,
    api_intel_service,
)
from reconx.core.api_intelligence.validator import SafeEndpointValidator

__all__ = [
    "ApiEndpoint",
    "ApiEndpointCategory",
    "ApiEndpointDiff",
    "ApiEndpointGroup",
    "ApiIntelligenceConfig",
    "ApiIntelligenceService",
    "ApiIntelligenceSession",
    "ApiParameter",
    "ApiStyle",
    "ApiTemporalDiffTracker",
    "CanonicalEndpointNormalizer",
    "EndpointGroupManager",
    "MethodDeclaration",
    "MethodInferenceEngine",
    "ParameterLocation",
    "ResolutionFidelity",
    "SafeEndpointValidator",
    "ScopeBoundary",
    "ValidationStatus",
    "api_intel_service",
    "get_stage34_api_intelligence_catalogue",
    "STAGE34_PARAMETER_DEFINITIONS",
    "STAGE34_PROFILES",
]
