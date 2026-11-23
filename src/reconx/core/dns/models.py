"""
ReconX Stage 12 — DNS Intelligence & Relationship Analysis Data Models.
Defines authoritative schemas for DNS record types, normalized responses,
CNAME chains, email infrastructure policies, DNSSEC, CAA, reverse DNS,
resolver comparisons, and comprehensive target dossiers.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class DNSRecordType(str, Enum):
    """Supported authoritative DNS resource record types."""
    # Core Records
    A = "A"
    AAAA = "AAAA"
    CNAME = "CNAME"
    MX = "MX"
    NS = "NS"
    TXT = "TXT"
    SOA = "SOA"
    CAA = "CAA"
    PTR = "PTR"

    # Extended & Security Records
    SRV = "SRV"
    NAPTR = "NAPTR"
    TLSA = "TLSA"
    SSHFP = "SSHFP"
    DS = "DS"
    DNSKEY = "DNSKEY"
    RRSIG = "RRSIG"
    NSEC = "NSEC"
    NSEC3 = "NSEC3"
    HTTPS = "HTTPS"
    SVCB = "SVCB"
    LOC = "LOC"
    CERT = "CERT"
    URI = "URI"

    @classmethod
    def from_str(cls, val: str) -> "DNSRecordType":
        clean = (val or "").strip().upper()
        for member in cls:
            if member.value == clean:
                return member
        raise ValueError(f"Unsupported DNS record type: {val}")


class DNSResponseCode(str, Enum):
    """Standard DNS response status codes (RCODEs) and transport states."""
    NOERROR = "NOERROR"
    FORMERR = "FORMERR"
    SERVFAIL = "SERVFAIL"
    NXDOMAIN = "NXDOMAIN"
    NOTIMP = "NOTIMP"
    REFUSED = "REFUSED"
    YXDOMAIN = "YXDOMAIN"
    YXRRSET = "YXRRSET"
    NXRRSET = "NXRRSET"
    NOTAUTH = "NOTAUTH"
    NOTZONE = "NOTZONE"
    TIMEOUT = "TIMEOUT"
    ERROR = "ERROR"


class NormalizedDNSRecord(BaseModel):
    """Authoritative normalized DNS resource record representation."""
    model_config = ConfigDict(extra="ignore")

    record_id: str
    query_name: str
    normalized_domain: str
    record_type: DNSRecordType
    record_value: str
    ttl: int = 300
    record_class: str = "IN"
    raw_data: dict[str, Any] = Field(default_factory=dict)
    parsed_fields: dict[str, Any] = Field(default_factory=dict)
    resolver: str = "system"
    response_code: DNSResponseCode = DNSResponseCode.NOERROR
    queried_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duration_ms: float = 0.0
    source: str = "native_resolver"  # native_resolver, dnsx, cache, historical
    is_authoritative: bool = False


class CNAMELink(BaseModel):
    """Individual hop in a CNAME redirection chain."""
    model_config = ConfigDict(frozen=True)

    source: str
    target: str
    ttl: int = 300
    link_order: int = 1


class CNAMEChain(BaseModel):
    """Complete, bounded CNAME resolution chain with loop detection."""
    model_config = ConfigDict(extra="ignore")

    initial_hostname: str
    chain: list[CNAMELink] = Field(default_factory=list)
    final_target: Optional[str] = None
    resolved_ips: list[str] = Field(default_factory=list)
    depth: int = 0
    has_loop: bool = False
    is_unresolved: bool = False


class EmailInfrastructureIntel(BaseModel):
    """Parsed and correlated email infrastructure posture."""
    model_config = ConfigDict(extra="ignore")

    domain: str
    mx_records: list[NormalizedDNSRecord] = Field(default_factory=list)
    mail_servers: list[str] = Field(default_factory=list)
    resolved_mail_ips: dict[str, list[str]] = Field(default_factory=dict)
    spf_record: Optional[str] = None
    spf_mechanisms: list[str] = Field(default_factory=list)
    dmarc_record: Optional[str] = None
    dmarc_policy: Optional[str] = None
    dmarc_subdomain_policy: Optional[str] = None
    dmarc_percentage: Optional[int] = None
    dmarc_rua: list[str] = Field(default_factory=list)
    dkim_records: dict[str, str] = Field(default_factory=dict)  # selector -> value
    mta_sts_record: Optional[str] = None
    tls_rpt_record: Optional[str] = None
    has_mx: bool = False
    has_spf: bool = False
    has_dmarc: bool = False
    has_dkim: bool = False
    has_mta_sts: bool = False
    configuration_observations: list[str] = Field(default_factory=list)


class DNSSECIntel(BaseModel):
    """Evidence-backed DNSSEC posture and cryptographic record observations."""
    model_config = ConfigDict(extra="ignore")

    domain: str
    has_dnssec: bool = False
    dnskey_records: list[NormalizedDNSRecord] = Field(default_factory=list)
    ds_records: list[NormalizedDNSRecord] = Field(default_factory=list)
    rrsig_records: list[NormalizedDNSRecord] = Field(default_factory=list)
    nsec_records: list[NormalizedDNSRecord] = Field(default_factory=list)
    algorithm_ids: list[int] = Field(default_factory=list)
    key_tags: list[int] = Field(default_factory=list)
    validation_status: str = "UNSIGNED"  # VALIDATED, UNSIGNED, INDETERMINATE, QUERY_FAILED
    observations: list[str] = Field(default_factory=list)


class CAAIntel(BaseModel):
    """Certificate Authority Authorization policy inspection."""
    model_config = ConfigDict(extra="ignore")

    domain: str
    has_caa: bool = False
    caa_records: list[NormalizedDNSRecord] = Field(default_factory=list)
    issuers: list[str] = Field(default_factory=list)
    issuewild_entries: list[str] = Field(default_factory=list)
    iodef: Optional[str] = None
    is_malformed: bool = False
    observations: list[str] = Field(default_factory=list)


class ReverseDNSIntel(BaseModel):
    """Reverse pointer (PTR) lookup result for IPv4 or IPv6."""
    model_config = ConfigDict(extra="ignore")

    ip_address: str
    ip_version: int = 4
    reverse_pointer: str
    ptr_records: list[str] = Field(default_factory=list)
    forward_confirmed: Optional[bool] = None
    resolver: str = "system"
    duration_ms: float = 0.0
    status: DNSResponseCode = DNSResponseCode.NOERROR


class ResolverHealth(BaseModel):
    """Health check and capability profile for a DNS resolver address."""
    model_config = ConfigDict(extra="ignore")

    address: str
    is_alive: bool = True
    latency_ms: float = 0.0
    is_ipv6: bool = False
    supports_tcp: bool = True
    supports_edns: bool = True
    supports_dnssec: bool = False
    error_message: Optional[str] = None
    tested_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ResolverComparison(BaseModel):
    """Comparison of responses across multiple distinct DNS resolvers."""
    model_config = ConfigDict(extra="ignore")

    target: str
    record_type: DNSRecordType
    resolver_answers: dict[str, list[str]] = Field(default_factory=dict)
    resolver_ttls: dict[str, int] = Field(default_factory=dict)
    has_discrepancy: bool = False
    discrepancy_details: list[str] = Field(default_factory=list)
    queried_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DNSQueryConfig(BaseModel):
    """Configurable execution parameters for DNS resolution operations."""
    model_config = ConfigDict(extra="ignore")

    resolvers: list[str] = Field(default_factory=list)
    timeout: float = Field(3.0, ge=0.5, le=30.0)
    retries: int = Field(2, ge=0, le=5)
    tcp_fallback: bool = True
    use_cache: bool = True
    concurrency: int = Field(20, ge=1, le=100)
    record_types: Optional[list[DNSRecordType]] = None


class DNSDossier(BaseModel):
    """Comprehensive DNS intelligence dossier for a target domain."""
    model_config = ConfigDict(extra="ignore")

    target: str
    root_domain: str
    queried_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    execution_duration_ms: float = 0.0
    records_by_type: dict[str, list[NormalizedDNSRecord]] = Field(default_factory=dict)
    total_records_count: int = 0
    cname_chain: Optional[CNAMEChain] = None
    email_intel: Optional[EmailInfrastructureIntel] = None
    dnssec_intel: Optional[DNSSECIntel] = None
    caa_intel: Optional[CAAIntel] = None
    reverse_dns: list[ReverseDNSIntel] = Field(default_factory=list)
    relationships: list[dict[str, Any]] = Field(default_factory=list)
    configuration_observations: list[str] = Field(default_factory=list)
    resolvers_used: list[str] = Field(default_factory=list)
    cache_hits: int = 0


# ============================================================================
# STAGE 13: ADVANCED DNS RESOLUTION & VALIDATION SCHEMAS
# ============================================================================

class DNSResolutionStatus(str, Enum):
    """Detailed DNS resolution outcome classification."""
    NOERROR_WITH_ANSWERS = "NOERROR_WITH_ANSWERS"
    NODATA = "NODATA"                     # NOERROR returned but 0 answer records
    NXDOMAIN = "NXDOMAIN"                 # Non-existent domain (authoritative negative answer)
    SERVFAIL = "SERVFAIL"                 # Server failure (not proof of non-existence)
    REFUSED = "REFUSED"                   # Query refused by nameserver
    FORMERR = "FORMERR"                   # Format error in query
    NOTIMP = "NOTIMP"                     # Feature not implemented by server
    TIMEOUT = "TIMEOUT"                   # Query timed out (not proof of non-existence)
    CONNECTION_FAILURE = "CONNECTION_FAILURE"  # Network/socket level failure
    MALFORMED_RESPONSE = "MALFORMED_RESPONSE"  # Corrupt or unparseable payload
    RESOLVER_UNAVAILABLE = "RESOLVER_UNAVAILABLE" # Upstream resolver unreachable
    DNSSEC_FAILED = "DNSSEC_FAILED"       # DNSSEC signature verification failed
    SCOPE_VIOLATION = "SCOPE_VIOLATION"   # Hostname out of authorized scope
    WILDCARD_SUPPRESSED = "WILDCARD_SUPPRESSED" # Answer matches wildcard baseline
    UNKNOWN = "UNKNOWN"


class IPResolutionState(str, Enum):
    """Independent IPv4 / IPv6 dual-stack resolution classification."""
    DUAL_STACK = "DUAL_STACK"             # Both IPv4 (A) and IPv6 (AAAA) resolved
    IPV4_ONLY = "IPV4_ONLY"               # IPv4 resolved, IPv6 has no records
    IPV6_ONLY = "IPV6_ONLY"               # IPv6 resolved, IPv4 has no records
    IPV4_RESOLVED_IPV6_FAILED = "IPV4_RESOLVED_IPV6_FAILED"
    IPV6_RESOLVED_IPV4_FAILED = "IPV6_RESOLVED_IPV4_FAILED"
    NEITHER_RESOLVED = "NEITHER_RESOLVED" # Neither family returned address records
    RESOLUTION_FAILED = "RESOLUTION_FAILED" # Queries failed (timeouts/errors)


class ResolverSelectionPolicy(str, Enum):
    """Resolver selection strategy for queries."""
    SYSTEM_DEFAULT = "SYSTEM_DEFAULT"
    USER_SELECTED = "USER_SELECTED"
    FIXED = "FIXED"
    ROUND_ROBIN = "ROUND_ROBIN"
    LOWEST_LATENCY = "LOWEST_LATENCY"
    HEALTH_AWARE = "HEALTH_AWARE"
    MULTI_RESOLVER_COMPARE = "MULTI_RESOLVER_COMPARE"


class AnswerComparisonClassification(str, Enum):
    """Classification of multi-resolver comparison results."""
    IDENTICAL = "IDENTICAL"
    DIFFERENT_ANSWERS = "DIFFERENT_ANSWERS"
    DIFFERENT_TTLS = "DIFFERENT_TTLS"
    DIFFERENT_RCODES = "DIFFERENT_RCODES"
    PARTIAL_ANSWERS = "PARTIAL_ANSWERS"
    RESOLVER_FAILURE = "RESOLVER_FAILURE"
    INCONCLUSIVE = "INCONCLUSIVE"


class ResolutionMode(str, Enum):
    """Execution mode for resolution workflows."""
    SINGLE_HOSTNAME = "SINGLE_HOSTNAME"
    DOMAIN_INVENTORY = "DOMAIN_INVENTORY"
    CANDIDATE_VALIDATION = "CANDIDATE_VALIDATION"
    BULK_RESOLUTION = "BULK_RESOLUTION"
    MULTI_RESOLVER = "MULTI_RESOLVER"
    SCHEDULED = "SCHEDULED"
    HISTORICAL_REVALIDATION = "HISTORICAL_REVALIDATION"


class NormalizedHostname(BaseModel):
    """Structured, validated hostname with IDN/punycode normalization."""
    model_config = ConfigDict(extra="ignore")

    raw_input: str
    normalized: str
    punycode: str
    unicode: str
    root_domain: str
    subdomain: Optional[str] = None
    is_valid_syntax: bool = True
    in_scope: bool = True
    labels: list[str] = Field(default_factory=list)
    validation_error: Optional[str] = None


class IPValidationResult(BaseModel):
    """Validated IPv4 and IPv6 resolution telemetry."""
    model_config = ConfigDict(extra="ignore")

    hostname: str
    ipv4_addresses: list[str] = Field(default_factory=list)
    ipv6_addresses: list[str] = Field(default_factory=list)
    ipv4_ttls: dict[str, int] = Field(default_factory=dict)
    ipv6_ttls: dict[str, int] = Field(default_factory=dict)
    state: IPResolutionState = IPResolutionState.NEITHER_RESOLVED
    is_dual_stack: bool = False
    ipv4_status: DNSResolutionStatus = DNSResolutionStatus.NODATA
    ipv6_status: DNSResolutionStatus = DNSResolutionStatus.NODATA
    details: str = ""


class ResolutionConfidence(BaseModel):
    """Transparent and explainable resolution confidence score."""
    model_config = ConfigDict(extra="ignore")

    score: float = Field(0.0, ge=0.0, le=1.0)
    reasons: list[str] = Field(default_factory=list)
    multi_resolver_agreement: bool = False
    is_authoritative: bool = False
    is_wildcard: bool = False
    has_historical_continuity: bool = False


class ValidatedDNSResponse(BaseModel):
    """Validated DNS query response for a specific record type."""
    model_config = ConfigDict(extra="ignore")

    hostname: str
    record_type: DNSRecordType
    records: list[NormalizedDNSRecord] = Field(default_factory=list)
    status: DNSResolutionStatus = DNSResolutionStatus.NOERROR_WITH_ANSWERS
    rcode: DNSResponseCode = DNSResponseCode.NOERROR
    resolver: str = "system"
    duration_ms: float = 0.0
    from_cache: bool = False
    is_authoritative: bool = False
    answers: list[str] = Field(default_factory=list)


class ResolutionResult(BaseModel):
    """Complete validation and resolution result for a single target."""
    model_config = ConfigDict(extra="ignore")

    target: str
    hostname_info: NormalizedHostname
    responses: dict[str, ValidatedDNSResponse] = Field(default_factory=dict)
    ip_validation: Optional[IPValidationResult] = None
    cname_chain: Optional[CNAMEChain] = None
    is_wildcard: bool = False
    is_wildcard_suppressed: bool = False
    confidence: ResolutionConfidence = Field(default_factory=ResolutionConfidence)
    overall_status: DNSResolutionStatus = DNSResolutionStatus.NOERROR_WITH_ANSWERS
    resolvers_used: list[str] = Field(default_factory=list)
    resolved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duration_ms: float = 0.0


class ResolverMetrics(BaseModel):
    """Detailed operational metrics for a specific resolver."""
    model_config = ConfigDict(extra="ignore")

    address: str
    protocol: str = "udp"
    is_ipv6: bool = False
    total_queries: int = 0
    successful_queries: int = 0
    failed_queries: int = 0
    timeouts: int = 0
    avg_latency_ms: float = 0.0
    last_latency_ms: float = 0.0
    last_success: Optional[datetime] = None
    last_failure: Optional[datetime] = None
    health_score: float = 1.0


class DNSDiffResult(BaseModel):
    """Historical change detection between two observation sets."""
    model_config = ConfigDict(extra="ignore")

    target: str
    new_records: list[NormalizedDNSRecord] = Field(default_factory=list)
    removed_records: list[NormalizedDNSRecord] = Field(default_factory=list)
    modified_records: list[dict[str, Any]] = Field(default_factory=list)
    ttl_changes: list[dict[str, Any]] = Field(default_factory=list)
    rcode_changes: list[dict[str, Any]] = Field(default_factory=list)
    has_changes: bool = False
    detected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class BulkResolutionConfig(BaseModel):
    """Configuration for controlled bulk resolution operations."""
    model_config = ConfigDict(extra="ignore")

    targets: list[str] = Field(default_factory=list)
    record_types: list[DNSRecordType] = Field(default_factory=lambda: [DNSRecordType.A, DNSRecordType.AAAA, DNSRecordType.CNAME])
    policy: ResolverSelectionPolicy = ResolverSelectionPolicy.SYSTEM_DEFAULT
    resolvers: list[str] = Field(default_factory=list)
    concurrency: int = Field(20, ge=1, le=100)
    rate_limit_qps: float = Field(50.0, ge=1.0, le=500.0)
    timeout: float = Field(3.0, ge=0.5, le=30.0)
    retries: int = Field(2, ge=0, le=5)
    follow_cnames: bool = True
    max_cname_depth: int = 10
    check_wildcards: bool = True
    authorized_roots: list[str] = Field(default_factory=list)
    project_id: Optional[str] = None
    scan_id: Optional[str] = None


class BulkResolutionSummary(BaseModel):
    """Aggregated outcome of a bulk resolution job."""
    model_config = ConfigDict(extra="ignore")

    job_id: str
    total_targets: int = 0
    completed_targets: int = 0
    successful_targets: int = 0
    failed_targets: int = 0
    dual_stack_count: int = 0
    ipv4_only_count: int = 0
    ipv6_only_count: int = 0
    no_records_count: int = 0
    nxdomain_count: int = 0
    wildcard_suppressed_count: int = 0
    duration_seconds: float = 0.0
    status: str = "completed"

