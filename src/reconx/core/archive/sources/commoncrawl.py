"""ReconX Stage 27 — Common Crawl Index Server API Adapter.

Queries the official Common Crawl Index (index.commoncrawl.org) to identify historical
crawled URLs, WARC metadata references, MIME types, and HTTP statuses.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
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

logger = logging.getLogger("reconx.core.archive.sources.commoncrawl")

COLLINFO_URL = "https://index.commoncrawl.org/collinfo.json"


class CommonCrawlAdapter(ArchiveSourceAdapter):
    """Adapter for Common Crawl's distributed URL index APIs."""

    def __init__(self):
        super().__init__(ArchiveSourceId.COMMON_CRAWL)
        self._last_success: Optional[datetime] = None
        self._last_error: Optional[str] = None
        self._health = SourceHealthStatus.OPERATIONAL
        self._cached_latest_index: Optional[str] = None

    def get_metadata(self) -> ArchiveSourceMetadata:
        return ArchiveSourceMetadata(
            source_id=ArchiveSourceId.COMMON_CRAWL,
            name="Common Crawl Index",
            category="web_archive",
            official_website="https://commoncrawl.org",
            official_documentation="https://commoncrawl.org/overview/",
            endpoint=COLLINFO_URL,
            api_version="index_cdx",
            auth_type="none",
            requires_credentials=False,
            supported_match_types=[
                QueryMatchType.EXACT,
                QueryMatchType.PREFIX,
                QueryMatchType.DOMAIN,
            ],
            rate_limit_desc="Public community archive rate limits apply",
            health_status=self._health,
            last_successful_query=self._last_success,
            last_failure_reason=self._last_error,
            is_enabled=True,
        )

    async def _get_active_index_endpoint(self, client: httpx.AsyncClient) -> str:
        """Discover latest available Common Crawl index collection endpoint."""
        if self._cached_latest_index:
            return self._cached_latest_index

        try:
            resp = await client.get(COLLINFO_URL, timeout=10.0)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list) and len(data) > 0:
                    # Select the most recent collection (first item)
                    first_col = data[0]
                    cdx_url = first_col.get("cdx-api")
                    if cdx_url:
                        self._cached_latest_index = cdx_url
                        return cdx_url
        except Exception as e:
            logger.debug(f"Failed to fetch collinfo.json: {e}")

        # Fallback to default recent index
        fallback = "https://index.commoncrawl.org/CC-MAIN-2024-51-index"
        self._cached_latest_index = fallback
        return fallback

    async def check_health(self, client: Optional[httpx.AsyncClient] = None) -> SourceHealthStatus:
        """Verify reachability of Common Crawl collinfo."""
        try:
            if client:
                resp = await client.get(COLLINFO_URL, timeout=10.0)
            else:
                async with httpx.AsyncClient(timeout=10.0) as cl:
                    resp = await cl.get(COLLINFO_URL)
            if resp.status_code == 200:
                self._health = SourceHealthStatus.OPERATIONAL
                self._last_success = datetime.now(timezone.utc)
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
        """Query Common Crawl index server for target records."""
        records: List[HistoricalRecord] = []
        index_endpoint = await self._get_active_index_endpoint(client)

        target_clean = config.target.strip()
        if target_clean.startswith("http://") or target_clean.startswith("https://"):
            from urllib.parse import urlsplit
            target_clean = urlsplit(target_clean).netloc or target_clean

        # Format URL pattern
        if config.match_type == QueryMatchType.DOMAIN:
            url_pattern = f"*.{target_clean}/*"
        elif config.match_type == QueryMatchType.PREFIX:
            url_pattern = f"{target_clean}/*"
        else:
            url_pattern = target_clean

        params = {
            "url": url_pattern,
            "output": "json",
            "pageSize": str(min(config.limit_per_source, 1000)),
        }

        try:
            resp = await client.get(index_endpoint, params=params, timeout=config.timeout)
            if resp.status_code == 429:
                self._health = SourceHealthStatus.RATE_LIMITED
                self._last_error = "Rate limit reached on Common Crawl index"
                return []
            if resp.status_code != 200:
                self._last_error = f"Common Crawl index returned status {resp.status_code}"
                return []

            # Common Crawl outputs newline-delimited JSON (JSONL)
            lines = resp.text.strip().split("\n")
            for line in lines:
                if not line or not line.strip():
                    continue
                try:
                    doc = json.loads(line)
                except Exception:
                    continue

                raw_orig = doc.get("url") or doc.get("original")
                if not raw_orig:
                    continue

                raw_ts = doc.get("timestamp")
                mime = doc.get("mime") or doc.get("mime-detected")
                digest = doc.get("digest")
                warc_fn = doc.get("filename")
                warc_off = int(doc["offset"]) if doc.get("offset") and str(doc["offset"]).isdigit() else None
                warc_len = int(doc["length"]) if doc.get("length") and str(doc["length"]).isdigit() else None
                status_raw = doc.get("status")
                status_code: Optional[int] = int(status_raw) if status_raw and str(status_raw).isdigit() else None

                capture_dt: Optional[datetime] = None
                if raw_ts and len(raw_ts) >= 8:
                    try:
                        clean_ts = raw_ts.ljust(14, "0")[:14]
                        capture_dt = datetime.strptime(clean_ts, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
                    except Exception:
                        capture_dt = None

                raw_clean, norm_url, can_hash, host, path, q = ArchiveUrlNormalizer.normalize_record_url(raw_orig)
                category = HistoricalResourceClassifier.classify(norm_url, path, mime_type=mime, http_status=status_code)

                records.append(HistoricalRecord(
                    record_id=f"cc_{uuid.uuid4().hex[:12]}",
                    source_id=ArchiveSourceId.COMMON_CRAWL,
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
                    content_digest=digest,
                    content_length=warc_len,
                    warc_filename=warc_fn,
                    warc_offset=warc_off,
                    warc_record_length=warc_len,
                    resource_category=category,
                ))

                if len(records) >= config.limit_per_source:
                    break

            self._last_success = datetime.now(timezone.utc)
            self._health = SourceHealthStatus.OPERATIONAL

        except Exception as e:
            logger.debug(f"Common Crawl query error: {e}")
            self._last_error = str(e)

        return records
