"""
ReconX Stage 10 — Passive DNS Subdomain Collector.
Aggregates historical DNS resolutions and IP associations across AlienVault OTX,
HackerTarget, and ThreatMiner passive datasets.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
from typing import Any

import httpx

from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.subdomains.collectors.base import BaseSubdomainCollector
from reconx.core.subdomains.models import RawSubdomainFinding, SubdomainSourceType

logger = logging.getLogger("reconx.core.subdomains.collectors.passive_dns")


class PassiveDNSCollector(BaseSubdomainCollector):
    """Aggregates passive DNS records across public threat intelligence endpoints."""

    def __init__(self, source_id: str = "otx") -> None:
        name_map = {
            "otx": ("AlienVault OTX Passive DNS", 0.85),
            "hackertarget": ("HackerTarget Host Search", 0.80),
            "threatminer": ("ThreatMiner Passive DNS", 0.80),
        }
        name, weight = name_map.get(source_id, ("Passive DNS Collector", 0.80))
        super().__init__(
            source_id=source_id,
            source_name=name,
            source_type=SubdomainSourceType.PASSIVE_DNS,
            reliability_weight=weight,
        )

    async def collect(
        self,
        target: str,
        root_domain: str,
        timeout: float = 30.0,
        **kwargs: Any,
    ) -> list[RawSubdomainFinding]:
        domain = root_domain or target
        if self.source_id == "otx":
            return await self._collect_otx(domain, timeout)
        elif self.source_id == "hackertarget":
            return await self._collect_hackertarget(domain, timeout)
        elif self.source_id == "threatminer":
            return await self._collect_threatminer(domain, timeout)
        return []

    async def _collect_otx(self, domain: str, timeout: float) -> list[RawSubdomainFinding]:
        findings: list[RawSubdomainFinding] = []
        url = f"https://otx.alienvault.com/api/v1/indicators/domain/{domain}/passive_dns"
        headers = {"User-Agent": "ReconX-PassiveDNS/3.0.0"}

        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code != 200:
                    return findings

                data = resp.json()
                passive_dns = data.get("passive_dns", [])
                now = datetime.now(timezone.utc)
                seen: set[str] = set()

                for entry in passive_dns:
                    hostname = entry.get("hostname", "").strip().lower().rstrip(".")
                    if not hostname or hostname in seen:
                        continue
                    if not (hostname.endswith(f".{domain}") or hostname == domain):
                        continue

                    norm = domain_normalizer.normalize(hostname)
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
                                    "record_type": entry.get("record_type"),
                                    "address": entry.get("address"),
                                    "first": entry.get("first"),
                                    "last": entry.get("last"),
                                },
                            )
                        )
        except Exception as exc:
            logger.debug(f"OTX passive DNS query error for {domain}: {exc}")

        return findings

    async def _collect_hackertarget(self, domain: str, timeout: float) -> list[RawSubdomainFinding]:
        findings: list[RawSubdomainFinding] = []
        url = f"https://api.hackertarget.com/hostsearch/?q={domain}"
        headers = {"User-Agent": "ReconX-PassiveDNS/3.0.0"}

        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code != 200 or "error" in resp.text.lower():
                    return findings

                now = datetime.now(timezone.utc)
                seen: set[str] = set()

                for line in resp.text.splitlines():
                    parts = line.strip().split(",")
                    if not parts or not parts[0]:
                        continue
                    host = parts[0].strip().lower().rstrip(".")
                    ip = parts[1].strip() if len(parts) > 1 else None

                    if not host or host in seen:
                        continue
                    if not (host.endswith(f".{domain}") or host == domain):
                        continue

                    norm = domain_normalizer.normalize(host)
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
                                raw_evidence={"ip": ip},
                            )
                        )
        except Exception as exc:
            logger.debug(f"HackerTarget query error for {domain}: {exc}")

        return findings

    async def _collect_threatminer(self, domain: str, timeout: float) -> list[RawSubdomainFinding]:
        findings: list[RawSubdomainFinding] = []
        url = f"https://api.threatminer.org/v2/domain.php?q={domain}&rt=5"
        headers = {"User-Agent": "ReconX-PassiveDNS/3.0.0"}

        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code != 200:
                    return findings

                data = resp.json()
                results = data.get("results", [])
                if not isinstance(results, list):
                    return findings

                now = datetime.now(timezone.utc)
                seen: set[str] = set()

                for host in results:
                    host_clean = str(host).strip().lower().rstrip(".")
                    if not host_clean or host_clean in seen:
                        continue
                    if not (host_clean.endswith(f".{domain}") or host_clean == domain):
                        continue

                    norm = domain_normalizer.normalize(host_clean)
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
                                raw_evidence={},
                            )
                        )
        except Exception as exc:
            logger.debug(f"ThreatMiner query error for {domain}: {exc}")

        return findings
