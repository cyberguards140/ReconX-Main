"""
ReconX Stage 24 — HTTP Intelligence, Advanced Web Response Analysis & Web Technology Discovery Models.
Provides authoritative Pydantic models, enumerations, and schemas for HTTP request configurations,
response classifications, redirect chains, header intelligence, cookie metadata, content classification,
technology fingerprints, response fingerprints, and historical comparisons.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
import hashlib
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class HttpMethod(str, Enum):
    GET = "GET"
    HEAD = "HEAD"
    # Safe reconnaissance methods only
    OPTIONS = "OPTIONS"


class HttpStatusClass(str, Enum):
    INFORMATIONAL = "1xx_INFORMATIONAL"
    SUCCESS = "2xx_SUCCESS"
    REDIRECT = "3xx_REDIRECT"
    CLIENT_ERROR = "4xx_CLIENT_ERROR"
    SERVER_ERROR = "5xx_SERVER_ERROR"
    TRANSPORT_ERROR = "0xx_TRANSPORT_ERROR"


class ResponseCategory(str, Enum):
    SUCCESSFUL_RESPONSE = "SUCCESSFUL_RESPONSE"
    REDIRECT = "REDIRECT"
    CLIENT_ERROR = "CLIENT_ERROR"
    SERVER_ERROR = "SERVER_ERROR"
    AUTHENTICATION_REQUIRED = "AUTHENTICATION_REQUIRED"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    RATE_LIMITED = "RATE_LIMITED"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"
    NO_CONTENT = "NO_CONTENT"
    PARTIAL_CONTENT = "PARTIAL_CONTENT"
    TIMEOUT = "TIMEOUT"
    CONNECTION_REFUSED = "CONNECTION_REFUSED"
    TLS_FAILURE = "TLS_FAILURE"
    DNS_FAILURE = "DNS_FAILURE"
    CONNECTION_RESET = "CONNECTION_RESET"
    INVALID_RESPONSE = "INVALID_RESPONSE"
    OVERSIZED_RESPONSE = "OVERSIZED_RESPONSE"
    UNSUPPORTED_PROTOCOL = "UNSUPPORTED_PROTOCOL"
    UNKNOWN = "UNKNOWN"


class ContentTypeCategory(str, Enum):
    HTML = "HTML"
    XHTML = "XHTML"
    JSON = "JSON"
    XML = "XML"
    PLAIN_TEXT = "PLAIN_TEXT"
    CSS = "CSS"
    JAVASCRIPT = "JAVASCRIPT"
    IMAGE = "IMAGE"
    FONT = "FONT"
    PDF = "PDF"
    ARCHIVE = "ARCHIVE"
    BINARY = "BINARY"
    STREAMING = "STREAMING"
    UNKNOWN = "UNKNOWN"


class TechnologyCategory(str, Enum):
    WEB_SERVER = "WEB_SERVER"
    REVERSE_PROXY = "REVERSE_PROXY"
    CDN = "CDN"
    WEB_FRAMEWORK = "WEB_FRAMEWORK"
    APP_SERVER = "APP_SERVER"
    PROGRAMMING_LANGUAGE = "PROGRAMMING_LANGUAGE"
    CMS = "CMS"
    HOSTING_PLATFORM = "HOSTING_PLATFORM"
    LOAD_BALANCER = "LOAD_BALANCER"
    SECURITY_MECHANISM = "SECURITY_MECHANISM"
    ANALYTICS = "ANALYTICS"
    CSS_FRAMEWORK = "CSS_FRAMEWORK"
    JS_LIBRARY = "JS_LIBRARY"
    OTHER = "OTHER"


class ChangeConfidence(str, Enum):
    CONFIRMED = "CONFIRMED"
    PROBABLE = "PROBABLE"
    VARIATION = "VARIATION"
    TEMPORARY_FAILURE = "TEMPORARY_FAILURE"
    INCOMPLETE = "INCOMPLETE"
    UNKNOWN = "UNKNOWN"


class HttpRequestConfig(BaseModel):
    """Configuration for safe, bounded HTTP reconnaissance requests."""
    model_config = ConfigDict(extra="ignore")

    method: HttpMethod = HttpMethod.GET
    user_agent: str = "ReconX/3.0.0 (Authorized Security Research; https://reconx.local)"
    custom_headers: Dict[str, str] = Field(default_factory=dict)
    connect_timeout: float = 5.0
    read_timeout: float = 15.0
    total_timeout: float = 20.0
    max_redirects: int = 5
    follow_redirects: bool = True
    verify_tls: bool = True
    http_version: str = "HTTP/1.1"
    ipv4_ipv6_preference: str = "ipv4_preferred"  # "ipv4_preferred", "ipv6_preferred", "ipv4_only", "ipv6_only"
    max_response_size_bytes: int = 2 * 1024 * 1024  # 2MB ceiling
    max_header_size_bytes: int = 64 * 1024          # 64KB ceiling
    concurrency: int = 10
    rate_limit_rps: float = 20.0
    max_retries: int = 2
    allow_private: bool = False                    # RFC 1918 / loopback target authorization
    sample_body: bool = True                       # Extract HTML title/meta/body sampling
    max_body_sample_bytes: int = 512 * 1024        # 512KB for parser inspection


class RedirectHop(BaseModel):
    """An individual hop within an observed HTTP redirect sequence."""
    model_config = ConfigDict(extra="ignore")

    hop_index: int
    from_url: str
    status_code: int
    location_header: str
    to_url: str
    redirect_type: str  # same_host, cross_host, scheme_change, port_change
    is_scope_valid: bool = True
    blocked_reason: Optional[str] = None


class RedirectChain(BaseModel):
    """Complete observed HTTP redirect chain and destination characteristics."""
    model_config = ConfigDict(extra="ignore")

    initial_url: str
    final_url: str
    hop_count: int = 0
    hops: List[RedirectHop] = Field(default_factory=list)
    has_redirects: bool = False
    is_loop: bool = False
    is_scope_exceeded: bool = False
    scheme_transition: Optional[str] = None  # e.g. "http_to_https", "https_to_http", "same_scheme"


class HttpHeaderObservation(BaseModel):
    """Captured HTTP header with original casing, normalized key, and security context."""
    model_config = ConfigDict(extra="ignore")

    name: str                              # Normalized lower-case name e.g. "content-type"
    original_name: str                     # Observed case e.g. "Content-Type"
    value: str                             # Header value
    is_security_header: bool = False       # Flagged if security posture header
    is_custom: bool = False


class CookieMetadata(BaseModel):
    """Parsed cookie metadata extracted from Set-Cookie headers with value redaction."""
    model_config = ConfigDict(extra="ignore")

    name: str
    domain: Optional[str] = None
    path: Optional[str] = None
    expires: Optional[str] = None
    max_age: Optional[int] = None
    secure: bool = False
    http_only: bool = False
    same_site: Optional[str] = None        # "Strict", "Lax", "None", or None
    partitioned: bool = False
    host_only: bool = False
    size: int = 0
    raw_value_masked: str = "[REDACTED]"
    is_redacted: bool = True


class BodyMetadata(BaseModel):
    """Safe, bounded HTML and document metadata extracted from response body."""
    model_config = ConfigDict(extra="ignore")

    title: Optional[str] = None
    html_language: Optional[str] = None
    meta_description: Optional[str] = None
    meta_generator: Optional[str] = None
    canonical_url: Optional[str] = None
    favicon_url: Optional[str] = None
    doc_type: Optional[str] = None
    links_count: int = 0
    scripts_count: int = 0
    stylesheets_count: int = 0
    static_assets_count: int = 0
    robots_tag: Optional[str] = None
    body_length: int = 0
    body_sha256: str = ""
    is_truncated: bool = False


class TechnologyObservation(BaseModel):
    """Evidence-based technology or server component observation."""
    model_config = ConfigDict(extra="ignore")

    technology_name: str
    category: TechnologyCategory
    confidence: float = 1.0                # 0.0 to 1.0 confidence score
    evidence_source: str                   # "HEADER", "COOKIE", "BODY_PATTERN", "META_TAG", "STATUS"
    matched_pattern: str                   # Specific evidence rule or pattern
    version_hint: Optional[str] = None
    provenance_tool: str = "native_http_engine"


class ResponseFingerprint(BaseModel):
    """Reproducible response identity fingerprint for comparison and clustering."""
    model_config = ConfigDict(extra="ignore")

    fingerprint_id: str                    # SHA256 deterministic hash
    status_code: int
    content_type: str
    body_length: int
    header_names_hash: str
    body_hash: str
    server_indicator: Optional[str] = None


class HttpResponseObservation(BaseModel):
    """Authoritative, comprehensive HTTP response observation complying with Stage 24 specification."""
    model_config = ConfigDict(extra="ignore")

    observation_id: str
    target: str                            # Hostname, domain, or IP
    requested_url: str
    final_url: str
    method: HttpMethod
    status_code: int
    reason_phrase: str = ""
    protocol_version: str = "HTTP/1.1"
    status_class: HttpStatusClass
    response_category: ResponseCategory
    duration_ms: float = 0.0
    size_bytes: int = 0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    redirect_chain: RedirectChain
    headers: Dict[str, str] = Field(default_factory=dict)
    header_observations: List[HttpHeaderObservation] = Field(default_factory=list)
    cookies: List[CookieMetadata] = Field(default_factory=list)
    content_type_declared: Optional[str] = None
    content_type_detected: ContentTypeCategory = ContentTypeCategory.UNKNOWN
    body_metadata: Optional[BodyMetadata] = None
    technologies: List[TechnologyObservation] = Field(default_factory=list)
    fingerprint: Optional[ResponseFingerprint] = None
    is_error: bool = False
    error_message: Optional[str] = None
    provenance_collector: str = "ReconX-HttpIntelligence/3.0.0"

    @classmethod
    def compute_observation_id(cls, target: str, url: str) -> str:
        seed = f"{target.strip().lower()}:{url.strip()}:{datetime.now(timezone.utc).isoformat()}"
        return f"http-{hashlib.sha256(seed.encode()).hexdigest()[:16]}"


class HttpResponseComparison(BaseModel):
    """Differential analysis between two HTTP response observations."""
    model_config = ConfigDict(extra="ignore")

    target_a: str
    target_b: str
    is_exact_match: bool
    is_similar: bool
    similarity_score: float                # 0.0 to 1.0
    status_match: bool
    content_type_match: bool
    fingerprint_match: bool
    shared_technologies: List[str] = Field(default_factory=list)
    technologies_only_in_a: List[str] = Field(default_factory=list)
    technologies_only_in_b: List[str] = Field(default_factory=list)
    header_differences: Dict[str, Any] = Field(default_factory=dict)
    body_delta_bytes: int = 0


class HttpHistoricalDiff(BaseModel):
    """Historical progression and change tracking between two points in time."""
    model_config = ConfigDict(extra="ignore")

    target: str
    previous_timestamp: datetime
    current_timestamp: datetime
    status_changed: bool = False
    old_status: Optional[int] = None
    new_status: Optional[int] = None
    redirect_changed: bool = False
    server_changed: bool = False
    old_server: Optional[str] = None
    new_server: Optional[str] = None
    technologies_added: List[str] = Field(default_factory=list)
    technologies_removed: List[str] = Field(default_factory=list)
    cookie_attributes_changed: bool = False
    change_confidence: ChangeConfidence = ChangeConfidence.CONFIRMED
    notes: List[str] = Field(default_factory=list)
