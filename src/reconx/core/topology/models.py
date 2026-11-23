"""
ReconX Stage 22 — Network Relationship Mapping, Infrastructure Topology & Asset Graph Intelligence Models.
Structured data models for topology nodes, relationship edges, evidence provenance,
topology views (Domain, Network, Service, Certificate, Cloud, Email), infrastructure dependencies,
and historical graph deltas.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
import hashlib
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from reconx.core.intelligence.enums import AssetType, ConfidenceLevel


class RelationshipDirection(str, Enum):
    """Directionality of graph relationship."""
    DIRECTED = "DIRECTED"
    UNDIRECTED = "UNDIRECTED"
    BIDIRECTIONAL = "BIDIRECTIONAL"


class EvidenceProvenanceType(str, Enum):
    """Classification of relationship evidence provenance."""
    DIRECTLY_OBSERVED = "DIRECTLY_OBSERVED"
    PROTOCOL_DERIVED = "PROTOCOL_DERIVED"
    SOURCE_REPORTED = "SOURCE_REPORTED"
    CORRELATED = "CORRELATED"
    INFERRED = "INFERRED"
    HISTORICAL = "HISTORICAL"
    UNKNOWN = "UNKNOWN"


class TopologyRelationshipType(str, Enum):
    """Authoritative catalog of infrastructure relationship types."""
    # Domain & Hostname
    ROOT_TO_SUBDOMAIN = "ROOT_TO_SUBDOMAIN"
    SUBDOMAIN_TO_HOSTNAME = "SUBDOMAIN_TO_HOSTNAME"
    HOSTNAME_RESOLVES_TO_IPV4 = "HOSTNAME_RESOLVES_TO_IPV4"
    HOSTNAME_RESOLVES_TO_IPV6 = "HOSTNAME_RESOLVES_TO_IPV6"
    HOSTNAME_ALIASES_CNAME = "HOSTNAME_ALIASES_CNAME"
    DOMAIN_HAS_MX = "DOMAIN_HAS_MX"
    DOMAIN_HAS_NS = "DOMAIN_HAS_NS"
    DOMAIN_HAS_TXT = "DOMAIN_HAS_TXT"
    DOMAIN_USES_CERTIFICATE = "DOMAIN_USES_CERTIFICATE"

    # Network & Routing
    IP_IN_CIDR = "IP_IN_CIDR"
    IP_IN_ASN = "IP_IN_ASN"
    ASN_ANNOUNCES_PREFIX = "ASN_ANNOUNCES_PREFIX"
    IP_HOSTED_BY = "IP_HOSTED_BY"
    IP_HAS_RDNS = "IP_HAS_RDNS"
    PREFIX_CONTAINS_PREFIX = "PREFIX_CONTAINS_PREFIX"

    # Service & Endpoint
    HOST_RUNS_SERVICE = "HOST_RUNS_SERVICE"
    IP_EXPOSES_PORT = "IP_EXPOSES_PORT"
    PORT_IDENTIFIES_SERVICE = "PORT_IDENTIFIES_SERVICE"
    SERVICE_USES_PRODUCT = "SERVICE_USES_PRODUCT"
    SERVICE_HAS_VERSION = "SERVICE_HAS_VERSION"
    SERVICE_USES_TLS = "SERVICE_USES_TLS"
    SERVICE_PRESENTS_CERT = "SERVICE_PRESENTS_CERT"

    # Certificate & Identity
    CERT_COVERS_HOSTNAME = "CERT_COVERS_HOSTNAME"
    CERT_ISSUED_BY_CA = "CERT_ISSUED_BY_CA"
    CERT_IN_CHAIN = "CERT_IN_CHAIN"
    SHARED_CERT_FINGERPRINT = "SHARED_CERT_FINGERPRINT"

    # Cloud & Hosting
    IP_USES_CLOUD_PROVIDER = "IP_USES_CLOUD_PROVIDER"
    HOSTNAME_USES_CDN = "HOSTNAME_USES_CDN"
    CNAME_POINTS_TO_PROVIDER = "CNAME_POINTS_TO_PROVIDER"

    # Email Infrastructure
    DOMAIN_HAS_SPF = "DOMAIN_HAS_SPF"
    DOMAIN_HAS_DMARC = "DOMAIN_HAS_DMARC"
    DOMAIN_HAS_DKIM = "DOMAIN_HAS_DKIM"
    MX_RESOLVES_TO_IP = "MX_RESOLVES_TO_IP"

    # Infrastructure Dependencies
    DEPENDS_ON_DNS_PROVIDER = "DEPENDS_ON_DNS_PROVIDER"
    DEPENDS_ON_CDN = "DEPENDS_ON_CDN"
    DEPENDS_ON_MAIL_PROVIDER = "DEPENDS_ON_MAIL_PROVIDER"
    SHARED_INFRASTRUCTURE = "SHARED_INFRASTRUCTURE"


class TopologyNode(BaseModel):
    """Canonical graph node representing an infrastructure asset."""
    model_config = ConfigDict(extra="ignore")

    id: str                                # Deterministic canonical node identifier
    canonical_id: str                      # Stage 7 canonical entity ID
    entity_type: str                       # DOMAIN, IPV4, SERVICE, CERTIFICATE, ASN, etc.
    label: str                             # Human-readable display label
    scope: str = "IN_SCOPE"                # IN_SCOPE or OUT_OF_SCOPE
    confidence_level: str = "CONFIRMED"    # CONFIRMED, HIGH, MEDIUM, LOW, UNKNOWN
    confidence_score: float = 1.0
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = Field(default_factory=dict)


class TopologyEdge(BaseModel):
    """Evidence-backed directed or undirected relationship edge between assets."""
    model_config = ConfigDict(extra="ignore")

    id: str                                # Deterministic SHA-256 edge ID
    source_id: str                         # Source TopologyNode ID
    target_id: str                         # Target TopologyNode ID
    relationship_type: TopologyRelationshipType
    directionality: RelationshipDirection = RelationshipDirection.DIRECTED
    evidence_type: EvidenceProvenanceType = EvidenceProvenanceType.DIRECTLY_OBSERVED
    confidence: float = 1.00
    confidence_level: str = "CONFIRMED"
    source_tool: str = "reconx_extraction_engine"
    observation_timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def compute_edge_id(cls, source_id: str, target_id: str, rel_type: str) -> str:
        """Deterministic identity for edge deduplication."""
        seed = f"{source_id.lower()}->{target_id.lower()}:{rel_type}"
        return hashlib.sha256(seed.encode("utf-8")).hexdigest()[:32]


class InfrastructureDependency(BaseModel):
    """Evidence-backed external provider or architectural dependency."""
    model_config = ConfigDict(extra="ignore")

    source_asset: str                      # Asset that depends on the provider (e.g. example.com)
    provider_asset: str                    # Upstream dependency (e.g. Cloudflare, AWS Route53)
    dependency_type: str                   # DNS, CDN, HOSTING, MAIL, CERTIFICATE
    is_critical: bool = True               # Whether loss of this upstream provider breaks service
    evidence: str                          # Supporting observation reference
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TopologyViewType(str, Enum):
    """Specialized views of the infrastructure topology."""
    FULL = "FULL"
    DOMAIN = "DOMAIN"
    NETWORK = "NETWORK"
    SERVICE = "SERVICE"
    CERTIFICATE = "CERTIFICATE"
    CLOUD = "CLOUD"
    EMAIL = "EMAIL"


class TopologyView(BaseModel):
    """Structured graph representation of an infrastructure topology perspective."""
    model_config = ConfigDict(extra="ignore")

    target: str
    view_type: TopologyViewType = TopologyViewType.FULL
    nodes: List[TopologyNode] = Field(default_factory=list)
    edges: List[TopologyEdge] = Field(default_factory=list)
    nodes_count: int = 0
    edges_count: int = 0
    type_counts: Dict[str, int] = Field(default_factory=dict)
    relationship_counts: Dict[str, int] = Field(default_factory=dict)
    dependencies: List[InfrastructureDependency] = Field(default_factory=list)
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def recompute_summaries(self) -> None:
        """Recompute node and edge statistics."""
        self.nodes_count = len(self.nodes)
        self.edges_count = len(self.edges)
        self.type_counts = {}
        for n in self.nodes:
            t = n.entity_type
            self.type_counts[t] = self.type_counts.get(t, 0) + 1
        self.relationship_counts = {}
        for e in self.edges:
            r = e.relationship_type.value if hasattr(e.relationship_type, "value") else str(e.relationship_type)
            self.relationship_counts[r] = self.relationship_counts.get(r, 0) + 1


class TopologyGraphQuery(BaseModel):
    """Bounded graph query configuration for traversal and neighborhood queries."""
    model_config = ConfigDict(extra="ignore")

    seed_asset: Optional[str] = None
    view_type: TopologyViewType = TopologyViewType.FULL
    max_depth: int = Field(2, ge=1, le=5)
    max_nodes: int = Field(200, ge=10, le=2000)
    max_edges: int = Field(500, ge=20, le=5000)
    entity_types: Optional[List[str]] = None
    relationship_types: Optional[List[str]] = None
    min_confidence: float = Field(0.1, ge=0.0, le=1.0)
    direction: str = Field("both", pattern="^(in|out|both)$")
    include_historical: bool = False


class TopologyComparison(BaseModel):
    """Historical topology comparison tracking added and removed nodes/edges."""
    model_config = ConfigDict(extra="ignore")

    target: str
    baseline_timestamp: Optional[datetime] = None
    current_timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    added_nodes_count: int = 0
    removed_nodes_count: int = 0
    added_edges_count: int = 0
    removed_edges_count: int = 0
    added_nodes: List[TopologyNode] = Field(default_factory=list)
    removed_nodes: List[TopologyNode] = Field(default_factory=list)
    added_edges: List[TopologyEdge] = Field(default_factory=list)
    removed_edges: List[TopologyEdge] = Field(default_factory=list)
    summary: str = ""
