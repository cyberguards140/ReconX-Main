"""ReconX Stage 25 — Deterministic RFC 3986 URL Normalizer.

Provides high-fidelity, deterministic URL normalization handling scheme, hostname,
ports, dot segments, percent-encoding, tracking parameters, and relative resolution.
"""

from __future__ import annotations

import posixpath
import re
from typing import Optional, Set
from urllib.parse import parse_qsl, quote, unquote, urlencode, urljoin, urlsplit, urlunsplit

from reconx.core.crawler.models import QueryHandlingPolicy

TRACKING_PARAMS: Set[str] = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "fbclid", "gclid", "msclkid", "mc_eid", "_ga", "_gl", "ref", "trk",
    "yclid", "zanpid", "igshid",
}

DEFAULT_PORTS = {
    "http": 80,
    "https": 443,
}


class UrlNormalizer:
    """Deterministic, RFC 3986 compliant URL normalization engine."""

    @classmethod
    def resolve_url(cls, raw_url: str, base_url: Optional[str] = None) -> str:
        """Resolve relative or protocol-relative URL against a base URL."""
        raw = raw_url.strip()
        if not raw:
            return ""

        raw_lower = raw.lower()
        # Reject unsupported schemes immediately
        for sch in ("mailto:", "tel:", "javascript:", "data:", "sms:", "whatsapp:", "callto:"):
            if raw_lower.startswith(sch):
                return ""

        # Protocol-relative URL
        if raw.startswith("//"):
            if base_url:
                base_scheme = urlsplit(base_url).scheme or "https"
                return f"{base_scheme}:{raw}"
            return f"https:{raw}"

        # Already an absolute HTTP/HTTPS URL
        if raw_lower.startswith("http://") or raw_lower.startswith("https://"):
            return raw

        # Relative URL with base
        if base_url:
            return urljoin(base_url, raw)

        # Standalone missing scheme
        return f"https://{raw}"

    @classmethod
    def normalize_path(cls, path: str) -> str:
        """Normalize dot segments and redundant slashes in URL path."""
        if not path or path == "/":
            return "/"

        # Collapse duplicate slashes
        clean = re.sub(r"/+", "/", path)

        # Resolve dot segments using posixpath.normpath
        parts = clean.split("/")
        resolved = []
        for p in parts:
            if p == ".":
                continue
            elif p == "..":
                if resolved:
                    resolved.pop()
            else:
                resolved.append(p)

        norm = "/".join(resolved)
        if not norm.startswith("/"):
            norm = "/" + norm

        # Retain trailing slash if original had it and not root
        if clean.endswith("/") and not norm.endswith("/"):
            norm += "/"

        # Unquote unreserved chars and re-quote safe path chars
        try:
            norm = unquote(norm)
            norm = quote(norm, safe="/:@&=+$,-_.!~*'()")
        except Exception:
            pass

        return norm or "/"

    @classmethod
    def normalize_query(cls, query: str, policy: QueryHandlingPolicy) -> str:
        """Normalize query string according to configured policy."""
        if not query:
            return ""

        if policy == QueryHandlingPolicy.IGNORE_ALL:
            return ""

        pairs = parse_qsl(query, keep_blank_values=True)
        if not pairs:
            return ""

        filtered = []
        for k, v in pairs:
            k_lower = k.lower().strip()
            if policy == QueryHandlingPolicy.STRIP_TRACKING and k_lower in TRACKING_PARAMS:
                continue
            filtered.append((k, v))

        if not filtered:
            return ""

        if policy in (QueryHandlingPolicy.STRIP_TRACKING, QueryHandlingPolicy.NORMALIZE_ORDER):
            # Sort query parameters by key, then by value
            filtered.sort(key=lambda x: (x[0], x[1]))

        return urlencode(filtered, safe=":/?@&=+$,-_.!~*'()")

    @classmethod
    def normalize(
        cls,
        raw_url: str,
        base_url: Optional[str] = None,
        query_policy: QueryHandlingPolicy = QueryHandlingPolicy.STRIP_TRACKING,
        strip_fragment: bool = True,
    ) -> str:
        """Fully normalize a URL into canonical representation.
        
        Args:
            raw_url: Discovered or input URL string.
            base_url: Optional parent/base URL to resolve relative paths.
            query_policy: Query handling and ordering policy.
            strip_fragment: Strip #hash fragment from canonical identity.
            
        Returns:
            Normalized URL string.
        """
        resolved = cls.resolve_url(raw_url, base_url)
        if not resolved:
            return ""

        parsed = urlsplit(resolved)

        # Normalize scheme
        scheme = (parsed.scheme or "https").lower()
        if scheme not in ("http", "https"):
            return ""  # Unsupported scheme (mailto, tel, javascript, etc.)

        # Normalize host and port
        netloc = parsed.netloc.lower()

        # Remove userinfo (user:pass@)
        if "@" in netloc:
            netloc = netloc.split("@")[-1]

        # Parse port
        host = netloc
        port: Optional[int] = None

        # Handle IPv6 brackets
        if netloc.startswith("["):
            bracket_end = netloc.find("]")
            if bracket_end != -1:
                host = netloc[:bracket_end + 1]
                remaining = netloc[bracket_end + 1:]
                if remaining.startswith(":"):
                    try:
                        port = int(remaining[1:])
                    except ValueError:
                        pass
        elif ":" in netloc:
            parts = netloc.split(":")
            host = parts[0]
            try:
                port = int(parts[1])
            except ValueError:
                pass

        # Strip default ports
        if port is not None and port == DEFAULT_PORTS.get(scheme):
            port = None

        # Reconstruct canonical netloc
        if port is not None:
            canonical_netloc = f"{host}:{port}"
        else:
            canonical_netloc = host

        # Normalize path
        canonical_path = cls.normalize_path(parsed.path)

        # Normalize query
        canonical_query = cls.normalize_query(parsed.query, query_policy)

        # Fragment
        canonical_fragment = "" if strip_fragment else parsed.fragment

        return urlunsplit((
            scheme,
            canonical_netloc,
            canonical_path,
            canonical_query,
            canonical_fragment,
        ))
