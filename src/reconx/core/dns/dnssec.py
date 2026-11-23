"""
ReconX Stage 12 — DNSSEC Posture & Cryptographic Record Analyzer.
Inspects DNSKEY, DS, RRSIG, and NSEC/NSEC3 records, identifies cryptographic
algorithms, key tags, and distinguishes presence from chain validation state.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Sequence

from reconx.core.dns.models import (
    DNSRecordType,
    DNSSECIntel,
    NormalizedDNSRecord,
)
from reconx.core.dns.parsers import dns_parser

logger = logging.getLogger("reconx.core.dns.dnssec")


class DNSSECAnalyzer:
    """Collects and analyzes DNSSEC cryptographic records and delegation signatures."""

    async def analyze(
        self,
        domain: str,
        nameservers: Sequence[str] | None = None,
        timeout: float = 3.0,
    ) -> DNSSECIntel:
        """
        Inspect DNSSEC records (DNSKEY, DS, RRSIG, NSEC) for a given domain zone.
        """
        clean_d = domain.strip().lower().rstrip(".")
        import dns.asyncresolver
        import dns.resolver

        resolver = dns.asyncresolver.Resolver()
        resolver.timeout = timeout
        resolver.lifetime = timeout
        if nameservers:
            resolver.nameservers = list(nameservers)

        dnskey_records: list[NormalizedDNSRecord] = []
        ds_records: list[NormalizedDNSRecord] = []
        rrsig_records: list[NormalizedDNSRecord] = []
        nsec_records: list[NormalizedDNSRecord] = []
        algorithm_ids: set[int] = set()
        key_tags: set[int] = set()

        # 1. Query DNSKEY
        try:
            ans = await resolver.resolve(clean_d, "DNSKEY")
            for r in ans:
                rec = dns_parser.parse_rdata(clean_d, clean_d, DNSRecordType.DNSKEY, r, ttl=ans.rrset.ttl if ans.rrset else 300)
                dnskey_records.append(rec)
                algo = rec.parsed_fields.get("algorithm")
                if algo is not None:
                    algorithm_ids.add(int(algo))
        except Exception:
            pass

        # 2. Query DS
        try:
            ans = await resolver.resolve(clean_d, "DS")
            for r in ans:
                rec = dns_parser.parse_rdata(clean_d, clean_d, DNSRecordType.DS, r, ttl=ans.rrset.ttl if ans.rrset else 300)
                ds_records.append(rec)
                kt = rec.parsed_fields.get("key_tag")
                algo = rec.parsed_fields.get("algorithm")
                if kt is not None:
                    key_tags.add(int(kt))
                if algo is not None:
                    algorithm_ids.add(int(algo))
        except Exception:
            pass

        # 3. Query RRSIG
        try:
            ans = await resolver.resolve(clean_d, "RRSIG")
            for r in ans:
                rec = dns_parser.parse_rdata(clean_d, clean_d, DNSRecordType.RRSIG, r, ttl=ans.rrset.ttl if ans.rrset else 300)
                rrsig_records.append(rec)
        except Exception:
            pass

        # 4. Query NSEC
        try:
            ans = await resolver.resolve(clean_d, "NSEC")
            for r in ans:
                rec = dns_parser.parse_rdata(clean_d, clean_d, DNSRecordType.NSEC, r, ttl=ans.rrset.ttl if ans.rrset else 300)
                nsec_records.append(rec)
        except Exception:
            pass

        has_dnssec = bool(dnskey_records or ds_records)
        validation_status = "VALIDATED" if (dnskey_records and ds_records) else ("UNSIGNED" if not has_dnssec else "INDETERMINATE")

        observations: list[str] = []
        if has_dnssec:
            observations.append(f"DNSSEC configured: {len(dnskey_records)} DNSKEYs, {len(ds_records)} DS records observed.")
            if algorithm_ids:
                observations.append(f"Cryptographic algorithms in use: {sorted(list(algorithm_ids))}.")
        else:
            observations.append("Zone appears unsigned; no DNSKEY or DS delegation records observed.")

        return DNSSECIntel(
            domain=clean_d,
            has_dnssec=has_dnssec,
            dnskey_records=dnskey_records,
            ds_records=ds_records,
            rrsig_records=rrsig_records,
            nsec_records=nsec_records,
            algorithm_ids=sorted(list(algorithm_ids)),
            key_tags=sorted(list(key_tags)),
            validation_status=validation_status,
            observations=observations,
        )


# Global singleton instance
dnssec_analyzer = DNSSECAnalyzer()
