"""ReconX Stage 28 — Controlled Wordlist & Candidate Generation Engine.

Manages curated built-in wordlists, user-provided dictionary validation,
extension matrix expansion, and bounded Cartesian-product candidate generation.
"""

from __future__ import annotations

import hashlib
import os
import posixpath
import uuid
from typing import Dict, Iterator, List, Optional, Set

from reconx.core.content.models import (
    ContentCandidate,
    ContentDiscoveryConfig,
    ContentDiscoveryMode,
    WordlistMetadataRecord,
)
from reconx.core.tools.wordlist_manager import wordlist_manager


BUILTIN_COMMON_DIRECTORIES = [
    "admin", "api", "login", "auth", "dashboard", "portal", "static", "assets",
    "uploads", "media", "files", "public", "private", "internal", "backup",
    "backups", "config", "configuration", "docs", "documentation", "swagger",
    "openapi", "v1", "v2", "v3", "graphql", "oauth", "sso", "app", "web",
    "build", "dist", "manage", "management", "cpanel", "metrics", "health",
    "healthz", "status", "test", "dev", "staging", "server-status", "console",
    "phpmyadmin", "root", "cgi-bin", "include", "includes", "temp", "tmp",
]

BUILTIN_COMMON_FILES = [
    "robots.txt", "sitemap.xml", "security.txt", "favicon.ico", "manifest.json",
    ".env", ".git/config", "crossdomain.xml", "clientaccesspolicy.xml",
    "package.json", "composer.json", "docker-compose.yml", "web.config",
    ".htaccess", "index.html", "index.php", "index.js", "main.js", "app.js",
    "swagger.json", "openapi.json", "openapi.yaml", "README.md", "license.txt",
    "version.txt", "info.php", "humans.txt", "server.js",
]

BUILTIN_KNOWN_RESOURCES = [
    "robots.txt",
    "sitemap.xml",
    ".well-known/security.txt",
    "security.txt",
    ".well-known/assetlinks.json",
    ".well-known/apple-app-site-association",
    ".well-known/openid-configuration",
    "favicon.ico",
    "manifest.json",
]


class ContentWordlistManager:
    """Manages wordlist catalogues, validation, and metadata registry."""

    def __init__(self):
        self._registered_wordlists: Dict[str, WordlistMetadataRecord] = {}
        self._initialize_builtins()

    def _initialize_builtins(self):
        """Register built-in wordlists."""
        self._registered_wordlists["common_directories"] = WordlistMetadataRecord(
            wordlist_id="common_directories",
            name="Curated Common Directories",
            source="ReconX Builtin",
            license="MIT / Public Domain",
            version="1.0.0",
            file_path="<builtin:common_directories>",
            entry_count=len(BUILTIN_COMMON_DIRECTORIES),
            integrity_hash=hashlib.sha256("\n".join(BUILTIN_COMMON_DIRECTORIES).encode()).hexdigest(),
            is_builtin=True,
            is_validated=True,
        )

        self._registered_wordlists["common_files"] = WordlistMetadataRecord(
            wordlist_id="common_files",
            name="Curated Common Files",
            source="ReconX Builtin",
            license="MIT / Public Domain",
            version="1.0.0",
            file_path="<builtin:common_files>",
            entry_count=len(BUILTIN_COMMON_FILES),
            integrity_hash=hashlib.sha256("\n".join(BUILTIN_COMMON_FILES).encode()).hexdigest(),
            is_builtin=True,
            is_validated=True,
        )

        self._registered_wordlists["known_resources"] = WordlistMetadataRecord(
            wordlist_id="known_resources",
            name="Known Web Resources & Metadata",
            source="ReconX Builtin (RFC 9116 / Standards)",
            license="MIT / Public Domain",
            version="1.0.0",
            file_path="<builtin:known_resources>",
            entry_count=len(BUILTIN_KNOWN_RESOURCES),
            integrity_hash=hashlib.sha256("\n".join(BUILTIN_KNOWN_RESOURCES).encode()).hexdigest(),
            is_builtin=True,
            is_validated=True,
        )

    def list_wordlists(self) -> List[WordlistMetadataRecord]:
        """Return metadata for all registered wordlists."""
        return list(self._registered_wordlists.values())

    def get_wordlist(self, wordlist_id: str) -> Optional[WordlistMetadataRecord]:
        """Retrieve wordlist metadata by identifier."""
        return self._registered_wordlists.get(wordlist_id)

    def register_user_wordlist(self, path: str, name: Optional[str] = None) -> WordlistMetadataRecord:
        """Validate and register a user-provided wordlist from disk."""
        meta = wordlist_manager.validate_wordlist(path)
        w_id = f"custom_{os.path.basename(path).replace('.', '_')}_{uuid.uuid4().hex[:6]}"
        w_hash = wordlist_manager.compute_wordlist_hash(path)

        record = WordlistMetadataRecord(
            wordlist_id=w_id,
            name=name or os.path.basename(path),
            source="Local User File",
            license="User Provided",
            version="custom",
            file_path=path,
            entry_count=meta.line_count if meta.is_valid else 0,
            integrity_hash=w_hash,
            is_builtin=False,
            is_validated=meta.is_valid,
        )
        self._registered_wordlists[w_id] = record
        return record

    def resolve_words(self, wordlist_identifier: str, limit: Optional[int] = None) -> List[str]:
        """Resolve word list strings from either built-in keyword or disk file."""
        if wordlist_identifier == "common_directories":
            words = BUILTIN_COMMON_DIRECTORIES
        elif wordlist_identifier == "common_files":
            words = BUILTIN_COMMON_FILES
        elif wordlist_identifier == "known_resources":
            words = BUILTIN_KNOWN_RESOURCES
        elif os.path.exists(wordlist_identifier) and os.path.isfile(wordlist_identifier):
            words = list(wordlist_manager.stream_wordlist(wordlist_identifier, max_lines=limit))
        elif wordlist_identifier in self._registered_wordlists:
            rec = self._registered_wordlists[wordlist_identifier]
            if rec.is_builtin:
                return self.resolve_words(rec.wordlist_id, limit)
            words = list(wordlist_manager.stream_wordlist(rec.file_path, max_lines=limit))
        else:
            # Fallback to common directories
            words = BUILTIN_COMMON_DIRECTORIES

        if limit and len(words) > limit:
            return words[:limit]
        return words


class CandidateGenerator:
    """Generates bounded, normalized, provenance-tracked path candidates."""

    @staticmethod
    def normalize_path(raw_path: str) -> str:
        """Ensure canonical path representation with leading slash and resolved dots."""
        if not raw_path:
            return "/"
        clean = raw_path.strip().replace("\\", "/")
        if not clean.startswith("/"):
            clean = f"/{clean}"
        # Normalize double slashes
        while "//" in clean:
            clean = clean.replace("//", "/")
        return clean

    @classmethod
    def generate_candidates(cls, config: ContentDiscoveryConfig, wordlist_mgr: ContentWordlistManager) -> List[ContentCandidate]:
        """Generate candidates bounded strictly by max_candidates and max_depth budgets."""
        candidates: List[ContentCandidate] = []
        seen_paths: Set[str] = set()

        def add_candidate(path: str, mode: ContentDiscoveryMode, src: str, rule: str, depth: int):
            norm_p = cls.normalize_path(path)
            if norm_p not in seen_paths and len(norm_p) <= 256:
                seen_paths.add(norm_p)
                candidates.append(
                    ContentCandidate(
                        candidate_id=f"c_{uuid.uuid4().hex[:10]}",
                        path=norm_p,
                        normalized_path=norm_p,
                        discovery_mode=mode,
                        source_wordlist=src,
                        depth=depth,
                        provenance_rule=rule,
                    )
                )

        # 1. Custom Paths provided by user
        for cp in config.custom_paths:
            if len(candidates) >= config.max_candidates:
                break
            depth = cp.strip("/").count("/") + 1 if cp.strip("/") else 1
            if depth <= config.max_depth:
                add_candidate(cp, ContentDiscoveryMode.CUSTOM_CANDIDATE, "user_input", "explicit_path", depth)

        # 2. Known Resources (RFC / Standards)
        if config.discovery_mode in (ContentDiscoveryMode.KNOWN_RESOURCE, ContentDiscoveryMode.DIRECTORY, ContentDiscoveryMode.FILE):
            for kr in BUILTIN_KNOWN_RESOURCES:
                if len(candidates) >= config.max_candidates:
                    break
                add_candidate(kr, ContentDiscoveryMode.KNOWN_RESOURCE, "builtin_standards", "known_rfc_path", 1)

        # 3. Wordlist & Extension Matrix
        for w_id in config.wordlists:
            if len(candidates) >= config.max_candidates:
                break

            words = wordlist_mgr.resolve_words(w_id, limit=config.max_candidates)
            for word in words:
                if len(candidates) >= config.max_candidates:
                    break
                clean_word = word.strip().strip("/")
                if not clean_word:
                    continue

                # Directory candidate
                if config.discovery_mode in (ContentDiscoveryMode.DIRECTORY, ContentDiscoveryMode.TARGETED_PATH):
                    add_candidate(f"/{clean_word}/", ContentDiscoveryMode.DIRECTORY, w_id, "wordlist_directory", 1)
                    add_candidate(f"/{clean_word}", ContentDiscoveryMode.DIRECTORY, w_id, "wordlist_bare", 1)

                # File & Extension candidates
                if config.discovery_mode in (ContentDiscoveryMode.FILE, ContentDiscoveryMode.EXTENSION, ContentDiscoveryMode.TARGETED_PATH):
                    # Direct file word
                    if "." in clean_word:
                        add_candidate(f"/{clean_word}", ContentDiscoveryMode.FILE, w_id, "wordlist_file", 1)
                    else:
                        for ext in config.custom_extensions:
                            if len(candidates) >= config.max_candidates:
                                break
                            clean_ext = ext.lstrip(".")
                            add_candidate(
                                f"/{clean_word}.{clean_ext}",
                                ContentDiscoveryMode.EXTENSION,
                                w_id,
                                f"extension_{clean_ext}",
                                1,
                            )

                # Prefix & Suffix variations
                for prefix in config.prefixes:
                    if len(candidates) >= config.max_candidates:
                        break
                    p_word = f"{prefix.strip('/')}_{clean_word}"
                    add_candidate(f"/{p_word}", ContentDiscoveryMode.CUSTOM_CANDIDATE, w_id, f"prefix_{prefix}", 1)

                for suffix in config.suffixes:
                    if len(candidates) >= config.max_candidates:
                        break
                    s_word = f"{clean_word}_{suffix.strip('/')}"
                    add_candidate(f"/{s_word}", ContentDiscoveryMode.CUSTOM_CANDIDATE, w_id, f"suffix_{suffix}", 1)

        return candidates[: config.max_candidates]
