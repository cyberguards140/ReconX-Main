"""ReconX Stage 31 — Asset Identity and URL Normalization.

Implements deterministic URL normalization, protocol-relative resolution,
canonical identity computation, Punycode/IDN handling, and extension extraction.
"""

from __future__ import annotations

import posixpath
import re
from typing import Optional
from urllib.parse import parse_qsl, unquote, urlencode, urljoin, urlsplit, urlunsplit


class AssetIdentityNormalizer:
    """Normalizes web asset URLs and computes deterministic resource identities."""

    CACHE_BUSTING_PARAMS = {
        "v", "version", "ver", "ts", "t", "_", "hash", "cb", "bust",
        "cachebuster", "timestamp", "rev", "build", "mtime"
    }

    MULTI_SEGMENT_EXTENSIONS = {
        ".min.js", ".bundle.js", ".chunk.js", ".worker.js",
        ".min.css", ".theme.css", ".module.css",
        ".tar.gz", ".tar.bz2", ".tar.xz"
    }

    @classmethod
    def normalize_url(cls, raw_url: str, base_url: Optional[str] = None) -> str:
        """Deterministically normalize an asset URL string."""
        url = raw_url.strip()
        if not url:
            return ""

        # Handle base resolution
        if base_url:
            base_url = base_url.strip()
            # If protocol-relative, resolve using base scheme
            if url.startswith("//"):
                base_scheme = urlsplit(base_url).scheme or "https"
                url = f"{base_scheme}:{url}"
            else:
                url = urljoin(base_url, url)
        elif url.startswith("//"):
            url = f"https:{url}"
        elif not url.startswith(("http://", "https://")):
            url = f"https://{url}"

        parts = urlsplit(url)
        scheme = parts.scheme.lower()
        if scheme not in ("http", "https"):
            scheme = "https"

        # Hostname normalization (lowercase, IDN Punycode decoding if applicable, strip default ports)
        netloc = parts.netloc.lower()
        hostname = parts.hostname or ""
        port = parts.port

        # Punycode conversion if needed
        try:
            hostname = hostname.encode("idna").decode("ascii")
        except Exception:
            pass

        if port:
            if (scheme == "http" and port == 80) or (scheme == "https" and port == 443):
                netloc = hostname
            else:
                netloc = f"{hostname}:{port}"
        else:
            netloc = hostname

        # Path normalization (clean dot-segments, decode unreserved percent encodings)
        raw_path = parts.path or "/"
        clean_path = posixpath.normpath(unquote(raw_path))
        if raw_path.endswith("/") and not clean_path.endswith("/"):
            clean_path += "/"

        # Query normalization (sort deterministically)
        clean_query = ""
        if parts.query:
            query_pairs = parse_qsl(parts.query, keep_blank_values=True)
            sorted_pairs = sorted(query_pairs, key=lambda x: (x[0], x[1]))
            clean_query = urlencode(sorted_pairs)

        # Strip fragment completely as fragments are client-side only
        return urlunsplit((scheme, netloc, clean_path, clean_query, ""))

    @classmethod
    def get_canonical_url(cls, normalized_url: str) -> str:
        """Return canonical URL by stripping standard ephemeral cache-busting query params."""
        parts = urlsplit(normalized_url)
        if not parts.query:
            return normalized_url

        query_pairs = parse_qsl(parts.query, keep_blank_values=True)
        filtered = [
            (k, v) for (k, v) in query_pairs
            if k.lower() not in cls.CACHE_BUSTING_PARAMS
        ]

        if not filtered:
            return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))

        sorted_pairs = sorted(filtered, key=lambda x: (x[0], x[1]))
        return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(sorted_pairs), ""))

    @classmethod
    def extract_origin(cls, url: str) -> str:
        """Extract scheme://hostname[:port] origin string."""
        parts = urlsplit(url)
        return f"{parts.scheme.lower()}://{parts.netloc.lower()}"

    @classmethod
    def extract_extension(cls, url_or_path: str) -> str:
        """Extract normalized file extension (e.g. .min.js or .png)."""
        path = urlsplit(url_or_path).path.lower()
        for multi_ext in cls.MULTI_SEGMENT_EXTENSIONS:
            if path.endswith(multi_ext):
                return multi_ext

        ext = posixpath.splitext(path)[1]
        return ext.lower()
