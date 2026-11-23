"""ReconX Stage 27 — Internet Archive Wayback Machine CDX API Adapter.

Connects to the official Wayback Machine CDX Server (web.archive.org/cdx/search/cdx)
to discover historical URLs, capture timestamps, MIME types, and response digests.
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

logger = logging.getLogger("reconx.core.archive.sources.wayback")

WAYBACK_CDX_ENDPOINT = "https://web.archive.org/cdx/search/cdx"


class WaybackMachineAdapter(ArchiveSourceAdapter):
    """Adapter for Internet Archive's Wayback Machine CDX Server API."""

    def __init__(self):
        super().__init__(ArchiveSourceId.WAYBACK)
        self._last_success: Optional[datetime] = None
        self._last_error: Optional[str] = None
        self._health = SourceHealthStatus.OPERATIONAL

    def get_metadata(self) -> ArchiveSourceMetadata:
        return ArchiveSourceMetadata(
            source_id=ArchiveSourceId.WAYBACK,
            name="Internet Archive (Wayback Machine)",
            category="web_archive",
            official_website="https://web.archive.org",
            official_documentation="https://github.com/internetarchive/wayback/tree/master/wayback-cdx-server",
            endpoint=WAYBACK_CDX_ENDPOINT,
            api_version="cdx_v2",
            auth_type="none",
            requires_credentials=False,
            supported_match_types=[
                QueryMatchType.EXACT,
                QueryMatchType.PREFIX,
                QueryMatchType.HOST,
                QueryMatchType.DOMAIN,
            ],
            rate_limit_desc="15 req/min recommended by Internet Archive",
            health_status=self._health,
            last_successful_query=self._last_success,
            last_failure_reason=self._last_error,
            is_enabled=True,
        )

    async def check_health(self, client: Optional[httpx.AsyncClient] = None) -> SourceHealthStatus:
        """Check availability of Wayback CDX endpoint."""
        url = f"{WAYBACK_CDX_ENDPOINT}?url=example.com&limit=1&output=json"
        try:
            if client:
                resp = await client.get(url, timeout=10.0)
            else:
                async with httpx.AsyncClient(timeout=10.0) as cl:
                    resp = await cl.get(url)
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
        """Query Wayback CDX server for historical URL records."""
        records: List[HistoricalRecord] = []

        # Format URL matching query
        target_clean = config.target.strip()
        if target_clean.startswith("http://") or target_clean.startswith("https://"):
            from urllib.parse import urlsplit
            target_clean = urlsplit(target_clean).netloc or target_clean

        match_param = config.match_type.value
        url_query = target_clean
        if config.match_type == QueryMatchType.DOMAIN:
            url_query = f"*.{target_clean}/*"
        elif config.match_type == QueryMatchType.PREFIX:
            url_query = f"{target_clean}/*"

        params = {
            "url": url_query,
            "output": "json",
            "fl": "original,timestamp,mimetype,statuscode,digest,length",
            "limit": str(config.limit_per_source),
        }

        if config.match_type in (QueryMatchType.EXACT, QueryMatchType.PREFIX, QueryMatchType.HOST, QueryMatchType.DOMAIN):
            params["matchType"] = match_param

        if config.collapse_key:
            params["collapse"] = config.collapse_key
        if config.from_date:
            params["from"] = config.from_date
        if config.to_date:
            params["to"] = config.to_date

        if config.filter_statuses:
            # e.g., statuscode:200
            status_pattern = "|".join(str(s) for s in config.filter_statuses)
            params["filter"] = f"statuscode:{status_pattern}"

        try:
            resp = await client.get(WAYBACK_CDX_ENDPOINT, params=params, timeout=config.timeout)
            if resp.status_code == 429:
                self._health = SourceHealthStatus.RATE_LIMITED
                self._last_error = "Rate limit reached on Wayback CDX API"
                return []
            if resp.status_code != 200:
                self._last_error = f"Wayback CDX responded with status {resp.status_code}"
                return []

            data = resp.json()
            if not data or len(data) < 2:
                self._last_success = datetime.now(timezone.utc)
                return []

            headers = [h.lower() for h in data[0]]
            # Map index positions
            idx_orig = headers.index("original") if "original" in headers else 0
            idx_ts = headers.index("timestamp") if "timestamp" in headers else 1
            idx_mime = headers.index("mimetype") if "mimetype" in headers else 2
            idx_status = headers.index("statuscode") if "statuscode" in headers else 3
            idx_digest = headers.index("digest") if "digest" in headers else 4
            idx_len = headers.index("length") if "length" in headers else 5

            for row in data[1:]:
                if not row or len(row) <= idx_orig:
                    continue
                raw_orig = str(row[idx_orig])
                raw_ts = str(row[idx_ts]) if len(row) > idx_ts else None
                mime = str(row[idx_mime]) if len(row) > idx_mime else None
                status_raw = str(row[idx_status]) if len(row) > idx_status else None
                digest = str(row[idx_digest]) if len(row) > idx_digest else None
                length_raw = str(row[idx_len]) if len(row) > idx_len else None

                # Parse status code
                status_code: Optional[int] = None
                if status_raw and status_raw.isdigit():
                    status_code = int(status_raw)

                # Parse length
                content_len: Optional[int] = None
                if length_raw and length_raw.isdigit():
                    content_len = int(length_raw)

                # Parse timestamp YYYYMMDDhhmmss
                capture_dt: Optional[datetime] = None
                if raw_ts and len(raw_ts) >= 8:
                    try:
                        clean_ts = raw_ts.ljust(14, "0")[:14]
                        capture_dt = datetime.strptime(clean_ts, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
                    except Exception:
                        capture_dt = None

                # Normalize URL
                raw_clean, norm_url, can_hash, host, path, q = ArchiveUrlNormalizer.normalize_record_url(raw_orig)
                category = HistoricalResourceClassifier.classify(norm_url, path, mime_type=mime, http_status=status_code)

                records.append(HistoricalRecord(
                    record_id=f"wb_{uuid.uuid4().hex[:12]}",
                    source_id=ArchiveSourceId.WAYBACK,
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
                    content_length=content_len,
                    resource_category=category,
                ))

            self._last_success = datetime.now(timezone.utc)
            self._health = SourceHealthStatus.OPERATIONAL

        except Exception as e:
            logger.debug(f"Wayback query error: {e}")
            self._last_error = str(e)

        return records
