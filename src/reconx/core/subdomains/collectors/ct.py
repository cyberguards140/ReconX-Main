"""
ReconX Stage 10 — Certificate Transparency Subdomain Collector.
Extracts Subject Alternative Names (SANs) and common names from public CT logs (crt.sh).
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any

import httpx

from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.subdomains.collectors.base import BaseSubdomainCollector
from reconx.core.subdomains.models import RawSubdomainFinding, SubdomainSourceType

logger = logging.getLogger("reconx.core.subdomains.collectors.ct")


class CertificateTransparencyCollector(BaseSubdomainCollector):
    """Harvests domain assets from public Certificate Transparency logs."""

    def __init__(self) -> None:
        super().__init__(
            source_id="crtsh",
            source_name="Certificate Transparency (crt.sh)",
            source_type=SubdomainSourceType.CERTIFICATE_TRANSPARENCY,
            reliability_weight=0.90,
        )

    async def collect(
        self,
        target: str,
        root_domain: str,
        timeout: float = 30.0,
        **kwargs: Any,
    ) -> list[RawSubdomainFinding]:
        findings: list[RawSubdomainFinding] = []
        domain = root_domain or target
        url = f"https://crt.sh/?q=%25.{domain}&output=json"
        headers = {"User-Agent": "ReconX-CT-Collector/3.0.0"}

        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code != 200:
                    logger.debug(f"crt.sh returned status {resp.status_code} for {domain}")
                    return findings

                entries = resp.json()
                if not isinstance(entries, list):
                    return findings

                now = datetime.now(timezone.utc)
                seen: set[str] = set()

                for entry in entries:
                    raw_names = entry.get("name_value", "")
                    for candidate in raw_names.split("\n"):
                        clean = candidate.strip().lower().rstrip(".")
                        if clean.startswith("*."):
                            clean = clean[2:]

                        if not clean or clean in seen:
                            continue

                        # Ensure it belongs to the target zone
                        if not (clean.endswith(f".{domain}") or clean == domain):
                            continue

                        norm = domain_normalizer.normalize(clean)
                        if norm.is_valid_syntax:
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
                                        "ct_entry_id": entry.get("id"),
                                        "issuer_name": entry.get("issuer_name"),
                                        "not_before": entry.get("not_before"),
                                        "not_after": entry.get("not_after"),
                                    },
                                )
                            )

        except Exception as exc:
            logger.debug(f"Certificate Transparency collection error for {domain}: {exc}")

        return findings
