"""ReconX Stage 30 — Web Application Structure Mapping Data Models.

Defines schemas for logical application boundaries, page inventories, URL hierarchies,
resource relationship dependencies, client-side routes, API references, form metadata,
component classifications, framework architectures, and historical structural comparisons.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
import hashlib
from typing import Any, Dict, List, Optional, Set
from pydantic import BaseModel, Field


class ApplicationBoundaryType(str, Enum):
    """Type of logical web application boundary."""
    ORIGIN_BOUNDARY = "origin_boundary"
    HOSTNAME_BOUNDARY = "hostname_boundary"
    PATH_PREFIX_BOUNDARY = "path_prefix_boundary"
    MULTI_HOST_BOUNDARY = "multi_host_boundary"
    SHARED_CDN_BOUNDARY = "shared_cdn_boundary"
    UNKNOWN = "unknown"


class ApplicationArchitectureType(str, Enum):
    """High-level application architecture and rendering methodology."""
    SPA = "spa"
    SERVER_RENDERED = "server_rendered"
    STATIC_WEBSITE = "static_website"
    HYBRID_SSR = "hybrid_ssr"
    CMS_DRIVEN = "cms_driven"
    DOCUMENTATION_PLATFORM = "documentation_platform"
    UNKNOWN = "unknown"


class ComponentCategory(str, Enum):
    """Semantic classification of an application component or page."""
    LANDING_PAGE = "landing_page"
    CONTENT_PAGE = "content_page"
    DOCUMENTATION = "documentation"
    AUTH_PAGE = "auth_page"
    ACCOUNT_PAGE = "account_page"
    PRODUCT_PAGE = "product_page"
    SEARCH_PAGE = "search_page"
    STATIC_RESOURCE = "static_resource"
    JAVASCRIPT_APP = "javascript_app"
    API_REFERENCE = "api_reference"
    MEDIA_RESOURCE = "media_resource"
    EMBEDDED_APP = "embedded_app"
    ERROR_PAGE = "error_page"
    REDIRECT_PAGE = "redirect_page"
    UNKNOWN = "unknown"


class ResourceRelationshipType(str, Enum):
    """Evidence-backed relationship between application pages, routes, and resources."""
    PAGE_REFERENCES_SCRIPT = "page_references_script"
    PAGE_REFERENCES_STYLESHEET = "page_references_stylesheet"
    PAGE_REFERENCES_IMAGE = "page_references_image"
    PAGE_REFERENCES_FONT = "page_references_font"
    PAGE_REFERENCES_DOCUMENT = "page_references_document"
    PAGE_REFERENCES_IFRAME = "page_references_iframe"
    PAGE_REFERENCES_MEDIA = "page_references_media"
    PAGE_REFERENCES_API = "page_references_api"
    PAGE_REFERENCES_PAGE = "page_references_page"
    PAGE_REFERENCES_CANONICAL = "page_references_canonical"
    RESOURCE_IMPORTS_RESOURCE = "resource_imports_resource"
    RESOURCE_REDIRECTS_TO = "resource_redirects_to"
    BELONGS_TO_APPLICATION = "belongs_to_application"
    ASSOCIATED_WITH_HOSTNAME = "associated_with_hostname"


class RelationshipProvenance(str, Enum):
    """Origin and evidence certainty of a relationship link."""
    DIRECTLY_OBSERVED = "directly_observed"
    STATICALLY_EXTRACTED = "statically_extracted"
    RUNTIME_OBSERVED = "runtime_observed"
    INFERRED = "inferred"
    HISTORICAL = "historical"


class StructuralChangeType(str, Enum):
    """Classification of structural difference between collection snapshots."""
    NEWLY_OBSERVED = "newly_observed"
    PREVIOUSLY_OBSERVED = "previously_observed"
    NOT_OBSERVED_CURRENT = "not_observed_current"
    CHANGED_EVIDENCE = "changed_evidence"
    INCONCLUSIVE = "inconclusive"


class ApplicationBoundary(BaseModel):
    """Defines a logical web application boundary demarcated by origins, paths, and vhosts."""
    boundary_id: str = Field(default_factory=lambda: hashlib.sha256(str(datetime.now(timezone.utc).timestamp()).encode()).hexdigest()[:16])
    name: str
    boundary_type: ApplicationBoundaryType = ApplicationBoundaryType.ORIGIN_BOUNDARY
    origins: List[str] = Field(default_factory=list)
    hostnames: List[str] = Field(default_factory=list)
    path_prefixes: List[str] = Field(default_factory=list)
    root_url: str = ""
    confidence: float = 1.0
    evidence: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ApplicationPage(BaseModel):
    """Inventory record for a discovered web page within an application boundary."""
    page_id: str = Field(default_factory=lambda: hashlib.sha256(str(datetime.now(timezone.utc).timestamp()).encode()).hexdigest()[:16])
    boundary_id: Optional[str] = None
    original_url: str
    normalized_url: str
    origin: str
    hostname: str
    path: str
    status_code: int = 200
    mime_type: Optional[str] = "text/html"
    title: Optional[str] = None
    canonical_url: Optional[str] = None
    response_fingerprint: Optional[str] = None
    redirect_chain: List[str] = Field(default_factory=list)
    referencing_pages: List[str] = Field(default_factory=list)
    referenced_resources: List[str] = Field(default_factory=list)
    api_references: List[str] = Field(default_factory=list)
    forms_count: int = 0
    component_category: ComponentCategory = ComponentCategory.CONTENT_PAGE
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    provenance: RelationshipProvenance = RelationshipProvenance.DIRECTLY_OBSERVED


class ApplicationRoute(BaseModel):
    """Client-side route identified through frontend JavaScript analysis."""
    route_id: str = Field(default_factory=lambda: hashlib.sha256(str(datetime.now(timezone.utc).timestamp()).encode()).hexdigest()[:16])
    boundary_id: Optional[str] = None
    route_pattern: str
    framework: Optional[str] = None
    is_dynamic: bool = False
    parameters: List[str] = Field(default_factory=list)
    source_resource_url: str = ""
    confidence: float = 0.90
    provenance: RelationshipProvenance = RelationshipProvenance.STATICALLY_EXTRACTED
    discovered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ApplicationResource(BaseModel):
    """Discovered static or dynamic web resource (JS, CSS, Image, Font, Doc)."""
    resource_id: str = Field(default_factory=lambda: hashlib.sha256(str(datetime.now(timezone.utc).timestamp()).encode()).hexdigest()[:16])
    boundary_id: Optional[str] = None
    url: str
    normalized_url: str
    resource_category: str = "static_resource"
    mime_type: Optional[str] = None
    size_bytes: int = 0
    content_hash: Optional[str] = None
    referencing_pages: List[str] = Field(default_factory=list)
    is_shared: bool = False
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    provenance: RelationshipProvenance = RelationshipProvenance.DIRECTLY_OBSERVED


class ApplicationApiReference(BaseModel):
    """API-like endpoint reference extracted from pages or JavaScript bundles."""
    api_id: str = Field(default_factory=lambda: hashlib.sha256(str(datetime.now(timezone.utc).timestamp()).encode()).hexdigest()[:16])
    boundary_id: Optional[str] = None
    raw_url: str
    normalized_url: str
    base_path: str = ""
    http_method: Optional[str] = None
    referencing_resources: List[str] = Field(default_factory=list)
    confidence: float = 0.85
    provenance: RelationshipProvenance = RelationshipProvenance.STATICALLY_EXTRACTED
    discovered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ApplicationForm(BaseModel):
    """HTML form structure and reconnaissance metadata without submission."""
    form_id: str = Field(default_factory=lambda: hashlib.sha256(str(datetime.now(timezone.utc).timestamp()).encode()).hexdigest()[:16])
    boundary_id: Optional[str] = None
    page_url: str
    action_url: str
    method: str = "GET"
    field_count: int = 0
    fields: List[Dict[str, Any]] = Field(default_factory=list)
    is_auth_related: bool = False
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ApplicationReference(BaseModel):
    """Evidence-backed relationship link between application entities."""
    reference_id: str = Field(default_factory=lambda: hashlib.sha256(str(datetime.now(timezone.utc).timestamp()).encode()).hexdigest()[:16])
    boundary_id: Optional[str] = None
    source_id: str
    destination_id: str
    relationship_type: ResourceRelationshipType
    provenance: RelationshipProvenance = RelationshipProvenance.DIRECTLY_OBSERVED
    confidence: float = 1.0
    discovery_method: str = "html_analysis"
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ApplicationStructureSnapshot(BaseModel):
    """Comprehensive snapshot of an application's reconstructed structure."""
    snapshot_id: str = Field(default_factory=lambda: hashlib.sha256(str(datetime.now(timezone.utc).timestamp()).encode()).hexdigest()[:16])
    target: str
    boundaries: List[ApplicationBoundary] = Field(default_factory=list)
    pages_count: int = 0
    routes_count: int = 0
    resources_count: int = 0
    apis_count: int = 0
    forms_count: int = 0
    architecture: ApplicationArchitectureType = ApplicationArchitectureType.UNKNOWN
    framework: Optional[str] = None
    summary: Dict[str, Any] = Field(default_factory=dict)
    captured_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ApplicationStructureComparison(BaseModel):
    """Differential analysis between two application structure snapshots or historical data."""
    comparison_id: str = Field(default_factory=lambda: hashlib.sha256(str(datetime.now(timezone.utc).timestamp()).encode()).hexdigest()[:16])
    base_snapshot_id: str
    target_snapshot_id: str
    new_pages: List[str] = Field(default_factory=list)
    removed_pages: List[str] = Field(default_factory=list)
    new_routes: List[str] = Field(default_factory=list)
    removed_routes: List[str] = Field(default_factory=list)
    new_resources: List[str] = Field(default_factory=list)
    removed_resources: List[str] = Field(default_factory=list)
    changed_frameworks: Dict[str, Any] = Field(default_factory=dict)
    changes_summary: Dict[str, Any] = Field(default_factory=dict)
    compared_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ApplicationStructureConfig(BaseModel):
    """Configuration options for application structure mapping execution."""
    target: str
    depth: int = 3
    max_pages: int = 200
    max_resources: int = 500
    include_js_analysis: bool = True
    include_routes: bool = True
    include_apis: bool = True
    include_forms: bool = True
    include_historical: bool = True
    compare_with_snapshot_id: Optional[str] = None
    rate_limit: int = 10
    timeout: float = 10.0
    verify_ssl: bool = False
    allow_private_ips: bool = False
    authorized_domains: List[str] = Field(default_factory=list)
