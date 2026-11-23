"""
ReconX Stage 10 — Subdomain DNS Validation & Wildcard Association Engine.
Performs concurrent asynchronous DNS resolution, record harvesting, and wildcard tagging.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Sequence

from reconx.core.domain.models import ValidationStatus, WildcardDetectionResult
from reconx.core.domain.validator import domain_validator
from reconx.core.domain.wildcard import wildcard_detector
from reconx.core.subdomains.models import DiscoveredSubdomainRecord

logger = logging.getLogger("reconx.core.subdomains.dns_validator")


class SubdomainDNSValidator:
    """Validates aggregated subdomains against live DNS and identifies wildcard associations."""

    def __init__(self, concurrency_limit: int = 25) -> None:
        self.concurrency_limit = concurrency_limit

    async def validate_records(
        self,
        records: Sequence[DiscoveredSubdomainRecord],
        wildcard_result: WildcardDetectionResult | None = None,
        timeout: float = 3.0,
        nameservers: list[str] | None = None,
    ) -> None:
        """
        Concurrently validate all discovered subdomain records in-place.
        Updates dns_validation_status, dns_records, resolved_ips, resolved_cnames,
        and wildcard associations.
        """
        if not records:
            return

        semaphore = asyncio.Semaphore(self.concurrency_limit)

        async def _validate_one(rec: DiscoveredSubdomainRecord) -> None:
            async with semaphore:
                try:
                    val_res = await domain_validator.validate(
                        rec.canonical_domain,
                        nameservers=nameservers,
                        timeout=timeout,
                        check_dns=True,
                    )

                    rec.dns_records = val_res.records
                    rec.resolved_ips = val_res.ips
                    rec.resolved_cnames = val_res.records.get("CNAME", [])

                    if val_res.status == ValidationStatus.RESOLVABLE:
                        rec.dns_validation_status = "RESOLVABLE"
                    elif val_res.status == ValidationStatus.TEMPORARY_DNS_ERROR:
                        rec.dns_validation_status = "TEMPORARY_ERROR"
                    elif val_res.status == ValidationStatus.RESTRICTED_SCOPE:
                        rec.dns_validation_status = "OUT_OF_SCOPE"
                    else:
                        rec.dns_validation_status = "NON_RESOLVABLE"

                    # Check wildcard association
                    if wildcard_result and wildcard_result.has_wildcard:
                        if rec.resolved_ips:
                            is_wc = all(
                                wildcard_detector.is_wildcard_ip(ip, wildcard_result)
                                for ip in rec.resolved_ips
                            )
                            if is_wc:
                                rec.is_wildcard_associated = True
                                rec.wildcard_detail = f"Resolved IPs {rec.resolved_ips} match confirmed wildcard set"

                except Exception as exc:
                    logger.debug(f"DNS validation error for {rec.canonical_domain}: {exc}")
                    rec.dns_validation_status = "TEMPORARY_ERROR"

        tasks = [_validate_one(r) for r in records]
        await asyncio.gather(*tasks)


# Global singleton instance
subdomain_dns_validator = SubdomainDNSValidator()
