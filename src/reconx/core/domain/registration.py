"""
ReconX Stage 9 — Domain Registration Intelligence (RDAP & WHOIS).
Queries RDAP (RFC 7480) with graceful socket WHOIS fallback, handling privacy redactions,
nameserver extraction, lifecycle event parsing, and TTL caching.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
import logging
import time
from typing import Any, Optional

import httpx

from reconx.core.domain.models import RegistrationInfo
from reconx.core.domain.normalizer import domain_normalizer
from reconx.core.recon.dns_intel import DNSIntelligenceEngine

logger = logging.getLogger("reconx.core.domain.registration")


class RegistrationIntelligence:
    """RDAP-first registration intelligence provider with WHOIS fallback and TTL caching."""

    RDAP_BASE_URL = "https://rdap.org/domain/"
    REDACTED_STRINGS = {
        "redacted for privacy",
        "gdpr masked",
        "privacy service",
        "whoisguard",
        "domains by proxy",
        "contact privacy inc",
        "withheld for privacy",
    }

    def __init__(self, cache_ttl_seconds: int = 3600) -> None:
        self.cache_ttl_seconds = cache_ttl_seconds
        self._cache: dict[str, tuple[float, RegistrationInfo]] = {}
        self._lock = asyncio.Lock()

    async def lookup(
        self,
        domain_str: str,
        force_refresh: bool = False,
        timeout: float = 6.0,
    ) -> RegistrationInfo:
        """
        Retrieve registration details for the root domain via RDAP with WHOIS fallback.
        """
        norm_info = domain_normalizer.normalize(domain_str)
        target_domain = norm_info.root_domain or norm_info.normalized_domain

        if not target_domain:
            return RegistrationInfo(
                domain=domain_str,
                protocol="NONE",
                raw_data="Empty or invalid domain",
            )

        now = time.time()
        # Check cache
        if not force_refresh and target_domain in self._cache:
            ts, cached_info = self._cache[target_domain]
            if now - ts < self.cache_ttl_seconds:
                return cached_info

        async with self._lock:
            # Double check cache
            if not force_refresh and target_domain in self._cache:
                ts, cached_info = self._cache[target_domain]
                if now - ts < self.cache_ttl_seconds:
                    return cached_info

            # 1. Attempt RDAP
            rdap_info = await self._query_rdap(target_domain, timeout=timeout)
            if rdap_info and rdap_info.registrar:
                self._cache[target_domain] = (now, rdap_info)
                return rdap_info

            # 2. Fallback to WHOIS
            whois_info = await self._query_whois(target_domain, timeout=timeout)
            if whois_info:
                # Merge with any partial RDAP data if available
                if rdap_info and not whois_info.registrar:
                    whois_info.registrar = rdap_info.registrar
                self._cache[target_domain] = (now, whois_info)
                return whois_info

            # Return empty skeleton if both failed
            fallback = RegistrationInfo(
                domain=target_domain,
                protocol="UNAVAILABLE",
                raw_data="RDAP and WHOIS queries unsuccessful or rate limited",
            )
            self._cache[target_domain] = (now, fallback)
            return fallback

    async def _query_rdap(self, domain: str, timeout: float) -> RegistrationInfo | None:
        """Execute RDAP JSON lookup over HTTPS."""
        url = f"{self.RDAP_BASE_URL}{domain}"
        headers = {
            "User-Agent": "ReconX-Intelligence-Engine/3.0.0",
            "Accept": "application/rdap+json, application/json",
        }
        try:
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
                resp = await client.get(url, headers=headers)
                if resp.status_code != 200:
                    logger.debug(f"RDAP returned status {resp.status_code} for {domain}")
                    return None

                data = resp.json()
                return self._parse_rdap_payload(domain, data)
        except Exception as exc:
            logger.debug(f"RDAP request exception for {domain}: {exc}")
            return None

    def _parse_rdap_payload(self, domain: str, data: dict[str, Any]) -> RegistrationInfo:
        """Parse RFC 7483 RDAP response into standardized RegistrationInfo."""
        registrar = None
        creation_date = None
        expiration_date = None
        updated_date = None
        registrant_org = None
        registrant_country = None
        is_redacted = False
        nameservers: list[str] = []
        statuses: list[str] = data.get("status", [])

        # Parse events (dates)
        for event in data.get("events", []):
            action = event.get("eventAction", "").lower()
            date_str = event.get("eventDate")
            if "registration" in action or "created" in action:
                creation_date = date_str
            elif "expiration" in action:
                expiration_date = date_str
            elif "last changed" in action or "last update" in action:
                updated_date = date_str

        # Parse entities
        for entity in data.get("entities", []):
            roles = entity.get("roles", [])
            vcard = entity.get("vcardArray", [])
            fn_val = None
            org_val = None
            country_val = None

            if len(vcard) > 1 and isinstance(vcard[1], list):
                for prop in vcard[1]:
                    if not isinstance(prop, list) or len(prop) < 4:
                        continue
                    prop_name = prop[0].lower()
                    prop_val = prop[3]
                    if prop_name == "fn":
                        fn_val = str(prop_val)
                    elif prop_name == "org":
                        org_val = str(prop_val)
                    elif prop_name == "adr" and isinstance(prop_val, list) and len(prop_val) > 6:
                        country_val = str(prop_val[6])

            if "registrar" in roles:
                registrar = fn_val or org_val or entity.get("handle")
            elif "registrant" in roles:
                registrant_org = org_val or fn_val
                registrant_country = country_val

        # Check for redaction in values
        raw_text = json.dumps(data)
        raw_text_lower = raw_text.lower()
        for red_str in self.REDACTED_STRINGS:
            if red_str in raw_text_lower:
                is_redacted = True
                break

        # Nameservers
        for ns_obj in data.get("nameservers", []):
            ldh = ns_obj.get("ldhName")
            if ldh:
                nameservers.append(ldh.strip().lower().rstrip("."))

        return RegistrationInfo(
            domain=domain,
            protocol="RDAP",
            registrar=registrar,
            creation_date=creation_date,
            expiration_date=expiration_date,
            updated_date=updated_date,
            status=statuses,
            nameservers=sorted(list(set(nameservers))),
            registrant_organization=registrant_org,
            registrant_country=registrant_country,
            raw_data=raw_text[:4096],
            is_redacted=is_redacted,
        )

    async def _query_whois(self, domain: str, timeout: float) -> RegistrationInfo | None:
        """Fallback to socket WHOIS protocol."""
        try:
            whois_res = await DNSIntelligenceEngine.whois_lookup(domain, timeout=timeout)
            if not whois_res or whois_res.get("error"):
                return None

            raw_text = whois_res.get("raw_text") or ""
            is_redacted = any(r in raw_text.lower() for r in self.REDACTED_STRINGS)

            return RegistrationInfo(
                domain=domain,
                protocol="WHOIS",
                registrar=whois_res.get("registrar"),
                creation_date=whois_res.get("creation_date"),
                expiration_date=whois_res.get("expiry_date"),
                nameservers=whois_res.get("nameservers", []),
                raw_data=raw_text[:4096],
                is_redacted=is_redacted,
            )
        except Exception as exc:
            logger.debug(f"WHOIS fallback query failed for {domain}: {exc}")
            return None


# Global singleton instance
registration_intelligence = RegistrationIntelligence()
