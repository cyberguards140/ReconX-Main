"""
ReconX Stage 14 — IP Address, ASN, CIDR & Network Ownership Intelligence Models.
Defines authoritative schemas for IP addresses, ASN registries, CIDR prefix blocks,
RDAP registration metadata, BGP routing context, network provider classification,
geolocation enrichment, and unified network dossiers.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class IPVersion(int, Enum):
    """Internet Protocol address family."""
    IPV4 = 4
    IPV6 = 6


class IPScopeCategory(str, Enum):
    """RFC-compliant IP address reachability and allocation classification."""
    PUBLIC = "PUBLIC"                     # Globally routable public unicast
    PRIVATE = "PRIVATE"                   # RFC 1918 (IPv4) or Unique-Local ULA (IPv6)
    LOOPBACK = "LOOPBACK"                 # 127.0.0.0/8 or ::1/128
    LINK_LOCAL = "LINK_LOCAL"             # 169.254.0.0/16 or fe80::/10
    SHARED_CGNAT = "SHARED_CGNAT"         # RFC 6598 Carrier-Grade NAT (100.64.0.0/10)
    DOCUMENTATION = "DOCUMENTATION"       # RFC 5737 / RFC 3849 test & documentation
    BENCHMARKING = "BENCHMARKING"         # RFC 2544 benchmarking
    MULTICAST = "MULTICAST"               # 224.0.0.0/4 or ff00::/8
    RESERVED = "RESERVED"                 # IETF / IANA reserved ranges
    UNSPECIFIED = "UNSPECIFIED"           # 0.0.0.0/32 or ::/128
    UNKNOWN = "UNKNOWN"


class NetworkProviderType(str, Enum):
    """Categorization of network infrastructure operators."""
    CLOUD_PROVIDER = "CLOUD_PROVIDER"     # AWS, Azure, GCP, OCI, etc.
    CDN_PROVIDER = "CDN_PROVIDER"         # Cloudflare, Fastly, Akamai, CloudFront
    HOSTING_PROVIDER = "HOSTING_PROVIDER" # DigitalOcean, Hetzner, OVH, Linode
    TRANSIT_OPERATOR = "TRANSIT_OPERATOR" # Tier-1/Tier-2 Telco carriers (Lumen, Cogent, Telia)
    ISP = "ISP"                           # Consumer / Commercial broadband
    DATA_CENTER = "DATA_CENTER"           # Colocation / IXP
    ENTERPRISE = "ENTERPRISE"             # Corporate internal / non-hosting network
    EDUCATIONAL = "EDUCATIONAL"           # Universities / Research networks
    UNKNOWN = "UNKNOWN"


class RDAPStatus(str, Enum):
    """Registration status reported by Regional Internet Registries."""
    ACTIVE = "ACTIVE"
    ALLOCATED = "ALLOCATED"
    ASSIGNED = "ASSIGNED"
    RESERVED = "RESERVED"
    SUSPENDED = "SUSPENDED"
    UNKNOWN = "UNKNOWN"


class RouteStatus(str, Enum):
    """BGP route propagation and announcement status."""
    ANNOUNCED = "ANNOUNCED"
    WITHDRAWN = "WITHDRAWN"
    CONFLICTING = "CONFLICTING"
    UNKNOWN = "UNKNOWN"


class NormalizedIPAddress(BaseModel):
    """Canonical representation of an IPv4 or IPv6 address with RFC classification."""
    model_config = ConfigDict(extra="ignore")

    raw_input: str
    canonical_ip: str
    version: IPVersion
    is_valid: bool = True
    classification: IPScopeCategory = IPScopeCategory.PUBLIC
    is_public: bool = True
    is_private: bool = False
    is_loopback: bool = False
    is_multicast: bool = False
    is_link_local: bool = False
    is_reserved: bool = False
    compressed: str = ""
    expanded: str = ""
    ptr_record: Optional[str] = None
    integer_value: Optional[int] = None
    validation_error: Optional[str] = None

    @property
    def scope_category(self) -> IPScopeCategory:
        return self.classification

    @property
    def reverse_ptr(self) -> Optional[str]:
        return self.ptr_record


class CIDRInfo(BaseModel):
    """Structured network prefix and CIDR block metrics."""
    model_config = ConfigDict(extra="ignore")

    cidr: str
    version: IPVersion
    network_address: str
    broadcast_address: Optional[str] = None
    netmask: str
    prefix_length: int
    total_addresses: int
    usable_addresses: int = 0
    is_private: bool = False


class ASNInfo(BaseModel):
    """Autonomous System Number (ASN) intelligence and routing attribution."""
    model_config = ConfigDict(extra="ignore")

    asn: int
    as_name: str
    org_name: str
    country: Optional[str] = None
    registry: str = "UNKNOWN"            # ARIN, RIPE, APNIC, LACNIC, AFRINIC
    allocated_date: Optional[str] = None
    announced_prefixes: list[str] = Field(default_factory=list)
    source: str = "cymru_dns"             # cymru_dns, rdap, bgpview, local_cache
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def name(self) -> str:
        return self.as_name


class RDAPNetworkInfo(BaseModel):
    """RIR registration metadata retrieved via Registration Data Access Protocol (RDAP)."""
    model_config = ConfigDict(extra="ignore")

    handle: str
    name: str
    type: Optional[str] = None
    country: Optional[str] = None
    start_address: str
    end_address: str
    cidr_ranges: list[str] = Field(default_factory=list)
    org_name: Optional[str] = None
    abuse_contacts: list[str] = Field(default_factory=list)
    events: dict[str, str] = Field(default_factory=dict)
    registry_source: str = "UNKNOWN"
    raw_response: dict[str, Any] = Field(default_factory=dict)


class RoutingIntelligence(BaseModel):
    """Passive BGP routing observations and prefix visibility."""
    model_config = ConfigDict(extra="ignore")

    prefix: str
    origin_asn: Optional[int] = None
    as_path: list[int] = Field(default_factory=list)
    visibility: float = 1.0              # 0.0 to 1.0 route propagation score
    route_status: RouteStatus = RouteStatus.ANNOUNCED
    collector_source: str = "ripe_ris"
    first_seen: Optional[datetime] = None
    last_seen: Optional[datetime] = None
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class NetworkProviderInfo(BaseModel):
    """Infrastructural organization attribution separating operator from legal owner."""
    model_config = ConfigDict(extra="ignore")

    provider_type: NetworkProviderType = NetworkProviderType.UNKNOWN
    provider_name: str = "Unknown"
    asn_operator: Optional[str] = None
    hosting_organization: Optional[str] = None
    registered_organization: Optional[str] = None
    cloud_platform: Optional[str] = None # AWS, GCP, Azure, Cloudflare, DigitalOcean, Hetzner, etc.
    confidence: float = 1.0


class IPGeolocationInfo(BaseModel):
    """Approximate IP geolocation and administrative region enrichment."""
    model_config = ConfigDict(extra="ignore")

    ip: str
    country_code: Optional[str] = None
    country_name: Optional[str] = None
    region: Optional[str] = None
    city: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    timezone: Optional[str] = None
    isp: Optional[str] = None
    dataset_source: str = "local_ip_dataset"
    disclaimer: str = "Approximate geolocation only; does not establish physical server location."


class NetworkChangeRecord(BaseModel):
    """Temporal change or drift detected for an IP or network entity."""
    model_config = ConfigDict(extra="ignore")

    ip: str
    change_type: str                     # ASN_CHANGED, CIDR_CHANGED, ORG_CHANGED, ROUTE_CHANGED
    previous_value: Any
    current_value: Any
    detected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class IPNetworkDossier(BaseModel):
    """Unified network intelligence dossier for an investigated IP address."""
    model_config = ConfigDict(extra="ignore")

    ip_info: NormalizedIPAddress
    asn_info: Optional[ASNInfo] = None
    cidr_info: Optional[CIDRInfo] = None
    rdap_info: Optional[RDAPNetworkInfo] = None
    routing_info: Optional[RoutingIntelligence] = None
    provider_info: Optional[NetworkProviderInfo] = None
    geo_info: Optional[IPGeolocationInfo] = None
    associated_domains: list[str] = Field(default_factory=list)
    confidence_score: float = 1.0
    confidence_reasons: list[str] = Field(default_factory=list)
    relationships: list[dict[str, Any]] = Field(default_factory=list)
    changes: list[NetworkChangeRecord] = Field(default_factory=list)
    queried_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duration_ms: float = 0.0

    @property
    def ip(self) -> NormalizedIPAddress:
        return self.ip_info

    @property
    def asn(self) -> Optional[ASNInfo]:
        return self.asn_info

    @property
    def cidr(self) -> Optional[CIDRInfo]:
        return self.cidr_info

    @property
    def rdap(self) -> Optional[RDAPNetworkInfo]:
        return self.rdap_info

    @property
    def routing(self) -> Optional[RoutingIntelligence]:
        return self.routing_info

    @property
    def provider(self) -> Optional[NetworkProviderInfo]:
        return self.provider_info

    @property
    def geo(self) -> Optional[IPGeolocationInfo]:
        return self.geo_info


class NetworkQueryConfig(BaseModel):
    """Operator configuration options for network reconnaissance operations."""
    model_config = ConfigDict(extra="ignore")

    enable_rdap: bool = True
    enable_routing: bool = True
    enable_geo: bool = True
    timeout: float = Field(4.0, ge=0.5, le=30.0)
    retries: int = Field(2, ge=0, le=5)
    project_id: Optional[str] = None
    scan_id: Optional[str] = None
