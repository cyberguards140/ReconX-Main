"""Gobuster Large-Wordlist Optimization Engine.

Provides memory-efficient streaming, wordlist validation, encoding resilience,
line-ending normalization, empty/unreadable file handling, and safe fallback resolution.
"""

from __future__ import annotations

import logging
import os
import tempfile
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger("reconx.core.tools.wordlist_manager")

DEFAULT_COMMON_WORDLIST = (
    "admin\napi\nlogin\nauth\ndashboard\nrobots.txt\n.env\n.git\nconfig\n"
    "docs\nswagger\nmetrics\nhealth\ntest\ndev\nstatic\nassets\nbackup\n"
    "uploads\nportal\nv1\nv2\ngraphql\nconsole\nphpmyadmin\nindex.html\n"
)

STANDARD_WORDLIST_CANDIDATES = [
    "/usr/share/wordlists/dirb/common.txt",
    "/usr/share/wordlists/dirbuster/directory-list-2.3-small.txt",
    "/usr/share/seclists/Discovery/Web-Content/common.txt",
]


@dataclass
class WordlistMetadata:
    path: str
    exists: bool
    is_readable: bool
    file_size_bytes: int
    line_count: int
    is_empty: bool
    is_valid: bool
    error: str | None = None


class WordlistManager:
    """Manages wordlist validation, safe fallback resolution, and memory-efficient streaming."""

    @staticmethod
    def compute_wordlist_hash(path: str) -> str:
        """Compute deterministic SHA-256 hash of wordlist content without excessive memory overhead."""
        import hashlib
        if not path or not os.path.exists(path) or not os.path.isfile(path):
            return "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        h = hashlib.sha256()
        try:
            with open(path, "rb") as f:
                while chunk := f.read(65536):
                    h.update(chunk)
            return h.hexdigest()
        except Exception:
            return "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

    @staticmethod
    def validate_wordlist(path: str) -> WordlistMetadata:
        """Validate a wordlist file on disk without loading its contents into memory."""
        if not path or not isinstance(path, str):
            return WordlistMetadata(
                path="",
                exists=False,
                is_readable=False,
                file_size_bytes=0,
                line_count=0,
                is_empty=True,
                is_valid=False,
                error="Path is empty or invalid",
            )

        if not os.path.exists(path):
            return WordlistMetadata(
                path=path,
                exists=False,
                is_readable=False,
                file_size_bytes=0,
                line_count=0,
                is_empty=True,
                is_valid=False,
                error=f"Wordlist file does not exist: {path}",
            )

        if not os.path.isfile(path):
            return WordlistMetadata(
                path=path,
                exists=True,
                is_readable=False,
                file_size_bytes=0,
                line_count=0,
                is_empty=True,
                is_valid=False,
                error=f"Path is not a regular file: {path}",
            )

        if not os.access(path, os.R_OK):
            return WordlistMetadata(
                path=path,
                exists=True,
                is_readable=False,
                file_size_bytes=0,
                line_count=0,
                is_empty=True,
                is_valid=False,
                error=f"Permission denied: cannot read wordlist file {path}",
            )

        try:
            size = os.path.getsize(path)
        except OSError as e:
            return WordlistMetadata(
                path=path,
                exists=True,
                is_readable=False,
                file_size_bytes=0,
                line_count=0,
                is_empty=True,
                is_valid=False,
                error=f"Error accessing file size: {e}",
            )

        if size == 0:
            return WordlistMetadata(
                path=path,
                exists=True,
                is_readable=True,
                file_size_bytes=0,
                line_count=0,
                is_empty=True,
                is_valid=False,
                error=f"Wordlist is empty (0 bytes): {path}",
            )

        # Estimate lines by counting newline bytes in chunks (low memory footprint)
        line_count = 0
        try:
            with open(path, "rb") as f:
                while chunk := f.read(65536):
                    line_count += chunk.count(b"\n")
            # If file has content but no trailing newline, count at least 1 line
            if line_count == 0 and size > 0:
                line_count = 1
        except Exception as e:
            return WordlistMetadata(
                path=path,
                exists=True,
                is_readable=False,
                file_size_bytes=size,
                line_count=0,
                is_empty=False,
                is_valid=False,
                error=f"Failed counting wordlist lines: {e}",
            )

        return WordlistMetadata(
            path=path,
            exists=True,
            is_readable=True,
            file_size_bytes=size,
            line_count=line_count,
            is_empty=False,
            is_valid=True,
            error=None,
        )

    @staticmethod
    def stream_wordlist(
        path: str,
        max_lines: int | None = None,
        strip_comments: bool = True,
    ) -> Iterator[str]:
        """Stream words line-by-line using a generator to avoid loading large files into RAM.

        Normalizes line endings (CRLF and LF), strips whitespace, ignores comments,
        and uses UTF-8 with 'replace' error handling for invalid encodings.
        """
        meta = WordlistManager.validate_wordlist(path)
        if not meta.is_valid:
            logger.warning(f"Cannot stream invalid wordlist {path}: {meta.error}")
            return

        emitted = 0
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    word = line.rstrip("\r\n").strip()
                    if not word:
                        continue
                    if strip_comments and word.startswith("#"):
                        continue
                    yield word
                    emitted += 1
                    if max_lines and emitted >= max_lines:
                        break
        except Exception as e:
            logger.error(f"Error while streaming wordlist {path}: {e}")

    @staticmethod
    async def astream_wordlist(
        path: str,
        max_lines: int | None = None,
        strip_comments: bool = True,
    ) -> AsyncIterator[str]:
        """Asynchronously stream words line-by-line without blocking event loop."""
        for word in WordlistManager.stream_wordlist(path, max_lines, strip_comments):
            yield word

    @staticmethod
    def get_fallback_wordlist_path() -> str:
        """Create or return standard built-in fallback wordlist in temp directory."""
        fallback_path = os.path.join(tempfile.gettempdir(), "reconx_common_wordlist.txt")
        if not os.path.exists(fallback_path) or os.path.getsize(fallback_path) == 0:
            try:
                with open(fallback_path, "w", encoding="utf-8") as f:
                    f.write(DEFAULT_COMMON_WORDLIST)
            except Exception as exc:
                logger.debug(f"Failed writing fallback wordlist: {exc}")
        return fallback_path

    @staticmethod
    def resolve_wordlist(configured_path: str | None = None) -> tuple[str, WordlistMetadata]:
        """Resolve a safe, verified wordlist path with automatic fallback if configured is invalid."""
        if configured_path:
            meta = WordlistManager.validate_wordlist(configured_path)
            if meta.is_valid:
                return configured_path, meta
            logger.warning(
                f"Configured wordlist '{configured_path}' is invalid ({meta.error}). Falling back..."
            )

        # Check standard system wordlists
        for candidate in STANDARD_WORDLIST_CANDIDATES:
            meta = WordlistManager.validate_wordlist(candidate)
            if meta.is_valid:
                return candidate, meta

        # Built-in fallback
        fb_path = WordlistManager.get_fallback_wordlist_path()
        fb_meta = WordlistManager.validate_wordlist(fb_path)
        return fb_path, fb_meta


wordlist_manager = WordlistManager()
