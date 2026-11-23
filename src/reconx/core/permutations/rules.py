"""
ReconX Stage 11 — Permutation Transformation Rules Engine.
Implements prefix/suffix mutations, environment swapping, numeric iterations,
and region alterations with strict generation ceilings and explainability.
"""

from __future__ import annotations

import logging
import re
from typing import Callable, Sequence

from reconx.core.permutations.models import (
    ExtractedToken,
    PermutationBudget,
    PermutationRuleDefinition,
    RuleCategory,
    TokenCategory,
)
from reconx.core.permutations.tokens import token_registry

logger = logging.getLogger("reconx.core.permutations.rules")


class BasePermutationRule:
    """Base class for all candidate transformation rules."""

    def __init__(self, definition: PermutationRuleDefinition) -> None:
        self.definition = definition

    @property
    def rule_id(self) -> str:
        return self.definition.rule_id

    @property
    def enabled(self) -> bool:
        return self.definition.enabled

    @enabled.setter
    def enabled(self, val: bool) -> None:
        object.__setattr__(self.definition, "enabled", bool(val))

    def generate(
        self,
        seed_label: str,
        extracted_tokens: dict[TokenCategory, list[ExtractedToken]],
        budget: PermutationBudget,
    ) -> list[str]:
        """Generate candidate subdomain prefixes/labels from seed label."""
        raise NotImplementedError


class PrefixMutationRule(BasePermutationRule):
    """Prepends environment, service, or role tokens with common separators."""

    def __init__(self) -> None:
        super().__init__(
            PermutationRuleDefinition(
                rule_id="prefix_mutation",
                name="Prefix Mutation",
                category=RuleCategory.PREFIX,
                description="Prepends environment and service tokens (e.g. dev-api, internal-app)",
                enabled=True,
                weight=1.0,
            )
        )

    def generate(
        self,
        seed_label: str,
        extracted_tokens: dict[TokenCategory, list[ExtractedToken]],
        budget: PermutationBudget,
    ) -> list[str]:
        if not self.enabled or not seed_label:
            return []

        candidates: list[str] = []
        separators = ["-", ""]

        # Prioritize tokens extracted from discovered assets, then fallback to registry
        prefix_words: list[str] = []
        for cat in (TokenCategory.ENVIRONMENT, TokenCategory.SERVICE):
            for t in extracted_tokens.get(cat, [])[:8]:
                if t.token not in prefix_words and t.token != seed_label:
                    prefix_words.append(t.token)

        # Builtin top defaults
        for def_word in ["dev", "stage", "prod", "api", "internal", "test", "admin"]:
            if def_word not in prefix_words and def_word != seed_label:
                prefix_words.append(def_word)

        for w in prefix_words[: budget.max_candidates_per_seed]:
            for sep in separators:
                cand = f"{w}{sep}{seed_label}"
                if cand not in candidates and cand != seed_label:
                    candidates.append(cand)
                    if len(candidates) >= budget.max_candidates_per_seed:
                        return candidates

        return candidates


class SuffixMutationRule(BasePermutationRule):
    """Appends environment, role, or version tokens with common separators."""

    def __init__(self) -> None:
        super().__init__(
            PermutationRuleDefinition(
                rule_id="suffix_mutation",
                name="Suffix Mutation",
                category=RuleCategory.SUFFIX,
                description="Appends environment, internal, or role tokens (e.g. api-dev, app-internal)",
                enabled=True,
                weight=1.0,
            )
        )

    def generate(
        self,
        seed_label: str,
        extracted_tokens: dict[TokenCategory, list[ExtractedToken]],
        budget: PermutationBudget,
    ) -> list[str]:
        if not self.enabled or not seed_label:
            return []

        candidates: list[str] = []
        separators = ["-", ""]
        suffix_words: list[str] = []

        for cat in (TokenCategory.ENVIRONMENT, TokenCategory.SERVICE):
            for t in extracted_tokens.get(cat, [])[:8]:
                if t.token not in suffix_words and t.token != seed_label:
                    suffix_words.append(t.token)

        for def_word in ["dev", "stage", "prod", "internal", "corp", "test", "v2"]:
            if def_word not in suffix_words and def_word != seed_label:
                suffix_words.append(def_word)

        for w in suffix_words[: budget.max_candidates_per_seed]:
            for sep in separators:
                cand = f"{seed_label}{sep}{w}"
                if cand not in candidates and cand != seed_label:
                    candidates.append(cand)
                    if len(candidates) >= budget.max_candidates_per_seed:
                        return candidates

        return candidates


class EnvironmentSwapRule(BasePermutationRule):
    """Detects existing environment token and swaps with alternate environment tokens."""

    def __init__(self) -> None:
        super().__init__(
            PermutationRuleDefinition(
                rule_id="environment_swap",
                name="Environment Swap",
                category=RuleCategory.ENVIRONMENT_SWAP,
                description="Swaps detected environment tokens (e.g. dev-api -> prod-api, stage-api)",
                enabled=True,
                weight=1.2,
            )
        )

    def generate(
        self,
        seed_label: str,
        extracted_tokens: dict[TokenCategory, list[ExtractedToken]],
        budget: PermutationBudget,
    ) -> list[str]:
        if not self.enabled or not seed_label:
            return []

        candidates: list[str] = []
        envs = token_registry.get_tokens(TokenCategory.ENVIRONMENT)

        # Check if seed contains any known environment token
        matched_env = None
        for env in envs:
            # Match standalone label or delimited by dash or dot
            pattern = rf"(^|[-._]){re.escape(env)}([-._]|$)"
            if re.search(pattern, seed_label):
                matched_env = env
                break

        if not matched_env:
            return []

        # Target swap environments
        target_envs = ["prod", "production", "stage", "staging", "dev", "test", "qa", "uat", "preprod"]
        for alt_env in target_envs:
            if alt_env == matched_env:
                continue

            # Replace token preserving delimiters
            swapped = re.sub(
                rf"(^|[-._]){re.escape(matched_env)}([-._]|$)",
                rf"\g<1>{alt_env}\g<2>",
                seed_label,
                count=1,
            )
            if swapped not in candidates and swapped != seed_label:
                candidates.append(swapped)
                if len(candidates) >= budget.max_candidates_per_seed:
                    break

        return candidates


class NumericMutationRule(BasePermutationRule):
    """Mutates existing numbers or appends numeric sequence variations."""

    def __init__(self) -> None:
        super().__init__(
            PermutationRuleDefinition(
                rule_id="numeric_mutation",
                name="Numeric Mutation",
                category=RuleCategory.NUMERIC_MUTATION,
                description="Iterates numbers on numbered hosts (e.g. app01 -> app02, api1 -> api2)",
                enabled=True,
                weight=1.1,
            )
        )

    def generate(
        self,
        seed_label: str,
        extracted_tokens: dict[TokenCategory, list[ExtractedToken]],
        budget: PermutationBudget,
    ) -> list[str]:
        if not self.enabled or not seed_label:
            return []

        candidates: list[str] = []

        # Case 1: Seed ends with digits (e.g. app01, node1)
        match_end = re.search(r"(\d+)$", seed_label)
        if match_end:
            num_str = match_end.group(1)
            num_val = int(num_str)
            pad_len = len(num_str)
            prefix = seed_label[: -len(num_str)]

            limit = min(budget.max_numeric_range, 10)
            # Generate adjacent numbers
            for delta in range(1, limit + 1):
                nxt = num_val + delta
                cand = f"{prefix}{str(nxt).zfill(pad_len)}"
                if cand not in candidates and cand != seed_label:
                    candidates.append(cand)
            return candidates

        # Case 2: Seed has no digits; append bounded sequence (e.g. api -> api1, api2, api01)
        for num_tok in ["1", "2", "01", "02"][: budget.max_numeric_range]:
            cand = f"{seed_label}{num_tok}"
            if cand not in candidates and cand != seed_label:
                candidates.append(cand)

        return candidates[: budget.max_candidates_per_seed]


class RegionMutationRule(BasePermutationRule):
    """Mutates regional and geographic identifiers in seed labels."""

    def __init__(self) -> None:
        super().__init__(
            PermutationRuleDefinition(
                rule_id="region_mutation",
                name="Region Mutation",
                category=RuleCategory.REGION_MUTATION,
                description="Mutates geographic indicators (e.g. us-east-api -> us-west-api, eu-west-api)",
                enabled=True,
                weight=1.0,
            )
        )

    def generate(
        self,
        seed_label: str,
        extracted_tokens: dict[TokenCategory, list[ExtractedToken]],
        budget: PermutationBudget,
    ) -> list[str]:
        if not self.enabled or not seed_label:
            return []

        candidates: list[str] = []
        regions = token_registry.get_tokens(TokenCategory.REGION)

        matched_reg = None
        for r in regions:
            if r in seed_label:
                matched_reg = r
                break

        if not matched_reg:
            return []

        for alt_reg in ["us-east", "us-west", "eu-west", "ap-south", "apac", "emea"]:
            if alt_reg == matched_reg:
                continue
            swapped = seed_label.replace(matched_reg, alt_reg, 1)
            if swapped not in candidates and swapped != seed_label:
                candidates.append(swapped)
                if len(candidates) >= budget.max_candidates_per_seed:
                    break

        return candidates


class PermutationRuleRegistry:
    """Manages all transformation rules and configuration."""

    def __init__(self) -> None:
        self._rules: dict[str, BasePermutationRule] = {}
        self._register_default_rules()

    def _register_default_rules(self) -> None:
        rules = [
            PrefixMutationRule(),
            SuffixMutationRule(),
            EnvironmentSwapRule(),
            NumericMutationRule(),
            RegionMutationRule(),
        ]
        for r in rules:
            self._rules[r.rule_id] = r

    def list_rules(self) -> list[PermutationRuleDefinition]:
        return [r.definition for r in self._rules.values()]

    def get_rule(self, rule_id: str) -> BasePermutationRule | None:
        return self._rules.get(rule_id.lower().strip())

    def set_rule_enabled(self, rule_id: str, enabled: bool) -> bool:
        r = self.get_rule(rule_id)
        if r:
            r.enabled = enabled
            return True
        return False


# Global singleton instance
permutation_rule_registry = PermutationRuleRegistry()
