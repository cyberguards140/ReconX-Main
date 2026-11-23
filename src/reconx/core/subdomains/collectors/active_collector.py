"""
ReconX Stage 10 — Controlled Active Wordlist Subdomain Collector.
Executes high-throughput asynchronous DNS probing for candidate subdomains with
strict target scope enforcement and concurrency bounding.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
import time
from typing import Any, Sequence

from reconx.core.domain.models import ValidationStatus
from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.domain.validator import domain_validator
from reconx.core.domain.wordlists import wordlist_manager
from reconx.core.scope import is_restricted_target_address
from reconx.core.subdomains.collectors.base import BaseSubdomainCollector
from reconx.core.subdomains.models import RawSubdomainFinding, SubdomainSourceType

logger = logging.getLogger("reconx.core.subdomains.collectors.active_collector")


class ActiveWordlistCollector(BaseSubdomainCollector):
    """Executes controlled active DNS candidate validation."""

    def __init__(self, concurrency_limit: int = 25) -> None:
        super().__init__(
            source_id="active_wordlist",
            source_name="Controlled Active DNS Probing",
            source_type=SubdomainSourceType.ACTIVE_WORDLIST,
            reliability_weight=1.00,
        )
        self.concurrency_limit = concurrency_limit

    async def collect(
        self,
        target: str,
        root_domain: str,
        timeout: float = 60.0,
        wordlist_path: str | None = None,
        max_candidates: int = 50,
        concurrency: int | None = None,
        nameservers: list[str] | None = None,
        **kwargs: Any,
    ) -> list[RawSubdomainFinding]:
        findings: list[RawSubdomainFinding] = []
        domain = root_domain or target

        # 1. Load candidates
        candidates = wordlist_manager.load_wordlist(wordlist_path, max_entries=max_candidates)
        if not candidates:
            return findings

        # 2. Build candidate FQDNs adhering to scope
        fqdns: list[str] = []
        for c in candidates:
            fqdn = f"{c}.{domain}"
            if not is_restricted_target_address(fqdn):
                fqdns.append(fqdn)

        # 3. Bounded concurrent DNS validation
        limit = concurrency or self.concurrency_limit
        semaphore = asyncio.Semaphore(limit)

        async def _probe(name: str) -> RawSubdomainFinding | None:
            async with semaphore:
                try:
                    res = await domain_validator.validate(
                        name, nameservers=nameservers, timeout=3.0, check_dns=True
                    )
                    if res.is_valid and res.resolvable:
                        return RawSubdomainFinding(
                            raw_domain=res.domain,
                            source_id=self.source_id,
                            source_name=self.source_name,
                            source_type=self.source_type,
                            confidence_weight=self.reliability_weight,
                            discovered_at=datetime.now(timezone.utc),
                            raw_evidence={
                                "ips": res.ips,
                                "records": res.records,
                                "dns_response_time_ms": res.dns_response_time_ms,
                            },
                        )
                except Exception as exc:
                    logger.debug(f"Active probe error for {name}: {exc}")
                return None

        tasks = [_probe(d) for d in fqdns]
        results = await asyncio.gather(*tasks)

        for r in results:
            if r is not None:
                findings.append(r)

        return findings
