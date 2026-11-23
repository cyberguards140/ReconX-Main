"""
ReconX Stage 9 — Comprehensive Domain Validation Engine.
Performs RFC syntax validation, strict target scope enforcement, and
asynchronous DNS resolution distinguishing true resolution failures from transient errors.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Sequence

from reconx.core.domain.models import DomainValidationResult, ValidationStatus
from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.scope import is_restricted_target_address

logger = logging.getLogger("reconx.core.domain.validator")


class DomainValidationEngine:
    """Validates domain syntax, scope membership, and DNS resolvability."""

    def __init__(
        self,
        default_nameservers: list[str] | None = None,
        default_timeout: float = 3.0,
        concurrency_limit: int = 25,
    ) -> None:
        self.default_nameservers = default_nameservers
        self.default_timeout = default_timeout
        self.concurrency_limit = concurrency_limit

    async def validate(
        self,
        domain_str: str,
        nameservers: list[str] | None = None,
        timeout: float | None = None,
        check_dns: bool = True,
    ) -> DomainValidationResult:
        """
        Validate domain syntax, check target scope restrictions, and optionally resolve DNS.
        """
        norm_info = domain_normalizer.normalize(domain_str)
        canonical = norm_info.normalized_domain or domain_str.strip().lower()

        # 1. Scope boundary check on target itself (security-first check)
        if is_restricted_target_address(domain_str.strip()) or is_restricted_target_address(canonical):
            return DomainValidationResult(
                domain=canonical,
                is_valid=False,
                status=ValidationStatus.RESTRICTED_SCOPE,
                resolvable=False,
                in_scope=False,
                error_detail=f"Target '{domain_str}' is restricted (loopback, metadata, or prohibited network)",
            )

        # 2. Syntactic validation
        if not norm_info.is_valid_syntax or not canonical:
            return DomainValidationResult(
                domain=domain_str,
                is_valid=False,
                status=ValidationStatus.INVALID_SYNTAX,
                resolvable=False,
                in_scope=False,
                error_detail=f"Invalid domain syntax: '{domain_str}'",
            )

        # If DNS check is disabled, return valid syntactic status
        if not check_dns:
            return DomainValidationResult(
                domain=canonical,
                is_valid=True,
                status=ValidationStatus.VALID,
                resolvable=False,
                in_scope=True,
            )

        # 3. DNS Resolvability check
        effective_timeout = timeout or self.default_timeout
        effective_ns = nameservers or self.default_nameservers
        records: dict[str, list[str]] = {}
        ips: list[str] = []
        start_time = time.perf_counter()

        try:
            import dns.asyncresolver
            import dns.resolver

            resolver = dns.asyncresolver.Resolver()
            resolver.timeout = effective_timeout
            resolver.lifetime = effective_timeout
            if effective_ns:
                resolver.nameservers = effective_ns

            # Query A, AAAA, CNAME
            tasks = [
                self._resolve_rtype(resolver, canonical, "A"),
                self._resolve_rtype(resolver, canonical, "AAAA"),
                self._resolve_rtype(resolver, canonical, "CNAME"),
            ]
            a_res, aaaa_res, cname_res = await asyncio.gather(*tasks, return_exceptions=True)

            has_nxdomain = False
            has_servfail_or_timeout = False

            for rtype, res in [("A", a_res), ("AAAA", aaaa_res), ("CNAME", cname_res)]:
                if isinstance(res, list) and res:
                    records[rtype] = res
                    if rtype in ("A", "AAAA"):
                        ips.extend(res)
                elif isinstance(res, Exception):
                    if isinstance(res, (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer)):
                        has_nxdomain = True
                    elif isinstance(res, (dns.resolver.Timeout, dns.resolver.NoNameservers, dns.resolver.LifetimeTimeout)):
                        has_servfail_or_timeout = True

            elapsed_ms = (time.perf_counter() - start_time) * 1000.0

            # Scope check on any resolved IPs
            for ip in ips:
                if is_restricted_target_address(ip):
                    return DomainValidationResult(
                        domain=canonical,
                        is_valid=False,
                        status=ValidationStatus.RESTRICTED_SCOPE,
                        resolvable=True,
                        in_scope=False,
                        records=records,
                        ips=ips,
                        dns_response_time_ms=elapsed_ms,
                        error_detail=f"Domain resolved to restricted IP address: {ip}",
                    )

            if ips or ("CNAME" in records and records["CNAME"]):
                return DomainValidationResult(
                    domain=canonical,
                    is_valid=True,
                    status=ValidationStatus.RESOLVABLE,
                    resolvable=True,
                    in_scope=True,
                    records=records,
                    ips=sorted(list(set(ips))),
                    dns_response_time_ms=elapsed_ms,
                )

            if has_servfail_or_timeout and not has_nxdomain:
                return DomainValidationResult(
                    domain=canonical,
                    is_valid=True,
                    status=ValidationStatus.TEMPORARY_DNS_ERROR,
                    resolvable=False,
                    in_scope=True,
                    records=records,
                    ips=[],
                    dns_response_time_ms=elapsed_ms,
                    error_detail="Temporary DNS resolution error (timeout or SERVFAIL)",
                )

            return DomainValidationResult(
                domain=canonical,
                is_valid=True,
                status=ValidationStatus.NON_RESOLVABLE,
                resolvable=False,
                in_scope=True,
                records=records,
                ips=[],
                dns_response_time_ms=elapsed_ms,
                error_detail="Domain does not resolve (NXDOMAIN or NoAnswer)",
            )

        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            logger.debug(f"DNS validation error for {canonical}: {exc}")
            return DomainValidationResult(
                domain=canonical,
                is_valid=True,
                status=ValidationStatus.TEMPORARY_DNS_ERROR,
                resolvable=False,
                in_scope=True,
                records=records,
                ips=[],
                dns_response_time_ms=elapsed_ms,
                error_detail=f"Resolution failed: {str(exc)}",
            )

    async def validate_batch(
        self,
        domains: Sequence[str],
        nameservers: list[str] | None = None,
        timeout: float | None = None,
        check_dns: bool = True,
    ) -> list[DomainValidationResult]:
        """Validate a collection of domains concurrently with bounded concurrency."""
        semaphore = asyncio.Semaphore(self.concurrency_limit)

        async def _bound_validate(d: str) -> DomainValidationResult:
            async with semaphore:
                return await self.validate(
                    d, nameservers=nameservers, timeout=timeout, check_dns=check_dns
                )

        tasks = [_bound_validate(d) for d in domains]
        return await asyncio.gather(*tasks)

    @staticmethod
    async def _resolve_rtype(resolver: Any, domain: str, rtype: str) -> list[str]:
        answers = await resolver.resolve(domain, rtype)
        results: list[str] = []
        for rdata in answers:
            txt = rdata.to_text().strip('"').rstrip(".")
            if txt:
                results.append(txt)
        return results


# Global singleton instance
domain_validator = DomainValidationEngine()
