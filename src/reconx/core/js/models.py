"""ReconX Stage 26 — JavaScript Intelligence & Client-Side Mapping Data Models.

Provides strongly-typed schemas for JavaScript assets, AST-extracted API endpoints,
frontend client-side routes, SPA architectures, frameworks, workers, source maps,
and historical differential intelligence.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ScriptType(str, Enum):
    """Classification of discovered script resource."""
    EXTERNAL = "external"
    EXTERNAL_BUNDLE = "external_bundle"
    INLINE = "inline"
    INLINE_SCRIPT = "inline_script"
    MODULE = "module"
    WORKER = "worker"
    SERVICE_WORKER = "service_worker"
    UNKNOWN = "unknown"


class DiscoveryMethod(str, Enum):
    """Extraction origin or parser method."""
    STATIC_AST = "static_ast"
    STATIC_REGEX = "static_regex"
    RUNTIME_PASSIVE = "runtime_passive"
    SOURCE_MAP = "source_map"


class EndpointCategory(str, Enum):
    """Semantic category of discovered client-side URL reference."""
    REST_API = "rest_api"
    GRAPHQL = "graphql"
    WEBSOCKET = "websocket"
    EVENT_SOURCE = "event_source"
    STATIC_ASSET = "static_asset"
    INTERNAL_ROUTE = "internal_route"
    EXTERNAL_HOST = "external_host"
    UNKNOWN = "unknown"


class FrontendFramework(str, Enum):
    """Identified frontend JavaScript framework or bundler."""
    REACT = "react"
    NEXTJS = "nextjs"
    VUE = "vue"
    NUXT = "nuxt"
    ANGULAR = "angular"
    SVELTE = "svelte"
    SVELTEKIT = "sveltekit"
    ASTRO = "astro"
    REMIX = "remix"
    GATSBY = "gatsby"
    WEBPACK = "webpack"
    VITE = "vite"
    ROLLUP = "rollup"
    UNKNOWN = "unknown"


class ApplicationArchitecture(str, Enum):
    """Classified client-side rendering architecture."""
    TRADITIONAL_SERVER_RENDERED = "traditional_server_rendered"
    CLIENT_RENDERED_SPA = "client_rendered_spa"
    HYBRID_SSR = "hybrid_ssr"
    STATIC_FRONTEND = "static_frontend"
    UNKNOWN = "unknown"


class ReferenceConfidence(str, Enum):
    """Confidence level of discovered technical observation."""
    CONFIRMED = "confirmed"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    SPECULATIVE = "speculative"


class ScopeDecision(str, Enum):
    """Relationship of discovered reference to authorized target scope."""
    IN_SCOPE = "in_scope"
    APPROVED_SUBDOMAIN = "approved_subdomain"
    EXTERNAL_DOMAIN = "external_domain"
    OUT_OF_SCOPE = "out_of_scope"
    PRIVATE_ADDRESS = "private_address"


class JavaScriptAsset(BaseModel):
    """Discovered JavaScript bundle or inline script block."""
    asset_id: str
    url: str
    normalized_url: str
    parent_page_url: str
    script_type: ScriptType = ScriptType.EXTERNAL
    mime_type: Optional[str] = "application/javascript"
    status_code: int = 200
    size_bytes: int = 0
    content_hash: Optional[str] = None
    has_source_map: bool = False
    source_map_url: Optional[str] = None
    is_inline: bool = False
    is_module: bool = False
    discovered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExtractedEndpoint(BaseModel):
    """API route, URL, or service endpoint referenced in client-side code."""
    endpoint_id: str
    raw_reference: str = ""
    raw_literal: Optional[str] = None
    normalized_url: str
    category: EndpointCategory = EndpointCategory.REST_API
    http_method: Optional[str] = None
    source_script_url: str
    line_number: Optional[int] = None
    column_number: Optional[int] = None
    discovery_method: DiscoveryMethod = DiscoveryMethod.STATIC_AST
    confidence: ReferenceConfidence = ReferenceConfidence.HIGH
    is_static: bool = True
    scope_decision: ScopeDecision = ScopeDecision.IN_SCOPE
    is_reachable: Optional[bool] = None  # None = Unverified static observation

    def model_post_init(self, __context):
        if not self.raw_reference and self.raw_literal:
            self.raw_reference = self.raw_literal
        elif not self.raw_literal and self.raw_reference:
            self.raw_literal = self.raw_reference


class ClientSideRoute(BaseModel):
    """Client-side routing path identified from SPA routing libraries."""
    route_id: str
    path_pattern: str
    framework: FrontendFramework = FrontendFramework.UNKNOWN
    parent_route: Optional[str] = None
    is_dynamic: bool = False
    dynamic_segments: List[str] = Field(default_factory=list)
    source_script_url: str
    source_page_url: Optional[str] = None
    referenced_component: Optional[str] = None


class DynamicImportReference(BaseModel):
    """Dynamic chunk or module import discovered in script."""
    import_id: str
    source_script_url: str
    imported_specifier: str
    resolved_chunk_url: Optional[str] = None
    is_lazy_loaded: bool = True
    line_number: Optional[int] = None


class WorkerObservation(BaseModel):
    """Discovered Web Worker, SharedWorker, or Service Worker registration."""
    worker_id: str
    worker_type: str = "web_worker"  # web_worker, shared_worker, service_worker
    script_url: str
    source_page_url: str
    registration_scope: Optional[str] = None
    source_location: Optional[str] = None


class SourceMapObservation(BaseModel):
    """Source map reference and extracted project layout."""
    source_map_id: str
    source_script_url: str
    source_map_url: str
    file_size: int = 0
    map_version: Optional[int] = None
    source_files_count: int = 0
    source_paths: List[str] = Field(default_factory=list)
    is_collected: bool = False

    @property
    def script_url(self) -> str:
        return self.source_script_url

    @property
    def map_url(self) -> str:
        return self.source_map_url

    @property
    def original_sources(self) -> List[str]:
        return self.source_paths

    @property
    def is_valid(self) -> bool:
        return self.is_collected and bool(self.source_paths or self.map_version)


class FrameworkObservation(BaseModel):
    """Discovered frontend framework or tooling footprint."""
    framework: FrontendFramework
    version_hint: Optional[str] = None
    confidence: ReferenceConfidence = ReferenceConfidence.HIGH
    evidence: List[str] = Field(default_factory=list)
    detected_from_asset: str = ""


class SpaArchitectureObservation(BaseModel):
    """Evidence-backed classification of client-side application architecture."""
    target: str
    architecture_type: ApplicationArchitecture
    routing_type: str = "none"  # history_api, hash_based, server, none
    frameworks_detected: List[FrontendFramework] = Field(default_factory=list)
    dynamic_routes_count: int = 0
    endpoints_count: int = 0
    evidence: List[str] = Field(default_factory=list)


class JavaScriptRelationship(BaseModel):
    """Directional relationship between client-side assets and endpoints."""
    source_id: str
    source_type: str
    target_id: str
    target_type: str
    relationship_type: str
    evidence: Optional[str] = None


class JsCrawlConfig(BaseModel):
    """Configuration options for JavaScript intelligence and analysis."""
    target: str
    scope_type: str = "exact_hostname"
    allowed_hosts: List[str] = Field(default_factory=list)
    max_depth: int = Field(default=2, ge=0, le=10)
    max_scripts: int = Field(default=50, ge=1, le=500)
    max_script_size_bytes: int = Field(default=5242880, ge=1024, le=52428800)  # 5MB
    parse_inline_scripts: bool = True
    extract_routes: bool = True
    detect_frameworks: bool = True
    extract_source_maps: bool = True
    collect_source_maps: bool = False  # Bounded; requires explicit opt-in
    discover_workers: bool = True
    enable_runtime_observation: bool = False  # Strict isolation required
    timeout: float = Field(default=8.0, ge=1.0, le=60.0)
    allow_private: bool = False


class JsAnalysisSession(BaseModel):
    """Overview and statistics of a JavaScript intelligence analysis run."""
    session_id: str
    target: str
    config: JsCrawlConfig
    status: str = "completed"
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    scripts_discovered: int = 0
    scripts_analyzed: int = 0
    endpoints_discovered: int = 0
    routes_discovered: int = 0
    workers_discovered: int = 0
    sourcemaps_discovered: int = 0
    frameworks_identified: List[str] = Field(default_factory=list)
    architecture: Optional[SpaArchitectureObservation] = None


class JsHistoricalDiff(BaseModel):
    """Differential comparison between two historical JavaScript analyses."""
    session_a_id: str
    session_b_id: str
    target: str
    new_scripts: List[str] = Field(default_factory=list)
    removed_scripts: List[str] = Field(default_factory=list)
    new_endpoints: List[str] = Field(default_factory=list)
    removed_endpoints: List[str] = Field(default_factory=list)
    new_routes: List[str] = Field(default_factory=list)
    removed_routes: List[str] = Field(default_factory=list)
    changed_frameworks: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
