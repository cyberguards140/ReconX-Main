"""
ReconX Stage 15 — Cloud Asset, Hosting Provider & Infrastructure Discovery Models.
Authoritative schemas for cloud providers, hosting services, CDN edge platforms,
official published IP range datasets, DNS/CNAME pattern intelligence, multi-role
infrastructure classifications, and explainable attribution.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from reconx.core.network.models import IPVersion


class CloudProviderCategory(str, Enum):
    """Primary industry taxonomy for infrastructure operators."""
    CLOUD_INFRASTRUCTURE = "CLOUD_INFRASTRUCTURE" # AWS, Azure, GCP, OCI, Alibaba
    HOSTING_PLATFORM = "HOSTING_PLATFORM"         # DigitalOcean, Hetzner, OVH, Vultr, Linode
    CDN_EDGE = "CDN_EDGE"                         # Cloudflare, Fastly, Akamai, CloudFront
    APPLICATION_PLATFORM = "APPLICATION_PLATFORM" # Vercel, Netlify, Heroku, Render
    DNS_PROVIDER = "DNS_PROVIDER"                 # Route53, Cloudflare DNS, NS1
    MANAGED_SERVICE = "MANAGED_SERVICE"           # Specialized SaaS / DB / Storage
    UNKNOWN = "UNKNOWN"


class CloudServiceCategory(str, Enum):
    """Categorization of specific cloud services identified through technical evidence."""
    OBJECT_STORAGE = "OBJECT_STORAGE"             # S3, Azure Blob, GCS, R2
    STATIC_WEB = "STATIC_WEB"                     # S3 Static Website, GitHub Pages, Vercel
    CDN_EDGE_DELIVERY = "CDN_EDGE_DELIVERY"       # Cloudflare, CloudFront, Fastly
    LOAD_BALANCER = "LOAD_BALANCER"               # AWS ALB/ELB, Azure App Gateway, GCP LB
    APPLICATION_PLATFORM = "APPLICATION_PLATFORM" # Heroku Dynos, Vercel, Netlify
    SERVERLESS = "SERVERLESS"                     # AWS Lambda, Cloudflare Workers
    MANAGED_DATABASE = "MANAGED_DATABASE"         # AWS RDS, Supabase, PlanetScale
    KUBERNETES_CONTAINER = "KUBERNETES_CONTAINER" # EKS, GKE, AKS, ECS
    VIRTUAL_MACHINE = "VIRTUAL_MACHINE"           # EC2, Compute Engine, Azure VM, Droplet
    CLOUD_INFRASTRUCTURE = "CLOUD_INFRASTRUCTURE" # General Cloud Compute / Infrastructure
    MANAGED_DNS = "MANAGED_DNS"                   # Route53, Azure DNS, Cloudflare DNS
    API_GATEWAY = "API_GATEWAY"                   # AWS API Gateway, Kong, Apigee
    UNKNOWN = "UNKNOWN"


class InfrastructureRole(str, Enum):
    """Distinct architectural roles separating network operator from legal application owner."""
    NETWORK_OPERATOR = "NETWORK_OPERATOR"             # AS / IP carrier operator
    IP_ALLOCATION_HOLDER = "IP_ALLOCATION_HOLDER"     # RIR allocation registrant
    ROUTING_ORIGIN = "ROUTING_ORIGIN"                 # Origin BGP autonomous system
    HOSTING_INFRASTRUCTURE = "HOSTING_INFRASTRUCTURE" # Compute / VPS / Bare-metal host
    CDN_REVERSE_PROXY = "CDN_REVERSE_PROXY"           # Edge caching / proxy termination
    DNS_HOST = "DNS_HOST"                             # Authoritative name server host
    DOMAIN_REGISTRAR = "DOMAIN_REGISTRAR"             # ICANN domain registrar
    APPLICATION_OWNER_TENANT = "APPLICATION_OWNER_TENANT" # Customer / Tenant operating app


class ConfidenceBand(str, Enum):
    """Explainable confidence tiers based on evidence quality and corroboration."""
    CONFIRMED_DATASET_MATCH = "CONFIRMED_DATASET_MATCH" # Official provider-published CIDR match
    STRONGLY_SUPPORTED = "STRONGLY_SUPPORTED"           # Multi-source corroboration (DNS + ASN + HTTP)
    PROBABLE_ASSOCIATION = "PROBABLE_ASSOCIATION"       # High-fidelity single source (CNAME or ASN)
    POSSIBLE_ASSOCIATION = "POSSIBLE_ASSOCIATION"       # Weak signal or generic pattern
    AMBIGUOUS = "AMBIGUOUS"                             # Conflicting evidence from independent sources
    UNKNOWN = "UNKNOWN"                                 # Insufficient technical evidence
    CONFLICTING = "CONFLICTING"                         # Divergent provider evidence requiring manual audit


class CloudEvidenceType(str, Enum):
    """Categorization of technical signals used for cloud attribution."""
    OFFICIAL_IP_RANGE = "OFFICIAL_IP_RANGE"             # Match against official published CIDR dataset
    ASN_ATTRIBUTION = "ASN_ATTRIBUTION"                 # ASN registry match
    CNAME_PATTERN = "CNAME_PATTERN"                     # Canonical name DNS chain match
    NS_PATTERN = "NS_PATTERN"                           # Nameserver delegation match
    MX_PATTERN = "MX_PATTERN"                           # Mail exchange provider pattern
    TLS_CERTIFICATE = "TLS_CERTIFICATE"                 # Subject Alternative Name or Issuer match
    HTTP_HEADER = "HTTP_HEADER"                         # Server, Via, x-amz-*, cf-ray, etc.
    RDAP_REGISTRATION = "RDAP_REGISTRATION"             # RIR allocation handle/name
    HOSTNAME_CONVENTION = "HOSTNAME_CONVENTION"         # Hostname naming convention pattern


class CloudEvidenceItem(BaseModel):
    """Granular technical evidence supporting or refuting provider attribution."""
    model_config = ConfigDict(extra="ignore")

    evidence_type: CloudEvidenceType
    indicator: str                                      # e.g. "1.1.1.1 in 1.1.1.0/24", "CNAME to d1111.cloudfront.net"
    provider_id: str                                    # e.g. "aws", "cloudflare"
    weight: float = 1.0                                 # Relative contribution (0.1 to 1.0)
    service_hint: Optional[CloudServiceCategory] = None # e.g. CDN_EDGE_DELIVERY, OBJECT_STORAGE
    details: Optional[str] = None
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CloudProviderDefinition(BaseModel):
    """Comprehensive reference record for a recognized cloud or hosting provider."""
    model_config = ConfigDict(extra="ignore")

    provider_id: str                                    # Canonical key (lowercase, alphanumeric)
    name: str                                           # Official brand title
    aliases: list[str] = Field(default_factory=list)
    category: CloudProviderCategory
    website: str
    doc_url: Optional[str] = None
    asn_list: list[int] = Field(default_factory=list)
    published_ranges_url: Optional[str] = None
    service_categories: list[CloudServiceCategory] = Field(default_factory=list)
    is_active: bool = True
    attribution_notes: Optional[str] = None


class CloudIPRange(BaseModel):
    """Normalized network prefix from an official cloud provider range publication."""
    model_config = ConfigDict(extra="ignore")

    cidr: str
    provider_id: str
    version: IPVersion
    service: Optional[str] = None                       # e.g. "CLOUDFRONT", "EC2", "S3", "AzureCloud"
    region: Optional[str] = None                        # e.g. "us-east-1", "westeurope"
    network_border_group: Optional[str] = None


class CloudDatasetMetadata(BaseModel):
    """Provenance and integrity metadata for an imported official cloud IP dataset."""
    model_config = ConfigDict(extra="ignore")

    dataset_id: str
    provider_id: str
    source_url: str
    publication_date: Optional[str] = None
    checksum_sha256: str
    file_size_bytes: int
    record_count: int
    ipv4_count: int
    ipv6_count: int
    parsed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    version: str = "1.0.0"
    is_valid: bool = True
    validation_notes: Optional[str] = None


class HostnamePatternRule(BaseModel):
    """Compiled rule for identifying cloud providers from hostnames and CNAMEs."""
    model_config = ConfigDict(extra="ignore")

    rule_id: str
    provider_id: str
    pattern_type: str                                   # "suffix", "regex", "exact"
    pattern: str                                        # e.g. ".cloudfront.net", ".s3.amazonaws.com"
    service_category: CloudServiceCategory
    confidence_weight: float = 0.9                      # 0.0 to 1.0
    description: str
    known_limitations: Optional[str] = None


class CloudAssetClassification(BaseModel):
    """Authoritative multi-role cloud classification for an investigated asset."""
    model_config = ConfigDict(extra="ignore")

    target: str                                         # Domain name or IP address
    target_type: str = "domain"                         # "domain", "ip", "hostname"
    primary_provider: Optional[str] = None              # Main identified provider (e.g. "aws", "cloudflare")
    provider_name: str = "Unknown"
    provider_category: CloudProviderCategory = CloudProviderCategory.UNKNOWN
    detected_providers: list[str] = Field(default_factory=list) # All providers with technical presence
    service_categories: list[CloudServiceCategory] = Field(default_factory=list)
    infrastructure_roles: list[InfrastructureRole] = Field(default_factory=list)
    confidence_band: ConfidenceBand = ConfidenceBand.UNKNOWN
    confidence_score: float = 0.0
    confidence_explanation: str = ""
    attribution_disclaimer: str = (
        "Identifying cloud or CDN infrastructure establishes technical hosting only. "
        "It does NOT establish legal ownership or operation of the customer application."
    )
    supporting_evidence: list[CloudEvidenceItem] = Field(default_factory=list)
    conflicting_evidence: list[CloudEvidenceItem] = Field(default_factory=list)
    associated_ips: list[str] = Field(default_factory=list)
    associated_cnames: list[str] = Field(default_factory=list)
    classified_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duration_ms: float = 0.0


class CloudDriftRecord(BaseModel):
    """Temporal change in hosting infrastructure, CDN fronting, or cloud services."""
    model_config = ConfigDict(extra="ignore")

    target: str
    change_type: str                                    # "PROVIDER_MIGRATED", "CDN_ADDED", "CDN_REMOVED", "SERVICE_CHANGED"
    previous_provider: Optional[str] = None
    current_provider: Optional[str] = None
    previous_category: Optional[CloudProviderCategory] = None
    current_category: Optional[CloudProviderCategory] = None
    detected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CloudQueryConfig(BaseModel):
    """Operator configuration options for cloud reconnaissance operations."""
    model_config = ConfigDict(extra="ignore")

    enable_datasets: bool = True                        # Check official cloud IP range datasets
    enable_patterns: bool = True                        # Check DNS CNAME / hostname pattern rules
    enable_asn_corroboration: bool = True               # Corroborate via origin ASN
    enable_http_headers: bool = True                    # Parse HTTP headers for signature hints
    min_confidence: float = Field(0.3, ge=0.0, le=1.0)
    timeout: float = Field(5.0, ge=0.5, le=30.0)
    project_id: Optional[str] = None
    scan_id: Optional[str] = None
