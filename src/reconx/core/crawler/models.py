"""ReconX Stage 25 — Advanced Web Crawling & Resource Mapping Data Models.

Comprehensive, strongly-typed Pydantic schemas for crawling configuration, URL frontier,
resource classification, link observations, form metadata, robots.txt, sitemaps,
and historical differential analysis.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class CrawlStrategy(str, Enum):
    """Crawl traversal strategy."""
    BREADTH_FIRST = "breadth_first"
    DEPTH_FIRST = "depth_first"
    PRIORITY = "priority"


class ScopeRuleType(str, Enum):
    """Scope boundary enforcement rules."""
    EXACT_HOSTNAME = "exact_hostname"
    EXACT_ORIGIN = "exact_origin"
    DOMAIN_AND_APPROVED_SUBDOMAINS = "domain_and_approved_subdomains"
    HOSTNAME_ALLOWLIST = "hostname_allowlist"
    URL_ALLOWLIST = "url_allowlist"


class ScopeDecision(str, Enum):
    """Classification of target relationship to crawl authorization scope."""
    IN_SCOPE = "in_scope"
    SAME_HOSTNAME = "same_hostname"
    SAME_ORIGIN = "same_origin"
    APPROVED_SUBDOMAIN = "approved_subdomain"
    EXTERNAL_DOMAIN = "external_domain"
    OUT_OF_SCOPE = "out_of_scope"
    PRIVATE_ADDRESS = "private_address"
    UNKNOWN = "unknown"


class ResourceCategory(str, Enum):
    """Fine-grained classification of discovered web resources."""
    HTML_PAGE = "html_page"
    STATIC_JAVASCRIPT = "static_javascript"
    STATIC_CSS = "static_css"
    STATIC_IMAGE = "static_image"
    STATIC_FONT = "static_font"
    STATIC_MEDIA = "static_media"
    DOCUMENT_PDF = "document_pdf"
    DOCUMENT_XML = "document_xml"
    DOCUMENT_JSON = "document_json"
    DOCUMENT_ARCHIVE = "document_archive"
    DOCUMENT_TEXT = "document_text"
    DOCUMENT_OFFICE = "document_office"
    APPLICATION_API = "application_api"
    APPLICATION_MANIFEST = "application_manifest"
    APPLICATION_SOURCE_MAP = "application_source_map"
    APPLICATION_SERVICE_WORKER = "application_service_worker"
    OTHER_BINARY = "other_binary"
    UNKNOWN = "unknown"


class FrontierStatus(str, Enum):
    """Status of an item in the URL frontier."""
    QUEUED = "queued"
    FETCHING = "fetching"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    OUT_OF_SCOPE = "out_of_scope"
    RETRYING = "retrying"


class LinkType(str, Enum):
    """HTML / resource reference source type."""
    ANCHOR = "anchor"
    AREA = "area"
    LINK_TAG = "link_tag"
    SCRIPT_SRC = "script_src"
    IMG_SRC = "img_src"
    SOURCE_SRC = "source_src"
    IFRAME_SRC = "iframe_src"
    FRAME_SRC = "frame_src"
    AUDIO_SRC = "audio_src"
    VIDEO_SRC = "video_src"
    TRACK_SRC = "track_src"
    OBJECT_DATA = "object_data"
    EMBED_SRC = "embed_src"
    FORM_ACTION = "form_action"
    BASE_HREF = "base_href"
    CANONICAL = "canonical"
    ALTERNATE = "alternate"
    PRELOAD = "preload"
    PREFETCH = "prefetch"
    SITEMAP = "sitemap"
    ROBOTS = "robots"
    REDIRECT = "redirect"


class QueryHandlingPolicy(str, Enum):
    """Policy for query parameter normalization and comparison."""
    PRESERVE = "preserve"
    STRIP_TRACKING = "strip_tracking"
    NORMALIZE_ORDER = "normalize_order"
    IGNORE_ALL = "ignore_all"


class CrawlConfig(BaseModel):
    """Comprehensive, bounded configuration for a web crawl session."""
    target: str
    scope_type: ScopeRuleType = ScopeRuleType.EXACT_HOSTNAME
    allowed_hosts: List[str] = Field(default_factory=list)
    allowed_schemes: List[str] = Field(default_factory=lambda: ["http", "https"])
    max_depth: int = Field(default=3, ge=0, le=20)
    max_urls: int = Field(default=200, ge=1, le=10000)
    max_urls_per_host: int = Field(default=50, ge=1, le=2000)
    concurrency: int = Field(default=5, ge=1, le=50)
    rate_limit_rps: float = Field(default=10.0, ge=0.1, le=100.0)
    timeout: float = Field(default=8.0, ge=1.0, le=60.0)
    retry_limit: int = Field(default=2, ge=0, le=5)
    user_agent: str = "ReconX-Crawler/3.0.0 (Research/Authorized)"
    headers: Dict[str, str] = Field(default_factory=dict)
    proxy: Optional[str] = None
    allow_private: bool = False
    follow_redirects: bool = True
    max_redirects: int = Field(default=5, ge=0, le=15)
    parse_robots: bool = True
    parse_sitemaps: bool = True
    collect_forms: bool = True
    collect_static: bool = True
    collect_scripts: bool = True
    strategy: CrawlStrategy = CrawlStrategy.BREADTH_FIRST
    query_handling: QueryHandlingPolicy = QueryHandlingPolicy.STRIP_TRACKING
    max_response_size: int = Field(default=4194304, ge=1024, le=52428800)  # 4MB default


class FrontierItem(BaseModel):
    """State tracking for a URL queued or visited by the crawler."""
    item_id: str
    url: str
    normalized_url: str
    depth: int = 0
    parent_url: Optional[str] = None
    priority: int = 0
    status: FrontierStatus = FrontierStatus.QUEUED
    retry_count: int = 0
    discovery_source: str = "seed"
    discovery_element: Optional[str] = None
    discovery_attribute: Optional[str] = None
    added_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    attempted_at: Optional[datetime] = None


class FormField(BaseModel):
    """Metadata describing an input/select/textarea inside an HTML form."""
    name: str
    field_type: str = "text"
    required: bool = False
    has_value: bool = False  # Never store raw secret values
    id: Optional[str] = None


class FormMetadata(BaseModel):
    """HTML form structure and reconnaissance metadata without submission."""
    form_id: str
    name: Optional[str] = None
    action: str
    normalized_action: str
    method: str = "GET"
    inputs: List[FormField] = Field(default_factory=list)
    selects: List[str] = Field(default_factory=list)
    textareas: List[str] = Field(default_factory=list)
    button_types: List[str] = Field(default_factory=list)
    has_hidden: bool = False
    has_file: bool = False
    associated_page_url: str


class LinkObservation(BaseModel):
    """Recorded reference between web pages and resources."""
    source_url: str
    target_url: str
    normalized_target_url: str
    link_type: LinkType
    element: str
    attribute: str
    anchor_text: Optional[str] = None
    is_internal: bool = True
    scope_decision: ScopeDecision = ScopeDecision.IN_SCOPE


class DiscoveredResource(BaseModel):
    """Evidence-backed representation of an inspected web resource."""
    resource_id: str
    url: str
    normalized_url: str
    final_url: Optional[str] = None
    status_code: int = 0
    content_type: str = ""
    category: ResourceCategory = ResourceCategory.UNKNOWN
    depth: int = 0
    parent_url: Optional[str] = None
    discovery_source: str = ""
    discovery_element: Optional[str] = None
    discovery_attribute: Optional[str] = None
    duration_ms: float = 0.0
    size_bytes: int = 0
    title: Optional[str] = None
    hash_sha256: Optional[str] = None
    is_internal: bool = True
    forms_count: int = 0
    links_count: int = 0
    discovered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class RobotsTxtObservation(BaseModel):
    """Parsed robots.txt directives and discovery metadata."""
    target_url: str
    status_code: int
    user_agents: Dict[str, Dict[str, List[str]]] = Field(default_factory=dict)
    sitemaps: List[str] = Field(default_factory=list)
    crawl_delay: Optional[float] = None
    raw_text: str = ""
    collected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SitemapUrl(BaseModel):
    """Entry extracted from an XML sitemap."""
    loc: str
    lastmod: Optional[str] = None
    changefreq: Optional[str] = None
    priority: Optional[float] = None


class SitemapObservation(BaseModel):
    """Parsed XML sitemap metadata and discovered URLs."""
    sitemap_url: str
    status_code: int
    is_index: bool = False
    urls: List[SitemapUrl] = Field(default_factory=list)
    sub_sitemaps: List[str] = Field(default_factory=list)
    total_urls: int = 0
    collected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CrawlSession(BaseModel):
    """Overall state, statistics, and inventory of an active or completed crawl."""
    session_id: str
    target: str
    config: CrawlConfig
    status: str = "initialized"
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    urls_discovered: int = 0
    urls_processed: int = 0
    urls_skipped: int = 0
    out_of_scope_count: int = 0
    failed_count: int = 0
    resources_by_category: Dict[str, int] = Field(default_factory=dict)
    error_message: Optional[str] = None


class CrawlComparison(BaseModel):
    """Differential delta between two historical crawl sessions."""
    session_a_id: str
    session_b_id: str
    target: str
    new_urls: List[str] = Field(default_factory=list)
    removed_urls: List[str] = Field(default_factory=list)
    retained_urls: List[str] = Field(default_factory=list)
    status_changed_urls: Dict[str, Dict[str, int]] = Field(default_factory=dict)
    new_forms: List[str] = Field(default_factory=list)
    removed_forms: List[str] = Field(default_factory=list)
    category_drift: Dict[str, int] = Field(default_factory=dict)
    compared_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
