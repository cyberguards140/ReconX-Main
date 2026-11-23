"""
ReconX Stage 11 — Token Registry & Semantic Vocabulary Management.
Maintains curated vocabularies for environment, service, region, version,
and numeric naming patterns with custom vocabulary extension capabilities.
"""

from __future__ import annotations

import logging
import re
from typing import Sequence

from reconx.core.permutations.models import TokenCategory

logger = logging.getLogger("reconx.core.permutations.tokens")


class TokenRegistry:
    """Manages semantic naming vocabularies and token classification."""

    DEFAULT_ENVIRONMENTS = [
        "dev", "development", "stage", "staging", "prod", "production",
        "test", "testing", "qa", "uat", "preprod", "sandbox", "demo",
        "preview", "beta", "alpha", "lab", "local",
    ]

    DEFAULT_SERVICES = [
        "api", "auth", "login", "admin", "portal", "gateway", "gw",
        "app", "web", "mail", "smtp", "cdn", "static", "assets",
        "sso", "idp", "media", "upload", "storage", "internal", "corp",
        "vpn", "secure", "remote", "docs", "help", "chat", "status",
        "monitor", "grafana", "kibana", "vault", "registry", "hub",
    ]

    DEFAULT_REGIONS = [
        "us-east", "us-west", "eu-west", "eu-central", "ap-south",
        "ap-southeast", "ap-northeast", "apac", "emea", "latam",
        "east", "west", "central", "north", "south",
    ]

    DEFAULT_NUMERICS = ["1", "2", "3", "01", "02", "03"]
    DEFAULT_VERSIONS = ["v1", "v2", "v3", "v4"]

    def __init__(self) -> None:
        self._environments: set[str] = set(self.DEFAULT_ENVIRONMENTS)
        self._services: set[str] = set(self.DEFAULT_SERVICES)
        self._regions: set[str] = set(self.DEFAULT_REGIONS)
        self._numerics: list[str] = list(self.DEFAULT_NUMERICS)
        self._versions: list[str] = list(self.DEFAULT_VERSIONS)

    def get_tokens(self, category: TokenCategory | str) -> list[str]:
        """Return registered tokens for a specific semantic category."""
        cat_str = str(category).upper()
        if "ENV" in cat_str:
            return sorted(list(self._environments))
        elif "SERVICE" in cat_str or "ROLE" in cat_str:
            return sorted(list(self._services))
        elif "REGION" in cat_str:
            return sorted(list(self._regions))
        elif "NUM" in cat_str:
            return list(self._numerics)
        elif "VER" in cat_str:
            return list(self._versions)
        return []

    def add_custom_tokens(self, category: TokenCategory | str, tokens: Sequence[str]) -> None:
        """Add custom tokens to the active registry."""
        cat_str = str(category).upper()
        clean = [t.strip().lower() for t in tokens if t.strip()]
        if "ENV" in cat_str:
            self._environments.update(clean)
        elif "SERVICE" in cat_str or "ROLE" in cat_str:
            self._services.update(clean)
        elif "REGION" in cat_str:
            self._regions.update(clean)

    def categorize_token(self, word: str) -> TokenCategory:
        """Classify an arbitrary token into a semantic category."""
        w = word.strip().lower()
        if not w:
            return TokenCategory.GENERIC

        if w in self._environments:
            return TokenCategory.ENVIRONMENT
        if w in self._services:
            return TokenCategory.SERVICE
        if w in self._regions:
            return TokenCategory.REGION
        if re.match(r"^v[0-9]+$", w):
            return TokenCategory.VERSION
        if w.isdigit():
            return TokenCategory.NUMERIC

        return TokenCategory.GENERIC


# Global singleton instance
token_registry = TokenRegistry()
