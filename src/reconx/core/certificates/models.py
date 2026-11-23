"""
ReconX Stage 17 — Certificate Transparency, TLS Certificate Discovery & Certificate Intelligence Models.
Authoritative schemas for X.509 certificate normalization, Certificate Transparency (CT) log entries,
Subject Alternative Name (SAN) classification, Certificate Authority (CA) registry, validity/expiry monitoring,
TLS handshake telemetry, certificate chain analysis, reuse detection, and temporal change tracking.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class SANType(str, Enum):
    """Subject Alternative Name (SAN) entry types."""
    DNS = "DNS"
    IP = "IP"
    EMAIL = "EMAIL"
    URI = "URI"
    OTHER = "OTHER"


class SANRelationship(str, Enum):
    """Classification of SAN entry relationship to queried domain."""
    EXACT_MATCH = "EXACT_MATCH"
    SUBDOMAIN = "SUBDOMAIN"
    WILDCARD_COVERAGE = "WILDCARD_COVERAGE"
    RELATED_DOMAIN = "RELATED_DOMAIN"
    IP_SAN = "IP_SAN"
    UNKNOWN_EXTERNAL = "UNKNOWN_EXTERNAL"
    INVALID_SYNTAX = "INVALID_SYNTAX"


class CertStatus(str, Enum):
    """Certificate revocation and validation statuses."""
    GOOD = "GOOD"
    REVOKED = "REVOKED"
    UNKNOWN = "UNKNOWN"
    UNAVAILABLE = "UNAVAILABLE"
    NOT_CHECKED = "NOT_CHECKED"
    UNSUPPORTED = "UNSUPPORTED"


class FindingSeverity(str, Enum):
    """Technical severity classification of certificate and TLS observations."""
    INFORMATIONAL = "INFORMATIONAL"
    CONFIGURATION_OBSERVATION = "CONFIGURATION_OBSERVATION"
    POTENTIAL_WEAKNESS = "POTENTIAL_WEAKNESS"
    CONFIRMED_DEFECT = "CONFIRMED_DEFECT"


# ---------------------------------------------------------------------------
# Component Models
# ---------------------------------------------------------------------------

class SANEntry(BaseModel):
    """Extracted and classified Subject Alternative Name (SAN) entry."""
    model_config = ConfigDict(extra="ignore")

    san_type: SANType = SANType.DNS
    value: str
    normalized_value: str
    is_wildcard: bool = False
    relationship: SANRelationship = SANRelationship.UNKNOWN_EXTERNAL
    is_in_authorized_scope: bool = False   # Critical safety flag: never auto-authorize!


class CertificateRecord(BaseModel):
    """Canonical normalized X.509 certificate representation."""
    model_config = ConfigDict(extra="ignore")

    fingerprint_sha256: str                # Authoritative identity fingerprint (hex)
    fingerprint_sha1: Optional[str] = None # Legacy identifier only
    fingerprint_md5: Optional[str] = None  # Compatibility identifier only
    serial_number: str
    subject_dn: str
    subject_cn: Optional[str] = None
    issuer_dn: str
    issuer_cn: Optional[str] = None
    issuer_org: Optional[str] = None
    issuer_id: Optional[str] = None        # Mapped to CertificateAuthorityRegistry
    san_entries: list[SANEntry] = Field(default_factory=list)
    not_before: datetime
    not_after: datetime
    validity_duration_days: int = 0
    is_currently_valid: bool = True
    is_expired: bool = False
    is_not_yet_valid: bool = False
    days_until_expiry: int = 0
    signature_algorithm: str = "sha256WithRSAEncryption"
    public_key_algorithm: str = "RSA"
    public_key_bits: Optional[int] = None
    key_usage: list[str] = Field(default_factory=list)
    extended_key_usage: list[str] = Field(default_factory=list)
    is_self_signed: bool = False
    is_ca: bool = False
    chain_depth: int = 0
    ocsp_urls: list[str] = Field(default_factory=list)
    crl_urls: list[str] = Field(default_factory=list)
    raw_pem: Optional[str] = None
    first_observed: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_observed: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    sources: list[str] = Field(default_factory=list)


class CTLogEntry(BaseModel):
    """Certificate Transparency log observation entry."""
    model_config = ConfigDict(extra="ignore")

    log_id: Optional[str] = None
    source_name: str = "crtsh"
    cert_id: Optional[int] = None
    logged_at: Optional[datetime] = None
    common_name: Optional[str] = None
    name_value: list[str] = Field(default_factory=list)
    issuer_name: Optional[str] = None
    not_before: Optional[datetime] = None
    not_after: Optional[datetime] = None
    serial_number: Optional[str] = None
    sha256_fingerprint: Optional[str] = None


class CertificateAuthoritySignature(BaseModel):
    """Catalog entry for recognized Certificate Authority (CA) issuers."""
    model_config = ConfigDict(extra="ignore")

    ca_id: str
    organization: str
    common_name: str
    dn_patterns: list[str] = Field(default_factory=list)
    website: str
    is_trusted_public_ca: bool = True
    description: str


class TLSHandshakeTelemetry(BaseModel):
    """Telemetry captured from authorized TLS endpoint connections."""
    model_config = ConfigDict(extra="ignore")

    target_host: str
    target_ip: str
    port: int = 443
    sni_hostname: Optional[str] = None
    is_connected: bool = False
    peer_certificate: Optional[CertificateRecord] = None
    certificate_chain: list[CertificateRecord] = Field(default_factory=list)
    negotiated_tls_version: Optional[str] = None
    negotiated_cipher: Optional[str] = None
    alpn_protocol: Optional[str] = None
    verification_success: bool = True
    verification_error: Optional[str] = None
    is_diagnostic_insecure: bool = False   # True only if explicitly configured in test mode
    response_time_ms: float = 0.0
    error_message: Optional[str] = None


class CertificateReuseObservation(BaseModel):
    """Identifies shared certificates deployed across multiple endpoints or infrastructure."""
    model_config = ConfigDict(extra="ignore")

    fingerprint_sha256: str
    subject_cn: Optional[str] = None
    hostnames: list[str] = Field(default_factory=list)
    ip_addresses: list[str] = Field(default_factory=list)
    ports: list[int] = Field(default_factory=list)
    is_shared_across_ips: bool = False
    is_shared_across_domains: bool = False


class CertificateChangeRecord(BaseModel):
    """Point-in-time drift in certificate deployment, renewal, or issuer migration."""
    model_config = ConfigDict(extra="ignore")

    target: str
    change_type: str                        # NEW_CERTIFICATE, CERTIFICATE_RENEWED, ISSUER_CHANGED, KEY_CHANGED, SAN_CHANGED, EXPIRY_EXTENDED
    previous_fingerprint: Optional[str] = None
    new_fingerprint: str
    detected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    details: dict[str, Any] = Field(default_factory=dict)


class CertificateObservation(BaseModel):
    """Evidence-grounded certificate or TLS security observation."""
    model_config = ConfigDict(extra="ignore")

    observation_id: str
    title: str
    severity: FindingSeverity
    affected_asset: str
    description: str
    technical_evidence: str
    remediation_guidance: Optional[str] = None
    confidence: float = 1.0


class CertificateDossier(BaseModel):
    """Consolidated certificate and TLS intelligence dossier for a target domain or endpoint."""
    model_config = ConfigDict(extra="ignore")

    target: str
    assessed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duration_ms: float = 0.0
    active_certificate: Optional[CertificateRecord] = None
    certificate_chain: list[CertificateRecord] = Field(default_factory=list)
    tls_telemetry: Optional[TLSHandshakeTelemetry] = None
    ct_log_entries: list[CTLogEntry] = Field(default_factory=list)
    discovered_sans: list[SANEntry] = Field(default_factory=list)
    reuse_observations: list[CertificateReuseObservation] = Field(default_factory=list)
    drift_records: list[CertificateChangeRecord] = Field(default_factory=list)
    observations: list[CertificateObservation] = Field(default_factory=list)
    relationships: list[dict[str, Any]] = Field(default_factory=list)


class CertificateQueryConfig(BaseModel):
    """Operator configuration options for certificate and TLS reconnaissance operations."""
    model_config = ConfigDict(extra="ignore")

    enable_ct: bool = True
    ct_sources: list[str] = Field(default_factory=lambda: ["crtsh"])
    include_expired: bool = True
    include_wildcards: bool = True
    enable_tls_probe: bool = True
    tls_ports: list[int] = Field(default_factory=lambda: [443])
    sni_hostname: Optional[str] = None
    timeout: float = Field(5.0, ge=0.5, le=30.0)
    retries: int = Field(2, ge=0, le=5)
    verify_certificates: bool = True        # Strict verification by default
    diagnostic_insecure_mode: bool = False  # Diagnostic mode (default OFF, never silently trusted)
    check_revocation: bool = False          # OCSP/CRL safety boundary (default OFF)
    max_ct_records: int = Field(100, ge=1, le=1000)
    expiry_threshold_days: int = Field(30, ge=1, le=365)
    project_id: Optional[str] = None
    scan_id: Optional[str] = None
