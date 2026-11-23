"""
ReconX Stage 11 — Subdomain Permutation Coordinator.
Orchestrates pattern extraction, candidate generation, prioritization scoring,
DNS validation, wildcard correlation, and segregated database ingestion.
"""

from __future__ import annotations

import logging
import time
from typing import Sequence

from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.permutations.extractor import pattern_extractor
from reconx.core.permutations.generator import candidate_generator
from reconx.core.permutations.ingestion import candidate_ingestion_service
from reconx.core.permutations.models import (
    CandidateStatus,
    PermutationBudget,
    PermutationCandidate,
    PermutationExecutionResult,
    PermutationPreview,
    TokenCategory,
)
from reconx.core.permutations.rules import permutation_rule_registry
from reconx.core.permutations.scorer import candidate_scorer
from reconx.core.permutations.validator import candidate_dns_validator

logger = logging.getLogger("reconx.core.permutations.coordinator")


class PermutationCoordinator:
    """High-level coordinator orchestrating the end-to-end permutation lifecycle."""

    def __init__(self) -> None:
        self.extractor = pattern_extractor
        self.generator = candidate_generator
        self.scorer = candidate_scorer
        self.validator = candidate_dns_validator
        self.ingestion = candidate_ingestion_service
        self.rules = permutation_rule_registry

    async def preview(
        self,
        target: str,
        seeds: Sequence[str] | None = None,
        budget: PermutationBudget | None = None,
        active_rules: Sequence[str] | None = None,
        custom_tokens: dict[TokenCategory, list[str]] | None = None,
    ) -> PermutationPreview:
        """
        Produce a non-destructive dry-run preview of candidate generation,
        token extraction, and candidate volume estimates without DNS validation.
        """
        b = budget or PermutationBudget()
        norm = domain_normalizer.normalize(target)
        root_domain = norm.root_domain or norm.normalized_domain or target.strip().lower()

        seed_list = list(seeds or [])
        if not seed_list:
            seed_list = [norm.normalized_domain or root_domain]

        # Extract tokens
        tokens_map = self.extractor.extract_from_seeds(seed_list, root_domain=root_domain)
        token_summary = {
            cat.value: [t.token for t in tok_list]
            for cat, tok_list in tokens_map.items()
            if tok_list
        }

        # Generate candidates without DNS validation
        candidates = self.generator.generate_candidates(
            target=root_domain,
            seeds=seed_list,
            budget=b,
            active_rule_ids=active_rules,
            custom_tokens=custom_tokens,
        )

        scored = self.scorer.score_candidates(candidates, tokens_map)

        # Active rules
        enabled_rule_ids = [r.rule_id for r in self.rules.list_rules() if r.enabled]
        if active_rules:
            enabled_rule_ids = [r for r in enabled_rule_ids if r in set(active_rules)]

        return PermutationPreview(
            target=target,
            root_domain=root_domain,
            seed_count=len(seed_list),
            tokens_extracted=token_summary,
            estimated_candidate_count=len(scored),
            sample_candidates=[c.candidate_domain for c in scored[:15]],
            active_rules=enabled_rule_ids,
            budget=b,
        )

    async def generate_and_validate(
        self,
        target: str,
        seeds: Sequence[str] | None = None,
        budget: PermutationBudget | None = None,
        active_rules: Sequence[str] | None = None,
        custom_tokens: dict[TokenCategory, list[str]] | None = None,
        validate_dns: bool = True,
        filter_wildcards: bool = True,
        persist: bool = True,
        project_id: str = "default-project",
        nameservers: list[str] | None = None,
    ) -> PermutationExecutionResult:
        """
        Execute full permutation pipeline: pattern extraction, candidate generation,
        prioritization scoring, DNS validation, wildcard correlation, and segregated ingestion.
        """
        start_time = time.perf_counter()
        b = budget or PermutationBudget()
        norm = domain_normalizer.normalize(target)
        root_domain = norm.root_domain or norm.normalized_domain or target.strip().lower()

        seed_list = list(seeds or [])
        if not seed_list:
            seed_list = [norm.normalized_domain or root_domain]

        # 1. Pattern extraction
        tokens_map = self.extractor.extract_from_seeds(seed_list, root_domain=root_domain)

        # 2. Candidate generation
        generated = self.generator.generate_candidates(
            target=root_domain,
            seeds=seed_list,
            budget=b,
            active_rule_ids=active_rules,
            custom_tokens=custom_tokens,
        )

        # 3. Prioritization scoring
        scored = self.scorer.score_candidates(generated, tokens_map)

        # 4. Optional DNS validation & wildcard correlation
        if validate_dns:
            validated = await self.validator.validate_candidates(
                candidates=scored,
                budget=b,
                nameservers=nameservers,
                filter_wildcards=filter_wildcards,
            )
        else:
            validated = scored

        # 5. Segregation of results
        confirmed: list[PermutationCandidate] = []
        unresolved: list[PermutationCandidate] = []
        wildcard_count = 0
        resolvable_count = 0
        unresolved_count = 0
        restricted_count = 0

        rule_breakdown: dict[str, int] = {}
        for c in validated:
            rule_breakdown[c.rule_id] = rule_breakdown.get(c.rule_id, 0) + 1

            if c.is_wildcard:
                wildcard_count += 1
                unresolved.append(c)
            elif c.validation_status == CandidateStatus.RESOLVABLE:
                resolvable_count += 1
                confirmed.append(c)
            elif c.validation_status == CandidateStatus.RESTRICTED_SCOPE:
                restricted_count += 1
            else:
                unresolved_count += 1
                unresolved.append(c)

        # 6. Database Ingestion
        if persist:
            await self.ingestion.ingest_candidates(
                candidates=validated,
                project_id=project_id,
                persist_unvalidated=True,
            )

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0

        return PermutationExecutionResult(
            target=target,
            root_domain=root_domain,
            total_generated=len(generated),
            total_deduplicated=len(generated),
            total_validated=len(validated) if validate_dns else 0,
            resolvable_count=resolvable_count,
            unresolved_count=unresolved_count,
            wildcard_count=wildcard_count,
            out_of_scope_count=restricted_count,
            execution_duration_ms=round(elapsed_ms, 2),
            confirmed_discoveries=confirmed,
            unresolved_candidates=unresolved,
            rule_breakdown=rule_breakdown,
        )


# Global singleton instance
permutation_coordinator = PermutationCoordinator()
