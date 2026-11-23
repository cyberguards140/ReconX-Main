"""ReconX Stage 28 — Content and Directory Discovery Data Models.

Defines Pydantic models, domain enums, discovery modes, response classifications,
fingerprint definitions, hierarchy trees, and differential comparison structures.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ContentDiscoveryMode(str, Enum):
    """Execution modes for web content and directory discovery."""
    DIRECTORY = "directory"
    FILE = "file"
    EXTENSION = "extension"
    KNOWN_RESOURCE = "known_resource"
    CUSTOM_CANDIDATE = "custom_candidate"
    TARGETED_PATH = "targeted_path"


class HttpResponseClassification(str, Enum):
    """Multi-signal HTTP response classifications."""
    ACCESSIBLE_PAGE = "accessible_page"
    ACCESSIBLE_DIRECTORY = "accessible_directory"
    ACCESSIBLE_FILE = "accessible_file"
    REDIRECT = "redirect"
    FORBIDDEN = "forbidden"
    AUTH_REQUIRED = "auth_required"
    NOT_FOUND = "not_found"
    RATE_LIMITED = "rate_limited"
    SERVER_ERROR = "server_error"
    SOFT_404 = "soft_404"
    WILDCARD_RESPONSE = "wildcard_response"
    EMPTY_RESPONSE = "empty_response"
    UNKNOWN = "unknown"
    INCONCLUSIVE = "inconclusive"


class ContentResourceCategory(str, Enum):
    """Categorization of discovered web resources."""
    HTML = "html"
    JAVASCRIPT = "javascript"
    CSS = "css"
    JSON = "json"
    XML = "xml"
    IMAGE = "image"
    FONT = "font"
    DOCUMENT = "document"
    MEDIA = "media"
    ARCHIVE = "archive"
    API_ENDPOINT = "api_endpoint"
    STATIC_RESOURCE = "static_resource"
    CONFIGURATION = "configuration"
    SOURCE_MAP = "source_map"
    LOGIN_AUTH = "login_auth"
    ADMIN_PORTAL = "admin_portal"
    UNKNOWN = "unknown"


class WildcardConfidence(str, Enum):
    """Confidence levels for wildcard response behavior."""
    CONFIRMED_WILDCARD = "confirmed_wildcard"
    PROBABLE_WILDCARD = "probable_wildcard"
    NO_WILDCARD = "no_wildcard"
    INCONCLUSIVE = "inconclusive"


class ContentComparisonStatus(str, Enum):
    """Cross-stage differential comparison states."""
    NEWLY_OBSERVED = "newly_observed"
    PREVIOUSLY_OBSERVED = "previously_observed"
    HISTORICAL_ONLY = "historical_only"
    CURRENT_ONLY = "current_only"
    STATUS_CHANGED = "status_changed"
    MIME_CHANGED = "mime_changed"
    FINGERPRINT_CHANGED = "fingerprint_changed"
    REDIRECT_CHANGED = "redirect_changed"
    CLASSIFICATION_CHANGED = "classification_changed"
    INCONCLUSIVE = "inconclusive"


class WordlistMetadataRecord(BaseModel):
    """Metadata tracking for wordlists used in candidate generation."""
    wordlist_id: str
    name: str
    source: str
    license: str = "MIT / Public Domain"
    version: str = "1.0.0"
    file_path: str
    entry_count: int = 0
    encoding: str = "utf-8"
    last_modified: Optional[datetime] = None
    integrity_hash: str = ""
    is_builtin: bool = False
    is_validated: bool = True


class ContentCandidate(BaseModel):
    """An individual generated path candidate to probe."""
    candidate_id: str
    path: str
    normalized_path: str
    discovery_mode: ContentDiscoveryMode
    source_wordlist: str = "builtin"
    prefix: Optional[str] = None
    suffix: Optional[str] = None
    depth: int = 1
    provenance_rule: str = "wordlist"


class ResponseFingerprint(BaseModel):
    """Fingerprint representing stable characteristics of an HTTP response."""
    status_code: int
    content_type: str = ""
    content_length: int = 0
    body_hash: str = ""
    page_title: Optional[str] = None
    server_header: Optional[str] = None
    header_hash: str = ""
    word_count: int = 0
    line_count: int = 0


class WildcardEvidence(BaseModel):
    """Documented evidence from randomized baseline queries establishing wildcard behavior."""
    target: str
    baseline_paths: List[str] = Field(default_factory=list)
    status_codes: List[int] = Field(default_factory=list)
    content_lengths: List[int] = Field(default_factory=list)
    body_hashes: List[str] = Field(default_factory=list)
    detected_confidence: WildcardConfidence = WildcardConfidence.NO_WILDCARD
    explanation: str = ""


class Soft404Evidence(BaseModel):
    """Evidence indicating a 200 OK or 302 response is an application-level not-found condition."""
    target: str
    baseline_path: str
    status_code: int
    content_length: int
    body_hash: str
    title: Optional[str] = None
    similarity_score: float = 0.0
    explanation: str = ""


class ContentObservation(BaseModel):
    """Raw observation resulting from an HTTP probe to a candidate path."""
    observation_id: str
    session_id: str
    requested_url: str
    normalized_url: str
    path: str
    hostname: str
    http_method: str = "GET"
    status_code: int
    response_headers: Dict[str, str] = Field(default_factory=dict)
    content_type: str = ""
    content_length: int = 0
    response_duration_ms: float = 0.0
    redirect_chain: List[str] = Field(default_factory=list)
    final_url: str = ""
    response_fingerprint: Optional[ResponseFingerprint] = None
    classification: HttpResponseClassification = HttpResponseClassification.UNKNOWN
    resource_category: ContentResourceCategory = ContentResourceCategory.UNKNOWN
    discovery_mode: ContentDiscoveryMode = ContentDiscoveryMode.DIRECTORY
    wordlist_name: str = ""
    is_soft_404: bool = False
    is_wildcard: bool = False
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ContentResource(BaseModel):
    """Aggregated confirmed web resource or directory entity."""
    resource_id: str
    session_id: str
    canonical_url: str
    hostname: str
    path: str
    depth: int = 1
    is_directory: bool = False
    file_extension: Optional[str] = None
    resource_category: ContentResourceCategory = ContentResourceCategory.UNKNOWN
    status_code: int
    content_length: int = 0
    content_type: str = ""
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    observation_count: int = 1


class DirectoryHierarchyNode(BaseModel):
    """Hierarchical node representing an inferred URL directory or file node."""
    path: str
    segment: str
    depth: int = 0
    is_directory: bool = True
    direct_children_count: int = 0
    total_descendants_count: int = 0
    status_distribution: Dict[int, int] = Field(default_factory=dict)
    resource_categories: Dict[str, int] = Field(default_factory=dict)
    children: Dict[str, DirectoryHierarchyNode] = Field(default_factory=dict)


class ContentComparisonResult(BaseModel):
    """Differential analysis between current content discovery, crawl, and archive records."""
    path: str
    canonical_url: str
    comparison_status: ContentComparisonStatus
    historical_status: Optional[int] = None
    live_crawl_status: Optional[int] = None
    current_discovery_status: Optional[int] = None
    explanation: str = ""


class ContentDiscoveryConfig(BaseModel):
    """Comprehensive execution configuration for Content and Directory Discovery."""
    target: str
    discovery_mode: ContentDiscoveryMode = ContentDiscoveryMode.DIRECTORY
    wordlists: List[str] = Field(default_factory=lambda: ["common_directories"])
    custom_paths: List[str] = Field(default_factory=list)
    custom_extensions: List[str] = Field(default_factory=lambda: ["html", "php", "js", "json", "txt"])
    prefixes: List[str] = Field(default_factory=list)
    suffixes: List[str] = Field(default_factory=list)
    http_method: str = "GET"
    status_codes: str = "200,204,301,302,307,401,403"
    filter_codes: str = "404"
    filter_size: Optional[str] = None
    follow_redirects: bool = False
    max_redirects: int = 5
    timeout: float = 10.0
    concurrency: int = 10
    rate_limit: int = 0
    max_candidates: int = 1000
    max_depth: int = 3
    detect_wildcards: bool = True
    detect_soft_404: bool = True
    tool_name: str = "native"
    allow_private: bool = False
    extract_hierarchy: bool = True


class ContentDiscoverySession(BaseModel):
    """Complete execution record of a content discovery run."""
    session_id: str
    target: str
    config: ContentDiscoveryConfig
    start_time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    status: str = "running"
    candidates_generated: int = 0
    requests_sent: int = 0
    resources_discovered: int = 0
    soft_404_count: int = 0
    wildcard_count: int = 0
    wildcard_evidence: Optional[WildcardEvidence] = None
    soft_404_evidence: Optional[Soft404Evidence] = None
    errors: List[str] = Field(default_factory=list)
    summary: Dict[str, Any] = Field(default_factory=dict)


class ContentComparisonReport(BaseModel):
    """Cross-stage longitudinal comparison report."""
    session_id: str
    target: str
    total_historical_urls: int = 0
    total_live_crawl_urls: int = 0
    total_content_discovered: int = 0
    delta_breakdown: Dict[str, int] = Field(default_factory=dict)
    comparisons: List[ContentComparisonResult] = Field(default_factory=list)
