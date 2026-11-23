"""ReconX Stage 27 — Abstract Archive Source Adapter Base Class."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional
import httpx

from reconx.core.archive.models import (
    ArchiveDiscoveryConfig,
    ArchiveSourceId,
    ArchiveSourceMetadata,
    HistoricalRecord,
    SourceHealthStatus,
)


class ArchiveSourceAdapter(ABC):
    """Abstract base class for all public web archive and historical index adapters."""

    def __init__(self, source_id: ArchiveSourceId):
        self.source_id = source_id

    @abstractmethod
    def get_metadata(self) -> ArchiveSourceMetadata:
        """Return source configuration metadata and operational state."""
        pass

    @abstractmethod
    async def query_records(
        self,
        config: ArchiveDiscoveryConfig,
        client: httpx.AsyncClient,
    ) -> List[HistoricalRecord]:
        """Query archive source for historical URL records matching the target configuration."""
        pass

    @abstractmethod
    async def check_health(self, client: Optional[httpx.AsyncClient] = None) -> SourceHealthStatus:
        """Verify reachability and operational readiness of the source API endpoint."""
        pass
