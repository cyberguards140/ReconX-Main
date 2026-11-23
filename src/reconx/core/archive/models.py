"""ReconX Stage 27 — Historical URL Discovery & Web Archive Data Models.

Defines schemas for public archive sources, raw and normalized historical records,
temporal capture observations, query parameter intelligence, resource classifications,
and current-vs-historical comparisons.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ArchiveSourceId(str, Enum):
    """Supported public web archive and historical indexing sources."""
    WAYBACK = "wayback"
    COMMON_CRAWL = "common_crawl"
    URLSCAN = "urlscan"
    ALIENVAULT_OTX = "alienvault_otx"
    GAU = "gau"


class HistoricalResourceCategory(str, Enum):
    """Reconnaissance classification of historical web resources."""
    HTML_PAGE = "html_page"
    STATIC_ASSET = "static_asset"
    JAVASCRIPT = "javascript"
    CSS = "css"
    IMAGE = "image"
    FONT = "font"
    DOCUMENT = "document"
    PDF = "pdf"
    API_ENDPOINT = "api_endpoint"
    JSON_XML = "json_xml"
    CONFIGURATION = "configuration"
    SOURCE_MAP = "source_map"
    MEDIA = "media"
    LOGIN_AUTH = "login_auth"
    ADMIN_PORTAL = "admin_portal"
    DOCUMENTATION = "documentation"
    UNKNOWN = "unknown"


class TemporalComparisonStatus(str, Enum):
    """Status indicating how historical data compares to current live crawl observations."""
    HISTORICAL_ONLY = "historical_only"
    CURRENTLY_OBSERVED_ONLY = "currently_observed_only"
    OBSERVED_BOTH = "observed_both"
    STATUS_DIFFERS = "status_differs"
    MIME_DIFFERS = "mime_differs"
    DIGEST_DIFFERS = "digest_differs"
    REDIRECT_DIFFERS = "redirect_differs"
    INCOMPLETE_EVIDENCE = "incomplete_evidence"


class SourceHealthStatus(str, Enum):
    """Operational state of a public archive source adapter."""
    OPERATIONAL = "operational"
    AVAILABLE = "available"
    RATE_LIMITED = "rate_limited"
    UNAVAILABLE = "unavailable"
    DISABLED = "disabled"


class QueryMatchType(str, Enum):
    """URL matching scope supported by archive index servers."""
    EXACT = "exact"
    PREFIX = "prefix"
    HOST = "host"
    DOMAIN = "domain"


class ArchiveSourceMetadata(BaseModel):
    """Descriptor and health status of an archive intelligence source."""
    source_id: ArchiveSourceId
    name: str
    category: str = "web_archive"
    official_website: str
    official_documentation: str
    endpoint: str
    api_version: str = "v1"
    auth_type: str = "none"  # none, api_key, token
    requires_credentials: bool = False
    supported_match_types: List[QueryMatchType] = Field(default_factory=list)
    rate_limit_desc: str = "Respectful crawling"
    health_status: SourceHealthStatus = SourceHealthStatus.OPERATIONAL
    last_successful_query: Optional[datetime] = None
    last_failure_reason: Optional[str] = None
    is_enabled: bool = True


class HistoricalRecord(BaseModel):
    """An individual historical URL capture entry from an archive source."""
    model_config = ConfigDict(extra="ignore")

    record_id: str
    source_id: ArchiveSourceId
    raw_url: str
    normalized_url: str
    canonical_hash: str
    hostname: str
    path: str
    query_string: Optional[str] = None
    capture_timestamp: Optional[datetime] = None
    raw_timestamp_str: Optional[str] = None
    http_status: Optional[int] = None
    mime_type: Optional[str] = None
    content_digest: Optional[str] = None
    content_length: Optional[int] = None
    warc_filename: Optional[str] = None
    warc_offset: Optional[int] = None
    warc_record_length: Optional[int] = None
    resource_category: HistoricalResourceCategory = HistoricalResourceCategory.UNKNOWN


class HistoricalObservation(BaseModel):
    """Point-in-time capture event of a specific URL."""
    timestamp: datetime
    raw_timestamp: str
    source_id: ArchiveSourceId
    http_status: Optional[int] = None
    mime_type: Optional[str] = None
    content_digest: Optional[str] = None
    content_length: Optional[int] = None


class HistoricalQueryParameter(BaseModel):
    """Metadata regarding a discovered query parameter."""
    param_name: str
    occurrence_count: int = 1
    example_value: str = ""
    is_sensitive: bool = False
    associated_paths: List[str] = Field(default_factory=list)


class HistoricalUrlSummary(BaseModel):
    """Aggregated temporal intelligence for a distinct normalized URL."""
    normalized_url: str
    canonical_hash: str
    hostname: str
    path: str
    first_observed: datetime
    last_observed: datetime
    total_observations: int = 0
    distinct_captures: int = 0
    sources_observed: List[ArchiveSourceId] = Field(default_factory=list)
    resource_category: HistoricalResourceCategory = HistoricalResourceCategory.UNKNOWN
    status_sequence: List[int] = Field(default_factory=list)
    mime_sequence: List[str] = Field(default_factory=list)
    digest_sequence: List[str] = Field(default_factory=list)
    query_parameters: List[HistoricalQueryParameter] = Field(default_factory=list)
    observations: List[HistoricalObservation] = Field(default_factory=list)
    is_redirect: bool = False
    redirect_target: Optional[str] = None


class HistoricalComparisonResult(BaseModel):
    """Differential comparison between historical archive data and current live reconnaissance."""
    normalized_url: str
    comparison_status: TemporalComparisonStatus
    historical_status: Optional[int] = None
    current_status: Optional[int] = None
    historical_mime: Optional[str] = None
    current_mime: Optional[str] = None
    historical_digest: Optional[str] = None
    current_digest: Optional[str] = None
    first_seen_historical: Optional[datetime] = None
    last_seen_historical: Optional[datetime] = None
    first_seen_current: Optional[datetime] = None
    observation_notes: str = ""


class ArchiveDiscoveryConfig(BaseModel):
    """Configuration options for historical URL intelligence sweep."""
    target: str
    sources: List[ArchiveSourceId] = Field(
        default_factory=lambda: [ArchiveSourceId.WAYBACK, ArchiveSourceId.COMMON_CRAWL]
    )
    match_type: QueryMatchType = QueryMatchType.DOMAIN
    from_date: Optional[str] = None  # YYYYMMDD
    to_date: Optional[str] = None    # YYYYMMDD
    limit_per_source: int = Field(default=500, ge=1, le=10000)
    collapse_key: Optional[str] = "urlkey"  # e.g., urlkey, digest, timestamp:8
    filter_mimes: Optional[List[str]] = None
    filter_statuses: Optional[List[int]] = None
    redact_parameters: bool = True
    concurrency: int = Field(default=5, ge=1, le=20)
    timeout: float = Field(default=15.0, ge=1.0, le=60.0)
    allow_private: bool = False
    export_format: str = "json"


class ArchiveDiscoverySession(BaseModel):
    """Session envelope tracking an execution of historical discovery."""
    session_id: str
    target: str
    config: ArchiveDiscoveryConfig
    start_time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    status: str = "pending"  # pending, completed, failed
    total_records_ingested: int = 0
    unique_urls_discovered: int = 0
    sources_attempted: List[str] = Field(default_factory=list)
    sources_successful: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)


class TemporalComparisonReport(BaseModel):
    """Full delta report comparing historical archive against active crawl observations."""
    session_id: str
    target: str
    historical_total: int
    current_total: int
    historical_only_count: int
    currently_observed_only_count: int
    observed_both_count: int
    drift_count: int
    comparisons: List[HistoricalComparisonResult] = Field(default_factory=list)
