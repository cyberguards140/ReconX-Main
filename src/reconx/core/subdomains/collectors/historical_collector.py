"""
ReconX Stage 10 — Historical Local Database Subdomain Collector.
Retrieves previously discovered domain assets from the local ReconX SQLite database.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any

from sqlalchemy import select

from reconx.core.database.models import Asset
from reconx.core.database.session import async_session_factory
from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.subdomains.collectors.base import BaseSubdomainCollector
from reconx.core.subdomains.models import RawSubdomainFinding, SubdomainSourceType

logger = logging.getLogger("reconx.core.subdomains.collectors.historical_collector")


class HistoricalAssetCollector(BaseSubdomainCollector):
    """Harvests historical assets from local SQLite projects for longitudinal correlation."""

    def __init__(self) -> None:
        super().__init__(
            source_id="historical_db",
            source_name="ReconX Local Database History",
            source_type=SubdomainSourceType.HISTORICAL_LOCAL,
            reliability_weight=0.95,
        )

    async def collect(
        self,
        target: str,
        root_domain: str,
        timeout: float = 10.0,
        project_id: str | None = None,
        **kwargs: Any,
    ) -> list[RawSubdomainFinding]:
        findings: list[RawSubdomainFinding] = []
        domain = root_domain or target

        try:
            async with async_session_factory() as session:
                stmt = select(Asset).where(Asset.value.like(f"%{domain}%"))
                if project_id and project_id != "all":
                    stmt = stmt.where(Asset.project_id == project_id)

                res = await session.execute(stmt)
                assets = res.scalars().all()
                now = datetime.now(timezone.utc)
                seen: set[str] = set()

                for asset in assets:
                    val = (asset.value or "").strip().lower().rstrip(".")
                    if not val or val in seen:
                        continue
                    if not (val.endswith(f".{domain}") or val == domain):
                        continue

                    norm = domain_normalizer.normalize(val)
                    if norm.is_valid_syntax and norm.normalized_domain not in seen:
                        seen.add(norm.normalized_domain)
                        findings.append(
                            RawSubdomainFinding(
                                raw_domain=norm.normalized_domain,
                                source_id=self.source_id,
                                source_name=self.source_name,
                                source_type=self.source_type,
                                confidence_weight=self.reliability_weight,
                                discovered_at=now,
                                raw_evidence={
                                    "asset_id": asset.id,
                                    "project_id": asset.project_id,
                                    "first_seen": asset.created_at.isoformat() if hasattr(asset, "created_at") and asset.created_at else None,
                                },
                            )
                        )

        except Exception as exc:
            logger.debug(f"Historical DB collection error for {domain}: {exc}")

        return findings
