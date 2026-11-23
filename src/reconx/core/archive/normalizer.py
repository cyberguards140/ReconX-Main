"""ReconX Stage 27 — Historical URL Normalization & Key Extraction Engine.

Adapts raw URLs from varied web archive formats (including CDX urlkey notation,
Punycode, relative routes, and percent-encoded paths) into canonical representations
while preserving original provenance.
"""

from __future__ import annotations

import hashlib
import re
from typing import Dict, Optional, Tuple
from urllib.parse import parse_qsl, urlsplit, urlunsplit

from reconx.core.crawler.normalizer import UrlNormalizer


class ArchiveUrlNormalizer:
    """Specialized normalizer for historical web archive records."""

    @classmethod
    def parse_cdx_urlkey(cls, urlkey: str) -> Optional[str]:
        """Convert a CDX reversed urlkey (e.g. 'com,example)/path?a=1') into standard URL."""
        if not urlkey or not urlkey.strip():
            return None

        # Check if it has CDX key format: 'domain,tld)/path'
        if ")" in urlkey:
            parts = urlkey.split(")", 1)
            raw_host = parts[0].strip()
            rest = parts[1].strip() if len(parts) > 1 else ""

            # Reverse comma-separated parts
            host_parts = [p.strip() for p in raw_host.split(",") if p.strip()]
            host = ".".join(reversed(host_parts))

            if not rest.startswith("/"):
                rest = "/" + rest

            return f"https://{host}{rest}"

        return urlkey.strip()

    @classmethod
    def normalize_record_url(
        cls,
        raw_url: str,
        default_scheme: str = "https",
    ) -> Tuple[str, str, str, str, str, Optional[str]]:
        """Normalize an archive record URL into canonical parts.
        
        Args:
            raw_url: Raw URL string from archive index (may lack scheme or be CDX urlkey).
            default_scheme: Fallback scheme if missing.
            
        Returns:
            Tuple of (clean_raw_url, normalized_url, canonical_hash, hostname, path, query_string).
        """
        raw_clean = raw_url.strip()
        if ")" in raw_clean and not (raw_clean.startswith("http://") or raw_clean.startswith("https://")):
            converted = cls.parse_cdx_urlkey(raw_clean)
            if converted:
                raw_clean = converted

        # Resolve with Stage 25 UrlNormalizer
        resolved = UrlNormalizer.resolve_url(raw_clean)
        normalized = UrlNormalizer.normalize(resolved or raw_clean) or resolved or raw_clean

        # Split components
        split = urlsplit(normalized)
        scheme = split.scheme or default_scheme
        hostname = (split.hostname or "").lower()
        path = split.path or "/"
        query = split.query if split.query else None

        # Ensure path begins with /
        if not path.startswith("/"):
            path = "/" + path

        # Generate canonical hash for fast indexing and deduplication
        canonical_str = f"{scheme}://{hostname}{path}"
        if query:
            canonical_str += f"?{query}"
        canonical_hash = hashlib.sha256(canonical_str.encode("utf-8")).hexdigest()[:16]

        return raw_clean, normalized, canonical_hash, hostname, path, query
