"""
ReconX Stage 11 — Subdomain Candidate DNS Validation & Wildcard Correlator.
Performs asynchronous DNS validation of generated permutation candidates,
detects zone-level wildcard DNS behaviors, and tags wildcard matches non-destructively.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Sequence

from reconx.core.domain.wildcard import wildcard_detector
from reconx.core.permutations.models import (
    CandidateStatus,
    PermutationBudget,
    PermutationCandidate,
)
from reconx.core.scope import is_restricted_target_address

logger = logging.getLogger("reconx.core.permutations.validator")


class CandidateDNSValidator:
    """Validates candidate domain resolvability and correlates wildcard responses."""

    def __init__(self) -> None:
        self.wildcard_detector = wildcard_detector

    async def validate_candidates(
        self,
        candidates: Sequence[PermutationCandidate],
        budget: PermutationBudget | None = None,
        nameservers: list[str] | None = None,
        filter_wildcards: bool = True,
    ) -> list[PermutationCandidate]:
        """
        Asynchronously validate a list of permutation candidates against DNS,
        enriching records and classifying wildcard behaviors.
        """
        b = budget or PermutationBudget()
        if not candidates:
            return []

        # 1. Detect wildcard IPs on root domains involved
        root_domains = {c.root_domain for c in candidates if c.root_domain}
        wildcard_map: dict[str, set[str]] = {}

        if filter_wildcards:
            for root in root_domains:
                try:
                    wc_res = await self.wildcard_detector.detect(
                        root,
                        nameservers=nameservers,
                        timeout=b.dns_timeout_seconds,
                    )
                    if wc_res.has_wildcard:
                        wildcard_map[root] = set(wc_res.wildcard_ips)
                        logger.info(
                            f"Wildcard DNS confirmed for '{root}': {wc_res.wildcard_ips}"
                        )
                except Exception as exc:
                    logger.warning(f"Error checking wildcard DNS for '{root}': {exc}")
                    wildcard_map[root] = set()

        # 2. Asynchronously validate candidates with concurrency limiter
        sem = asyncio.Semaphore(b.dns_concurrency)
        tasks = [
            self._validate_single(c, sem, b.dns_timeout_seconds, nameservers, wildcard_map)
            for c in candidates
        ]
        validated_candidates = await asyncio.gather(*tasks, return_exceptions=False)
        return list(validated_candidates)

    async def _validate_single(
        self,
        candidate: PermutationCandidate,
        semaphore: asyncio.Semaphore,
        timeout: float,
        nameservers: list[str] | None,
        wildcard_map: dict[str, set[str]],
    ) -> PermutationCandidate:
        """Validate DNS for a single permutation candidate under semaphore control."""
        async with semaphore:
            # Check scope restriction first
            if is_restricted_target_address(candidate.candidate_domain):
                candidate.validation_status = CandidateStatus.RESTRICTED_SCOPE
                candidate.score_rationale.append("Target address violates scope constraints")
                return candidate

            try:
                import dns.asyncresolver
                import dns.resolver

                resolver = dns.asyncresolver.Resolver()
                resolver.timeout = timeout
                resolver.lifetime = timeout
                if nameservers:
                    resolver.nameservers = nameservers

                records: dict[str, list[str]] = {}
                resolved_ips: list[str] = []

                # Query A record
                try:
                    a_ans = await resolver.resolve(candidate.candidate_domain, "A")
                    a_records = [str(r).strip() for r in a_ans if str(r).strip()]
                    if a_records:
                        records["A"] = a_records
                        resolved_ips.extend(a_records)
                except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
                    pass
                except Exception:
                    pass

                # Query AAAA record
                try:
                    aaaa_ans = await resolver.resolve(candidate.candidate_domain, "AAAA")
                    aaaa_records = [str(r).strip() for r in aaaa_ans if str(r).strip()]
                    if aaaa_records:
                        records["AAAA"] = aaaa_records
                        resolved_ips.extend(aaaa_records)
                except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
                    pass
                except Exception:
                    pass

                # Query CNAME record
                try:
                    cname_ans = await resolver.resolve(candidate.candidate_domain, "CNAME")
                    cnames = [str(r.target).rstrip(".") for r in cname_ans]
                    if cnames:
                        records["CNAME"] = cnames
                except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
                    pass
                except Exception:
                    pass

                # Any resolved IPs or CNAMEs indicate DNS answer
                if resolved_ips or "CNAME" in records:
                    # Check wildcard match
                    root_wildcards = wildcard_map.get(candidate.root_domain, set())
                    ip_set = set(resolved_ips)

                    if root_wildcards and ip_set and (ip_set & root_wildcards):
                        candidate.is_wildcard = True
                        candidate.validation_status = CandidateStatus.WILDCARD_ASSOCIATED
                        candidate.resolved_ips = sorted(list(ip_set))
                        candidate.dns_records = records
                        candidate.score_rationale.append("Resolved IPs match known zone wildcard signatures")
                    else:
                        candidate.is_wildcard = False
                        candidate.validation_status = CandidateStatus.RESOLVABLE
                        candidate.resolved_ips = sorted(list(ip_set))
                        candidate.dns_records = records
                        candidate.score = 0.95
                        candidate.score_rationale.append("Confirmed live DNS resolution (+0.95)")
                else:
                    candidate.is_wildcard = False
                    candidate.validation_status = CandidateStatus.NON_RESOLVABLE

            except Exception as exc:
                logger.debug(f"DNS validation error for '{candidate.candidate_domain}': {exc}")
                candidate.validation_status = CandidateStatus.TEMPORARY_ERROR
                candidate.score_rationale.append(f"DNS query error: {str(exc)}")

            return candidate


# Global singleton instance
candidate_dns_validator = CandidateDNSValidator()
