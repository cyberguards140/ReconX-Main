"""
ReconX Stage 11 — Candidate Generator Engine.
Applies active permutation transformation rules to seed hostnames,
validates RFC 1035 domain label syntax, checks target scope restrictions,
and enforces strict candidate generation budgets.
"""

from __future__ import annotations

import logging
import re
from typing import Sequence

from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.permutations.extractor import pattern_extractor
from reconx.core.permutations.models import (
    ExtractedToken,
    PermutationBudget,
    PermutationCandidate,
    RuleCategory,
    TokenCategory,
)
from reconx.core.permutations.rules import (
    BasePermutationRule,
    permutation_rule_registry,
)
from reconx.core.scope import is_restricted_target_address

logger = logging.getLogger("reconx.core.permutations.generator")


class CandidateGenerator:
    """Generates bounded subdomain candidates using extracted patterns and transformation rules."""

    # RFC 1035/1123 label regex: alphanumeric, optional hyphens, no consecutive hyphens at ends
    LABEL_REGEX = re.compile(r"^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$")

    def __init__(self) -> None:
        self.extractor = pattern_extractor
        self.rules = permutation_rule_registry

    def generate_candidates(
        self,
        target: str,
        seeds: Sequence[str],
        budget: PermutationBudget | None = None,
        active_rule_ids: Sequence[str] | None = None,
        custom_tokens: dict[TokenCategory, list[str]] | None = None,
    ) -> list[PermutationCandidate]:
        """
        Generate candidate domain permutations from discovered seed hostnames.
        """
        b = budget or PermutationBudget()
        norm_target = domain_normalizer.normalize(target)
        root_domain = norm_target.root_domain or norm_target.normalized_domain or target.strip().lower()

        # Clean and filter seeds
        clean_seeds: list[str] = []
        for s in seeds:
            s_clean = s.strip().lower().rstrip(".")
            if s_clean and s_clean not in clean_seeds:
                # Basic scope sanity
                if not is_restricted_target_address(s_clean):
                    clean_seeds.append(s_clean)

        if not clean_seeds:
            # Fallback to root domain itself or base target as seed
            clean_seeds = [root_domain]

        # Extract semantic tokens from discovered seeds
        extracted = self.extractor.extract_from_seeds(clean_seeds, root_domain=root_domain)

        # Merge custom tokens if provided
        if custom_tokens:
            for cat, words in custom_tokens.items():
                if cat not in extracted:
                    extracted[cat] = []
                for w in words:
                    w_clean = w.strip().lower()
                    if w_clean and not any(t.token == w_clean for t in extracted[cat]):
                        extracted[cat].append(
                            ExtractedToken(
                                token=w_clean,
                                category=cat,
                                frequency=1,
                                source_hostnames=["custom_input"],
                            )
                        )

        # Select rules
        rules_to_run: list[BasePermutationRule] = []
        if active_rule_ids:
            clean_rule_ids = {rid.lower().strip() for rid in active_rule_ids}
            for r_def in self.rules.list_rules():
                if r_def.rule_id in clean_rule_ids:
                    r = self.rules.get_rule(r_def.rule_id)
                    if r and r.enabled:
                        rules_to_run.append(r)
        else:
            for r_def in self.rules.list_rules():
                if r_def.enabled:
                    r = self.rules.get_rule(r_def.rule_id)
                    if r:
                        rules_to_run.append(r)

        candidates: list[PermutationCandidate] = []
        seen_domains: set[str] = set()
        # Also avoid regenerating exact existing seeds
        for s in clean_seeds:
            seen_domains.add(s)
        seen_domains.add(root_domain)

        for seed in clean_seeds:
            if len(candidates) >= b.max_total_candidates:
                break

            norm_seed = domain_normalizer.normalize(seed)
            sub_label = norm_seed.subdomain

            # If seed has no subdomain (e.g. root domain), use default prefixes
            if not sub_label:
                sub_label = "app"

            seed_candidates_count = 0

            for rule in rules_to_run:
                if (
                    len(candidates) >= b.max_total_candidates
                    or seed_candidates_count >= b.max_candidates_per_seed
                ):
                    break

                mutated_labels = rule.generate(sub_label, extracted, b)
                for label in mutated_labels:
                    if (
                        len(candidates) >= b.max_total_candidates
                        or seed_candidates_count >= b.max_candidates_per_seed
                    ):
                        break

                    cand_domain = f"{label}.{root_domain}".lower().strip(".")

                    # Validation & Scope checks
                    if cand_domain in seen_domains:
                        continue
                    if not self._is_valid_rfc1035(label, cand_domain):
                        continue
                    if is_restricted_target_address(cand_domain):
                        continue

                    seen_domains.add(cand_domain)
                    seed_candidates_count += 1

                    candidate_obj = PermutationCandidate(
                        candidate_domain=cand_domain,
                        root_domain=root_domain,
                        subdomain_label=label,
                        source_hostname=seed,
                        rule_id=rule.rule_id,
                        rule_category=rule.definition.category,
                        score=0.5,
                        score_rationale=[f"Rule '{rule.definition.name}' applied to seed '{seed}'"],
                    )
                    candidates.append(candidate_obj)

        logger.info(
            f"Candidate generator produced {len(candidates)} permutations for target '{root_domain}' "
            f"across {len(clean_seeds)} seeds."
        )
        return candidates

    def _is_valid_rfc1035(self, label: str, full_domain: str) -> bool:
        """Validate RFC 1035 / RFC 1123 DNS hostname constraints."""
        if not label or not full_domain:
            return False
        if len(full_domain) > 253:
            return False

        # Check each dot-separated label
        for seg in label.split("."):
            if not seg or len(seg) > 63:
                return False
            if not self.LABEL_REGEX.match(seg):
                return False

        return True


# Global singleton instance
candidate_generator = CandidateGenerator()
