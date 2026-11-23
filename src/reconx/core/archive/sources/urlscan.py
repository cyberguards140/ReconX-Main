"""ReconX Stage 27 — urlscan.io Historical Search API Adapter.

Queries urlscan.io public search index for historically scanned URLs, IP addresses,
and page resource metadata.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
import uuid
from typing import List, Optional
import httpx

from reconx.core.archive.classifier import HistoricalResourceClassifier
from reconx.core.archive.models import (
    ArchiveDiscoveryConfig,
    ArchiveSourceId,
    ArchiveSourceMetadata,
    HistoricalRecord,
    QueryMatchType,
    SourceHealthStatus,
)
from reconx.core.archive.normalizer import ArchiveUrlNormalizer
from reconx.core.archive.sources.base import ArchiveSourceAdapter

logger = logging.getLogger("reconx.core.archive.sources.urlscan")

URLSCAN_SEARCH_ENDPOINT = "https://urlscan.io/api/v1/search/"


class UrlscanAdapter(ArchiveSourceAdapter):
    """Adapter for urlscan.io's historical scan repository."""

    def __init__(self, api_key: Optional[str] = None):
        super().__init__(ArchiveSourceId.URLSCAN)
        self.api_key = api_key
        self._last_success: Optional[datetime] = None
        self._last_error: Optional[str] = None
        self._health = SourceHealthStatus.OPERATIONAL

    def get_metadata(self) -> ArchiveSourceMetadata:
        return ArchiveSourceMetadata(
            source_id=ArchiveSourceId.URLSCAN,
            name="urlscan.io Historical Index",
            category="web_archive",
            official_website="https://urlscan.io",
            official_documentation="https://urlscan.io/docs/api/",
            endpoint=URLSCAN_SEARCH_ENDPOINT,
            api_version="v1",
            auth_type="api_key" if self.api_key else "none",
            requires_credentials=False,
            supported_match_types=[
                QueryMatchType.DOMAIN,
                QueryMatchType.HOST,
                QueryMatchType.EXACT,
            ],
            rate_limit_desc="Public unauthenticated: 60 req/min; Authenticated: higher tiers",
            health_status=self._health,
            last_successful_query=self._last_success,
            last_failure_reason=self._last_error,
            is_enabled=True,
        )

    async def check_health(self, client: Optional[httpx.AsyncClient] = None) -> SourceHealthStatus:
        """Check reachability of urlscan API."""
        url = f"{URLSCAN_SEARCH_ENDPOINT}?q=domain:example.com&size=1"
        headers = {"API-Key": self.api_key} if self.api_key else {}
        try:
            if client:
                resp = await client.get(url, headers=headers, timeout=10.0)
            else:
                async with httpx.AsyncClient(timeout=10.0) as cl:
                    resp = await cl.get(url, headers=headers)
            if resp.status_code == 200:
                self._health = SourceHealthStatus.OPERATIONAL
                self._last_success = datetime.now(timezone.utc)
            elif resp.status_code == 429:
                self._health = SourceHealthStatus.RATE_LIMITED
            else:
                self._health = SourceHealthStatus.AVAILABLE
        except Exception as e:
            self._health = SourceHealthStatus.UNAVAILABLE
            self._last_error = str(e)

        return self._health

    async def query_records(
        self,
        config: ArchiveDiscoveryConfig,
        client: httpx.AsyncClient,
    ) -> List[HistoricalRecord]:
        """Query urlscan.io search API for target domain."""
        records: List[HistoricalRecord] = []
        target_clean = config.target.strip()
        if target_clean.startswith("http://") or target_clean.startswith("https://"):
            from urllib.parse import urlsplit
            target_clean = urlsplit(target_clean).netloc or target_clean

        query_str = f"domain:{target_clean}"
        headers = {"API-Key": self.api_key} if self.api_key else {}
        params = {
            "q": query_str,
            "size": str(min(config.limit_per_source, 100)),
        }

        try:
            resp = await client.get(URLSCAN_SEARCH_ENDPOINT, params=params, headers=headers, timeout=config.timeout)
            if resp.status_code == 429:
                self._health = SourceHealthStatus.RATE_LIMITED
                self._last_error = "Rate limit reached on urlscan.io"
                return []
            if resp.status_code != 200:
                self._last_error = f"urlscan.io returned status {resp.status_code}"
                return []

            data = resp.json()
            results = data.get("results", [])

            for item in results:
                page = item.get("page", {})
                raw_orig = page.get("url")
                if not raw_orig:
                    continue

                raw_ts = item.get("task", {}).get("time")
                status_code = page.get("status")
                mime = page.get("mimeType")

                capture_dt: Optional[datetime] = None
                if raw_ts:
                    try:
                        # e.g., "2024-03-01T12:00:00.000Z"
                        clean_ts = raw_ts.replace("Z", "+00:00")
                        capture_dt = datetime.fromisoformat(clean_ts)
                    except Exception:
                        capture_dt = None

                raw_clean, norm_url, can_hash, host, path, q = ArchiveUrlNormalizer.normalize_record_url(raw_orig)
                category = HistoricalResourceClassifier.classify(norm_url, path, mime_type=mime, http_status=status_code)

                records.append(HistoricalRecord(
                    record_id=f"us_{uuid.uuid4().hex[:12]}",
                    source_id=ArchiveSourceId.URLSCAN,
                    raw_url=raw_clean,
                    normalized_url=norm_url,
                    canonical_hash=can_hash,
                    hostname=host,
                    path=path,
                    query_string=q,
                    capture_timestamp=capture_dt,
                    raw_timestamp_str=raw_ts,
                    http_status=status_code,
                    mime_type=mime,
                    resource_category=category,
                ))

            self._last_success = datetime.now(timezone.utc)
            self._health = SourceHealthStatus.OPERATIONAL

        except Exception as e:
            logger.debug(f"urlscan.io query error: {e}")
            self._last_error = str(e)

        return records
