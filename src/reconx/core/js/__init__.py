"""ReconX Stage 26 — JavaScript-Aware Crawling & Dynamic Resource Discovery Subsystem."""

from reconx.core.js.models import (
    ApplicationArchitecture,
    ClientSideRoute,
    DiscoveryMethod,
    DynamicImportReference,
    EndpointCategory,
    ExtractedEndpoint,
    FrameworkObservation,
    FrontendFramework,
    JavaScriptAsset,
    JavaScriptRelationship,
    JsAnalysisSession,
    JsCrawlConfig,
    JsHistoricalDiff,
    ReferenceConfidence,
    ScopeDecision,
    ScriptType,
    SourceMapObservation,
    SpaArchitectureObservation,
    WorkerObservation,
)
from reconx.core.js.parser import StaticJavaScriptParser
from reconx.core.js.routes import FrontendRouteExtractor
from reconx.core.js.framework import FrameworkFingerprintEngine
from reconx.core.js.sourcemap import SourceMapIntelligenceEngine
from reconx.core.js.runtime import RuntimeObservationEngine, RuntimeRequestRecord
from reconx.core.js.history import JsHistoryEngine
from reconx.core.js.service import JavaScriptIntelligenceService, js_intelligence_service

__all__ = [
    "ApplicationArchitecture",
    "ClientSideRoute",
    "DiscoveryMethod",
    "DynamicImportReference",
    "EndpointCategory",
    "ExtractedEndpoint",
    "FrameworkObservation",
    "FrontendFramework",
    "JavaScriptAsset",
    "JavaScriptRelationship",
    "JsAnalysisSession",
    "JsCrawlConfig",
    "JsHistoricalDiff",
    "ReferenceConfidence",
    "ScopeDecision",
    "ScriptType",
    "SourceMapObservation",
    "SpaArchitectureObservation",
    "WorkerObservation",
    "StaticJavaScriptParser",
    "FrontendRouteExtractor",
    "FrameworkFingerprintEngine",
    "SourceMapIntelligenceEngine",
    "RuntimeObservationEngine",
    "RuntimeRequestRecord",
    "JsHistoryEngine",
    "JavaScriptIntelligenceService",
    "js_intelligence_service",
]
