"""ReconX Stage 31 — Web Asset Intelligence Data Models.

Defines Pydantic V2 schemas for web assets, observations, classifications,
metadata, dependencies, library identifications, CDN/hosting correlations,
and historical asset changes.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class AssetCategory(str, Enum):
    """Primary functional classification category of web asset."""
    JAVASCRIPT = "javascript"
    CSS = "css"
    IMAGE = "image"
    FONT = "font"
    DOCUMENT = "document"
    MEDIA = "media"
    MANIFEST = "manifest"
    ICON = "icon"
    CONFIG = "config"
    DATA_JSON_XML = "data_json_xml"
    SOURCE_MAP = "source_map"
    WASM = "wasm"
    THIRD_PARTY_LIB = "third_party_lib"
    BUNDLE_CHUNK = "bundle_chunk"
    OTHER = "other"


class AssetSubtype(str, Enum):
    """Granular classification subtype of web asset."""
    # JavaScript Subtypes
    JAVASCRIPT = "javascript"
    ES_MODULE = "es_module"
    MINIFIED_JS = "minified_js"
    BUNDLED_JS = "bundled_js"
    RUNTIME_BUNDLE = "runtime_bundle"
    FRAMEWORK_CHUNK = "framework_chunk"
    APP_CHUNK = "app_chunk"
    WORKER_SCRIPT = "worker_script"
    SERVICE_WORKER = "service_worker"
    UNKNOWN_SCRIPT = "unknown_script"

    # CSS Subtypes
    STYLESHEET = "stylesheet"
    MINIFIED_CSS = "minified_css"
    THEME_CSS = "theme_css"
    FRAMEWORK_CSS = "framework_css"
    COMPONENT_CSS = "component_css"
    FONT_CSS = "font_css"
    UNKNOWN_CSS = "unknown_css"

    # Image Subtypes
    PNG = "png"
    JPEG = "jpeg"
    GIF = "gif"
    WEBP = "webp"
    AVIF = "avif"
    SVG = "svg"
    ICO = "ico"
    BMP = "bmp"
    OTHER_IMAGE = "other_image"

    # Font Subtypes
    WOFF = "woff"
    WOFF2 = "woff2"
    TTF = "ttf"
    OTF = "otf"
    EOT = "eot"
    OTHER_FONT = "other_font"

    # Document Subtypes
    PDF = "pdf"
    TXT = "txt"
    XML = "xml"
    JSON = "json"
    CSV = "csv"
    OFFICE_DOC = "office_doc"
    ARCHIVE = "archive"
    OTHER_DOC = "other_doc"

    # Media Subtypes
    AUDIO = "audio"
    VIDEO = "video"
    STREAMING_MANIFEST = "streaming_manifest"
    MEDIA_SEGMENT = "media_segment"
    OTHER_MEDIA = "other_media"

    # Other Subtypes
    WEB_MANIFEST = "web_manifest"
    SOURCE_MAP = "source_map"
    WASM = "wasm"
    BINARY_RESOURCE = "binary_resource"
    CONFIG_METADATA = "config_metadata"
    UNKNOWN_RESOURCE = "unknown_resource"


class HostingRelationshipType(str, Enum):
    """Classifies the hosting boundary relationship of the asset."""
    FIRST_PARTY = "first_party"
    THIRD_PARTY = "third_party"
    CDN_HOSTED = "cdn_hosted"
    UNKNOWN_HOSTING = "unknown_hosting"
    HISTORICAL_HOSTING = "historical_hosting"


class AssetChangeType(str, Enum):
    """Categorizes structural/temporal delta between observations."""
    NEW_ASSET = "new_asset"
    PREVIOUSLY_OBSERVED = "previously_observed"
    NOT_OBSERVED_CURRENT = "not_observed_current"
    HASH_CHANGED = "hash_changed"
    SIZE_CHANGED = "size_changed"
    MIME_CHANGED = "mime_changed"
    REDIRECT_CHANGED = "redirect_changed"
    HOSTING_CHANGED = "hosting_changed"
    CDN_CHANGED = "cdn_changed"
    LIBRARY_CHANGED = "library_changed"
    DEPENDENCY_CHANGED = "dependency_changed"
    HISTORICAL_ONLY = "historical_only"
    INCONCLUSIVE = "inconclusive"


class AssetRelationshipType(str, Enum):
    """Semantic relationship between assets, pages, and infrastructure."""
    REFERENCES_ASSET = "references_asset"
    IMPORTS_SCRIPT = "imports_script"
    REFERENCES_CHUNK = "references_chunk"
    IMPORTS_STYLESHEET = "imports_stylesheet"
    REFERENCES_FONT = "references_font"
    REFERENCES_IMAGE = "references_image"
    USES_ASSET = "uses_asset"
    HOSTED_BY = "hosted_by"
    SERVED_THROUGH_CDN = "served_through_cdn"
    HAS_FINGERPRINT = "has_fingerprint"
    OBSERVED_HISTORICALLY = "observed_historically"
    CHANGED_BETWEEN_EXECUTIONS = "changed_between_executions"


class ProvenanceType(str, Enum):
    """Collection or parsing origin of the asset discovery."""
    HTML_PARSED = "html_parsed"
    JS_STATIC_ANALYSIS = "js_static_analysis"
    CSS_PARSED = "css_parsed"
    HTTP_OBSERVED = "http_observed"
    ARCHIVE_OBSERVED = "archive_observed"
    CONTENT_DISCOVERY = "content_discovery"
    INFERRED = "inferred"


class WebAsset(BaseModel):
    """Canonical representation of a discovered web asset."""
    asset_id: str
    url: str
    normalized_url: str
    canonical_url: Optional[str] = None
    origin: str
    hostname: str
    path: str
    extension: str
    category: AssetCategory = AssetCategory.OTHER
    subtype: AssetSubtype = AssetSubtype.UNKNOWN_RESOURCE
    mime_type: str = "application/octet-stream"
    content_length: Optional[int] = None
    hash_sha256: Optional[str] = None
    etag: Optional[str] = None
    last_modified: Optional[str] = None
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    observation_count: int = 1
    is_third_party: bool = False
    is_cdn: bool = False
    cdn_provider: Optional[str] = None
    hosting_type: HostingRelationshipType = HostingRelationshipType.FIRST_PARTY
    confidence: float = 1.0
    metadata: Dict[str, Any] = Field(default_factory=dict)
    referencing_pages: List[str] = Field(default_factory=list)
    libraries: List[str] = Field(default_factory=list)


class AssetObservation(BaseModel):
    """Point-in-time observation of an asset reference or response."""
    observation_id: str
    asset_id: str
    url: str
    source_page: Optional[str] = None
    tag_name: Optional[str] = None
    attribute_name: Optional[str] = None
    status_code: Optional[int] = None
    content_type: Optional[str] = None
    content_length: Optional[int] = None
    hash_sha256: Optional[str] = None
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    execution_id: Optional[str] = None
    headers: Dict[str, str] = Field(default_factory=dict)
    provenance: ProvenanceType = ProvenanceType.HTML_PARSED


class AssetClassification(BaseModel):
    """Format and MIME intelligence evidence."""
    category: AssetCategory
    subtype: AssetSubtype
    mime_type: str
    detected_format: str
    confidence: float
    evidence: List[str] = Field(default_factory=list)
    format_conflicts: List[str] = Field(default_factory=list)


class AssetFingerprint(BaseModel):
    """Cryptographic and structural hash digests for identity verification."""
    sha256: Optional[str] = None
    file_size: Optional[int] = None
    etag: Optional[str] = None
    last_modified: Optional[str] = None
    normalized_hash: Optional[str] = None
    structural_hash: Optional[str] = None


class AssetDependency(BaseModel):
    """Dependency relationship between two resources (e.g. Page->Script, CSS->Font)."""
    dependency_id: str
    source_url: str
    target_url: str
    relationship_type: AssetRelationshipType
    context: Optional[str] = None
    is_dynamic: bool = False
    confidence: float = 1.0
    provenance: ProvenanceType = ProvenanceType.HTML_PARSED


class AssetLibraryIdentification(BaseModel):
    """Evidence-backed identification of a third-party framework or library."""
    identification_id: str
    asset_id: str
    name: str
    version: Optional[str] = None
    confidence: float = 0.8
    evidence: List[str] = Field(default_factory=list)
    detection_method: str = "signature"
    dataset_name: str = "reconx_asset_fingerprint_rules"
    rule_version: str = "1.0.0"


class AssetHostingRelationship(BaseModel):
    """Network and infrastructure hosting classification for an asset."""
    asset_id: str
    hostname: str
    ip_address: Optional[str] = None
    asn: Optional[int] = None
    cdn_provider: Optional[str] = None
    hosting_provider: Optional[str] = None
    hosting_type: HostingRelationshipType = HostingRelationshipType.FIRST_PARTY
    evidence: List[str] = Field(default_factory=list)


class AssetChangeRecord(BaseModel):
    """Delta record between historical observations or executions."""
    change_id: str
    asset_url: str
    change_type: AssetChangeType
    previous_value: Optional[str] = None
    current_value: Optional[str] = None
    detected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    details: Dict[str, Any] = Field(default_factory=dict)


class AssetHistorySnapshot(BaseModel):
    """Snapshot container for temporal comparison."""
    snapshot_id: str
    target: str
    asset_count: int
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    assets: List[WebAsset] = Field(default_factory=list)


class AssetDiscoveryConfig(BaseModel):
    """Configuration options for web asset discovery and intelligence."""
    target: str
    profile: str = "comprehensive_asset_intelligence"
    max_depth: int = 3
    max_pages: int = 200
    max_assets: int = 1000
    include_js_analysis: bool = True
    include_css_analysis: bool = True
    include_metadata: bool = True
    include_libraries: bool = True
    include_fingerprints: bool = True
    include_duplicates: bool = True
    include_cdn_correlation: bool = True
    include_historical: bool = True
    verify_ssl: bool = False
    allow_private_ips: bool = False
    timeout: float = 10.0
    rate_limit: int = 15
    concurrency: int = 5
    max_resource_size: int = 5_000_000


class AssetIntelligenceSession(BaseModel):
    """Complete aggregated session container for Stage 31 execution."""
    session_id: str
    target: str
    config: AssetDiscoveryConfig
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    status: str = "completed"
    assets: List[WebAsset] = Field(default_factory=list)
    observations: List[AssetObservation] = Field(default_factory=list)
    dependencies: List[AssetDependency] = Field(default_factory=list)
    libraries: List[AssetLibraryIdentification] = Field(default_factory=list)
    hosting_relationships: List[AssetHostingRelationship] = Field(default_factory=list)
    changes: List[AssetChangeRecord] = Field(default_factory=list)
    duplicates: Dict[str, List[str]] = Field(default_factory=dict)
    shared_assets: Dict[str, List[str]] = Field(default_factory=dict)
