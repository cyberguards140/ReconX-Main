"""ReconX Stage 31 — Web Asset Intelligence Subsystem.

Provides comprehensive discovery, classification, metadata extraction,
dependency mapping, library fingerprinting, CDN correlation, and temporal tracking
of static web assets associated with authorized target applications.
"""

from reconx.core.assets.cdn import CdnHostingCorrelator
from reconx.core.assets.classifier import AssetClassifier, MimeSignatureInspector
from reconx.core.assets.comparison import AssetChangeDetector
from reconx.core.assets.css import CssAssetAnalyzer
from reconx.core.assets.fingerprint import AssetFingerprintManager
from reconx.core.assets.graph import AssetGraphAdapter
from reconx.core.assets.javascript import JavaScriptAssetAnalyzer
from reconx.core.assets.libraries import ThirdPartyLibraryIdentifier
from reconx.core.assets.metadata import AssetMetadataExtractor
from reconx.core.assets.models import (
    AssetCategory,
    AssetChangeRecord,
    AssetChangeType,
    AssetClassification,
    AssetDependency,
    AssetDiscoveryConfig,
    AssetFingerprint,
    AssetHistorySnapshot,
    AssetHostingRelationship,
    AssetIntelligenceSession,
    AssetLibraryIdentification,
    AssetObservation,
    AssetRelationshipType,
    AssetSubtype,
    HostingRelationshipType,
    ProvenanceType,
    WebAsset,
)
from reconx.core.assets.normalizer import AssetIdentityNormalizer
from reconx.core.assets.catalogue import get_stage31_asset_catalogue
from reconx.core.assets.service import (
    AssetIntelligenceService,
    asset_intelligence_service,
)

__all__ = [
    "AssetCategory",
    "AssetSubtype",
    "HostingRelationshipType",
    "AssetChangeType",
    "AssetRelationshipType",
    "ProvenanceType",
    "WebAsset",
    "AssetObservation",
    "AssetClassification",
    "AssetFingerprint",
    "AssetDependency",
    "AssetLibraryIdentification",
    "AssetHostingRelationship",
    "AssetChangeRecord",
    "AssetHistorySnapshot",
    "AssetDiscoveryConfig",
    "AssetIntelligenceSession",
    "AssetIdentityNormalizer",
    "MimeSignatureInspector",
    "AssetClassifier",
    "AssetMetadataExtractor",
    "JavaScriptAssetAnalyzer",
    "CssAssetAnalyzer",
    "ThirdPartyLibraryIdentifier",
    "AssetFingerprintManager",
    "CdnHostingCorrelator",
    "AssetChangeDetector",
    "AssetGraphAdapter",
    "get_stage31_asset_catalogue",
    "AssetIntelligenceService",
    "asset_intelligence_service",
]
