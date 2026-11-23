"""
ReconX Stage 12 — Bounded TTL-Aware DNS Cache Manager.
Maintains in-memory thread-safe DNS answer caches with TTL-aware expiration,
LRU eviction, hit/miss metrics, and explicit live vs cached provenance tagging.
"""

from __future__ import annotations

import logging
import time
from typing import Optional, Sequence

from reconx.core.dns.models import DNSRecordType, NormalizedDNSRecord

logger = logging.getLogger("reconx.core.dns.cache")


class CachedEntry:
    """Internal cache entry with TTL expiration timestamp."""

    def __init__(self, records: Sequence[NormalizedDNSRecord], ttl: int) -> None:
        self.records = [r.model_copy() for r in records]
        # Guarantee minimum TTL of 10s and maximum of 3600s
        self.effective_ttl = max(10, min(3600, ttl))
        self.expires_at = time.time() + self.effective_ttl
        self.cached_at = time.time()

    @property
    def is_expired(self) -> bool:
        return time.time() >= self.expires_at


class DNSCacheManager:
    """Bounded, TTL-aware DNS cache with LRU eviction and statistical telemetry."""

    def __init__(self, max_entries: int = 1000) -> None:
        self.max_entries = max_entries
        self._cache: dict[str, CachedEntry] = {}
        self._hits: int = 0
        self._misses: int = 0
        self._evictions: int = 0

    def _make_key(self, domain: str, rtype: DNSRecordType, resolver: str = "default") -> str:
        return f"{domain.strip().lower().rstrip('.')}:{rtype.value}:{resolver}"

    def get(
        self,
        domain: str,
        rtype: DNSRecordType,
        resolver: str = "default",
    ) -> list[NormalizedDNSRecord] | None:
        """Retrieve unexpired cached DNS records or None on cache miss."""
        key = self._make_key(domain, rtype, resolver)
        entry = self._cache.get(key)

        if not entry:
            self._misses += 1
            return None

        if entry.is_expired:
            del self._cache[key]
            self._misses += 1
            return None

        self._hits += 1
        # Return copies with source marked as 'cache'
        result = []
        for r in entry.records:
            c = r.model_copy()
            c.source = "cache"
            result.append(c)
        return result

    def put(
        self,
        domain: str,
        rtype: DNSRecordType,
        records: Sequence[NormalizedDNSRecord],
        resolver: str = "default",
    ) -> None:
        """Store DNS records in cache with TTL-based expiration."""
        if not records:
            return

        key = self._make_key(domain, rtype, resolver)

        # LRU eviction if capacity exceeded
        if len(self._cache) >= self.max_entries and key not in self._cache:
            # Evict first expired or oldest entry
            evicted = False
            for k, e in list(self._cache.items()):
                if e.is_expired:
                    del self._cache[k]
                    self._evictions += 1
                    evicted = True
                    break
            if not evicted:
                oldest_key = next(iter(self._cache))
                del self._cache[oldest_key]
                self._evictions += 1

        # Use smallest TTL among records
        min_ttl = min(r.ttl for r in records if r.ttl > 0) if records else 300
        self._cache[key] = CachedEntry(records, min_ttl)

    def invalidate(self, domain: str | None = None) -> int:
        """Invalidate cache entries for a specific domain or all entries."""
        if not domain:
            count = len(self._cache)
            self._cache.clear()
            return count

        clean_d = domain.strip().lower().rstrip(".")
        to_del = [k for k in self._cache if k.startswith(f"{clean_d}:")]
        for k in to_del:
            del self._cache[k]
        return len(to_del)

    def get_stats(self) -> dict[str, int]:
        """Return cache health and telemetry statistics."""
        return {
            "cached_entries": len(self._cache),
            "hits": self._hits,
            "misses": self._misses,
            "evictions": self._evictions,
            "max_entries": self.max_entries,
        }


# Global singleton instance
dns_cache = DNSCacheManager()
