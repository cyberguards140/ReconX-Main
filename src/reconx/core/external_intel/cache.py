"""
ReconX Stage 40 — Provider-Aware Response Cache & Terms-Compliant Data Retention Manager.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.external_intel.models import CacheEntry, CacheRetentionPolicy, ProviderCategory, QueryType


def make_cache_key(provider_id: str, query_type: QueryType, normalized_query: str) -> str:
    raw = f"{provider_id.lower()}::{query_type.value}::{normalized_query.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:48]


class ExternalIntelCache:
    """Bounded cache separating transient raw provider data from durable native ReconX history."""

    def __init__(self, max_entries: int = 2000) -> None:
        self._entries: Dict[str, CacheEntry] = {}
        self._max_entries = max(100, max_entries)

    def lookup(
        self,
        provider_id: str,
        query_type: QueryType,
        normalized_query: str,
        *,
        force_refresh: bool = False,
        allow_stale: bool = False,
    ) -> Tuple[Optional[CacheEntry], str]:
        if force_refresh:
            return None, "bypass_force_refresh"
        key = make_cache_key(provider_id, query_type, normalized_query)
        entry = self._entries.get(key)
        if entry is None:
            return None, "miss"

        now = datetime.now(timezone.utc)
        exp = entry.expires_at if entry.expires_at.tzinfo else entry.expires_at.replace(tzinfo=timezone.utc)
        purge = (
            (entry.purge_after if entry.purge_after.tzinfo else entry.purge_after.replace(tzinfo=timezone.utc))
            if entry.purge_after
            else None
        )

        # Terms retention boundary: never serve after purge_after even if allow_stale=True
        if purge and now >= purge:
            self._entries.pop(key, None)
            return None, "purged_retention"

        if now >= exp:
            entry.is_stale = True
            if allow_stale and entry.retention_class != CacheRetentionPolicy.NO_RAW_RETENTION:
                entry.hit_count += 1
                return entry, "stale"
            return None, "expired"

        entry.is_stale = False
        entry.hit_count += 1
        return entry, "hit"

    def store(
        self,
        provider_id: str,
        query_type: QueryType,
        normalized_query: str,
        data_category: ProviderCategory,
        payload: Dict[str, Any],
        *,
        ttl_seconds: int,
        retention_class: CacheRetentionPolicy = CacheRetentionPolicy.STANDARD_TTL,
        respect_retention: bool = True,
    ) -> Optional[CacheEntry]:
        if retention_class == CacheRetentionPolicy.NO_RAW_RETENTION:
            return None

        now = datetime.now(timezone.utc)
        ttl = max(1, int(ttl_seconds))
        purge_dt = now + timedelta(seconds=max(ttl, min(ttl * 2, 86400 * 7))) if respect_retention else None
        key = make_cache_key(provider_id, query_type, normalized_query)

        if len(self._entries) >= self._max_entries and key not in self._entries:
            oldest_key = min(self._entries, key=lambda k: self._entries[k].created_at)
            self._entries.pop(oldest_key, None)

        entry = CacheEntry(
            cache_key=key,
            provider_id=provider_id,
            query_type=query_type,
            normalized_query=normalized_query,
            data_category=data_category,
            payload=dict(payload),
            retention_class=retention_class,
            created_at=now,
            expires_at=now + timedelta(seconds=ttl),
            purge_after=purge_dt,
        )
        self._entries[key] = entry
        return entry

    def load_entry(self, entry: CacheEntry) -> None:
        self._entries[entry.cache_key] = entry

    def invalidate(
        self,
        *,
        provider_id: Optional[str] = None,
        query_type: Optional[QueryType] = None,
        normalized_query: Optional[str] = None,
    ) -> int:
        keys = [
            k
            for k, e in self._entries.items()
            if (not provider_id or e.provider_id == provider_id)
            and (not query_type or e.query_type == query_type)
            and (not normalized_query or e.normalized_query == normalized_query.lower())
        ]
        for k in keys:
            self._entries.pop(k, None)
        return len(keys)

    def purge_expired_retention(self) -> int:
        now = datetime.now(timezone.utc)
        expired_keys = []
        for k, e in self._entries.items():
            ref = e.purge_after or e.expires_at
            ref_aware = ref if ref.tzinfo else ref.replace(tzinfo=timezone.utc)
            if now >= ref_aware:
                expired_keys.append(k)
        for k in expired_keys:
            self._entries.pop(k, None)
        return len(expired_keys)

    def list_entries(self, *, provider_id: Optional[str] = None, limit: int = 200) -> List[CacheEntry]:
        now = datetime.now(timezone.utc)
        out: List[CacheEntry] = []
        for e in sorted(self._entries.values(), key=lambda x: x.created_at, reverse=True):
            if provider_id and e.provider_id != provider_id:
                continue
            exp = e.expires_at if e.expires_at.tzinfo else e.expires_at.replace(tzinfo=timezone.utc)
            e.is_stale = now >= exp
            out.append(e)
            if len(out) >= limit:
                break
        return out
