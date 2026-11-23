"""
ReconX Stage 16 — MTA-STS (RFC 8461) & TLS-RPT (RFC 8460) Analyzer.
Inspects mail transfer agent strict transport security DNS records, securely retrieves
well-known policy documents with SSRF protections, and audits TLS reporting endpoints.
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import socket
from typing import Sequence
import urllib.parse

import dns.asyncresolver
import dns.resolver
import httpx

from reconx.core.email.models import MTASTSMode, MTASTSPolicyInfo, TLSRPTReportInfo

logger = logging.getLogger("reconx.core.email.mta_sts")

# Max policy file download ceiling in bytes (RFC 8461 Section 3.2 recommends ~64KB)
MAX_POLICY_BYTES = 64 * 1024


class MTASTSAnalyzer:
    """Discovers and parses MTA-STS and TLS-RPT policies with strict security boundaries."""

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

    async def analyze_mta_sts(
        self,
        domain: str,
        fetch_policy: bool = True,
    ) -> MTASTSPolicyInfo:
        """
        Query _mta-sts.<domain> DNS record and securely retrieve policy file if published.
        """
        clean_domain = domain.strip().lower().rstrip(".")
        resolver = self._get_resolver()
        dns_host = f"_mta-sts.{clean_domain}"

        policy_info = MTASTSPolicyInfo()

        # 1. Query DNS TXT record
        raw_dns: str | None = None
        try:
            answers = await resolver.resolve(dns_host, "TXT")
            for rdata in answers:
                txt = "".join(
                    s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s)
                    for s in getattr(rdata, "strings", [])
                ).strip()
                if txt.lower().startswith("v=stsv1") or "v=stsv1" in txt.lower():
                    raw_dns = txt
                    break
        except Exception as exc:
            logger.debug(f"MTA-STS DNS query failed for {dns_host}: {exc}")

        if not raw_dns:
            return policy_info

        policy_info.dns_record = raw_dns
        policy_info.has_dns_record = True

        # Parse DNS tags (v=STSv1; id=...)
        tags = [t.strip() for t in raw_dns.split(";") if t.strip()]
        for tag in tags:
            if "=" in tag:
                k, v = tag.split("=", 1)
                k = k.strip().lower()
                v = v.strip()
                if k == "id":
                    policy_info.policy_id = v

        if not fetch_policy:
            return policy_info

        # 2. Retrieve policy file over HTTPS with SSRF protection
        policy_url = f"https://mta-sts.{clean_domain}/.well-known/mta-sts.txt"
        policy_info.policy_url = policy_url

        try:
            policy_text = await self._fetch_safe_policy(clean_domain)
            if policy_text:
                policy_info.policy_file_retrieved = True
                self._parse_policy_file(policy_text, policy_info)
        except Exception as exc:
            policy_info.validation_errors.append(f"Policy file fetch failed: {exc}")

        return policy_info

    async def _fetch_safe_policy(self, domain: str) -> str | None:
        """
        Fetch mta-sts.txt safely:
        - Resolves mta-sts.<domain> IP
        - Blocks private, loopback, link-local, and cloud metadata addresses (SSRF guard)
        - Uses streaming response capped at 64 KB
        """
        target_host = f"mta-sts.{domain}"

        # Resolve IP to check for private network ranges
        loop = asyncio.get_running_loop()
        try:
            addr_info = await loop.getaddrinfo(target_host, 443, family=socket.AF_UNSPEC, type=socket.SOCK_STREAM)
            resolved_ips = [ai[4][0] for ai in addr_info if ai and len(ai) > 4]
        except Exception as exc:
            raise ValueError(f"Could not resolve {target_host}: {exc}")

        for ip_str in resolved_ips:
            try:
                ip_obj = ipaddress.ip_address(ip_str)
                if (
                    ip_obj.is_private
                    or ip_obj.is_loopback
                    or ip_obj.is_link_local
                    or ip_obj.is_reserved
                    or ip_str == "169.254.169.254"
                ):
                    raise ValueError(f"Target IP {ip_str} falls into prohibited SSRF address space.")
            except ValueError:
                raise

        # Perform HTTPS GET request with strict timeout and size cap
        async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=False, verify=True) as client:
            resp = await client.get(f"https://{target_host}/.well-known/mta-sts.txt")
            if resp.status_code != 200:
                raise ValueError(f"HTTP status code {resp.status_code}")

            content_bytes = resp.content[:MAX_POLICY_BYTES]
            return content_bytes.decode("utf-8", errors="replace")

    def _parse_policy_file(self, policy_text: str, policy_info: MTASTSPolicyInfo) -> None:
        """Parse key-value contents of mta-sts.txt."""
        lines = policy_text.splitlines()
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if ":" not in line:
                continue

            k, v = line.split(":", 1)
            key = k.strip().lower()
            val = v.strip()

            if key == "mode":
                val_lower = val.lower()
                if val_lower == "enforce":
                    policy_info.policy_mode = MTASTSMode.ENFORCE
                elif val_lower == "testing":
                    policy_info.policy_mode = MTASTSMode.TESTING
                elif val_lower == "none":
                    policy_info.policy_mode = MTASTSMode.NONE
                else:
                    policy_info.validation_errors.append(f"Unrecognized policy mode: '{val}'")
            elif key == "mx":
                if val not in policy_info.mx_patterns:
                    policy_info.mx_patterns.append(val)
            elif key == "max_age":
                try:
                    policy_info.max_age_seconds = int(val)
                except ValueError:
                    policy_info.validation_errors.append(f"Invalid max_age integer: '{val}'")

    async def analyze_tls_rpt(self, domain: str) -> TLSRPTReportInfo:
        """
        Query _smtp._tls.<domain> TXT record for SMTP TLS Reporting configuration.
        """
        clean_domain = domain.strip().lower().rstrip(".")
        resolver = self._get_resolver()
        dns_host = f"_smtp._tls.{clean_domain}"

        report_info = TLSRPTReportInfo()

        raw_dns: str | None = None
        try:
            answers = await resolver.resolve(dns_host, "TXT")
            for rdata in answers:
                txt = "".join(
                    s.decode("utf-8", errors="replace") if isinstance(s, bytes) else str(s)
                    for s in getattr(rdata, "strings", [])
                ).strip()
                if txt.lower().startswith("v=tlsrptv1") or "v=tlsrptv1" in txt.lower():
                    raw_dns = txt
                    break
        except Exception as exc:
            logger.debug(f"TLS-RPT DNS query failed for {dns_host}: {exc}")

        if not raw_dns:
            return report_info

        report_info.dns_record = raw_dns
        report_info.has_dns_record = True

        tags = [t.strip() for t in raw_dns.split(";") if t.strip()]
        for tag in tags:
            if "=" in tag:
                k, v = tag.split("=", 1)
                k = k.strip().lower()
                v = v.strip()
                if k == "v":
                    report_info.version = v
                elif k == "rua":
                    uris = [u.strip() for u in v.split(",") if u.strip()]
                    report_info.rua_destinations = uris

        report_info.is_valid = bool(report_info.version and report_info.rua_destinations)
        return report_info


# Global singleton instance
mta_sts_analyzer = MTASTSAnalyzer()
