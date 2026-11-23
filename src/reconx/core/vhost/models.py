"""ReconX Stage 29 — Virtual Host Discovery, Host Header Intelligence & Web Hosting Relationship Mapping Models.

Defines Pydantic models, domain enums, observation schemas, TLS SNI records,
HTTP host header responses, comparison metrics, and relationship representations.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
import hashlib
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class VirtualHostDiscoveryMode(str, Enum):
    """Modes of virtual host discovery and analysis."""
    DNS_CORRELATION = "dns_correlation"
    HTTP_HOST_HEADER = "http_host_header"
    HTTPS_SNI = "https_sni"
    HYBRID = "hybrid"
    COMPREHENSIVE = "comprehensive"
    WORDLIST_ENUMERATION = "wordlist_enumeration"
    HISTORICAL_VERIFICATION = "historical_verification"


class VirtualHostClassification(str, Enum):
    """Authoritative classification of virtual host observation relationship."""
    DNS_ASSOCIATED = "dns_associated"
    HTTP_VHOST_OBSERVED = "http_vhost_observed"
    HTTPS_SNI_OBSERVED = "https_sni_observed"
    SNI_DEPENDENT = "sni_dependent"
    HOST_HEADER_DEPENDENT = "host_header_dependent"
    DEFAULT_VHOST = "default_vhost"
    CDN_FRONTED = "cdn_fronted"
    SHARED_IP = "shared_ip"
    REJECTED_OR_FILTERED = "rejected_or_filtered"
    CANONICAL_REDIRECT = "canonical_redirect"
    UNKNOWN = "unknown"


class TlsSniStatus(str, Enum):
    """TLS Server Name Indication negotiation status."""
    SNI_MATCH = "sni_match"
    SNI_FALLBACK = "sni_fallback"
    SNI_WILDCARD_MATCH = "sni_wildcard_match"
    SNI_REJECTED = "sni_rejected"
    NO_SNI_SUPPORT = "no_sni_support"
    NOT_APPLICABLE = "not_applicable"
    HANDSHAKE_FAILED = "handshake_failed"


class HostHeaderBehaviorType(str, Enum):
    """Observed HTTP routing behavior under Host-header variation."""
    ROUTED_HOST = "routed_host"
    DEFAULT_HOST = "default_host"
    REDIRECTED_HOST = "redirected_host"
    REJECTED_HOST = "rejected_host"
    IGNORED_HOST = "ignored_host"
    ERROR_HOST = "error_host"


class VirtualHostComparisonStatus(str, Enum):
    """Differential response comparison verdict against default baseline."""
    DISTINCT_VHOST = "distinct_vhost"
    IDENTICAL_TO_DEFAULT = "identical_to_default"
    REDIRECT_TO_CANONICAL = "redirect_to_canonical"
    ERROR_OR_FILTERED = "error_or_filtered"
    INCONCLUSIVE = "inconclusive"


class VirtualHostCandidateSource(str, Enum):
    """Source provenance for a virtual host candidate."""
    SUBDOMAIN_DISCOVERY = "subdomain_discovery"
    CERTIFICATE_SAN = "certificate_san"
    HTTP_INTELLIGENCE = "http_intelligence"
    CRAWL_DISCOVERY = "crawl_discovery"
    ARCHIVE_DISCOVERY = "archive_discovery"
    CONTENT_DISCOVERY = "content_discovery"
    WORDLIST = "wordlist"
    MANUAL_INPUT = "manual_input"
    DNS_REVERSE = "dns_reverse"


class VirtualHostCandidate(BaseModel):
    """Represents a candidate hostname to probe against an IP or target service."""
    candidate_id: str = Field(default_factory=lambda: hashlib.sha256(str(datetime.now(timezone.utc).timestamp()).encode()).hexdigest()[:16])
    hostname: str
    source: VirtualHostCandidateSource = VirtualHostCandidateSource.MANUAL_INPUT
    in_scope: bool = True
    ip_target: Optional[str] = None
    target_port: int = 80
    scheme: str = "http"
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class HostHeaderObservation(BaseModel):
    """Technical observation of an HTTP response under a specific Host header."""
    target_ip: str
    target_port: int
    host_header: str
    scheme: str = "http"
    status_code: int = 0
    content_length: int = 0
    title: Optional[str] = None
    body_sha256: Optional[str] = None
    headers: Dict[str, str] = Field(default_factory=dict)
    redirect_target: Optional[str] = None
    response_time_ms: float = 0.0
    behavior_type: HostHeaderBehaviorType = HostHeaderBehaviorType.IGNORED_HOST
    is_baseline: bool = False
    error: Optional[str] = None


class SniObservation(BaseModel):
    """Technical observation of a TLS handshake under a specific SNI hostname."""
    target_ip: str
    target_port: int = 443
    sni_value: str
    tls_version: Optional[str] = None
    cipher_suite: Optional[str] = None
    certificate_subject: Optional[str] = None
    san_entries: List[str] = Field(default_factory=list)
    issuer: Optional[str] = None
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None
    cert_sha256: Optional[str] = None
    sni_status: TlsSniStatus = TlsSniStatus.NOT_APPLICABLE
    is_baseline: bool = False
    error: Optional[str] = None


class VirtualHostComparisonReport(BaseModel):
    """Differential response comparison against baseline default host."""
    candidate_hostname: str
    target_ip: str
    target_port: int
    scheme: str
    status_diff: bool = False
    length_diff: int = 0
    length_ratio: float = 1.0
    title_diff: bool = False
    headers_diff: List[str] = Field(default_factory=list)
    body_hash_match: bool = True
    similarity_score: float = 1.0  # 1.0 = identical to baseline, 0.0 = completely different
    comparison_status: VirtualHostComparisonStatus = VirtualHostComparisonStatus.IDENTICAL_TO_DEFAULT
    details: Dict[str, Any] = Field(default_factory=dict)


class VirtualHostObservation(BaseModel):
    """Comprehensive observation record for a virtual host candidate."""
    observation_id: str = Field(default_factory=lambda: hashlib.sha256(str(datetime.now(timezone.utc).timestamp()).encode()).hexdigest()[:16])
    session_id: str
    candidate_hostname: str
    target_ip: str
    target_port: int
    scheme: str = "http"
    source: VirtualHostCandidateSource = VirtualHostCandidateSource.MANUAL_INPUT
    host_header_obs: Optional[HostHeaderObservation] = None
    sni_obs: Optional[SniObservation] = None
    comparison_report: Optional[VirtualHostComparisonReport] = None
    classification: VirtualHostClassification = VirtualHostClassification.UNKNOWN
    confidence: float = 0.0  # 0.0 to 1.0
    in_scope: bool = True
    is_distinct_vhost: bool = False
    notes: Optional[str] = None
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class VirtualHostRelationship(BaseModel):
    """Evidence-backed relationship between target IP endpoint and virtual hostname."""
    relationship_id: str = Field(default_factory=lambda: hashlib.sha256(str(datetime.now(timezone.utc).timestamp()).encode()).hexdigest()[:16])
    session_id: str
    target_ip: str
    target_port: int
    hostname: str
    relationship_type: VirtualHostClassification
    confidence: float = 1.0
    evidence: Dict[str, Any] = Field(default_factory=dict)
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class VirtualHostDiscoveryConfig(BaseModel):
    """Configuration settings for virtual host discovery execution."""
    target_ip: Optional[str] = None
    target_host: Optional[str] = None
    candidates: List[str] = Field(default_factory=list)
    wordlists: List[str] = Field(default_factory=list)
    ports: List[int] = Field(default_factory=lambda: [80, 443])
    schemes: List[str] = Field(default_factory=lambda: ["http", "https"])
    discovery_mode: VirtualHostDiscoveryMode = VirtualHostDiscoveryMode.HYBRID
    timeout_seconds: float = 10.0
    rate_limit: int = 10  # requests per second
    concurrency: int = 5
    max_candidates: int = 500
    follow_redirects: bool = False
    verify_ssl: bool = False
    allow_private_ips: bool = False
    authorized_domains: List[str] = Field(default_factory=list)
    custom_headers: Dict[str, str] = Field(default_factory=dict)
    baseline_host_override: Optional[str] = None
    user_agent: str = "ReconX-VirtualHost-Intelligence/3.0.0"


class VirtualHostDiscoverySession(BaseModel):
    """Execution session metadata for a virtual host discovery job."""
    session_id: str = Field(default_factory=lambda: hashlib.sha256(str(datetime.now(timezone.utc).timestamp()).encode()).hexdigest()[:16])
    target: str
    discovery_mode: VirtualHostDiscoveryMode = VirtualHostDiscoveryMode.HYBRID
    status: str = "pending"
    candidates_count: int = 0
    probed_count: int = 0
    distinct_vhosts_count: int = 0
    shared_ip_count: int = 0
    cdn_fronted_count: int = 0
    config: Optional[VirtualHostDiscoveryConfig] = None
    summary: Dict[str, Any] = Field(default_factory=dict)
    start_time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    end_time: Optional[datetime] = None
