"""
ReconX Stage 16 — Email Infrastructure Intelligence & Mail Security Posture Models.
Authoritative schemas for MX routing, SPF policies, DMARC enforcement, DKIM selector discovery,
MTA-STS mail transport security, TLS-RPT reporting, SMTP service metadata, mail provider
attribution, technical security posture findings, and temporal change tracking.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class SPFQualifier(str, Enum):
    """SPF mechanism evaluation qualifiers."""
    PASS = "+"
    FAIL = "-"
    SOFTFAIL = "~"
    NEUTRAL = "?"


class DMARCPolicyMode(str, Enum):
    """Authoritative DMARC enforcement policy modes."""
    NONE = "none"
    QUARANTINE = "quarantine"
    REJECT = "reject"
    UNKNOWN = "unknown"


class DMARCAlignment(str, Enum):
    """Identifier alignment modes for SPF and DKIM."""
    STRICT = "s"
    RELAXED = "r"


class MTASTSMode(str, Enum):
    """MTA Strict Transport Security enforcement modes (RFC 8461)."""
    ENFORCE = "enforce"
    TESTING = "testing"
    NONE = "none"
    UNKNOWN = "unknown"


class FindingSeverity(str, Enum):
    """Technical classification of email posture observations."""
    INFORMATIONAL = "INFORMATIONAL"
    CONFIGURATION_OBSERVATION = "CONFIGURATION_OBSERVATION"
    POTENTIAL_WEAKNESS = "POTENTIAL_WEAKNESS"
    CONFIRMED_DEFECT = "CONFIRMED_DEFECT"


class MailProviderType(str, Enum):
    """Role classification of mail service operators."""
    HOSTED_MAILBOX = "HOSTED_MAILBOX"       # Google Workspace, M365, Fastmail, Zoho
    INBOUND_FILTER = "INBOUND_FILTER"       # Proofpoint, Mimecast, Barracuda
    OUTBOUND_RELAY = "OUTBOUND_RELAY"       # SendGrid, Mailgun, Amazon SES
    ROUTING_GATEWAY = "ROUTING_GATEWAY"     # Cloudflare Email Routing
    UNKNOWN = "UNKNOWN"


# ---------------------------------------------------------------------------
# Component Models
# ---------------------------------------------------------------------------

class MXHostInfo(BaseModel):
    """Mail exchanger host resolution, routing priority, and network attribution."""
    model_config = ConfigDict(extra="ignore")

    hostname: str
    preference: int
    ipv4_addresses: list[str] = Field(default_factory=list)
    ipv6_addresses: list[str] = Field(default_factory=list)
    asn: Optional[int] = None
    as_org: Optional[str] = None
    provider_id: Optional[str] = None
    provider_name: Optional[str] = None
    is_null_mx: bool = False                # RFC 7505 Null MX (host is "." with preference 0)
    is_resolvable: bool = True
    cname_target: Optional[str] = None


class SPFMechanism(BaseModel):
    """Individual parsed SPF mechanism or modifier."""
    model_config = ConfigDict(extra="ignore")

    mechanism_type: str                     # include, ip4, ip6, a, mx, ptr, exists, redirect, all
    qualifier: SPFQualifier = SPFQualifier.PASS
    raw_value: str
    target_value: Optional[str] = None
    is_dns_lookup: bool = False             # Does this mechanism count toward the 10-lookup limit?


class SPFPolicyInfo(BaseModel):
    """Sender Policy Framework (SPF) evaluation and lookup accounting (RFC 7208)."""
    model_config = ConfigDict(extra="ignore")

    raw_record: Optional[str] = None
    is_valid: bool = False
    version: Optional[str] = None
    mechanisms: list[SPFMechanism] = Field(default_factory=list)
    includes: list[str] = Field(default_factory=list)
    ip4_blocks: list[str] = Field(default_factory=list)
    ip6_blocks: list[str] = Field(default_factory=list)
    redirect_domain: Optional[str] = None
    all_qualifier: Optional[SPFQualifier] = None
    dns_lookup_count: int = 0               # Evaluated against RFC 7208 10-lookup limit
    exceeds_10_lookup_limit: bool = False
    void_lookup_count: int = 0              # Evaluated against RFC 7208 void lookup limit (max 2)
    has_multiple_records: bool = False      # RFC 7208 Section 3.2 violation
    syntax_errors: list[str] = Field(default_factory=list)


class DMARCPolicyInfo(BaseModel):
    """Domain-based Message Authentication, Reporting, and Conformance (RFC 7489)."""
    model_config = ConfigDict(extra="ignore")

    raw_record: Optional[str] = None
    is_valid: bool = False
    version: Optional[str] = None
    policy: DMARCPolicyMode = DMARCPolicyMode.UNKNOWN
    subdomain_policy: Optional[DMARCPolicyMode] = None
    percentage: int = 100
    aspf: DMARCAlignment = DMARCAlignment.RELAXED
    adkim: DMARCAlignment = DMARCAlignment.RELAXED
    rua_reporting_uris: list[str] = Field(default_factory=list)
    ruf_forensic_uris: list[str] = Field(default_factory=list)
    reporting_interval: int = 86400
    failure_options: str = "0"
    external_reporting_domains: list[str] = Field(default_factory=list)
    syntax_errors: list[str] = Field(default_factory=list)


class DKIMKeyInfo(BaseModel):
    """DomainKeys Identified Mail (DKIM) selector public key record (RFC 6376)."""
    model_config = ConfigDict(extra="ignore")

    selector: str
    domain: str
    dns_host: str
    raw_record: str
    is_valid: bool = True
    key_type: str = "rsa"                   # rsa, ed25519
    public_key_base64: Optional[str] = None
    key_bits_approx: Optional[int] = None
    is_revoked: bool = False                # Empty p= tag indicates revoked key
    hash_algorithms: list[str] = Field(default_factory=list)
    notes: Optional[str] = None
    syntax_errors: list[str] = Field(default_factory=list)


class MTASTSPolicyInfo(BaseModel):
    """SMTP MTA Strict Transport Security policy metadata (RFC 8461)."""
    model_config = ConfigDict(extra="ignore")

    dns_record: Optional[str] = None
    has_dns_record: bool = False
    policy_id: Optional[str] = None
    policy_file_retrieved: bool = False
    policy_mode: MTASTSMode = MTASTSMode.UNKNOWN
    mx_patterns: list[str] = Field(default_factory=list)
    max_age_seconds: int = 0
    policy_url: Optional[str] = None
    validation_errors: list[str] = Field(default_factory=list)


class TLSRPTReportInfo(BaseModel):
    """SMTP TLS Reporting policy metadata (RFC 8460)."""
    model_config = ConfigDict(extra="ignore")

    dns_record: Optional[str] = None
    has_dns_record: bool = False
    version: Optional[str] = None
    rua_destinations: list[str] = Field(default_factory=list)
    is_valid: bool = False
    syntax_errors: list[str] = Field(default_factory=list)


class SMTPServerTelemetry(BaseModel):
    """Controlled, opt-in SMTP server handshake and STARTTLS capability metadata."""
    model_config = ConfigDict(extra="ignore")

    target_host: str
    target_ip: str
    port: int = 25
    is_connected: bool = False
    server_greeting: Optional[str] = None
    starttls_advertised: bool = False
    tls_negotiated: bool = False
    tls_version: Optional[str] = None
    cipher_suite: Optional[str] = None
    supported_extensions: list[str] = Field(default_factory=list)
    error_message: Optional[str] = None
    response_time_ms: float = 0.0


class MailProviderSignature(BaseModel):
    """Catalog entry for recognized email service and gateway providers."""
    model_config = ConfigDict(extra="ignore")

    provider_id: str
    name: str
    provider_type: MailProviderType
    mx_patterns: list[str] = Field(default_factory=list)
    spf_include_patterns: list[str] = Field(default_factory=list)
    description: str


class EmailSecurityFinding(BaseModel):
    """Evidence-based security posture observation or defect finding."""
    model_config = ConfigDict(extra="ignore")

    finding_id: str
    title: str
    severity: FindingSeverity
    affected_domain: str
    description: str
    technical_evidence: str
    remediation_guidance: Optional[str] = None
    confidence: float = 1.0


class EmailPostureSummary(BaseModel):
    """Consolidated email infrastructure security score and posture evaluation."""
    model_config = ConfigDict(extra="ignore")

    domain: str
    assessed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    has_mx: bool = False
    is_null_mx: bool = False
    mx_count: int = 0
    has_spf: bool = False
    spf_valid: bool = False
    spf_lookup_count: int = 0
    has_dmarc: bool = False
    dmarc_policy: DMARCPolicyMode = DMARCPolicyMode.UNKNOWN
    dmarc_enforced: bool = False            # quarantine or reject with pct=100
    has_dkim: bool = False
    dkim_selectors_found: int = 0
    has_mta_sts: bool = False
    mta_sts_mode: MTASTSMode = MTASTSMode.UNKNOWN
    has_tls_rpt: bool = False
    overall_posture_score: float = 0.0      # 0.0 to 100.0 score
    overall_status: str = "UNCONFIGURED"    # EXPOSED, PARTIAL, PROTECTED, COMPREHENSIVE, DEFECTIVE


class EmailInfrastructureDossier(BaseModel):
    """Unified email intelligence dossier for an investigated domain."""
    model_config = ConfigDict(extra="ignore")

    domain: str
    assessed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duration_ms: float = 0.0
    mx_hosts: list[MXHostInfo] = Field(default_factory=list)
    spf_policy: Optional[SPFPolicyInfo] = None
    dmarc_policy: Optional[DMARCPolicyInfo] = None
    dkim_keys: list[DKIMKeyInfo] = Field(default_factory=list)
    mta_sts: Optional[MTASTSPolicyInfo] = None
    tls_rpt: Optional[TLSRPTReportInfo] = None
    smtp_telemetry: list[SMTPServerTelemetry] = Field(default_factory=list)
    identified_providers: list[str] = Field(default_factory=list)
    findings: list[EmailSecurityFinding] = Field(default_factory=list)
    posture_summary: EmailPostureSummary
    relationships: list[dict[str, Any]] = Field(default_factory=list)


class EmailChangeRecord(BaseModel):
    """Temporal drift in email routing, authentication policies, or security controls."""
    model_config = ConfigDict(extra="ignore")

    domain: str
    change_type: str                        # MX_CHANGED, SPF_CHANGED, DMARC_CHANGED, DKIM_ROTATED, MTA_STS_CHANGED
    previous_value: Any
    current_value: Any
    detected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class EmailQueryConfig(BaseModel):
    """Operator configuration options for email reconnaissance operations."""
    model_config = ConfigDict(extra="ignore")

    nameservers: Optional[list[str]] = None
    timeout: float = Field(3.0, ge=0.5, le=30.0)
    retries: int = Field(2, ge=0, le=5)
    enable_spf_recursion: bool = True       # Follow SPF includes to count recursive DNS lookups
    max_spf_depth: int = Field(5, ge=1, le=10)
    enable_dkim_discovery: bool = True
    max_dkim_selectors: int = Field(25, ge=1, le=100)
    custom_dkim_selectors: Optional[list[str]] = None
    enable_mta_sts_fetch: bool = True       # Retrieve https://mta-sts.<domain>/.well-known/mta-sts.txt
    enable_smtp_probe: bool = False         # Minimal opt-in STARTTLS probe (default OFF)
    smtp_ports: list[int] = Field(default_factory=lambda: [25])
    smtp_banner_collection: bool = False    # Opt-in server greeting collection (default OFF)
    project_id: Optional[str] = None
    scan_id: Optional[str] = None
