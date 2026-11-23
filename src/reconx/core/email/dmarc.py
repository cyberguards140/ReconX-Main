"""
ReconX Stage 16 — DMARC (RFC 7489) Policy Analysis & External Reporting Authorization.
Parses DMARC records, extracts alignment configurations and reporting URIs, and verifies
cross-domain reporting authorization (RFC 7489 Section 7.1).
"""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Sequence
from urllib.parse import urlparse

import dns.asyncresolver
import dns.resolver

from reconx.core.email.models import DMARCAlignment, DMARCPolicyInfo, DMARCPolicyMode

logger = logging.getLogger("reconx.core.email.dmarc")


class DMARCAnalyzer:
    """Rigorous RFC 7489 DMARC policy parser and external report authorization verifier."""

    def __init__(self, timeout: float = 3.0, nameservers: Sequence[str] | None = None) -> None:
        self.timeout = timeout
        self.nameservers = list(nameservers) if nameservers else None

    def _get_resolver(self) -> dns.asyncresolver.Resolver:
        resolver = dns.asyncresolver.Resolver()
        resolver.timeout = self.timeout
        resolver.lifetime = self.timeout
        if self.nameservers:
            resolver.nameservers = list(self.nameservers)
        return resolver

    async def analyze(self, domain: str, check_external_auth: bool = True) -> DMARCPolicyInfo:
        """
        Query and analyze DMARC record for the specified domain under _dmarc.<domain>.
        Optionally verifies external report destination authorization.
        """
        clean_domain = domain.strip().lower().rstrip(".")
        resolver = self._get_resolver()
        dmarc_host = f"_dmarc.{clean_domain}"

        dmarc_raw: str | None = None
        try:
            answers = await resolver.resolve(dmarc_host, "TXT")
            for rdata in answers:
                txt = "".join(
                    s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s)
                    for s in getattr(rdata, "strings", [])
                ).strip()
                if txt.lower().startswith("v=dmarc1") or "v=dmarc1" in txt.lower():
                    dmarc_raw = txt
                    break
        except Exception as exc:
            logger.debug(f"DMARC DNS resolution failed for {dmarc_host}: {exc}")
            return DMARCPolicyInfo(
                raw_record=None,
                is_valid=False,
                policy=DMARCPolicyMode.UNKNOWN,
                syntax_errors=[f"DMARC DNS lookup failed: {exc}"],
            )

        if not dmarc_raw:
            return DMARCPolicyInfo(
                raw_record=None,
                is_valid=False,
                policy=DMARCPolicyMode.UNKNOWN,
                syntax_errors=["No DMARC record found under _dmarc."],
            )

        policy_info = self.parse_record(dmarc_raw, clean_domain)

        # RFC 7489 Section 7.1: Check external report authorization if requested
        if check_external_auth and policy_info.external_reporting_domains:
            for ext_dom in policy_info.external_reporting_domains:
                is_authorized = await self._verify_external_reporting(clean_domain, ext_dom, resolver)
                if not is_authorized:
                    policy_info.syntax_errors.append(
                        f"External DMARC report domain '{ext_dom}' lacks valid authorization record at "
                        f"'{clean_domain}._report._dmarc.{ext_dom}' (RFC 7489 Section 7.1)."
                    )

        return policy_info

    def parse_record(self, raw_record: str, domain: str = "") -> DMARCPolicyInfo:
        """Parse raw DMARC string into structured tags and RFC 7489 settings."""
        stripped = raw_record.strip()
        tags = [t.strip() for t in stripped.split(";") if t.strip()]

        if not tags:
            return DMARCPolicyInfo(
                raw_record=raw_record,
                is_valid=False,
                policy=DMARCPolicyMode.UNKNOWN,
                syntax_errors=["Empty DMARC record."],
            )

        # RFC 7489: The first tag MUST be 'v=DMARC1'
        first_tag = tags[0]
        if not first_tag.lower().startswith("v=dmarc1"):
            return DMARCPolicyInfo(
                raw_record=raw_record,
                is_valid=False,
                version=first_tag,
                policy=DMARCPolicyMode.UNKNOWN,
                syntax_errors=[f"Invalid initial tag '{first_tag}'. Expected 'v=DMARC1'."],
            )

        parsed_tags: dict[str, str] = {}
        syntax_errors: list[str] = []

        for tag in tags:
            if "=" not in tag:
                syntax_errors.append(f"Malformed tag without '=' separator: '{tag}'")
                continue
            k, v = tag.split("=", 1)
            parsed_tags[k.strip().lower()] = v.strip()

        # Mandatory 'p' tag
        p_raw = parsed_tags.get("p", "").lower()
        if not p_raw:
            syntax_errors.append("Mandatory policy tag 'p=' is missing.")
            policy_mode = DMARCPolicyMode.UNKNOWN
        elif p_raw == "none":
            policy_mode = DMARCPolicyMode.NONE
        elif p_raw == "quarantine":
            policy_mode = DMARCPolicyMode.QUARANTINE
        elif p_raw == "reject":
            policy_mode = DMARCPolicyMode.REJECT
        else:
            syntax_errors.append(f"Invalid policy value '{p_raw}'. Expected none, quarantine, or reject.")
            policy_mode = DMARCPolicyMode.UNKNOWN

        # Subdomain policy 'sp'
        sp_raw = parsed_tags.get("sp", "").lower()
        sub_policy_mode: DMARCPolicyMode | None = None
        if sp_raw:
            if sp_raw == "none":
                sub_policy_mode = DMARCPolicyMode.NONE
            elif sp_raw == "quarantine":
                sub_policy_mode = DMARCPolicyMode.QUARANTINE
            elif sp_raw == "reject":
                sub_policy_mode = DMARCPolicyMode.REJECT
            else:
                syntax_errors.append(f"Invalid subdomain policy value '{sp_raw}'.")

        # Percentage 'pct' (default 100)
        pct = 100
        if "pct" in parsed_tags:
            try:
                pct = int(parsed_tags["pct"])
                if not (0 <= pct <= 100):
                    syntax_errors.append(f"DMARC pct tag out of bounds (0-100): {pct}")
                    pct = max(0, min(100, pct))
            except ValueError:
                syntax_errors.append(f"DMARC pct tag is not an integer: '{parsed_tags['pct']}'")

        # Alignments 'aspf' and 'adkim' (default 'r')
        aspf = DMARCAlignment.STRICT if parsed_tags.get("aspf", "").lower() == "s" else DMARCAlignment.RELAXED
        adkim = DMARCAlignment.STRICT if parsed_tags.get("adkim", "").lower() == "s" else DMARCAlignment.RELAXED

        # Reporting destinations 'rua' and 'ruf'
        rua_list = [u.strip() for u in parsed_tags.get("rua", "").split(",") if u.strip()]
        ruf_list = [u.strip() for u in parsed_tags.get("ruf", "").split(",") if u.strip()]

        # Reporting interval 'ri'
        ri = 86400
        if "ri" in parsed_tags:
            try:
                ri = int(parsed_tags["ri"])
            except ValueError:
                pass

        # Failure options 'fo'
        fo = parsed_tags.get("fo", "0")

        # Extract external reporting domains
        clean_domain = domain.strip().lower().rstrip(".")
        external_domains: list[str] = []
        for uri in rua_list + ruf_list:
            dest_domain = self._extract_domain_from_uri(uri)
            if dest_domain and clean_domain and not dest_domain.endswith(clean_domain):
                if dest_domain not in external_domains:
                    external_domains.append(dest_domain)

        is_valid = policy_mode != DMARCPolicyMode.UNKNOWN

        return DMARCPolicyInfo(
            raw_record=raw_record,
            is_valid=is_valid,
            version=parsed_tags.get("v", "DMARC1"),
            policy=policy_mode,
            subdomain_policy=sub_policy_mode,
            percentage=pct,
            aspf=aspf,
            adkim=adkim,
            rua_reporting_uris=rua_list,
            ruf_forensic_uris=ruf_list,
            reporting_interval=ri,
            failure_options=fo,
            external_reporting_domains=external_domains,
            syntax_errors=syntax_errors,
        )

    def _extract_domain_from_uri(self, uri: str) -> str | None:
        """Extract apex/recipient domain from mailto: or http(s) URI."""
        clean = uri.strip()
        if clean.lower().startswith("mailto:"):
            addr = clean[7:].split("?")[0]
            if "@" in addr:
                return addr.split("@")[-1].strip().lower()
        elif "://" in clean:
            parsed = urlparse(clean)
            return (parsed.hostname or "").strip().lower()
        return None

    async def _verify_external_reporting(
        self,
        target_domain: str,
        external_domain: str,
        resolver: dns.asyncresolver.Resolver,
    ) -> bool:
        """
        Check RFC 7489 Section 7.1 authorization record:
        <target_domain>._report._dmarc.<external_domain> TXT
        """
        auth_record_host = f"{target_domain}._report._dmarc.{external_domain}"
        try:
            answers = await resolver.resolve(auth_record_host, "TXT")
            for rdata in answers:
                txt = "".join(
                    s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s)
                    for s in getattr(rdata, "strings", [])
                ).strip()
                if txt.lower().startswith("v=dmarc1") or "v=dmarc1" in txt.lower():
                    return True
        except Exception:
            pass
        return False


# Global singleton instance
dmarc_analyzer = DMARCAnalyzer()
