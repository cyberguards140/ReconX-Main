"""
ReconX Stage 11 — Candidate Prioritization & Scoring Engine.
Computes explainable likelihood scores and transparent rationales for generated
candidates based on observed token telemetry, rule weights, and pattern alignment.
"""

from __future__ import annotations

import logging
from typing import Sequence

from reconx.core.permutations.extractor import pattern_extractor
from reconx.core.permutations.models import (
    ExtractedToken,
    PermutationCandidate,
    RuleCategory,
    TokenCategory,
)
from reconx.core.permutations.rules import permutation_rule_registry

logger = logging.getLogger("reconx.core.permutations.scorer")


class CandidateScorer:
    """Prioritizes permutation candidates using statistical and structural signals."""

    def __init__(self) -> None:
        self.rules = permutation_rule_registry
        self.extractor = pattern_extractor

    def score_candidates(
        self,
        candidates: Sequence[PermutationCandidate],
        extracted_tokens: dict[TokenCategory, list[ExtractedToken]] | None = None,
    ) -> list[PermutationCandidate]:
        """
        Compute transparent prioritization scores and human-readable rationales for candidates.
        """
        scored: list[PermutationCandidate] = []

        # Build token frequency lookup
        token_freq: dict[str, int] = {}
        if extracted_tokens:
            for cat_tokens in extracted_tokens.values():
                for t in cat_tokens:
                    token_freq[t.token.lower()] = t.frequency

        for cand in candidates:
            rule = self.rules.get_rule(cand.rule_id)
            base_weight = rule.definition.weight if rule else 1.0

            # Starting baseline score
            score = 0.5 * base_weight
            rationale: list[str] = [f"Base rule weight: {base_weight:.2f} ({cand.rule_id})"]

            # 1. Environment swap bonus: proven operational naming pattern
            if cand.rule_category == RuleCategory.ENVIRONMENT_SWAP:
                score += 0.15
                rationale.append("High-probability environment tier swap pattern (+0.15)")

            # 2. Numeric mutation bonus: sequential infrastructure instances
            elif cand.rule_category == RuleCategory.NUMERIC_MUTATION:
                score += 0.10
                rationale.append("Sequential numbered infrastructure instance pattern (+0.10)")

            # 3. Token reuse frequency bonus: tokens observed in real target telemetry
            label_lower = cand.subdomain_label.lower()
            tokens_in_label = self.extractor._split_label(label_lower)
            observed_count = 0
            for tok in tokens_in_label:
                freq = token_freq.get(tok, 0)
                if freq > 1:
                    observed_count += 1
                    score += min(0.08, 0.02 * freq)
                    rationale.append(f"Observed pattern token '{tok}' occurs {freq}x in assets (+{min(0.08, 0.02 * freq):.2f})")

            # 4. Length/Complexity adjustment
            if len(label_lower) > 25:
                score -= 0.05
                rationale.append("Excessive label complexity / length penalty (-0.05)")

            # Clamp between 0.10 and 0.90 for unvalidated candidates
            final_score = round(max(0.10, min(0.90, score)), 2)

            cand.score = final_score
            cand.score_rationale = rationale
            scored.append(cand)

        # Sort descending by score
        scored.sort(key=lambda c: c.score, reverse=True)
        return scored


# Global singleton instance
candidate_scorer = CandidateScorer()
