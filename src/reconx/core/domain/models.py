"""
ReconX Stage 9 — Advanced Domain Discovery & Domain Intelligence Data Models.
Standardized schemas for domain normalization, validation, wildcard DNS detection,
classification, registration intelligence, source aggregation, and relationship mapping.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class DomainCategory(str, Enum):
    """Authoritative semantic classification categories for domain assets."""
    ROOT_DOMAIN = "root_domain"
    SUBDOMAIN = "subdomain"
    MAIL_INFRASTRUCTURE = "mail_infrastructure"
    NAMESERVER_INFRASTRUCTURE = "nameserver_infrastructure"
    CDN = "cdn"
    CLOUD_HOSTED = "cloud_hosted"
    DEV_ENV = "dev_env"
    STAGING_ENV = "staging_env"
    PRODUCTION = "production"
    AUTH_PORTAL = "auth_portal"
    API_ENDPOINT = "api_endpoint"
    STATIC_ASSET = "static_asset"
    ADMIN_PORTAL = "admin_portal"
    UNKNOWN = "unknown"


class ValidationStatus(str, Enum):
    """Syntactic, operational, and DNS validation states."""
    VALID = "VALID"
    INVALID_SYNTAX = "INVALID_SYNTAX"
    RESTRICTED_SCOPE = "RESTRICTED_SCOPE"
    RESOLVABLE = "RESOLVABLE"
    NON_RESOLVABLE = "NON_RESOLVABLE"
    TEMPORARY_DNS_ERROR = "TEMPORARY_DNS_ERROR"


class WildcardStatus(str, Enum):
    """Wildcard DNS resolution behavior classifications."""
    NO_WILDCARD = "NO_WILDCARD"
    CONFIRMED_WILDCARD = "CONFIRMED_WILDCARD"
    INDETERMINATE = "INDETERMINATE"


class SourceConfidence(str, Enum):
    """Confidence scoring for source reliability."""
    CONFIRMED = "CONFIRMED"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class DomainInfo(BaseModel):
    """Normalized, PSL-aware decomposition and canonical metadata of a domain."""
    model_config = ConfigDict(frozen=True)

    raw_input: str
    normalized_domain: str
    punycode: str
    unicode: str
    root_domain: str
    subdomain: str
    domain: str
    suffix: str
    is_root: bool = False
    is_valid_syntax: bool = True
    labels: list[str] = Field(default_factory=list)
    labels_count: int = 0
    total_length: int = 0


class DomainValidationResult(BaseModel):
    """Result of syntactic, scope, and DNS resolution validation."""
    model_config = ConfigDict(extra="ignore")

    domain: str
    is_valid: bool
    status: ValidationStatus
    resolvable: bool = False
    in_scope: bool = True
    error_detail: Optional[str] = None
    records: dict[str, list[str]] = Field(default_factory=dict)
    ips: list[str] = Field(default_factory=list)
    dns_response_time_ms: float = 0.0
    validated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WildcardDetectionResult(BaseModel):
    """Multi-probe wildcard DNS detection findings and evidence."""
    model_config = ConfigDict(extra="ignore")

    domain: str
    has_wildcard: bool = False
    status: WildcardStatus = WildcardStatus.NO_WILDCARD
    confidence: float = 1.0
    probe_count: int = 0
    resolved_ips: list[str] = Field(default_factory=list)
    resolved_cnames: list[str] = Field(default_factory=list)
    probes_tested: list[dict[str, Any]] = Field(default_factory=list)
    detected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DomainClassificationResult(BaseModel):
    """Multi-tag, evidence-based architectural classification."""
    model_config = ConfigDict(extra="ignore")

    domain: str
    primary_category: DomainCategory = DomainCategory.UNKNOWN
    all_categories: list[DomainCategory] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    confidence_score: float = 0.5
    is_internal_dev_staging: bool = False
    is_infrastructure: bool = False


class RegistrationInfo(BaseModel):
    """Authoritative registration metadata gathered via RDAP or WHOIS."""
    model_config = ConfigDict(extra="ignore")

    domain: str
    protocol: str = "RDAP"  # "RDAP" or "WHOIS"
    registrar: Optional[str] = None
    creation_date: Optional[str] = None
    expiration_date: Optional[str] = None
    updated_date: Optional[str] = None
    status: list[str] = Field(default_factory=list)
    nameservers: list[str] = Field(default_factory=list)
    registrant_organization: Optional[str] = None
    registrant_country: Optional[str] = None
    dnssec: Optional[bool] = None
    raw_data: Optional[str] = None
    is_redacted: bool = False
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SourceRecord(BaseModel):
    """Individual source finding record preserving provenance and discovery metadata."""
    model_config = ConfigDict(extra="ignore")

    source_name: str
    source_type: str  # "PASSIVE_CT", "PASSIVE_DNS", "ACTIVE_PROBE", "HISTORICAL_DB", "OTX", etc.
    discovered_asset: str
    confidence: float = 1.0
    metadata: dict[str, Any] = Field(default_factory=dict)
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DomainRelationshipRecord(BaseModel):
    """Semantic graph edge linking domain to infrastructure or hierarchy."""
    model_config = ConfigDict(extra="ignore")

    source_domain: str
    target: str
    relationship_type: str  # "PARENT_DOMAIN_OF", "SUBDOMAIN_OF", "RESOLVES_TO", "USES_NAMESERVER", "USES_MX", "CNAME_TO"
    target_type: str  # "DOMAIN", "IP", "NAMESERVER", "MAIL_SERVER"
    confidence: float = 1.0
    evidence: Optional[str] = None


class DomainIntelligenceSnapshot(BaseModel):
    """Comprehensive aggregated intelligence snapshot for a domain entity."""
    model_config = ConfigDict(extra="ignore")

    domain: str
    normalized_info: DomainInfo
    validation: DomainValidationResult
    wildcard: WildcardDetectionResult
    classification: DomainClassificationResult
    registration: Optional[RegistrationInfo] = None
    dns_records: dict[str, list[str]] = Field(default_factory=dict)
    subdomains_discovered: list[str] = Field(default_factory=list)
    relationships: list[DomainRelationshipRecord] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    sources_detail: list[SourceRecord] = Field(default_factory=list)
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    observation_count: int = 1
