"""ReconX Stage 32 — JavaScript Asset Discovery & Deep Script Inventory Subsystem.

Provides deep discovery, inventory gathering, inline script auditing, modulepreload
mapping, build manifest intelligence, bundler classification, and dependency graphing
for JavaScript assets across authorized target applications.
"""

from reconx.core.js_discovery.bundler import BundleChunkClassifier
from reconx.core.js_discovery.catalogue import get_stage32_js_discovery_catalogue
from reconx.core.js_discovery.extractor import HtmlScriptExtractor
from reconx.core.js_discovery.graph import JsGraphAdapter
from reconx.core.js_discovery.history import JsHistoricalTracker
from reconx.core.js_discovery.hosting import JsHostingClassifier
from reconx.core.js_discovery.manifest import BuildManifestDetector
from reconx.core.js_discovery.models import (
    BuildToolType,
    HostingClassification,
    InlineScriptBlock,
    JsAssetInventoryItem,
    JsDependencyEdge,
    JsDiscoveryConfig,
    JsDiscoverySession,
    JsProvenanceSource,
    JsRelationshipType,
    ManifestAssetReference,
    ScriptAttributeMetadata,
    ScriptClassification,
    ScriptLifecycleStatus,
)
from reconx.core.js_discovery.service import (
    JsAssetDiscoveryService,
    js_discovery_service,
)
from reconx.core.js_discovery.sourcemap import SourceMapReferenceAuditor

__all__ = [
    "BundleChunkClassifier",
    "get_stage32_js_discovery_catalogue",
    "HtmlScriptExtractor",
    "JsGraphAdapter",
    "JsHistoricalTracker",
    "JsHostingClassifier",
    "BuildManifestDetector",
    "BuildToolType",
    "HostingClassification",
    "InlineScriptBlock",
    "JsAssetInventoryItem",
    "JsDependencyEdge",
    "JsDiscoveryConfig",
    "JsDiscoverySession",
    "JsProvenanceSource",
    "JsRelationshipType",
    "ManifestAssetReference",
    "ScriptAttributeMetadata",
    "ScriptClassification",
    "ScriptLifecycleStatus",
    "JsAssetDiscoveryService",
    "js_discovery_service",
    "SourceMapReferenceAuditor",
]
