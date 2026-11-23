"""ReconX Stage 27 — AlienVault OTX (Open Threat Exchange) URL List Adapter.

Queries AlienVault OTX domain indicator endpoints to discover historical and telemetry-observed
URLs and paths associated with the target domain.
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

logger = logging.getLogger("reconx.core.archive.sources.otx")

OTX_DOMAIN_URL = "https://otx.alienvault.com/api/v1/indicators/domain/{domain}/url_list"


class AlienVaultOtxAdapter(ArchiveSourceAdapter):
    """Adapter for AlienVault OTX domain URL indicator API."""

    def __init__(self, api_key: Optional[str] = None):
        super().__init__(ArchiveSourceId.ALIENVAULT_OTX)
        self.api_key = api_key
        self._last_success: Optional[datetime] = None
        self._last_error: Optional[str] = None
        self._health = SourceHealthStatus.OPERATIONAL

    def get_metadata(self) -> ArchiveSourceMetadata:
        return ArchiveSourceMetadata(
            source_id=ArchiveSourceId.ALIENVAULT_OTX,
            name="AlienVault OTX (URL Telemetry)",
            category="threat_intel_archive",
            official_website="https://otx.alienvault.com",
            official_documentation="https://otx.alienvault.com/api",
            endpoint="https://otx.alienvault.com/api/v1/indicators/domain/{domain}/url_list",
            api_version="v1",
            auth_type="api_key" if self.api_key else "none",
            requires_credentials=False,
            supported_match_types=[
                QueryMatchType.DOMAIN,
                QueryMatchType.HOST,
            ],
            rate_limit_desc="Public community rate limits",
            health_status=self._health,
            last_successful_query=self._last_success,
            last_failure_reason=self._last_error,
            is_enabled=True,
        )

    async def check_health(self, client: Optional[httpx.AsyncClient] = None) -> SourceHealthStatus:
        """Verify reachability of OTX indicator endpoint."""
        url = OTX_DOMAIN_URL.format(domain="example.com") + "?limit=1"
        headers = {"X-OTX-API-KEY": self.api_key} if self.api_key else {}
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
        """Query AlienVault OTX for URLs associated with domain."""
        records: List[HistoricalRecord] = []
        target_clean = config.target.strip()
        if target_clean.startswith("http://") or target_clean.startswith("https://"):
            from urllib.parse import urlsplit
            target_clean = urlsplit(target_clean).netloc or target_clean

        url = OTX_DOMAIN_URL.format(domain=target_clean)
        headers = {"X-OTX-API-KEY": self.api_key} if self.api_key else {}
        params = {"limit": str(min(config.limit_per_source, 500))}

        try:
            resp = await client.get(url, params=params, headers=headers, timeout=config.timeout)
            if resp.status_code == 429:
                self._health = SourceHealthStatus.RATE_LIMITED
                self._last_error = "Rate limit reached on AlienVault OTX"
                return []
            if resp.status_code != 200:
                self._last_error = f"AlienVault OTX returned status {resp.status_code}"
                return []

            data = resp.json()
            url_list = data.get("url_list", [])

            for item in url_list:
                raw_orig = item.get("url")
                if not raw_orig:
                    continue

                raw_ts = item.get("date")
                status_raw = item.get("httpcode")
                status_code: Optional[int] = int(status_raw) if status_raw and str(status_raw).isdigit() else None

                capture_dt: Optional[datetime] = None
                if raw_ts:
                    try:
                        capture_dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
                    except Exception:
                        capture_dt = None

                raw_clean, norm_url, can_hash, host, path, q = ArchiveUrlNormalizer.normalize_record_url(raw_orig)
                category = HistoricalResourceClassifier.classify(norm_url, path, http_status=status_code)

                records.append(HistoricalRecord(
                    record_id=f"otx_{uuid.uuid4().hex[:12]}",
                    source_id=ArchiveSourceId.ALIENVAULT_OTX,
                    raw_url=raw_clean,
                    normalized_url=norm_url,
                    canonical_hash=can_hash,
                    hostname=host,
                    path=path,
                    query_string=q,
                    capture_timestamp=capture_dt,
                    raw_timestamp_str=raw_ts,
                    http_status=status_code,
                    resource_category=category,
                ))

            self._last_success = datetime.now(timezone.utc)
            self._health = SourceHealthStatus.OPERATIONAL

        except Exception as e:
            logger.debug(f"AlienVault OTX query error: {e}")
            self._last_error = str(e)

        return records
