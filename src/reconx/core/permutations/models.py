"""
ReconX Stage 11 — Subdomain Permutation & Candidate Generation Data Models.
Defines schemas for token extraction, permutation transformation rules,
candidate budgets, prioritization scoring, DNS validation, and ingestion results.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class RuleCategory(str, Enum):
    """Authoritative categorization of permutation transformation rules."""
    PREFIX = "PREFIX"
    SUFFIX = "SUFFIX"
    ENVIRONMENT_SWAP = "ENVIRONMENT_SWAP"
    NUMERIC_MUTATION = "NUMERIC_MUTATION"
    REGION_MUTATION = "REGION_MUTATION"
    WORDLIST_COMBINATION = "WORDLIST_COMBINATION"
    CUSTOM = "CUSTOM"


class CandidateStatus(str, Enum):
    """Lifecycle and validation state of a generated subdomain candidate."""
    GENERATED = "GENERATED"
    PENDING_VALIDATION = "PENDING_VALIDATION"
    RESOLVABLE = "RESOLVABLE"
    NON_RESOLVABLE = "NON_RESOLVABLE"
    WILDCARD_ASSOCIATED = "WILDCARD_ASSOCIATED"
    RESTRICTED_SCOPE = "RESTRICTED_SCOPE"
    TEMPORARY_ERROR = "TEMPORARY_ERROR"


class TokenCategory(str, Enum):
    """Classification of extracted naming pattern tokens."""
    ENVIRONMENT = "ENVIRONMENT"
    SERVICE = "SERVICE"
    ROLE = "ROLE"
    REGION = "REGION"
    VERSION = "VERSION"
    NUMERIC = "NUMERIC"
    GENERIC = "GENERIC"


class ExtractedToken(BaseModel):
    """A semantic naming token discovered from in-scope asset telemetry."""
    model_config = ConfigDict(frozen=True)

    token: str
    category: TokenCategory
    frequency: int = 1
    source_hostnames: list[str] = Field(default_factory=list)


class PermutationCandidate(BaseModel):
    """A generated candidate domain with generation lineage, scoring, and DNS evidence."""
    model_config = ConfigDict(extra="ignore")

    candidate_domain: str
    root_domain: str
    subdomain_label: str
    source_hostname: Optional[str] = None
    rule_id: str
    rule_category: RuleCategory
    score: float = 0.5
    score_rationale: list[str] = Field(default_factory=list)
    validation_status: CandidateStatus = CandidateStatus.GENERATED
    dns_records: dict[str, list[str]] = Field(default_factory=dict)
    resolved_ips: list[str] = Field(default_factory=list)
    is_wildcard: bool = False
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PermutationBudget(BaseModel):
    """Enforceable candidate generation bounds and resource constraints."""
    model_config = ConfigDict(extra="ignore")

    max_total_candidates: int = Field(500, ge=1, le=5000)
    max_candidates_per_seed: int = Field(50, ge=1, le=500)
    max_numeric_range: int = Field(5, ge=1, le=20)
    max_combination_depth: int = Field(2, ge=1, le=4)
    max_wordlist_entries: int = Field(100, ge=1, le=1000)
    dns_timeout_seconds: float = Field(3.0, ge=0.5, le=15.0)
    dns_concurrency: int = Field(25, ge=1, le=100)


class PermutationRuleDefinition(BaseModel):
    """Specification of an active permutation rule in the registry."""
    model_config = ConfigDict(frozen=True)

    rule_id: str
    name: str
    category: RuleCategory
    description: str = ""
    enabled: bool = True
    weight: float = Field(1.0, ge=0.1, le=2.0)


class PermutationPreview(BaseModel):
    """Dry-run preview summarizing extracted patterns and candidate estimates before execution."""
    model_config = ConfigDict(extra="ignore")

    target: str
    root_domain: str
    seed_count: int
    tokens_extracted: dict[str, list[str]] = Field(default_factory=dict)
    estimated_candidate_count: int = 0
    sample_candidates: list[str] = Field(default_factory=list)
    active_rules: list[str] = Field(default_factory=list)
    budget: PermutationBudget


class PermutationExecutionResult(BaseModel):
    """Authoritative top-level execution result envelope for permutation runs."""
    model_config = ConfigDict(extra="ignore")

    target: str
    root_domain: str
    total_generated: int = 0
    total_deduplicated: int = 0
    total_validated: int = 0
    resolvable_count: int = 0
    unresolved_count: int = 0
    wildcard_count: int = 0
    out_of_scope_count: int = 0
    execution_duration_ms: float = 0.0
    confirmed_discoveries: list[PermutationCandidate] = Field(default_factory=list)
    unresolved_candidates: list[PermutationCandidate] = Field(default_factory=list)
    rule_breakdown: dict[str, int] = Field(default_factory=dict)
