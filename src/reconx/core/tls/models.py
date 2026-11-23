"""
ReconX Stage 21 — TLS Intelligence, Advanced Configuration Analysis & Cryptographic Profile Models.
Structured data models for protocol negotiation, cipher suites, certificate chains, ALPN,
TLS extensions, STARTTLS, OCSP stapling, session resumption, cryptographic profiles,
and historical drift comparisons.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
import hashlib
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from reconx.core.certificates.models import CertificateRecord


class TLSVersionEnum(str, Enum):
    """Supported and recognized TLS and SSL protocol versions."""
    TLS_1_3 = "TLSv1.3"
    TLS_1_2 = "TLSv1.2"
    TLS_1_1 = "TLSv1.1"
    TLS_1_0 = "TLSv1.0"
    SSL_3_0 = "SSLv3"
    SSL_2_0 = "SSLv2"
    UNKNOWN = "UNKNOWN"


class ProtocolNegotiationStatus(str, Enum):
    """Status of protocol negotiation attempts."""
    NEGOTIATED = "NEGOTIATED"
    ADVERTISED = "ADVERTISED"
    REJECTED = "REJECTED"
    UNSUPPORTED_LOCAL = "UNSUPPORTED_LOCAL"
    NEGOTIATION_FAILED = "NEGOTIATION_FAILED"
    NOT_TESTED = "NOT_TESTED"


class KeyExchangeMechanism(str, Enum):
    """Cryptographic key exchange or key establishment mechanisms."""
    ECDHE = "ECDHE"
    DHE = "DHE"
    RSA = "RSA"
    PSK = "PSK"
    ECDH = "ECDH"
    DH = "DH"
    UNKNOWN = "UNKNOWN"


class AuthenticationMechanism(str, Enum):
    """Peer identity authentication mechanisms."""
    ECDSA = "ECDSA"
    RSA = "RSA"
    ED25519 = "ED25519"
    DSS = "DSS"
    ANONYMOUS = "ANONYMOUS"
    UNKNOWN = "UNKNOWN"


class BulkEncryptionAlgorithm(str, Enum):
    """Symmetric bulk encryption algorithms."""
    AES_128_GCM = "AES-128-GCM"
    AES_256_GCM = "AES-256-GCM"
    CHACHA20_POLY1305 = "CHACHA20-POLY1305"
    AES_128_CBC = "AES-128-CBC"
    AES_256_CBC = "AES-256-CBC"
    TRIPLE_DES_EDE_CBC = "3DES-EDE-CBC"
    RC4_128 = "RC4-128"
    NULL = "NULL"
    UNKNOWN = "UNKNOWN"


class TLSCipherSuite(BaseModel):
    """Detailed cryptographic cipher suite definition."""
    model_config = ConfigDict(extra="ignore")

    suite_id: str                          # Hex string e.g. "0x1301" or "0xC02F"
    iana_name: str                         # Standard IANA registry name
    openssl_name: str                      # OpenSSL naming standard
    protocol_version: TLSVersionEnum = TLSVersionEnum.TLS_1_2
    key_exchange: KeyExchangeMechanism = KeyExchangeMechanism.UNKNOWN
    authentication: AuthenticationMechanism = AuthenticationMechanism.UNKNOWN
    bulk_cipher: BulkEncryptionAlgorithm = BulkEncryptionAlgorithm.UNKNOWN
    key_bits: int = 128
    mode: str = "GCM"                      # GCM, Poly1305, CBC, Stream
    mac: str = "AEAD"                      # AEAD, SHA256, SHA384, SHA1, MD5
    is_aead: bool = True
    has_forward_secrecy: bool = True
    is_insecure: bool = False
    source: str = "negotiated"             # negotiated, probed, nmap_enum, openssl


class ALPNResult(BaseModel):
    """Application-Layer Protocol Negotiation (ALPN) outcome."""
    model_config = ConfigDict(extra="ignore")

    client_offered: list[str] = Field(default_factory=list)
    negotiated: Optional[str] = None
    server_supported: list[str] = Field(default_factory=list)


class TLSExtension(BaseModel):
    """TLS handshake extension observation."""
    model_config = ConfigDict(extra="ignore")

    type_id: int
    name: str
    parsed_data: dict[str, Any] = Field(default_factory=dict)
    source: str = "server_hello"           # client_hello, server_hello, certificate


class OCSPStaplingStatus(BaseModel):
    """OCSP Stapling observation and validation metadata."""
    model_config = ConfigDict(extra="ignore")

    status: str = "NOT_STAPLED"            # GOOD, REVOKED, UNKNOWN, NOT_STAPLED, REQUESTED_NO_RESPONSE, UNSUPPORTED
    is_stapled: bool = False
    responder_url: Optional[str] = None
    this_update: Optional[datetime] = None
    next_update: Optional[datetime] = None
    cert_status: Optional[str] = None
    raw_response_bytes: Optional[int] = None


class SessionResumptionBehavior(BaseModel):
    """TLS session resumption and connection reuse behavior."""
    model_config = ConfigDict(extra="ignore")

    is_supported: bool = False
    method: str = "none"                   # session_id, session_ticket, tls13_ticket, none
    resumption_successful: bool = False
    details: str = "Not tested"


class STARTTLSResult(BaseModel):
    """Protocol-specific STARTTLS upgrade telemetry."""
    model_config = ConfigDict(extra="ignore")

    protocol: str                          # smtp, imap, pop3, ftp, ldap
    banner: Optional[str] = None
    starttls_advertised: bool = False
    starttls_accepted: bool = False
    tls_negotiated: bool = False
    error_message: Optional[str] = None


class TLSConfigurationClassification(BaseModel):
    """Deterministic, rule-based TLS configuration classification."""
    model_config = ConfigDict(extra="ignore")

    rule_id: str                           # e.g. TLS-RULE-001
    rule_name: str
    classification_type: str               # MODERN_TLS, LEGACY_PROTOCOL, WEAK_CIPHER, etc.
    severity: str = "INFORMATIONAL"        # INFORMATIONAL, OBSERVATION, WEAKNESS, DEFECT
    severity_rationale: str
    evidence: str
    limitations: str
    rule_version: str = "1.0.0"


class CryptographicProfile(BaseModel):
    """Comprehensive synthesized cryptographic profile for an endpoint."""
    model_config = ConfigDict(extra="ignore")

    tls_version: Optional[str] = None
    cipher_suite: Optional[str] = None
    key_exchange: Optional[str] = None
    signature_algorithm: Optional[str] = None
    cert_key_type: Optional[str] = None
    cert_key_bits: Optional[int] = None
    cert_signature_algorithm: Optional[str] = None
    supported_groups: list[str] = Field(default_factory=list)
    alpn: Optional[str] = None
    session_resumption: Optional[str] = None
    cert_valid: bool = False
    chain_complete: bool = False
    has_forward_secrecy: bool = False
    is_modern: bool = False
    classifications: list[TLSConfigurationClassification] = Field(default_factory=list)


class TLSObservation(BaseModel):
    """Authoritative normalized observation for a TLS endpoint."""
    model_config = ConfigDict(extra="ignore")

    observation_id: str                    # Unique SHA-256 hash
    target_host: str
    target_ip: str
    port: int
    sni_hostname: Optional[str] = None
    negotiated_protocol: Optional[str] = None
    negotiated_cipher: Optional[str] = None
    cipher_suite_details: Optional[TLSCipherSuite] = None
    offered_ciphers: list[TLSCipherSuite] = Field(default_factory=list)
    alpn_result: Optional[ALPNResult] = None
    certificate_chain: list[CertificateRecord] = Field(default_factory=list)
    leaf_certificate: Optional[CertificateRecord] = None
    chain_valid: bool = False
    ocsp_stapling: Optional[OCSPStaplingStatus] = None
    session_resumption: Optional[SessionResumptionBehavior] = None
    extensions: list[TLSExtension] = Field(default_factory=list)
    starttls: Optional[STARTTLSResult] = None
    cryptographic_profile: Optional[CryptographicProfile] = None
    classifications: list[TLSConfigurationClassification] = Field(default_factory=list)
    confidence_score: float = 1.00
    confidence_tier: str = "CONFIRMED"     # CONFIRMED, HIGH, MEDIUM, LOW, UNKNOWN
    confidence_rationale: str = "Direct TLS handshake completed"
    source_tool: str = "native_tls_collector"
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    response_time_ms: float = 0.0
    error_message: Optional[str] = None

    @classmethod
    def compute_id(cls, target_host: str, port: int, protocol: str | None, cipher: str | None) -> str:
        """Deterministic identity for deduplication and storage."""
        seed = f"{target_host.lower()}:{port}:{protocol or 'NONE'}:{cipher or 'NONE'}"
        return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:32]


class HostTLSDossier(BaseModel):
    """Consolidated TLS intelligence dossier across endpoints for a host."""
    model_config = ConfigDict(extra="ignore")

    target: str
    observations: list[TLSObservation] = Field(default_factory=list)
    endpoints_count: int = 0
    modern_tls_count: int = 0
    legacy_protocol_count: int = 0
    weak_cipher_count: int = 0
    expired_cert_count: int = 0
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def recompute_summaries(self) -> None:
        """Calculate aggregate indicators."""
        self.endpoints_count = len(self.observations)
        self.modern_tls_count = sum(
            1 for o in self.observations
            if o.negotiated_protocol == TLSVersionEnum.TLS_1_3 or (
                o.negotiated_protocol == TLSVersionEnum.TLS_1_2 and o.cipher_suite_details and o.cipher_suite_details.is_aead
            )
        )
        self.legacy_protocol_count = sum(
            1 for o in self.observations
            if o.negotiated_protocol in (TLSVersionEnum.TLS_1_0, TLSVersionEnum.TLS_1_1, TLSVersionEnum.SSL_3_0, TLSVersionEnum.SSL_2_0)
        )
        self.weak_cipher_count = sum(
            1 for o in self.observations
            if o.cipher_suite_details and o.cipher_suite_details.is_insecure
        )
        self.expired_cert_count = sum(
            1 for o in self.observations
            if o.leaf_certificate and o.leaf_certificate.is_expired
        )


class TLSComparison(BaseModel):
    """Historical TLS configuration change between two observations."""
    model_config = ConfigDict(extra="ignore")

    endpoint: str
    transition_type: str                   # TLS_VERSION_CHANGED, CIPHER_CHANGED, CERT_RENEWED, CERT_EXPIRED, CHAIN_CHANGED, ALPN_CHANGED, STARTTLS_CHANGED, UNCHANGED
    previous_observed_at: Optional[datetime] = None
    current_observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    changes: dict[str, Any] = Field(default_factory=dict)
    details: str = ""


class TLSCollectionPlan(BaseModel):
    """Scoped and budgeted execution plan for TLS intelligence discovery."""
    model_config = ConfigDict(extra="ignore")

    target: str
    endpoints: list[tuple[str, int]] = Field(default_factory=list)
    probe_protocols: list[str] = Field(default_factory=lambda: ["TLSv1.3", "TLSv1.2", "TLSv1.1", "TLSv1.0"])
    test_ciphers: bool = True
    test_alpn: bool = True
    test_resumption: bool = True
    test_starttls: bool = True
    timeout: float = 5.0
    allow_private: bool = False
    estimated_probe_count: int = 0
