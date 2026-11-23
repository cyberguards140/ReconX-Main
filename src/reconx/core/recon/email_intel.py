"""ReconX Email Security & Mail Infrastructure Reconnaissance Subsystem.

Performs passive DNS-based inspection of email security controls:
- MX record resolution and mail routing topology
- SPF (Sender Policy Framework) parsing, lookup limits, and qualifier evaluation
- DMARC policy parsing, alignment enforcement, and reporting endpoints
- DKIM (DomainKeys Identified Mail) common selector probing and key analysis

All operations are strictly non-intrusive DNS queries. No email is sent or exploited.
All observations are labeled with factual classification and explicit status:
OBSERVED, MISSING, or MALFORMED.
"""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime, timezone
from typing import Any

import dns.asyncresolver
import dns.resolver

logger = logging.getLogger("reconx.core.recon.email_intel")

COMMON_DKIM_SELECTORS = [
    "default",
    "google",
    "mail",
    "k1",
    "s1",
    "s2",
    "selector1",
    "selector2",
    "smtp",
    "dkim",
    "ms",
    "2023",
    "2024",
    "2025",
    "2026",
]


class EmailSecurityParser:
    """Parses raw DNS text records for SPF, DMARC, and DKIM into structured metadata."""

    @staticmethod
    def parse_spf(record: str) -> dict[str, Any]:
        """Parse an SPF TXT record into mechanisms, lookups, and all qualifier.
        
        Distinguishes between valid records (status: OBSERVED) and invalid syntax (status: MALFORMED).
        """
        stripped = record.strip()
        parts = stripped.split()
        version = parts[0] if parts and parts[0].lower().startswith("v=") else None

        if not version or version.lower() != "v=spf1":
            return {
                "classification": "FACTUAL_DNS_OBSERVATION",
                "status": "MALFORMED",
                "error_detail": f"Record does not start with valid 'v=spf1' identifier: {version or 'empty'}",
                "version": version,
                "raw_record": record,
                "mechanisms": parts[1:] if len(parts) > 1 else [],
                "includes": [],
                "ip4_blocks": [],
                "ip6_blocks": [],
                "dns_lookup_count": 0,
                "exceeds_rfc_limit": False,
                "all_qualifier": None,
                "policy_strength": "INVALID",
            }

        mechanisms: list[str] = []
        includes: list[str] = []
        ip4_blocks: list[str] = []
        ip6_blocks: list[str] = []
        lookups = 0
        all_mech: str | None = None
        syntax_errors: list[str] = []

        lookup_prefixes = ["include", "a", "mx", "ptr", "exists", "redirect"]

        for part in parts[1:]:
            lower_part = part.lower()
            mechanisms.append(part)
            if lower_part.endswith("all"):
                if all_mech is not None and all_mech != lower_part:
                    syntax_errors.append(f"Multiple conflicting 'all' qualifiers found: {all_mech} and {lower_part}")
                all_mech = lower_part
                continue
            elif lower_part.startswith("include:"):
                inc_domain = lower_part.split(":", 1)[1]
                if not inc_domain:
                    syntax_errors.append("Empty include domain in mechanism")
                else:
                    includes.append(inc_domain)
            elif lower_part.startswith("ip4:"):
                ip4_blocks.append(part.split(":", 1)[1])
                continue
            elif lower_part.startswith("ip6:"):
                ip6_blocks.append(part.split(":", 1)[1])
                continue

            for prefix in lookup_prefixes:
                if (
                    lower_part == prefix
                    or lower_part.startswith(f"{prefix}:")
                    or lower_part.startswith(f"{prefix}/")
                    or (
                        prefix in ["a", "mx", "ptr"]
                        and (
                            lower_part in [f"+{prefix}", f"-{prefix}", f"~{prefix}", f"?{prefix}"]
                            or lower_part.startswith(f"+{prefix}:")
                            or lower_part.startswith(f"-{prefix}:")
                            or lower_part.startswith(f"~{prefix}:")
                            or lower_part.startswith(f"?{prefix}:")
                            or lower_part.startswith(f"+{prefix}/")
                            or lower_part.startswith(f"-{prefix}/")
                            or lower_part.startswith(f"~{prefix}/")
                            or lower_part.startswith(f"?{prefix}/")
                        )
                    )
                ):
                    lookups += 1
                    break

        strength = "NEUTRAL"
        if all_mech == "-all":
            strength = "STRICT_HARDFAIL"
        elif all_mech == "~all":
            strength = "SOFTFAIL"
        elif all_mech in ("+all", "?all"):
            strength = "PERMISSIVE"

        status = "MALFORMED" if syntax_errors else "OBSERVED"
        error_detail = "; ".join(syntax_errors) if syntax_errors else None

        return {
            "classification": "FACTUAL_DNS_OBSERVATION",
            "status": status,
            "error_detail": error_detail,
            "version": version,
            "raw_record": record,
            "mechanisms": mechanisms,
            "includes": includes,
            "ip4_blocks": ip4_blocks,
            "ip6_blocks": ip6_blocks,
            "dns_lookup_count": lookups,
            "exceeds_rfc_limit": lookups > 10,
            "all_qualifier": all_mech,
            "policy_strength": strength if status == "OBSERVED" else "INVALID",
        }

    @staticmethod
    def parse_dmarc(record: str) -> dict[str, Any]:
        """Parse a DMARC TXT record into policy rules and reporting endpoints.
        
        Requires v=DMARC1 and p= tag per RFC 7489; sets status: MALFORMED if missing or invalid.
        """
        parts = [p.strip() for p in record.split(";")]
        tags: dict[str, str] = {}
        for p in parts:
            if not p:
                continue
            kv = p.split("=", 1)
            if len(kv) == 2:
                tags[kv[0].strip().lower()] = kv[1].strip()

        version = tags.get("v")
        policy = tags.get("p")
        syntax_errors: list[str] = []

        if not version or version.upper() != "DMARC1":
            syntax_errors.append(f"Invalid or missing DMARC version tag (expected 'v=DMARC1', got '{version}')")
        if not policy:
            syntax_errors.append("Missing required 'p=' policy tag in DMARC record")
        elif policy.lower() not in ("none", "quarantine", "reject"):
            syntax_errors.append(f"Invalid policy value '{policy}' (must be none, quarantine, or reject)")

        policy_lower = policy.lower() if policy else "none"
        subdomain_policy = tags.get("sp", policy_lower).lower()

        rua_raw = tags.get("rua", "")
        ruf_raw = tags.get("ruf", "")
        rua_uris = [u.strip() for u in rua_raw.split(",") if u.strip()]
        ruf_uris = [u.strip() for u in ruf_raw.split(",") if u.strip()]

        pct_val = 100
        try:
            if "pct" in tags:
                pct_val = int(tags["pct"])
        except ValueError:
            syntax_errors.append(f"Invalid pct tag value: '{tags.get('pct')}'")

        status = "MALFORMED" if syntax_errors else "OBSERVED"
        error_detail = "; ".join(syntax_errors) if syntax_errors else None

        strength = "MONITORING_ONLY"
        if status == "MALFORMED":
            strength = "INVALID"
        elif policy_lower == "reject":
            strength = "STRICT_REJECT"
        elif policy_lower == "quarantine":
            strength = "QUARANTINE"

        return {
            "classification": "FACTUAL_DNS_OBSERVATION",
            "status": status,
            "error_detail": error_detail,
            "version": version or "DMARC1",
            "raw_record": record,
            "policy": policy_lower,
            "subdomain_policy": subdomain_policy,
            "percentage": pct_val,
            "rua_reporting_uris": rua_uris,
            "ruf_forensic_uris": ruf_uris,
            "alignment_spf": tags.get("aspf", "r").lower(),
            "alignment_dkim": tags.get("adkim", "r").lower(),
            "policy_strength": strength,
        }

    @staticmethod
    def parse_dkim(record: str, selector: str) -> dict[str, Any]:
        """Parse a DKIM public key record.
        
        Requires p= tag; sets status: MALFORMED if missing or base64 decoding fails.
        """
        parts = [p.strip() for p in record.split(";")]
        tags: dict[str, str] = {}
        for p in parts:
            if not p:
                continue
            kv = p.split("=", 1)
            if len(kv) == 2:
                tags[kv[0].strip().lower()] = kv[1].strip()

        version = tags.get("v")
        pubkey = tags.get("p")
        syntax_errors: list[str] = []

        if version and version.upper() != "DKIM1":
            syntax_errors.append(f"Invalid DKIM version '{version}' (expected DKIM1)")

        if pubkey is None:
            syntax_errors.append("Missing required 'p=' public key tag")

        key_bits = None
        if pubkey:
            import base64
            try:
                padded = pubkey + "=" * ((4 - len(pubkey) % 4) % 4)
                raw_bytes = base64.b64decode(padded)
                key_bits = len(raw_bytes) * 8
            except Exception as e:
                syntax_errors.append(f"Public key base64 decoding error: {e}")

        status = "MALFORMED" if syntax_errors else "OBSERVED"
        error_detail = "; ".join(syntax_errors) if syntax_errors else None

        return {
            "classification": "FACTUAL_DNS_OBSERVATION",
            "status": status,
            "error_detail": error_detail,
            "selector": selector,
            "version": version or "DKIM1",
            "key_type": tags.get("k", "rsa").lower(),
            "has_public_key": bool(pubkey),
            "key_bits_approx": key_bits,
            "notes": tags.get("n", None),
        }


class EmailIntelligenceEngine:
    """Discovers and evaluates mail server infrastructure and DNS security controls."""

    def __init__(self, nameservers: list[str] | None = None, timeout: float = 3.0):
        self.resolver = dns.asyncresolver.Resolver()
        self.resolver.lifetime = timeout
        if nameservers:
            self.resolver.nameservers = nameservers

    async def analyze_domain(
        self,
        domain: str,
        selectors: list[str] | None = None,
    ) -> dict[str, Any]:
        """Perform comprehensive email infrastructure & security posture reconnaissance."""
        clean_domain = domain.strip().lower()
        if clean_domain.startswith("http://") or clean_domain.startswith("https://"):
            from urllib.parse import urlsplit
            clean_domain = urlsplit(clean_domain).hostname or clean_domain

        report: dict[str, Any] = {
            "classification": "FACTUAL_DNS_OBSERVATION",
            "domain": clean_domain,
            "scanned_at": datetime.now(timezone.utc).isoformat(),
            "mx_records": [],
            "mx": {
                "classification": "FACTUAL_DNS_OBSERVATION",
                "status": "MISSING",
                "count": 0,
                "records": [],
            },
            "spf": {
                "classification": "FACTUAL_DNS_OBSERVATION",
                "found": False,
                "status": "MISSING",
                "data": None,
            },
            "dmarc": {
                "classification": "FACTUAL_DNS_OBSERVATION",
                "found": False,
                "status": "MISSING",
                "data": None,
            },
            "dkim": {
                "classification": "FACTUAL_DNS_OBSERVATION",
                "status": "MISSING",
                "selectors_tested": 0,
                "found_records": [],
            },
            "posture_summary": {
                "has_mx": False,
                "has_spf": False,
                "has_dmarc": False,
                "has_dkim": False,
                "spf_status": "MISSING",
                "dmarc_status": "MISSING",
                "dkim_status": "MISSING",
                "mx_status": "MISSING",
                "overall_status": "UNCONFIGURED",
            },
        }

        # 1. Resolve MX Records
        mx_records = await self._resolve_mx(clean_domain)
        report["mx_records"] = mx_records
        report["mx"] = {
            "classification": "FACTUAL_DNS_OBSERVATION",
            "status": "OBSERVED" if mx_records else "MISSING",
            "count": len(mx_records),
            "records": mx_records,
        }
        report["posture_summary"]["has_mx"] = len(mx_records) > 0
        report["posture_summary"]["mx_status"] = "OBSERVED" if mx_records else "MISSING"

        # 2. Resolve SPF
        spf_data = await self._resolve_spf(clean_domain)
        if spf_data:
            report["spf"] = {
                "classification": "FACTUAL_DNS_OBSERVATION",
                "found": True,
                "status": spf_data.get("status", "OBSERVED"),
                "data": spf_data,
            }
            report["posture_summary"]["has_spf"] = spf_data.get("status") == "OBSERVED"
            report["posture_summary"]["spf_status"] = spf_data.get("status", "OBSERVED")
        else:
            report["spf"] = {
                "classification": "FACTUAL_DNS_OBSERVATION",
                "found": False,
                "status": "MISSING",
                "data": None,
            }
            report["posture_summary"]["spf_status"] = "MISSING"

        # 3. Resolve DMARC
        dmarc_data = await self._resolve_dmarc(clean_domain)
        if dmarc_data:
            report["dmarc"] = {
                "classification": "FACTUAL_DNS_OBSERVATION",
                "found": True,
                "status": dmarc_data.get("status", "OBSERVED"),
                "data": dmarc_data,
            }
            report["posture_summary"]["has_dmarc"] = dmarc_data.get("status") == "OBSERVED"
            report["posture_summary"]["dmarc_status"] = dmarc_data.get("status", "OBSERVED")
        else:
            report["dmarc"] = {
                "classification": "FACTUAL_DNS_OBSERVATION",
                "found": False,
                "status": "MISSING",
                "data": None,
            }
            report["posture_summary"]["dmarc_status"] = "MISSING"

        # 4. Probe DKIM Selectors
        active_selectors = selectors or COMMON_DKIM_SELECTORS
        dkim_records = await self._probe_dkim(clean_domain, active_selectors)
        valid_dkim = [r for r in dkim_records if r.get("status") == "OBSERVED"]
        report["dkim"]["selectors_tested"] = len(active_selectors)
        report["dkim"]["found_records"] = dkim_records
        report["dkim"]["status"] = "OBSERVED" if valid_dkim else ("MALFORMED" if dkim_records else "MISSING")
        report["posture_summary"]["has_dkim"] = len(valid_dkim) > 0
        report["posture_summary"]["dkim_status"] = report["dkim"]["status"]

        # Overall Status
        has_mx = report["posture_summary"]["has_mx"]
        has_spf = report["posture_summary"]["has_spf"]
        has_dmarc = report["posture_summary"]["has_dmarc"]
        has_dkim = report["posture_summary"]["has_dkim"]

        if report["spf"]["status"] == "MALFORMED" or report["dmarc"]["status"] == "MALFORMED":
            report["posture_summary"]["overall_status"] = "MALFORMED_CONFIG"
        elif has_spf and has_dmarc and has_dkim:
            report["posture_summary"]["overall_status"] = "COMPREHENSIVE"
        elif has_spf and has_dmarc:
            report["posture_summary"]["overall_status"] = "PROTECTED"
        elif has_spf or has_dmarc:
            report["posture_summary"]["overall_status"] = "PARTIAL"
        elif has_mx:
            report["posture_summary"]["overall_status"] = "EXPOSED"
        else:
            report["posture_summary"]["overall_status"] = "UNCONFIGURED"

        return report

    async def _resolve_mx(self, domain: str) -> list[dict[str, Any]]:
        results = []
        try:
            answers = await self.resolver.resolve(domain, "MX")
            for rdata in answers:
                results.append({
                    "classification": "FACTUAL_DNS_OBSERVATION",
                    "status": "OBSERVED",
                    "preference": rdata.preference,
                    "exchange": str(rdata.exchange).rstrip("."),
                })
            results.sort(key=lambda x: x["preference"])
        except Exception:
            pass
        return results

    async def _resolve_spf(self, domain: str) -> dict[str, Any] | None:
        spf_candidates = []
        try:
            answers = await self.resolver.resolve(domain, "TXT")
            for rdata in answers:
                txt = "".join(s.decode("utf-8", errors="replace") for s in rdata.strings)
                if txt.lower().startswith("v=spf1"):
                    spf_candidates.append(txt)
                elif "v=spf" in txt.lower():
                    spf_candidates.append(txt)
            if len(spf_candidates) > 1:
                # Multiple SPF records is an RFC 7208 Section 3.2 violation
                parsed = EmailSecurityParser.parse_spf(spf_candidates[0])
                parsed["status"] = "MALFORMED"
                parsed["error_detail"] = (
                    f"Domain publishes {len(spf_candidates)} multiple SPF records "
                    "(RFC 7208 Section 3.2 prohibits multiple SPF records on a single domain)"
                )
                parsed["policy_strength"] = "INVALID"
                return parsed
            elif len(spf_candidates) == 1:
                return EmailSecurityParser.parse_spf(spf_candidates[0])
        except Exception:
            pass
        return None

    async def _resolve_dmarc(self, domain: str) -> dict[str, Any] | None:
        try:
            dmarc_host = f"_dmarc.{domain}"
            answers = await self.resolver.resolve(dmarc_host, "TXT")
            for rdata in answers:
                txt = "".join(s.decode("utf-8", errors="replace") for s in rdata.strings)
                if txt.lower().startswith("v=dmarc1") or "dmarc1" in txt.lower():
                    return EmailSecurityParser.parse_dmarc(txt)
        except Exception:
            pass
        return None

    async def _probe_dkim(self, domain: str, selectors: list[str]) -> list[dict[str, Any]]:
        found = []

        async def check_sel(sel: str):
            dkim_host = f"{sel}._domainkey.{domain}"
            try:
                answers = await self.resolver.resolve(dkim_host, "TXT")
                for rdata in answers:
                    txt = "".join(s.decode("utf-8", errors="replace") for s in rdata.strings)
                    if "v=dkim1" in txt.lower() or "p=" in txt.lower():
                        return EmailSecurityParser.parse_dkim(txt, sel)
            except Exception:
                pass
            return None

        tasks = [check_sel(s) for s in selectors]
        res = await asyncio.gather(*tasks)
        for r in res:
            if r:
                found.append(r)
        return found
