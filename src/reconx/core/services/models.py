"""
ReconX Stage 19 — Service Identification, Protocol Recognition & Network Service Classification Models.
Provides typed schemas for protocol definitions, service observations, confidence scoring,
dossiers, multi-source comparisons, and temporal drift transitions.
"""

from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import Any, Optional
from pydantic import BaseModel, Field


class ServiceState(str, enum.Enum):
    """Explicit state classification for probed services."""
    IDENTIFIED = "identified"
    PROBABLE = "probable"
    UNKNOWN = "unknown"
    NO_RESPONSE = "no_response"
    PROTOCOL_MISMATCH = "protocol_mismatch"
    TLS_NEGOTIATION_FAILED = "tls_negotiation_failed"
    TIMEOUT = "timeout"
    UNSUPPORTED = "unsupported"
    PARTIAL = "partial"
    ERROR = "error"


class ServiceConfidence(str, enum.Enum):
    """Explainable confidence indicators based on collected evidence."""
    CONFIRMED = "confirmed"  # Strong protocol-specific handshake evidence (e.g. SSH-2.0-, HTTP/1.1, MySQL handshake)
    HIGH = "high"            # Multiple consistent indicators
    MEDIUM = "medium"        # Meaningful but incomplete protocol greeting
    LOW = "low"              # Indirect or ambiguous indicators
    UNKNOWN = "unknown"      # Insufficient evidence

    @property
    def score(self) -> float:
        mapping = {
            ServiceConfidence.CONFIRMED: 1.0,
            ServiceConfidence.HIGH: 0.85,
            ServiceConfidence.MEDIUM: 0.60,
            ServiceConfidence.LOW: 0.35,
            ServiceConfidence.UNKNOWN: 0.10,
        }
        return mapping.get(self, 0.5)


class RecognitionMethod(str, enum.Enum):
    """Method utilized to identify the protocol/service."""
    NATIVE_PROBE = "native_probe"
    BANNER_PARSED = "banner_parsed"
    NMAP_SERVICE = "nmap_service"
    TLS_ALPN = "tls_alpn"
    STARTTLS_PROBE = "starttls_probe"
    PORT_INFERRED = "port_inferred"


class ProtocolEntry(BaseModel):
    """Entry in the authoritative protocol recognition catalogue."""
    id: str = Field(description="Unique protocol key (e.g. http, ssh, mysql)")
    name: str = Field(description="Canonical protocol display name")
    category: str = Field(description="Protocol family (web, remote_access, mail, db, dns, infra, messaging, telecom)")
    default_ports: list[int] = Field(default_factory=list, description="Common default TCP/UDP ports")
    transport: str = Field(default="tcp", description="Underlying transport: tcp or udp")
    tls_required: bool = Field(default=False, description="Whether direct TLS encapsulation is required")
    starttls_supported: bool = Field(default=False, description="Whether opportunistic STARTTLS is supported")
    is_safe: bool = Field(default=True, description="Strictly non-destructive, read-only handshake")
    requires_auth_for_meta: bool = Field(default=False, description="Whether deep metadata requires credentials")
    description: str = Field(description="Technical protocol summary and recognition objective")


class ServiceObservation(BaseModel):
    """
    Authoritative service observation record for a single probed endpoint.
    Maintains rigorous evidence provenance while avoiding unwarranted service claims from port numbers alone.
    """
    asset_id: str = Field(description="Canonical asset ID: service:{canonical_ip}:{port}/{transport}")
    target: str = Field(description="Target hostname or IP address requested")
    hostname: Optional[str] = Field(default=None, description="Resolved reverse DNS or SNI hostname")
    canonical_ip: str = Field(description="Normalized destination IPv4 or IPv6 address")
    port: int = Field(ge=1, le=65535, description="Network port number")
    transport: str = Field(default="tcp", description="Transport protocol: tcp or udp")
    protocol: str = Field(default="unknown", description="Identified application layer protocol (e.g. http, ssh, mysql)")
    service_name: str = Field(default="unknown", description="Canonical service identifier")
    product: Optional[str] = Field(default=None, description="Software or server product if identifiable from evidence")
    vendor: Optional[str] = Field(default=None, description="Software vendor if identifiable")
    version_hint: Optional[str] = Field(default=None, description="Preliminary version hint naturally present in greeting")
    banner: Optional[str] = Field(default=None, description="Sampled greeting/banner text (truncated to 512 bytes)")
    state: ServiceState = Field(default=ServiceState.UNKNOWN, description="Service classification state")
    confidence: ServiceConfidence = Field(default=ServiceConfidence.UNKNOWN)
    confidence_score: float = Field(default=0.10, ge=0.0, le=1.0)
    detection_method: RecognitionMethod = Field(default=RecognitionMethod.PORT_INFERRED)
    tls_observed: bool = Field(default=False, description="Whether direct TLS is running on this service")
    tls_version: Optional[str] = Field(default=None, description="Negotiated TLS version (TLSv1.2, TLSv1.3)")
    alpn_selected: Optional[str] = Field(default=None, description="ALPN protocol negotiated (h2, http/1.1)")
    cert_fingerprint: Optional[str] = Field(default=None, description="SHA-256 fingerprint of peer TLS certificate")
    starttls_observed: bool = Field(default=False, description="Whether STARTTLS was successfully negotiated")
    rtt_ms: Optional[float] = Field(default=None, description="Handshake latency in milliseconds")
    tool_id: str = Field(default="native_prober", description="Scanner or detector tool: native_prober, nmap, etc.")
    tool_version: Optional[str] = Field(default=None)
    execution_id: str = Field(description="Execution session identifier")
    raw_evidence: Optional[dict[str, Any]] = Field(default=None, description="Underlying packet / response metadata")
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class HostServiceDossier(BaseModel):
    """Aggregated service inventory across all probed ports on a target host."""
    target: str
    canonical_ip: str
    total_services_checked: int = 0
    identified_count: int = 0
    probable_count: int = 0
    unknown_count: int = 0
    services: list[ServiceObservation] = Field(default_factory=list)
    duration_seconds: float = 0.0
    tool_id: str = "native_prober"
    execution_id: str = ""
    scanned_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ServiceIdentificationPlan(BaseModel):
    """Explainable plan mapping ports to appropriate protocol recognizers before probing."""
    target: str
    canonical_ip: str
    ports_to_probe: list[int] = Field(default_factory=list)
    selected_protocols: list[str] = Field(default_factory=list)
    tool_id: str = "native_prober"
    estimated_probes: int = 0
    scope_verified: bool = True
    warnings: list[str] = Field(default_factory=list)


class MultiSourceServiceComparison(BaseModel):
    """Correlation comparison for a service probed by multiple detection tools."""
    target: str
    port: int
    transport: str
    observations: list[ServiceObservation] = Field(default_factory=list)
    consensus_protocol: str
    consensus_service: str
    has_conflict: bool = False
    conflict_details: Optional[str] = None
    confidence: float = 1.0


class ServiceTransition(BaseModel):
    """Temporal drift record tracking service identity changes across scan runs."""
    target: str
    port: int
    transport: str
    previous_service: Optional[str] = None
    previous_protocol: Optional[str] = None
    current_service: str
    current_protocol: str
    transition_type: str = Field(description="NEW_SERVICE, PROTOCOL_CHANGED, UNRESPONSIVE, UNCHANGED, STATE_CHANGED")
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    details: Optional[str] = None
