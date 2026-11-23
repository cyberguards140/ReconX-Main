"""
ReconX Stage 17 — Certificate Transparency (CT) Collection Engine.
Harvests certificate logs, issuance history, and multi-domain SAN records from
public Certificate Transparency ecosystems (crt.sh, etc.) with rate-limiting and deduplication.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
from typing import Any, Sequence

import httpx

from reconx.core.certificates.models import CTLogEntry

logger = logging.getLogger("reconx.core.certificates.ct")


class CertificateTransparencyEngine:
    """Discovers certificates and issuance logs from Certificate Transparency log monitors."""

    def __init__(self, timeout: float = 15.0, user_agent: str = "ReconX-CT/3.0.0") -> None:
        self.timeout = timeout
        self.user_agent = user_agent

    async def search_domain(
        self,
        domain: str,
        include_expired: bool = True,
        include_wildcards: bool = True,
        max_records: int = 100,
    ) -> list[CTLogEntry]:
        """
        Query public CT logs (crt.sh) for target domain.
        """
        clean_domain = domain.strip().lower().rstrip(".")
        url = f"https://crt.sh/?q=%25.{clean_domain}&output=json"
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json",
        }

        raw_entries: list[dict[str, Any]] = []

        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    if isinstance(data, list):
                        raw_entries = data
                else:
                    logger.debug(f"crt.sh returned HTTP {resp.status_code} for {clean_domain}")
        except Exception as exc:
            logger.debug(f"CT lookup failed for {clean_domain}: {exc}")
            return []

        entries: list[CTLogEntry] = []
        seen_ids: set[Any] = set()

        for item in raw_entries[:max_records]:
            cert_id = item.get("id") or item.get("min_cert_id")
            if cert_id and cert_id in seen_ids:
                continue
            if cert_id:
                seen_ids.add(cert_id)

            # Extract names
            name_val_raw = item.get("name_value", "")
            names = [
                n.strip().lower().rstrip(".")
                for n in name_val_raw.split("\n")
                if n.strip()
            ]

            # Filter wildcards if operator disabled
            if not include_wildcards:
                names = [n for n in names if not n.startswith("*")]

            # Parse validity dates
            nb = self._parse_iso_date(item.get("not_before"))
            na = self._parse_iso_date(item.get("not_after"))

            # Filter expired if requested
            if not include_expired and na and na < datetime.now(timezone.utc):
                continue

            entry = CTLogEntry(
                log_id=str(item.get("id", "")),
                source_name="crt.sh",
                cert_id=cert_id,
                logged_at=self._parse_iso_date(item.get("entry_timestamp")),
                common_name=item.get("common_name"),
                name_value=names,
                issuer_name=item.get("issuer_name"),
                not_before=nb,
                not_after=na,
                serial_number=item.get("serial_number"),
            )
            entries.append(entry)

        return entries

    def _parse_iso_date(self, date_str: Any) -> datetime | None:
        """Safely parse crt.sh timestamp strings."""
        if not date_str or not isinstance(date_str, str):
            return None
        # Format typical from crt.sh: '2023-11-15T00:00:00' or '2023-11-15 00:00:00'
        clean = date_str.strip().replace("Z", "").replace(" ", "T")
        try:
            dt = datetime.fromisoformat(clean)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except Exception:
            return None

    async def fetch_certificate_pem(self, cert_id: int | str) -> str | None:
        """Fetch raw certificate PEM bytes from crt.sh by cert ID."""
        url = f"https://crt.sh/?d={cert_id}"
        headers = {"User-Agent": self.user_agent}

        try:
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code == 200 and "-----BEGIN CERTIFICATE-----" in resp.text:
                    return resp.text.strip()
        except Exception as exc:
            logger.debug(f"Failed to fetch cert PEM for id {cert_id}: {exc}")
        return None


# Global singleton instance
ct_engine = CertificateTransparencyEngine()
