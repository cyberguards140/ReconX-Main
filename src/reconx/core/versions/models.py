"""
ReconX Stage 20 — Service Version, Product Fingerprinting & Banner Intelligence Models.
Defines typed schemas for version observations, fingerprint definitions, normalized versions,
disclosure states, confidence scoring, temporal drift transitions, and multi-source comparisons.
"""

from __future__ import annotations

import enum
from datetime import datetime, timezone
from typing import Any, Optional
from pydantic import BaseModel, Field


class VersionDisclosureState(str, enum.Enum):
    """Classification of how explicitly a network service discloses its version."""
    EXPLICIT = "explicit"      # Unambiguously advertised in banner/headers (e.g. Server: nginx/1.18.0)
    INFERRED = "inferred"      # Deduced from subtle protocol behavior, header order, or fingerprint rules
    MASKED = "masked"          # Intentionally suppressed, generic, or sanitized (e.g. Server: nginx, Server: cloudflare)
    UNKNOWN = "unknown"        # Insufficient evidence to establish version disclosure state


class VersionConfidence(str, enum.Enum):
    """Explainable confidence indicators based on collected evidence."""
    CONFIRMED = "confirmed"    # Explicit, verified version disclosure or authoritative protocol handshake (1.00)
    HIGH = "high"              # Multiple consistent independent indicators or clear banner with version (0.85)
    MEDIUM = "medium"          # Credible but incomplete evidence (e.g. Server header without release) (0.60)
    LOW = "low"                # Weak, ambiguous, or inferred fingerprint (0.35)
    UNKNOWN = "unknown"        # Insufficient evidence (0.10)

    @property
    def score(self) -> float:
        mapping = {
            VersionConfidence.CONFIRMED: 1.00,
            VersionConfidence.HIGH: 0.85,
            VersionConfidence.MEDIUM: 0.60,
            VersionConfidence.LOW: 0.35,
            VersionConfidence.UNKNOWN: 0.10,
        }
        return mapping.get(self, 0.50)


class NormalizedVersion(BaseModel):
    """
    Standardized semantic and non-semantic version representation.
    Always preserves original raw observation.
    """
    raw_version: str = Field(description="Original, unmodified observed version string")
    major: Optional[int] = Field(default=None, description="Major version number if parseable")
    minor: Optional[int] = Field(default=None, description="Minor version number if parseable")
    patch: Optional[int] = Field(default=None, description="Patch/maintenance level if parseable")
    build: Optional[str] = Field(default=None, description="Build identifier or git commit hash")
    release: Optional[str] = Field(default=None, description="Release identifier (e.g. p1, rc1, beta)")
    distribution_suffix: Optional[str] = Field(default=None, description="OS or packaging distribution suffix (e.g. Ubuntu-3ubuntu0.10, Debian-1, el8)")
    is_semantic: bool = Field(default=False, description="Whether version strictly satisfies SemVer (X.Y.Z)")
    formatted: str = Field(description="Canonicalized clean version string")


class ProductFingerprintDefinition(BaseModel):
    """Definition entry in the authoritative Product and Vendor Fingerprint Registry."""
    fingerprint_id: str = Field(description="Unique fingerprint identifier (e.g. fp-http-nginx, fp-ssh-openssh)")
    product: str = Field(description="Canonical software product name (e.g. NGINX, OpenSSH, Apache)")
    vendor: str = Field(description="Canonical software vendor (e.g. F5, OpenBSD, Apache Software Foundation)")
    service_family: str = Field(description="Service family (web, remote_access, mail, db, etc.)")
    protocol: str = Field(description="Associated protocol (http, https, ssh, mysql, etc.)")
    match_type: str = Field(default="banner_regex", description="Match method: banner_exact, banner_regex, header_regex, probe_pattern")
    patterns: list[str] = Field(default_factory=list, description="Regex or exact strings matching banner/headers")
    version_regex: Optional[str] = Field(default=None, description="Regex with capture group for version extraction")
    os_regex: Optional[str] = Field(default=None, description="Regex with capture group for operating system extraction")
    default_confidence: VersionConfidence = Field(default=VersionConfidence.HIGH)
    source: str = Field(default="reconx_core", description="Origin of fingerprint definition")
    source_license: str = Field(default="Apache-2.0", description="License of fingerprint definition")
    dataset_version: str = Field(default="2026.11", description="Dataset revision identifier")
    description: Optional[str] = Field(default=None, description="Technical fingerprint description and notes")


class ServiceVersionObservation(BaseModel):
    """
    Authoritative observation record for a single probed endpoint's version and banner intelligence.
    Maintains rigorous provenance and evidence fidelity.
    """
    asset_id: str = Field(description="Canonical asset ID: version:{canonical_ip}:{port}/{transport}")
    target: str = Field(description="Target hostname or IP address requested")
    canonical_ip: str = Field(description="Destination IPv4 or IPv6 address")
    port: int = Field(ge=1, le=65535, description="Network port number")
    transport: str = Field(default="tcp", description="Transport layer: tcp or udp")
    protocol: str = Field(default="unknown", description="Application layer protocol (e.g. http, ssh, mysql)")
    service_name: str = Field(default="unknown", description="Service name")
    product: Optional[str] = Field(default=None, description="Identified software product name")
    vendor: Optional[str] = Field(default=None, description="Identified software vendor")
    original_version: Optional[str] = Field(default=None, description="Raw, unparsed version string observed")
    normalized_version: Optional[NormalizedVersion] = Field(default=None, description="Parsed structured version details")
    version_family: Optional[str] = Field(default=None, description="Version lineage/family (e.g. OpenSSH 8.x, Apache 2.4.x)")
    os_hint: Optional[str] = Field(default=None, description="Operating system distribution naturally exposed in banner")
    os_family: Optional[str] = Field(default=None, description="Inferred OS family: Linux, Windows, Unix, etc.")
    banner_raw: Optional[str] = Field(default=None, description="Sampled greeting/banner text (truncated to 1024 chars)")
    headers_raw: Optional[dict[str, str]] = Field(default=None, description="Normalized response headers or key-value metadata")
    disclosure_state: VersionDisclosureState = Field(default=VersionDisclosureState.UNKNOWN)
    confidence: VersionConfidence = Field(default=VersionConfidence.UNKNOWN)
    confidence_score: float = Field(default=0.10, ge=0.0, le=1.0)
    confidence_rationale: str = Field(default="", description="Explainable rationale for assigned confidence")
    fingerprint_id: Optional[str] = Field(default=None, description="Matched fingerprint rule ID if applicable")
    fingerprint_rule: Optional[str] = Field(default=None, description="Description or pattern of matched fingerprint")
    detection_method: str = Field(default="native_banner", description="Method: native_banner, header_analysis, nmap_sv, protocol_handshake")
    tls_observed: bool = Field(default=False, description="Whether TLS encapsulation was observed")
    tls_version: Optional[str] = Field(default=None, description="Negotiated TLS version (e.g. TLSv1.3)")
    cert_fingerprint: Optional[str] = Field(default=None, description="SHA-256 peer certificate fingerprint")
    alpn_selected: Optional[str] = Field(default=None, description="Negotiated ALPN protocol")
    rtt_ms: Optional[float] = Field(default=None, description="Handshake latency in milliseconds")
    tool_id: str = Field(default="reconx_version_engine", description="Detector tool identifier")
    tool_version: Optional[str] = Field(default="1.0.0")
    execution_id: str = Field(description="Execution session identifier")
    raw_evidence: Optional[dict[str, Any]] = Field(default=None, description="Underlying packet / response metadata")
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class HostVersionDossier(BaseModel):
    """Aggregated version and product inventory across all probed ports on a target host."""
    target: str
    canonical_ip: str
    total_endpoints_probed: int = 0
    confirmed_versions_count: int = 0
    inferred_versions_count: int = 0
    masked_versions_count: int = 0
    unknown_versions_count: int = 0
    observations: list[ServiceVersionObservation] = Field(default_factory=list)
    duration_seconds: float = 0.0
    tool_id: str = "reconx_version_engine"
    execution_id: str = ""
    scanned_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class VersionDetectionPlan(BaseModel):
    """Explainable pre-probe plan mapping target ports to version collectors and estimating budgets."""
    target: str
    canonical_ip: str
    endpoints_to_probe: list[dict[str, Any]] = Field(default_factory=list)
    tool_id: str = "reconx_version_engine"
    estimated_exchanges: int = 0
    scope_verified: bool = True
    warnings: list[str] = Field(default_factory=list)


class VersionComparison(BaseModel):
    """Multi-source consensus comparison for a service version probed by multiple tools."""
    target: str
    port: int
    transport: str
    observations: list[ServiceVersionObservation] = Field(default_factory=list)
    consensus_product: Optional[str] = None
    consensus_vendor: Optional[str] = None
    consensus_version: Optional[str] = None
    has_conflict: bool = False
    conflict_details: Optional[str] = None
    confidence_score: float = 1.0


class VersionTransition(BaseModel):
    """Temporal drift record tracking service version and product changes over time."""
    target: str
    port: int
    transport: str
    previous_product: Optional[str] = None
    previous_version: Optional[str] = None
    previous_banner: Optional[str] = None
    current_product: Optional[str] = None
    current_version: Optional[str] = None
    current_banner: Optional[str] = None
    transition_type: str = Field(description="NEW_PRODUCT, NEW_VERSION, VERSION_CHANGED, PRODUCT_CHANGED, BANNER_CHANGED, VERSION_MASKED, UNRESPONSIVE, UNCHANGED")
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    details: Optional[str] = None
