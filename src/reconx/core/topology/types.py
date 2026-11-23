"""
ReconX Stage 22 — Authoritative Topology Relationship Type Catalog.
Defines relationship metadata, descriptions, directional inverses, evidence requirements,
and view memberships for all infrastructure relationship types.
"""

from __future__ import annotations

from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict

from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyRelationshipType,
    TopologyViewType,
)


class RelationshipMetadata(BaseModel):
    """Metadata describing a topology relationship type."""
    model_config = ConfigDict(extra="ignore")

    relationship_type: TopologyRelationshipType
    display_name: str
    description: str
    inverse_name: Optional[str] = None
    default_direction: RelationshipDirection = RelationshipDirection.DIRECTED
    default_provenance: EvidenceProvenanceType = EvidenceProvenanceType.DIRECTLY_OBSERVED
    source_entity_types: List[str]
    target_entity_types: List[str]
    views: List[TopologyViewType]
    is_dependency: bool = False
    notes: str = ""


# Authoritative catalog of relationships
RELATIONSHIP_METADATA_CATALOG: Dict[TopologyRelationshipType, RelationshipMetadata] = {
    # --- Domain & Hostname ---
    TopologyRelationshipType.ROOT_TO_SUBDOMAIN: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.ROOT_TO_SUBDOMAIN,
        display_name="Has Subdomain",
        description="Root apex domain has discovered child subdomain.",
        inverse_name="SUBDOMAIN_OF",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["DOMAIN"],
        target_entity_types=["DOMAIN", "SUBDOMAIN"],
        views=[TopologyViewType.FULL, TopologyViewType.DOMAIN],
    ),
    TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME,
        display_name="Has Hostname",
        description="Subdomain zone contains specific resolved or target hostname.",
        inverse_name="HOSTNAME_OF",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["DOMAIN", "SUBDOMAIN"],
        target_entity_types=["HOSTNAME"],
        views=[TopologyViewType.FULL, TopologyViewType.DOMAIN],
    ),
    TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV4: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV4,
        display_name="Resolves to IPv4",
        description="Hostname resolves to IPv4 address via DNS A record.",
        inverse_name="IPV4_RESOLVED_FROM",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["DOMAIN", "HOSTNAME"],
        target_entity_types=["IPV4"],
        views=[TopologyViewType.FULL, TopologyViewType.DOMAIN, TopologyViewType.NETWORK],
    ),
    TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV6: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV6,
        display_name="Resolves to IPv6",
        description="Hostname resolves to IPv6 address via DNS AAAA record.",
        inverse_name="IPV6_RESOLVED_FROM",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["DOMAIN", "HOSTNAME"],
        target_entity_types=["IPV6"],
        views=[TopologyViewType.FULL, TopologyViewType.DOMAIN, TopologyViewType.NETWORK],
    ),
    TopologyRelationshipType.HOSTNAME_ALIASES_CNAME: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.HOSTNAME_ALIASES_CNAME,
        display_name="Aliases (CNAME)",
        description="Hostname delegates or aliases to target hostname via DNS CNAME record.",
        inverse_name="CNAME_TARGET_OF",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["DOMAIN", "HOSTNAME"],
        target_entity_types=["HOSTNAME", "DOMAIN"],
        views=[TopologyViewType.FULL, TopologyViewType.DOMAIN, TopologyViewType.CLOUD],
    ),
    TopologyRelationshipType.DOMAIN_HAS_MX: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.DOMAIN_HAS_MX,
        display_name="Mail Exchanger (MX)",
        description="Domain designates mail exchange server via DNS MX record.",
        inverse_name="MX_FOR_DOMAIN",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["DOMAIN"],
        target_entity_types=["HOSTNAME", "MAIL_SERVER"],
        views=[TopologyViewType.FULL, TopologyViewType.DOMAIN, TopologyViewType.EMAIL],
        is_dependency=True,
    ),
    TopologyRelationshipType.DOMAIN_HAS_NS: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.DOMAIN_HAS_NS,
        display_name="Name Server (NS)",
        description="Domain delegates authoritative DNS resolution to nameserver via NS record.",
        inverse_name="NS_FOR_DOMAIN",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["DOMAIN"],
        target_entity_types=["HOSTNAME", "NAMESERVER"],
        views=[TopologyViewType.FULL, TopologyViewType.DOMAIN],
        is_dependency=True,
    ),
    TopologyRelationshipType.DOMAIN_HAS_TXT: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.DOMAIN_HAS_TXT,
        display_name="TXT Record Associated",
        description="Domain publishes technical policy or verification string via DNS TXT record.",
        inverse_name="TXT_OF_DOMAIN",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["DOMAIN"],
        target_entity_types=["TXT_RECORD", "POLICY"],
        views=[TopologyViewType.FULL, TopologyViewType.DOMAIN, TopologyViewType.EMAIL],
    ),
    TopologyRelationshipType.DOMAIN_USES_CERTIFICATE: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.DOMAIN_USES_CERTIFICATE,
        display_name="Uses Certificate",
        description="Domain or hostname presents or is covered by a specific TLS certificate.",
        inverse_name="CERTIFICATE_COVERS",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["DOMAIN", "HOSTNAME"],
        target_entity_types=["CERTIFICATE"],
        views=[TopologyViewType.FULL, TopologyViewType.DOMAIN, TopologyViewType.CERTIFICATE],
    ),

    # --- Network & Routing ---
    TopologyRelationshipType.IP_IN_CIDR: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.IP_IN_CIDR,
        display_name="Located In CIDR",
        description="IP address belongs to network CIDR prefix block.",
        inverse_name="CIDR_CONTAINS_IP",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.PROTOCOL_DERIVED,
        source_entity_types=["IPV4", "IPV6"],
        target_entity_types=["CIDR"],
        views=[TopologyViewType.FULL, TopologyViewType.NETWORK],
    ),
    TopologyRelationshipType.IP_IN_ASN: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.IP_IN_ASN,
        display_name="Routed In ASN",
        description="IP address or route prefix is announced by Autonomous System.",
        inverse_name="ASN_CONTAINS_IP",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.PROTOCOL_DERIVED,
        source_entity_types=["IPV4", "IPV6", "CIDR"],
        target_entity_types=["ASN"],
        views=[TopologyViewType.FULL, TopologyViewType.NETWORK],
        is_dependency=True,
    ),
    TopologyRelationshipType.ASN_ANNOUNCES_PREFIX: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.ASN_ANNOUNCES_PREFIX,
        display_name="Announces Prefix",
        description="Autonomous System advertises routing prefix to global BGP routing table.",
        inverse_name="PREFIX_ANNOUNCED_BY_ASN",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.PROTOCOL_DERIVED,
        source_entity_types=["ASN"],
        target_entity_types=["CIDR"],
        views=[TopologyViewType.FULL, TopologyViewType.NETWORK],
    ),
    TopologyRelationshipType.IP_HOSTED_BY: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.IP_HOSTED_BY,
        display_name="Hosted By Organization",
        description="IP block or host is registered to hosting entity or cloud provider.",
        inverse_name="HOSTS_IP",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.SOURCE_REPORTED,
        source_entity_types=["IPV4", "IPV6"],
        target_entity_types=["ORGANIZATION", "CLOUD_PROVIDER"],
        views=[TopologyViewType.FULL, TopologyViewType.NETWORK, TopologyViewType.CLOUD],
        is_dependency=True,
    ),
    TopologyRelationshipType.IP_HAS_RDNS: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.IP_HAS_RDNS,
        display_name="Reverse DNS (PTR)",
        description="IP address resolves via in-addr.arpa / ip6.arpa PTR pointer to hostname.",
        inverse_name="RDNS_POINTS_TO_IP",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["IPV4", "IPV6"],
        target_entity_types=["HOSTNAME"],
        views=[TopologyViewType.FULL, TopologyViewType.NETWORK],
    ),
    TopologyRelationshipType.PREFIX_CONTAINS_PREFIX: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.PREFIX_CONTAINS_PREFIX,
        display_name="Sub-Prefix Of",
        description="Smaller subnet prefix is contained within supernet allocation.",
        inverse_name="CONTAINS_SUB_PREFIX",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.PROTOCOL_DERIVED,
        source_entity_types=["CIDR"],
        target_entity_types=["CIDR"],
        views=[TopologyViewType.FULL, TopologyViewType.NETWORK],
    ),

    # --- Service & Endpoint ---
    TopologyRelationshipType.HOST_RUNS_SERVICE: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.HOST_RUNS_SERVICE,
        display_name="Runs Service",
        description="Host or IP endpoint runs an active network service.",
        inverse_name="SERVICE_RUN_ON_HOST",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["HOSTNAME", "IPV4", "IPV6"],
        target_entity_types=["SERVICE"],
        views=[TopologyViewType.FULL, TopologyViewType.SERVICE],
    ),
    TopologyRelationshipType.IP_EXPOSES_PORT: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.IP_EXPOSES_PORT,
        display_name="Exposes Port",
        description="IP endpoint responds to TCP/UDP SYN/probes on port number.",
        inverse_name="PORT_OPEN_ON_IP",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["IPV4", "IPV6"],
        target_entity_types=["PORT"],
        views=[TopologyViewType.FULL, TopologyViewType.SERVICE],
    ),
    TopologyRelationshipType.PORT_IDENTIFIES_SERVICE: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.PORT_IDENTIFIES_SERVICE,
        display_name="Identifies Service",
        description="Network port and protocol fingerprint identify specific service.",
        inverse_name="SERVICE_BOUND_TO_PORT",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["PORT"],
        target_entity_types=["SERVICE"],
        views=[TopologyViewType.FULL, TopologyViewType.SERVICE],
    ),
    TopologyRelationshipType.SERVICE_USES_PRODUCT: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.SERVICE_USES_PRODUCT,
        display_name="Product Implementation",
        description="Service banner or response fingerprint identifies software product/vendor.",
        inverse_name="PRODUCT_USED_BY_SERVICE",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.CORRELATED,
        source_entity_types=["SERVICE"],
        target_entity_types=["PRODUCT"],
        views=[TopologyViewType.FULL, TopologyViewType.SERVICE],
    ),
    TopologyRelationshipType.SERVICE_HAS_VERSION: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.SERVICE_HAS_VERSION,
        display_name="Product Version",
        description="Service banner reveals specific release version metadata.",
        inverse_name="VERSION_DISCLOSED_BY",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.CORRELATED,
        source_entity_types=["SERVICE"],
        target_entity_types=["VERSION"],
        views=[TopologyViewType.FULL, TopologyViewType.SERVICE],
    ),
    TopologyRelationshipType.SERVICE_USES_TLS: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.SERVICE_USES_TLS,
        display_name="Encrypted with TLS",
        description="Service negotiates TLS/SSL cryptographic session.",
        inverse_name="TLS_TERMINATED_FOR_SERVICE",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["SERVICE"],
        target_entity_types=["TLS_PROFILE", "CERTIFICATE"],
        views=[TopologyViewType.FULL, TopologyViewType.SERVICE, TopologyViewType.CERTIFICATE],
    ),
    TopologyRelationshipType.SERVICE_PRESENTS_CERT: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.SERVICE_PRESENTS_CERT,
        display_name="Presents Certificate",
        description="Service presents TLS leaf certificate during handshake.",
        inverse_name="CERTIFICATE_PRESENTED_BY",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["SERVICE"],
        target_entity_types=["CERTIFICATE"],
        views=[TopologyViewType.FULL, TopologyViewType.SERVICE, TopologyViewType.CERTIFICATE],
    ),

    # --- Certificate & Identity ---
    TopologyRelationshipType.CERT_COVERS_HOSTNAME: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.CERT_COVERS_HOSTNAME,
        display_name="Covers Hostname (SAN/CN)",
        description="Certificate Common Name or Subject Alternative Name covers hostname.",
        inverse_name="HOSTNAME_COVERED_BY_CERT",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["CERTIFICATE"],
        target_entity_types=["DOMAIN", "HOSTNAME"],
        views=[TopologyViewType.FULL, TopologyViewType.CERTIFICATE, TopologyViewType.DOMAIN],
    ),
    TopologyRelationshipType.CERT_ISSUED_BY_CA: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.CERT_ISSUED_BY_CA,
        display_name="Issued By CA",
        description="Certificate was signed and issued by Certificate Authority.",
        inverse_name="CA_ISSUED_CERT",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["CERTIFICATE"],
        target_entity_types=["CA_ISSUER", "ORGANIZATION"],
        views=[TopologyViewType.FULL, TopologyViewType.CERTIFICATE],
        is_dependency=True,
    ),
    TopologyRelationshipType.CERT_IN_CHAIN: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.CERT_IN_CHAIN,
        display_name="Chain Parent",
        description="Certificate chains up to intermediate or root trust anchor.",
        inverse_name="CHAIN_CHILD",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["CERTIFICATE"],
        target_entity_types=["CERTIFICATE"],
        views=[TopologyViewType.FULL, TopologyViewType.CERTIFICATE],
    ),
    TopologyRelationshipType.SHARED_CERT_FINGERPRINT: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.SHARED_CERT_FINGERPRINT,
        display_name="Shares Certificate",
        description="Two or more endpoints serve identical certificate SHA-256 fingerprint.",
        inverse_name="SHARED_CERT_FINGERPRINT",
        default_direction=RelationshipDirection.UNDIRECTED,
        default_provenance=EvidenceProvenanceType.CORRELATED,
        source_entity_types=["HOSTNAME", "SERVICE", "IPV4"],
        target_entity_types=["HOSTNAME", "SERVICE", "IPV4"],
        views=[TopologyViewType.FULL, TopologyViewType.CERTIFICATE],
    ),

    # --- Cloud & Hosting ---
    TopologyRelationshipType.IP_USES_CLOUD_PROVIDER: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.IP_USES_CLOUD_PROVIDER,
        display_name="Uses Cloud Provider",
        description="IP prefix matches known cloud provider IP ranges (AWS, GCP, Azure, etc.).",
        inverse_name="CLOUD_PROVIDER_HOSTS_IP",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.CORRELATED,
        source_entity_types=["IPV4", "IPV6"],
        target_entity_types=["CLOUD_PROVIDER"],
        views=[TopologyViewType.FULL, TopologyViewType.CLOUD, TopologyViewType.NETWORK],
        is_dependency=True,
    ),
    TopologyRelationshipType.HOSTNAME_USES_CDN: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.HOSTNAME_USES_CDN,
        display_name="Fronted By CDN",
        description="Hostname is routed or proxied through Content Delivery Network.",
        inverse_name="CDN_FRONTS_HOSTNAME",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.CORRELATED,
        source_entity_types=["DOMAIN", "HOSTNAME"],
        target_entity_types=["CDN_PROVIDER"],
        views=[TopologyViewType.FULL, TopologyViewType.CLOUD],
        is_dependency=True,
    ),
    TopologyRelationshipType.CNAME_POINTS_TO_PROVIDER: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.CNAME_POINTS_TO_PROVIDER,
        display_name="CNAME Points to Cloud/SaaS",
        description="DNS CNAME points directly into third-party cloud/SaaS provider zone.",
        inverse_name="PROVIDER_TARGET_OF_CNAME",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.CORRELATED,
        source_entity_types=["DOMAIN", "HOSTNAME"],
        target_entity_types=["CLOUD_PROVIDER", "SAAS_PROVIDER"],
        views=[TopologyViewType.FULL, TopologyViewType.CLOUD],
        is_dependency=True,
    ),

    # --- Email Infrastructure ---
    TopologyRelationshipType.DOMAIN_HAS_SPF: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.DOMAIN_HAS_SPF,
        display_name="SPF Policy Configured",
        description="Domain publishes SPF authorization policy record via DNS TXT.",
        inverse_name="SPF_FOR_DOMAIN",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["DOMAIN"],
        target_entity_types=["POLICY", "SPF_RECORD"],
        views=[TopologyViewType.FULL, TopologyViewType.EMAIL],
    ),
    TopologyRelationshipType.DOMAIN_HAS_DMARC: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.DOMAIN_HAS_DMARC,
        display_name="DMARC Policy Configured",
        description="Domain publishes DMARC alignment and reporting policy at _dmarc.",
        inverse_name="DMARC_FOR_DOMAIN",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["DOMAIN"],
        target_entity_types=["POLICY", "DMARC_RECORD"],
        views=[TopologyViewType.FULL, TopologyViewType.EMAIL],
    ),
    TopologyRelationshipType.DOMAIN_HAS_DKIM: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.DOMAIN_HAS_DKIM,
        display_name="DKIM Key Configured",
        description="Domain publishes DKIM cryptographic public key selector.",
        inverse_name="DKIM_FOR_DOMAIN",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["DOMAIN"],
        target_entity_types=["DKIM_RECORD"],
        views=[TopologyViewType.FULL, TopologyViewType.EMAIL],
    ),
    TopologyRelationshipType.MX_RESOLVES_TO_IP: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.MX_RESOLVES_TO_IP,
        display_name="MX Host Resolves to IP",
        description="Mail exchange hostname resolves to network IP address.",
        inverse_name="IP_RECEIVES_MAIL_FOR",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.DIRECTLY_OBSERVED,
        source_entity_types=["MAIL_SERVER", "HOSTNAME"],
        target_entity_types=["IPV4", "IPV6"],
        views=[TopologyViewType.FULL, TopologyViewType.EMAIL, TopologyViewType.NETWORK],
    ),

    # --- Dependencies & Shared Infra ---
    TopologyRelationshipType.DEPENDS_ON_DNS_PROVIDER: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.DEPENDS_ON_DNS_PROVIDER,
        display_name="Depends On DNS Provider",
        description="Infrastructure depends on external managed DNS hosting provider.",
        inverse_name="DNS_PROVIDER_FOR",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.INFERRED,
        source_entity_types=["DOMAIN"],
        target_entity_types=["DNS_PROVIDER"],
        views=[TopologyViewType.FULL, TopologyViewType.DOMAIN, TopologyViewType.CLOUD],
        is_dependency=True,
    ),
    TopologyRelationshipType.DEPENDS_ON_CDN: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.DEPENDS_ON_CDN,
        display_name="Depends On CDN Provider",
        description="Web ingress depends on external content distribution or edge security proxy.",
        inverse_name="CDN_PROVIDER_FOR",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.INFERRED,
        source_entity_types=["DOMAIN", "HOSTNAME"],
        target_entity_types=["CDN_PROVIDER"],
        views=[TopologyViewType.FULL, TopologyViewType.CLOUD],
        is_dependency=True,
    ),
    TopologyRelationshipType.DEPENDS_ON_MAIL_PROVIDER: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.DEPENDS_ON_MAIL_PROVIDER,
        display_name="Depends On Mail Provider",
        description="Email delivery depends on external email hosting provider (e.g. Google, M365).",
        inverse_name="MAIL_PROVIDER_FOR",
        default_direction=RelationshipDirection.DIRECTED,
        default_provenance=EvidenceProvenanceType.INFERRED,
        source_entity_types=["DOMAIN"],
        target_entity_types=["MAIL_PROVIDER"],
        views=[TopologyViewType.FULL, TopologyViewType.EMAIL, TopologyViewType.CLOUD],
        is_dependency=True,
    ),
    TopologyRelationshipType.SHARED_INFRASTRUCTURE: RelationshipMetadata(
        relationship_type=TopologyRelationshipType.SHARED_INFRASTRUCTURE,
        display_name="Shares Infrastructure",
        description="Distinct assets co-locate on shared IP, server, or cloud allocation.",
        inverse_name="SHARED_INFRASTRUCTURE",
        default_direction=RelationshipDirection.UNDIRECTED,
        default_provenance=EvidenceProvenanceType.CORRELATED,
        source_entity_types=["DOMAIN", "HOSTNAME", "SERVICE"],
        target_entity_types=["DOMAIN", "HOSTNAME", "SERVICE"],
        views=[TopologyViewType.FULL],
    ),
}


def get_relationship_metadata(rel_type: TopologyRelationshipType) -> Optional[RelationshipMetadata]:
    """Retrieve metadata for a specific relationship type."""
    return RELATIONSHIP_METADATA_CATALOG.get(rel_type)


def list_relationships_for_view(view_type: TopologyViewType) -> List[TopologyRelationshipType]:
    """Return all relationship types included in a specific topology view."""
    if view_type == TopologyViewType.FULL:
        return list(RELATIONSHIP_METADATA_CATALOG.keys())
    return [
        rel_type for rel_type, meta in RELATIONSHIP_METADATA_CATALOG.items()
        if view_type in meta.views
    ]


def list_dependency_relationships() -> List[TopologyRelationshipType]:
    """Return relationship types that represent external architectural dependencies."""
    return [
        rel_type for rel_type, meta in RELATIONSHIP_METADATA_CATALOG.items()
        if meta.is_dependency
    ]
