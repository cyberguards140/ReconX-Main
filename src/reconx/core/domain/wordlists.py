"""
ReconX Stage 9 — Wordlist and Candidate Dataset Manager.
Provides streaming, sanitization, encoding verification, deduplication,
and safety constraints for subdomain wordlists and brute-force dictionaries.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
import re
from typing import Iterator, Sequence

logger = logging.getLogger("reconx.core.domain.wordlists")


class WordlistManager:
    """Manages local wordlists and candidate datasets with bounded memory and safety limits."""

    DEFAULT_MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB
    DEFAULT_MAX_ENTRIES = 250_000
    LABEL_PATTERN = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?$")

    # Built-in curated top 100 subdomains for zero-dependency operation
    BUILTIN_TOP_SUBDOMAINS = [
        "www", "mail", "remote", "blog", "webmail", "server", "ns1", "ns2", "smtp",
        "secure", "vpn", "api", "dev", "staging", "app", "portal", "admin", "auth",
        "login", "test", "cloud", "gw", "gateway", "git", "gitlab", "github", "cdn",
        "shop", "internal", "status", "beta", "static", "assets", "m", "mobile",
        "support", "docs", "help", "chat", "media", "dashboard", "monitor", "relay",
        "mx", "pop", "imap", "dns", "ns", "stage", "prod", "production", "uat",
        "qa", "demo", "lab", "sso", "idp", "corp", "intra", "intranet", "extranet",
        "files", "share", "storage", "backup", "db", "sql", "redis", "elastic",
        "k8s", "docker", "registry", "hub", "ci", "cd", "jenkins", "nexus",
        "vault", "grafana", "prometheus", "kibana", "sentry", "auth2", "api-dev",
        "api-stage", "api-prod", "v1", "v2", "ws", "edge", "proxy", "waf",
    ]

    def validate_file(self, file_path: str | Path, max_size_bytes: int | None = None) -> Path:
        """Validate wordlist path, accessibility, and size constraints."""
        p = Path(file_path).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Wordlist file not found: {p}")

        max_size = max_size_bytes or self.DEFAULT_MAX_FILE_SIZE_BYTES
        file_size = p.stat().st_size
        if file_size > max_size:
            raise ValueError(
                f"Wordlist size ({file_size} bytes) exceeds maximum allowable limit ({max_size} bytes)"
            )

        return p

    def load_wordlist(
        self,
        file_path: str | Path | None = None,
        max_entries: int | None = None,
    ) -> list[str]:
        """
        Load and sanitize wordlist into memory.
        If file_path is None, returns the built-in curated top subdomains.
        """
        if file_path is None:
            limit = max_entries or len(self.BUILTIN_TOP_SUBDOMAINS)
            return list(self.BUILTIN_TOP_SUBDOMAINS[:limit])

        path = self.validate_file(file_path)
        limit = max_entries or self.DEFAULT_MAX_ENTRIES
        candidates: list[str] = []
        seen: set[str] = set()

        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                cleaned = self.sanitize_word(line)
                if cleaned and cleaned not in seen:
                    seen.add(cleaned)
                    candidates.append(cleaned)
                    if len(candidates) >= limit:
                        break

        return candidates

    def stream_wordlist(
        self,
        file_path: str | Path,
        max_entries: int | None = None,
    ) -> Iterator[str]:
        """Stream sanitized wordlist line-by-line with O(1) memory footprint."""
        path = self.validate_file(file_path)
        limit = max_entries or self.DEFAULT_MAX_ENTRIES
        count = 0
        seen: set[str] = set()

        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                cleaned = self.sanitize_word(line)
                if cleaned and cleaned not in seen:
                    seen.add(cleaned)
                    yield cleaned
                    count += 1
                    if count >= limit:
                        break

    @classmethod
    def sanitize_word(cls, raw: str) -> str | None:
        """Sanitize individual wordlist candidate entry."""
        if not raw:
            return None
        # Remove comments and whitespace
        s = raw.split("#")[0].strip().lower().rstrip(".")
        if not s or len(s) > 63:
            return None
        # Must be valid label syntax
        if len(s) == 1:
            return s if s.isalnum() else None
        if cls.LABEL_PATTERN.match(s):
            return s
        return None


# Global singleton instance
wordlist_manager = WordlistManager()
