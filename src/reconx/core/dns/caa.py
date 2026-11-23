"""
ReconX Stage 12 — CAA & Certificate Policy Intelligence Analyzer.
Parses Certification Authority Authorization (CAA) records, extracts issuer restrictions,
issuewild policies, and iodef violation notification channels.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Sequence

from reconx.core.dns.models import (
    CAAIntel,
    DNSRecordType,
    NormalizedDNSRecord,
)
from reconx.core.dns.parsers import dns_parser

logger = logging.getLogger("reconx.core.dns.caa")


class CAAAnalyzer:
    """Collects and correlates CAA certificate issuance policies."""

    async def analyze(
        self,
        domain: str,
        nameservers: Sequence[str] | None = None,
        timeout: float = 3.0,
    ) -> CAAIntel:
        """
        Inspect CAA records published on a target domain zone.
        """
        clean_d = domain.strip().lower().rstrip(".")
        import dns.asyncresolver
        import dns.resolver

        resolver = dns.asyncresolver.Resolver()
        resolver.timeout = timeout
        resolver.lifetime = timeout
        if nameservers:
            resolver.nameservers = list(nameservers)

        caa_records: list[NormalizedDNSRecord] = []
        issuers: list[str] = []
        issuewild_entries: list[str] = []
        iodef: str | None = None
        is_malformed = False

        try:
            ans = await resolver.resolve(clean_d, "CAA")
            for r in ans:
                rec = dns_parser.parse_rdata(clean_d, clean_d, DNSRecordType.CAA, r, ttl=ans.rrset.ttl if ans.rrset else 300)
                caa_records.append(rec)
                tag = str(rec.parsed_fields.get("tag", "")).lower()
                val = str(rec.parsed_fields.get("value", "")).strip('"; ')

                if tag == "issue":
                    if val and val not in issuers:
                        issuers.append(val)
                elif tag == "issuewild":
                    if val and val not in issuewild_entries:
                        issuewild_entries.append(val)
                elif tag == "iodef":
                    iodef = val
                elif not tag:
                    is_malformed = True
        except Exception:
            pass

        has_caa = bool(caa_records)
        observations: list[str] = []

        if has_caa:
            observations.append(f"CAA policy configured with {len(caa_records)} statements.")
            if issuers:
                observations.append(f"Authorized CAs: {', '.join(issuers)}.")
            if issuewild_entries:
                observations.append(f"Wildcard issuance restricted to: {', '.join(issuewild_entries)}.")
            if iodef:
                observations.append(f"Violation reporting endpoint configured: {iodef}.")
        else:
            observations.append("No CAA policy configured; any publicly trusted CA may issue certificates for this domain.")

        return CAAIntel(
            domain=clean_d,
            has_caa=has_caa,
            caa_records=caa_records,
            issuers=issuers,
            issuewild_entries=issuewild_entries,
            iodef=iodef,
            is_malformed=is_malformed,
            observations=observations,
        )


# Global singleton instance
caa_analyzer = CAAAnalyzer()
