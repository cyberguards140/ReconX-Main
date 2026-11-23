"""
ReconX Stage 9 — Multi-Source Passive Domain Intelligence Aggregator.
Queries Certificate Transparency (crt.sh), AlienVault OTX, local database historical assets,
and TLS Subject Alternative Names without touching target network assets.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
from typing import Any

import httpx
from sqlalchemy import select

from reconx.core.database.models import Asset
from reconx.core.database.session import async_session_factory
from reconx.core.domain.models import SourceRecord
from reconx.core.domain.normalizer import domain_normalizer

logger = logging.getLogger("reconx.core.domain.passive")


class PassiveDomainDiscovery:
    """Orchestrates multi-source passive OSINT and historical subdomain enumeration."""

    SOURCE_PROFILES = {
        "crtsh": {
            "name": "Certificate Transparency (crt.sh)",
            "type": "PASSIVE_CT",
            "reliability_weight": 0.90,
            "passive": True,
            "requires_api_key": False,
        },
        "otx": {
            "name": "AlienVault OTX Passive DNS",
            "type": "PASSIVE_OTX",
            "reliability_weight": 0.85,
            "passive": True,
            "requires_api_key": False,
        },
        "historical_db": {
            "name": "ReconX Local Asset History",
            "type": "HISTORICAL_DB",
            "reliability_weight": 0.95,
            "passive": True,
            "requires_api_key": False,
        },
        "dns_san": {
            "name": "TLS Subject Alternative Names",
            "type": "PASSIVE_TLS_SAN",
            "reliability_weight": 0.95,
            "passive": True,
            "requires_api_key": False,
        },
    }

    def __init__(self, request_timeout: float = 6.0) -> None:
        self.request_timeout = request_timeout

    async def discover(
        self,
        domain_str: str,
        sources: list[str] | None = None,
        project_id: str | None = None,
    ) -> dict[str, list[SourceRecord]]:
        """
        Query passive sources concurrently and aggregate discovered subdomains with full provenance.
        Returns a dict mapping normalized_domain -> list[SourceRecord].
        """
        norm_info = domain_normalizer.normalize(domain_str)
        target_domain = norm_info.root_domain or norm_info.normalized_domain
        if not target_domain:
            return {}

        active_sources = sources or ["crtsh", "otx", "historical_db"]
        results: dict[str, list[SourceRecord]] = {}

        tasks = []
        if "crtsh" in active_sources:
            tasks.append(self._query_crtsh(target_domain))
        if "otx" in active_sources:
            tasks.append(self._query_otx(target_domain))
        if "historical_db" in active_sources:
            tasks.append(self._query_historical_db(target_domain, project_id=project_id))

        outcomes = await asyncio.gather(*tasks, return_exceptions=True)

        for outcome in outcomes:
            if isinstance(outcome, list):
                for record in outcome:
                    d = record.discovered_asset
                    if d not in results:
                        results[d] = []
                    results[d].append(record)

        return results

    async def _query_crtsh(self, domain: str) -> list[SourceRecord]:
        """Query crt.sh Certificate Transparency JSON endpoint."""
        records: list[SourceRecord] = []
        url = f"https://crt.sh/?q=%25.{domain}&output=json"
        headers = {"User-Agent": "ReconX-OSINT/3.0.0"}

        try:
            async with httpx.AsyncClient(timeout=self.request_timeout) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code != 200:
                    return records

                entries = resp.json()
                if not isinstance(entries, list):
                    return records

                now = datetime.now(timezone.utc)
                seen_in_batch: set[str] = set()

                for entry in entries:
                    raw_names = entry.get("name_value", "")
                    # May contain multiple names separated by newlines
                    for candidate in raw_names.split("\n"):
                        clean_candidate = candidate.strip().lower().rstrip(".")
                        if clean_candidate.startswith("*."):
                            clean_candidate = clean_candidate[2:]

                        if not clean_candidate or not clean_candidate.endswith(f".{domain}") and clean_candidate != domain:
                            continue

                        norm = domain_normalizer.normalize(clean_candidate)
                        if norm.is_valid_syntax and norm.normalized_domain not in seen_in_batch:
                            seen_in_batch.add(norm.normalized_domain)
                            records.append(
                                SourceRecord(
                                    source_name="crt.sh",
                                    source_type="PASSIVE_CT",
                                    discovered_asset=norm.normalized_domain,
                                    confidence=0.90,
                                    metadata={
                                        "entry_id": entry.get("id"),
                                        "issuer_name": entry.get("issuer_name"),
                                        "not_before": entry.get("not_before"),
                                    },
                                    observed_at=now,
                                )
                            )
        except Exception as exc:
            logger.debug(f"crt.sh query failed for {domain}: {exc}")

        return records

    async def _query_otx(self, domain: str) -> list[SourceRecord]:
        """Query AlienVault OTX passive DNS."""
        records: list[SourceRecord] = []
        url = f"https://otx.alienvault.com/api/v1/indicators/domain/{domain}/passive_dns"
        headers = {"User-Agent": "ReconX-OSINT/3.0.0"}

        try:
            async with httpx.AsyncClient(timeout=self.request_timeout) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code != 200:
                    return records

                data = resp.json()
                passive_dns = data.get("passive_dns", [])
                now = datetime.now(timezone.utc)
                seen: set[str] = set()

                for entry in passive_dns:
                    hostname = entry.get("hostname", "").strip().lower().rstrip(".")
                    if not hostname or not (hostname.endswith(f".{domain}") or hostname == domain):
                        continue

                    norm = domain_normalizer.normalize(hostname)
                    if norm.is_valid_syntax and norm.normalized_domain not in seen:
                        seen.add(norm.normalized_domain)
                        records.append(
                            SourceRecord(
                                source_name="AlienVault OTX",
                                source_type="PASSIVE_OTX",
                                discovered_asset=norm.normalized_domain,
                                confidence=0.85,
                                metadata={
                                    "record_type": entry.get("record_type"),
                                    "address": entry.get("address"),
                                    "last": entry.get("last"),
                                },
                                observed_at=now,
                            )
                        )
        except Exception as exc:
            logger.debug(f"AlienVault OTX query failed for {domain}: {exc}")

        return records

    async def _query_historical_db(
        self, domain: str, project_id: str | None = None
    ) -> list[SourceRecord]:
        """Query existing ReconX local SQLite database for historical assets."""
        records: list[SourceRecord] = []
        try:
            async with async_session_factory() as session:
                stmt = select(Asset).where(Asset.value.like(f"%{domain}%"))
                if project_id:
                    stmt = stmt.where(Asset.project_id == project_id)

                res = await session.execute(stmt)
                assets = res.scalars().all()
                now = datetime.now(timezone.utc)
                seen: set[str] = set()

                for asset in assets:
                    val = (asset.value or "").strip().lower().rstrip(".")
                    if not (val.endswith(f".{domain}") or val == domain):
                        continue

                    norm = domain_normalizer.normalize(val)
                    if norm.is_valid_syntax and norm.normalized_domain not in seen:
                        seen.add(norm.normalized_domain)
                        records.append(
                            SourceRecord(
                                source_name="ReconX Local Database",
                                source_type="HISTORICAL_DB",
                                discovered_asset=norm.normalized_domain,
                                confidence=0.95,
                                metadata={
                                    "asset_id": asset.id,
                                    "project_id": asset.project_id,
                                    "created_at": asset.created_at.isoformat() if hasattr(asset, "created_at") and asset.created_at else None,
                                },
                                observed_at=now,
                            )
                        )
        except Exception as exc:
            logger.debug(f"Historical DB query failed for {domain}: {exc}")

        return records


# Global singleton instance
passive_discovery = PassiveDomainDiscovery()
