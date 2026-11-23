"""ReconX Stage 32 — JavaScript Asset Discovery & Deep Script Inventory Data Models.

Defines Pydantic V2 schemas for JavaScript asset inventories, inline scripts,
module preloads, import maps, build manifests, bundles/chunks, hosting classifications,
dependency graphs, and historical tracking.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ScriptClassification(str, Enum):
    """Categorization of discovered JavaScript asset."""
    MAIN_APPLICATION_BUNDLE = "main_application_bundle"
    RUNTIME_BUNDLE = "runtime_bundle"
    VENDOR_BUNDLE = "vendor_bundle"
    ROUTE_CHUNK = "route_chunk"
    LAZY_CHUNK = "lazy_chunk"
    SHARED_CHUNK = "shared_chunk"
    FRAMEWORK_RUNTIME = "framework_runtime"
    WORKER_SCRIPT = "worker_script"
    SERVICE_WORKER = "service_worker"
    MODULE_ENTRY = "module_entry"
    THIRD_PARTY_LIBRARY = "third_party_library"
    INLINE_SCRIPT = "inline_script"
    IMPORT_MAP = "import_map"
    PRELOAD_RESOURCE = "preload_resource"
    BUILD_MANIFEST = "build_manifest"
    UNKNOWN = "unknown"


class ScriptLifecycleStatus(str, Enum):
    """Accurate lifecycle state of a script resource."""
    DISCOVERED_REFERENCE = "discovered_reference"
    NORMALIZED_ASSET = "normalized_asset"
    RETRIEVED_RESOURCE = "retrieved_resource"
    PARSED_RESOURCE = "parsed_resource"
    FRAMEWORK_ASSOCIATED = "framework_associated"
    HISTORICALLY_OBSERVED = "historically_observed"


class HostingClassification(str, Enum):
    """Hosting boundary classification for JavaScript resources."""
    SAME_ORIGIN = "same_origin"
    SAME_SITE = "same_site"
    FIRST_PARTY_HOSTED = "first_party_hosted"
    THIRD_PARTY_HOSTED = "third_party_hosted"
    CDN_HOSTED = "cdn_hosted"
    EXTERNAL_PROVIDER = "external_provider"
    UNKNOWN = "unknown"


class BuildToolType(str, Enum):
    """Identified bundler or build tool from technical markers."""
    WEBPACK = "webpack"
    VITE = "vite"
    NEXTJS = "nextjs"
    NUXT = "nuxt"
    ANGULAR = "angular"
    REACT = "react"
    VUE = "vue"
    SVELTE_KIT = "svelte_kit"
    ASTRO = "astro"
    REMIX = "remix"
    PARCEL = "parcel"
    ROLLUP = "rollup"
    UNKNOWN = "unknown"


class JsRelationshipType(str, Enum):
    """Semantic relationship types between pages, scripts, and components."""
    PAGE_TO_SCRIPT = "page_to_script"
    PAGE_TO_INLINE_SCRIPT = "page_to_inline_script"
    SCRIPT_TO_IMPORTED_MODULE = "script_to_imported_module"
    SCRIPT_TO_DYNAMIC_IMPORT = "script_to_dynamic_import"
    SCRIPT_TO_WORKER = "script_to_worker"
    SCRIPT_TO_SERVICE_WORKER = "script_to_service_worker"
    SCRIPT_TO_SOURCEMAP = "script_to_sourcemap"
    APPLICATION_TO_ENTRY_POINT = "application_to_entry_point"
    BUNDLE_TO_CHUNK = "bundle_to_chunk"
    ASSET_TO_THIRD_PARTY_LIBRARY = "asset_to_third_party_library"
    ASSET_TO_CDN = "asset_to_cdn"


class JsProvenanceSource(str, Enum):
    """Exact discovery vector or extraction origin."""
    HTML_SCRIPT_ELEMENT = "html_script_element"
    HTML_INLINE_BLOCK = "html_inline_block"
    HTML_MODULEPRELOAD = "html_modulepreload"
    HTML_PRELOAD = "html_preload"
    IMPORT_MAP_JSON = "import_map_json"
    BUILD_MANIFEST_JSON = "build_manifest_json"
    JS_STATIC_IMPORT = "js_static_import"
    JS_DYNAMIC_IMPORT = "js_dynamic_import"
    JS_WORKER_CONSTRUCTOR = "js_worker_constructor"
    JS_SERVICE_WORKER_REGISTER = "js_service_worker_register"
    HTTP_HEADER_SOURCEMAP = "http_header_sourcemap"
    HISTORICAL_ARCHIVE = "historical_archive"


class ScriptAttributeMetadata(BaseModel):
    """Technical metadata extracted from HTML script element attributes."""
    src: Optional[str] = None
    script_type: str = "text/javascript"
    is_module: bool = False
    is_async: bool = False
    is_defer: bool = False
    is_nomodule: bool = False
    integrity: Optional[str] = None
    crossorigin: Optional[str] = None
    referrerpolicy: Optional[str] = None
    has_nonce: bool = False  # Boolean only — never expose actual nonce values
    id_attr: Optional[str] = None
    class_attr: Optional[str] = None


class InlineScriptBlock(BaseModel):
    """Embedded inline script block treated as a first-class inventory resource."""
    inline_id: str
    source_page_url: str
    position_index: int
    script_type: str = "text/javascript"
    char_length: int = 0
    byte_length: int = 0
    hash_sha256: str
    has_module_syntax: bool = False
    has_source_map_url: bool = False
    source_map_url: Optional[str] = None
    extracted_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    raw_snippet: str = ""
    status: ScriptLifecycleStatus = ScriptLifecycleStatus.PARSED_RESOURCE


class ManifestAssetReference(BaseModel):
    """Framework or bundler build manifest identifying JavaScript assets."""
    manifest_id: str
    manifest_type: BuildToolType
    manifest_url: str
    referenced_chunks: List[str] = Field(default_factory=list)
    entry_points: List[str] = Field(default_factory=list)
    routes_map: Dict[str, List[str]] = Field(default_factory=dict)
    evidence: List[str] = Field(default_factory=list)


class JsAssetInventoryItem(BaseModel):
    """Canonical representation of a discovered JavaScript asset in the inventory."""
    asset_id: str
    url: str
    normalized_url: str
    canonical_url: str
    origin: str
    hostname: str
    referring_pages: List[str] = Field(default_factory=list)
    discovery_sources: List[JsProvenanceSource] = Field(default_factory=list)
    script_category: ScriptClassification = ScriptClassification.UNKNOWN
    script_attributes: Optional[ScriptAttributeMetadata] = None
    lifecycle_status: ScriptLifecycleStatus = ScriptLifecycleStatus.DISCOVERED_REFERENCE
    hosting_classification: HostingClassification = HostingClassification.UNKNOWN
    cdn_provider: Optional[str] = None
    build_tool: BuildToolType = BuildToolType.UNKNOWN
    framework: str = "unknown"
    is_inline: bool = False
    inline_block_id: Optional[str] = None
    mime_type: str = "application/javascript"
    content_length: Optional[int] = None
    hash_sha256: Optional[str] = None
    has_source_map: bool = False
    source_map_url: Optional[str] = None
    imported_modules: List[str] = Field(default_factory=list)
    dynamic_imports: List[str] = Field(default_factory=list)
    worker_references: List[str] = Field(default_factory=list)
    service_workers: List[str] = Field(default_factory=list)
    libraries: List[str] = Field(default_factory=list)
    confidence: float = 1.0
    evidence: List[str] = Field(default_factory=list)
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_historical: bool = False


class JsDependencyEdge(BaseModel):
    """Directed edge in the JavaScript dependency graph."""
    edge_id: str
    source_id: str
    target_id: str
    relationship_type: JsRelationshipType
    context: Optional[str] = None
    confidence: float = 1.0
    provenance: JsProvenanceSource = JsProvenanceSource.HTML_SCRIPT_ELEMENT


class JsDiscoveryConfig(BaseModel):
    """Execution options for deep JavaScript asset discovery and inventory."""
    target: str
    profile: str = "comprehensive_js_intelligence"
    max_scripts: int = 500
    max_individual_size_bytes: int = 5_000_000  # 5MB per script
    max_total_collection_bytes: int = 25_000_000  # 25MB total
    include_inline: bool = True
    include_modules: bool = True
    include_manifests: bool = True
    include_workers: bool = True
    include_sourcemaps: bool = True
    include_libraries: bool = True
    include_cdn_correlation: bool = True
    include_historical: bool = True
    verify_ssl: bool = False
    allow_private_ips: bool = False
    timeout: float = 10.0
    rate_limit: int = 15
    concurrency: int = 5


class JsDiscoverySession(BaseModel):
    """Complete aggregated session container for Stage 32 execution."""
    session_id: str
    target: str
    config: JsDiscoveryConfig
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    status: str = "completed"
    items: List[JsAssetInventoryItem] = Field(default_factory=list)
    inline_scripts: List[InlineScriptBlock] = Field(default_factory=list)
    manifests: List[ManifestAssetReference] = Field(default_factory=list)
    dependencies: List[JsDependencyEdge] = Field(default_factory=list)
    total_scripts_discovered: int = 0
    total_inline_blocks: int = 0
    total_chunks_identified: int = 0
    total_modules_discovered: int = 0
    cdn_hosted_count: int = 0
    third_party_count: int = 0
    sourcemap_count: int = 0
    metadata: Dict[str, Any] = Field(default_factory=dict)
