"""
ReconX Stage 10 — Advanced Subdomain Enumeration Data Models.
Defines schemas for multi-source subdomain discovery, source capability profiles,
raw collector findings, aggregated subdomain records, execution plans, and metrics.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class SubdomainSourceType(str, Enum):
    """Controlled categorization of subdomain discovery sources."""
    PASSIVE_TOOL = "PASSIVE_TOOL"
    CERTIFICATE_TRANSPARENCY = "CERTIFICATE_TRANSPARENCY"
    PASSIVE_DNS = "PASSIVE_DNS"
    SEARCH_ENGINE = "SEARCH_ENGINE"
    ACTIVE_WORDLIST = "ACTIVE_WORDLIST"
    HISTORICAL_LOCAL = "HISTORICAL_LOCAL"


class SubdomainSourceStatus(str, Enum):
    """Operational availability status of a discovery source."""
    AVAILABLE = "AVAILABLE"
    MISSING_BINARY = "MISSING_BINARY"
    MISSING_API_KEY = "MISSING_API_KEY"
    DISABLED = "DISABLED"
    ERROR = "ERROR"


class SubdomainSourceProfile(BaseModel):
    """Metadata specification and capabilities for an enumeration source."""
    model_config = ConfigDict(frozen=True)

    source_id: str
    name: str
    source_type: SubdomainSourceType
    reliability_weight: float = Field(0.85, ge=0.0, le=1.0)
    is_passive: bool = True
    requires_auth: bool = False
    rate_limit_rpm: int = 60
    status: SubdomainSourceStatus = SubdomainSourceStatus.AVAILABLE
    description: str = ""
    tool_id: Optional[str] = None


class RawSubdomainFinding(BaseModel):
    """Raw, collector-emitted observation before normalization and deduplication."""
    model_config = ConfigDict(extra="ignore")

    raw_domain: str
    source_id: str
    source_name: str
    source_type: SubdomainSourceType
    confidence_weight: float = 0.85
    discovered_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    raw_evidence: dict[str, Any] = Field(default_factory=dict)


class DiscoveredSubdomainRecord(BaseModel):
    """Canonical, aggregated, multi-source correlated subdomain record."""
    model_config = ConfigDict(extra="ignore")

    canonical_domain: str
    root_domain: str
    subdomain_label: str
    observed_forms: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    source_details: list[dict[str, Any]] = Field(default_factory=list)
    dns_validation_status: str = "UNVALIDATED"  # RESOLVABLE, NON_RESOLVABLE, TEMPORARY_ERROR, UNVALIDATED
    dns_records: dict[str, list[str]] = Field(default_factory=dict)
    resolved_ips: list[str] = Field(default_factory=list)
    resolved_cnames: list[str] = Field(default_factory=list)
    is_wildcard_associated: bool = False
    wildcard_detail: Optional[str] = None
    confidence_score: float = 0.5
    confidence_level: str = "MEDIUM"  # CONFIRMED, HIGH, MEDIUM, LOW, INFERRED
    confidence_rationale: list[str] = Field(default_factory=list)
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_new_discovery: bool = True
    historical_match: bool = False
    tags: list[str] = Field(default_factory=list)


class EnumerationPlan(BaseModel):
    """Configuration specification for a subdomain enumeration run."""
    model_config = ConfigDict(extra="ignore")

    target: str
    root_domain: str = ""
    project_id: str = "default"
    tenant_id: str = "default-tenant"
    enabled_sources: list[str] = Field(default_factory=list)
    run_passive: bool = True
    run_active: bool = False
    active_wordlist: Optional[str] = None
    active_limit: int = 50
    validate_dns: bool = True
    filter_wildcards: bool = True
    concurrency_limit: int = 20
    timeout_seconds: float = 120.0
    persist_results: bool = False


class EnumerationStatistics(BaseModel):
    """Exhaustive telemetry and operational metrics for an enumeration run."""
    model_config = ConfigDict(extra="ignore")

    target: str
    root_domain: str
    total_sources_selected: int = 0
    sources_successful: int = 0
    sources_failed: int = 0
    sources_unavailable: int = 0
    raw_records_collected: int = 0
    unique_subdomains_count: int = 0
    duplicate_records_count: int = 0
    invalid_domains_filtered: int = 0
    out_of_scope_filtered: int = 0
    wildcard_associated_count: int = 0
    dns_resolvable_count: int = 0
    dns_unresolved_count: int = 0
    newly_discovered_count: int = 0
    historical_matches_count: int = 0
    execution_duration_ms: float = 0.0
    source_breakdown: dict[str, int] = Field(default_factory=dict)
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SubdomainEnumerationResult(BaseModel):
    """Authoritative top-level execution result envelope."""
    model_config = ConfigDict(extra="ignore")

    target: str
    root_domain: str
    stats: EnumerationStatistics
    subdomains: list[DiscoveredSubdomainRecord] = Field(default_factory=list)
    wildcard_status: dict[str, Any] = Field(default_factory=dict)
    sources_executed: list[dict[str, Any]] = Field(default_factory=list)
