"""
ReconX Stage 11 — Subdomain Permutation, Alteration & Intelligent Candidate Generation Package.
"""

from reconx.core.permutations.coordinator import (
    PermutationCoordinator,
    permutation_coordinator,
)
from reconx.core.permutations.extractor import (
    NamingPatternExtractor,
    pattern_extractor,
)
from reconx.core.permutations.generator import (
    CandidateGenerator,
    candidate_generator,
)
from reconx.core.permutations.ingestion import (
    CandidateIngestionService,
    candidate_ingestion_service,
)
from reconx.core.permutations.models import (
    CandidateStatus,
    ExtractedToken,
    PermutationBudget,
    PermutationCandidate,
    PermutationExecutionResult,
    PermutationPreview,
    PermutationRuleDefinition,
    RuleCategory,
    TokenCategory,
)
from reconx.core.permutations.rules import (
    BasePermutationRule,
    EnvironmentSwapRule,
    NumericMutationRule,
    PermutationRuleRegistry,
    PrefixMutationRule,
    RegionMutationRule,
    SuffixMutationRule,
    permutation_rule_registry,
)
from reconx.core.permutations.tokens import (
    TokenRegistry,
    token_registry,
)
from reconx.core.permutations.validator import (
    CandidateDNSValidator,
    candidate_dns_validator,
)

__all__ = [
    "RuleCategory",
    "CandidateStatus",
    "TokenCategory",
    "ExtractedToken",
    "PermutationCandidate",
    "PermutationBudget",
    "PermutationRuleDefinition",
    "PermutationPreview",
    "PermutationExecutionResult",
    "TokenRegistry",
    "token_registry",
    "NamingPatternExtractor",
    "pattern_extractor",
    "BasePermutationRule",
    "PrefixMutationRule",
    "SuffixMutationRule",
    "EnvironmentSwapRule",
    "NumericMutationRule",
    "RegionMutationRule",
    "PermutationRuleRegistry",
    "permutation_rule_registry",
    "CandidateGenerator",
    "candidate_generator",
    "CandidateDNSValidator",
    "candidate_dns_validator",
    "CandidateIngestionService",
    "candidate_ingestion_service",
    "PermutationCoordinator",
    "permutation_coordinator",
]
