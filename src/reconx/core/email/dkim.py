"""
ReconX Stage 16 — DKIM (DomainKeys Identified Mail) RFC 6376 Selector Discovery & Key Analysis.
Discovers published DKIM public keys across common selectors, decodes public key material,
estimates bit length, and identifies revoked or weak cryptographic configurations.
"""

from __future__ import annotations

import asyncio
import base64
import logging
import re
from typing import Sequence

import dns.asyncresolver
import dns.resolver

from reconx.core.email.models import DKIMKeyInfo

logger = logging.getLogger("reconx.core.email.dkim")

DEFAULT_DKIM_SELECTORS: list[str] = [
    "default",
    "google",
    "k1",
    "k2",
    "k3",
    "s1",
    "s2",
    "s3",
    "selector1",
    "selector2",
    "mail",
    "smtp",
    "dkim",
    "ms",
    "2023",
    "2024",
    "2025",
    "2026",
    "mandrill",
    "sendgrid",
    "zendesk",
    "hubspot",
    "mailchimp",
    "protonmail",
    "zoho",
    "postmark",
]


class DKIMSelectorDiscoveryEngine:
    """Probes and analyzes DKIM selectors and public key cryptographic configurations."""

    def __init__(
        self,
        timeout: float = 3.0,
        nameservers: Sequence[str] | None = None,
        concurrency: int = 10,
    ) -> None:
        self.timeout = timeout
        self.nameservers = list(nameservers) if nameservers else None
        self.concurrency = concurrency

    def _get_resolver(self) -> dns.asyncresolver.Resolver:
        resolver = dns.asyncresolver.Resolver()
        resolver.timeout = self.timeout
        resolver.lifetime = self.timeout
        if self.nameservers:
            resolver.nameservers = list(self.nameservers)
        return resolver

    async def discover_selectors(
        self,
        domain: str,
        selectors: Sequence[str] | None = None,
        max_selectors: int = 30,
    ) -> list[DKIMKeyInfo]:
        """
        Probe candidate selectors for the target domain under <selector>._domainkey.<domain>.
        """
        clean_domain = domain.strip().lower().rstrip(".")
        resolver = self._get_resolver()
        active_selectors = list(selectors or DEFAULT_DKIM_SELECTORS)[:max_selectors]

        sem = asyncio.Semaphore(self.concurrency)

        async def _check_selector(sel: str) -> DKIMKeyInfo | None:
            clean_sel = sel.strip().lower()
            dns_host = f"{clean_sel}._domainkey.{clean_domain}"
            async with sem:
                try:
                    answers = await resolver.resolve(dns_host, "TXT")
                    for rdata in answers:
                        txt = "".join(
                            s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s)
                            for s in getattr(rdata, "strings", [])
                        ).strip()
                        if "v=dkim1" in txt.lower() or "p=" in txt.lower():
                            return self.parse_record(txt, clean_sel, clean_domain, dns_host)
                except Exception:
                    pass
            return None

        tasks = [_check_selector(s) for s in active_selectors]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        found_keys: list[DKIMKeyInfo] = []
        for r in results:
            if isinstance(r, DKIMKeyInfo):
                found_keys.append(r)

        return found_keys

    def parse_record(
        self,
        raw_record: str,
        selector: str,
        domain: str,
        dns_host: str,
    ) -> DKIMKeyInfo:
        """Parse and decode a DKIM DNS TXT record."""
        tags: dict[str, str] = {}
        syntax_errors: list[str] = []

        # Split on semicolons
        parts = [p.strip() for p in raw_record.split(";") if p.strip()]
        for part in parts:
            if "=" in part:
                k, v = part.split("=", 1)
                tags[k.strip().lower()] = v.strip()

        key_type = tags.get("k", "rsa").lower()
        public_key_b64 = tags.get("p", "")
        hash_algs = [h.strip().lower() for h in tags.get("h", "").split(":") if h.strip()]
        notes = tags.get("n", None)

        is_revoked = False
        key_bits: int | None = None

        if "p" in tags:
            if not public_key_b64:
                is_revoked = True
            else:
                # Calculate approximate key bit size from decoded base64 key
                key_bits = self._estimate_key_bits(public_key_b64, key_type)
        else:
            syntax_errors.append("Missing required public key tag 'p='.")

        return DKIMKeyInfo(
            selector=selector,
            domain=domain,
            dns_host=dns_host,
            raw_record=raw_record,
            is_valid=len(syntax_errors) == 0,
            key_type=key_type,
            public_key_base64=public_key_b64 if public_key_b64 else None,
            key_bits_approx=key_bits,
            is_revoked=is_revoked,
            hash_algorithms=hash_algs,
            notes=notes,
            syntax_errors=syntax_errors,
        )

    def _estimate_key_bits(self, base64_str: str, key_type: str) -> int | None:
        """Estimate the key bit size from the base64-encoded public key bytes."""
        try:
            # Clean possible spaces or linebreaks and fix padding
            clean_b64 = re.sub(r"\s+", "", base64_str)
            rem = len(clean_b64) % 4
            if rem:
                clean_b64 += "=" * (4 - rem)
            raw_bytes = base64.b64decode(clean_b64)
            byte_len = len(raw_bytes)

            if key_type == "rsa":
                # Typical SubjectPublicKeyInfo / PKCS#1 DER wrappers add ~24-40 bytes of ASN.1 overhead
                # 1024-bit modulus is 128 bytes, total DER is ~140-162 bytes
                # 2048-bit modulus is 256 bytes, total DER is ~270-294 bytes
                # 4096-bit modulus is 512 bytes, total DER is ~526-550 bytes
                if 120 <= byte_len <= 180:
                    return 1024
                elif 250 <= byte_len <= 320:
                    return 2048
                elif 500 <= byte_len <= 600:
                    return 4096
                elif 60 <= byte_len <= 100:
                    return 512
                # Fallback estimate: (byte_len - 30) * 8 rounded to nearest 256
                est = max(512, (byte_len - 28) * 8)
                return int(round(est / 256.0) * 256)
            elif key_type == "ed25519":
                return 256
            return byte_len * 8
        except Exception:
            return None


# Global singleton instance
dkim_selector_discovery_engine = DKIMSelectorDiscoveryEngine()
