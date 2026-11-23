"""
ReconX Stage 9 — Controlled Active Domain Discovery & Candidate Validation.
Performs bounded active DNS probing with strict scope boundary enforcement,
wildcard DNS filtering, and concurrency regulation.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import logging
from typing import Sequence

from reconx.core.domain.models import (
    DomainValidationResult,
    SourceRecord,
    ValidationStatus,
    WildcardDetectionResult,
    WildcardStatus,
)
from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.domain.validator import domain_validator
from reconx.core.domain.wildcard import wildcard_detector
from reconx.core.domain.wordlists import wordlist_manager
from reconx.core.scope import is_restricted_target_address

logger = logging.getLogger("reconx.core.domain.active")


class ActiveDomainDiscovery:
    """Manages controlled active DNS probing with concurrency bounds and wildcard filtering."""

    def __init__(
        self,
        default_concurrency: int = 20,
        default_timeout: float = 3.0,
    ) -> None:
        self.default_concurrency = default_concurrency
        self.default_timeout = default_timeout

    async def discover_candidates(
        self,
        root_domain: str,
        candidates: Sequence[str] | None = None,
        wordlist_path: str | None = None,
        max_candidates: int = 100,
        nameservers: list[str] | None = None,
        filter_wildcard: bool = True,
        concurrency: int | None = None,
    ) -> tuple[list[DomainValidationResult], list[SourceRecord]]:
        """
        Actively probe candidate subdomains against DNS within authorized target scope.
        Returns:
            (valid_resolvable_results, source_provenance_records)
        """
        norm_info = domain_normalizer.normalize(root_domain)
        base_domain = norm_info.root_domain or norm_info.normalized_domain
        if not base_domain:
            return [], []

        # 1. Detect wildcard DNS behavior on the parent zone
        wc_result: WildcardDetectionResult | None = None
        if filter_wildcard:
            wc_result = await wildcard_detector.detect(base_domain, nameservers=nameservers)

        # 2. Prepare candidate hostnames
        labels_to_probe: list[str] = []
        if candidates:
            for c in candidates:
                s = wordlist_manager.sanitize_word(c)
                if s and s not in labels_to_probe:
                    labels_to_probe.append(s)
        else:
            labels_to_probe = wordlist_manager.load_wordlist(
                wordlist_path, max_entries=max_candidates
            )

        fqdns: list[str] = []
        for label in labels_to_probe:
            candidate_fqdn = f"{label}.{base_domain}"
            # Check for restricted addresses or invalid syntax
            if not is_restricted_target_address(candidate_fqdn):
                fqdns.append(candidate_fqdn)

        # 3. Bounded concurrent DNS validation
        limit = concurrency or self.default_concurrency
        semaphore = asyncio.Semaphore(limit)

        async def _probe(fqdn: str) -> DomainValidationResult:
            async with semaphore:
                return await domain_validator.validate(
                    fqdn,
                    nameservers=nameservers,
                    timeout=self.default_timeout,
                    check_dns=True,
                )

        tasks = [_probe(d) for d in fqdns]
        validation_results = await asyncio.gather(*tasks)

        # 4. Filter resolvable candidates and apply wildcard eviction
        confirmed_valid: list[DomainValidationResult] = []
        source_records: list[SourceRecord] = []
        now = datetime.now(timezone.utc)

        for res in validation_results:
            if not res.resolvable or not res.is_valid:
                continue

            # If wildcard DNS is confirmed, check if this candidate's IPs match wildcard IPs
            if filter_wildcard and wc_result and wc_result.has_wildcard:
                # If all resolved IPs belong to the wildcard set, discard as false positive
                is_all_wc = all(
                    wildcard_detector.is_wildcard_ip(ip, wc_result) for ip in res.ips
                )
                if is_all_wc and res.ips:
                    logger.debug(f"Discarding wildcard false positive: {res.domain} -> {res.ips}")
                    continue

            confirmed_valid.append(res)
            source_records.append(
                SourceRecord(
                    source_name="Active DNS Probing Engine",
                    source_type="ACTIVE_PROBE",
                    discovered_asset=res.domain,
                    confidence=1.0,
                    metadata={
                        "ips": res.ips,
                        "records": res.records,
                        "dns_response_time_ms": res.dns_response_time_ms,
                    },
                    observed_at=now,
                )
            )

        return confirmed_valid, source_records


# Global singleton instance
active_discovery = ActiveDomainDiscovery()
