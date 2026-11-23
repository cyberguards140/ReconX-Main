"""
ReconX Stage 11 — Naming Pattern & Token Extractor.
Analyzes discovered in-scope subdomains to extract semantic naming patterns,
service identifiers, environment tiers, and version indicators.
"""

from __future__ import annotations

import logging
import re
from typing import Sequence

from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.permutations.models import ExtractedToken, TokenCategory
from reconx.core.permutations.tokens import token_registry

logger = logging.getLogger("reconx.core.permutations.extractor")


class NamingPatternExtractor:
    """Extracts reusable semantic tokens from discovered subdomain assets."""

    # Regex splitting on delimiters (- , . , _) or letter-to-digit / digit-to-letter transitions
    SPLIT_REGEX = re.compile(r"[-._]+|(?<=[a-zA-Z])(?=[0-9])|(?<=[0-9])(?=[a-zA-Z])")

    def __init__(self) -> None:
        self.tokens = token_registry

    def extract_from_seeds(
        self,
        seeds: Sequence[str],
        root_domain: str | None = None,
    ) -> dict[TokenCategory, list[ExtractedToken]]:
        """
        Analyze a collection of discovered seed hostnames and extract categorized tokens.
        """
        token_occurrences: dict[str, set[str]] = {}
        target_root = (root_domain or "").strip().lower().rstrip(".")

        for seed in seeds:
            clean = seed.strip().lower().rstrip(".")
            if not clean:
                continue

            # Normalize to get subdomain prefix
            norm = domain_normalizer.normalize(clean)
            sub = norm.subdomain
            if not sub:
                continue

            # If seed belongs to target zone, extract tokens from the subdomain prefix
            parts = self._split_label(sub)
            for part in parts:
                if len(part) < 2 and not part.isdigit():
                    continue
                if part not in token_occurrences:
                    token_occurrences[part] = set()
                token_occurrences[part].add(clean)

        # Categorize extracted tokens
        categorized: dict[TokenCategory, list[ExtractedToken]] = {
            cat: [] for cat in TokenCategory
        }

        for token_str, sources in token_occurrences.items():
            cat = self.tokens.categorize_token(token_str)
            token_obj = ExtractedToken(
                token=token_str,
                category=cat,
                frequency=len(sources),
                source_hostnames=sorted(list(sources)),
            )
            categorized[cat].append(token_obj)

        # Sort tokens by frequency descending
        for cat in categorized:
            categorized[cat].sort(key=lambda t: t.frequency, reverse=True)

        return categorized

    def _split_label(self, label: str) -> list[str]:
        """Split complex subdomain label into semantic tokens while preserving composite regions."""
        clean = label.strip().lower()
        # Check if full label or dash-parts contain known multi-part tokens like 'us-east'
        tokens: list[str] = []

        # Split on dots first to handle multi-level subdomains (e.g. dev.api.corp)
        dot_segments = [s for s in clean.split(".") if s]

        for seg in dot_segments:
            # Check for region composites like us-east, eu-west
            matched_region = False
            for reg in self.tokens.get_tokens(TokenCategory.REGION):
                if seg.startswith(f"{reg}-") or seg.endswith(f"-{reg}") or seg == reg:
                    tokens.append(reg)
                    seg = seg.replace(reg, "").strip("-")
                    matched_region = True
                    break

            raw_tokens = self.SPLIT_REGEX.split(seg)
            for t in raw_tokens:
                s_tok = t.strip()
                if s_tok and s_tok not in tokens:
                    tokens.append(s_tok)

        return tokens


# Global singleton instance
pattern_extractor = NamingPatternExtractor()
