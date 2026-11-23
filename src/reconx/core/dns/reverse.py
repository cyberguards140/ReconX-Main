"""
ReconX Stage 12 — Reverse DNS (PTR) Intelligence Analyzer.
Performs scoped reverse DNS lookups for IPv4 and IPv6 addresses,
verifies target scope restrictions, and provides optional Forward-Confirmed reverse verification.
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import time
from typing import Sequence

from reconx.core.dns.models import DNSResponseCode, ReverseDNSIntel
from reconx.core.scope import is_restricted_target_address

logger = logging.getLogger("reconx.core.dns.reverse")


class ReverseDNSAnalyzer:
    """Performs scoped reverse DNS lookups with forward-confirmation checks."""

    async def lookup(
        self,
        ip_str: str,
        nameservers: Sequence[str] | None = None,
        timeout: float = 3.0,
        verify_forward: bool = True,
    ) -> ReverseDNSIntel:
        """
        Execute PTR reverse lookup for an IPv4 or IPv6 address.
        """
        clean_ip = ip_str.strip()
        start = time.perf_counter()

        # 1. Scope restriction validation
        if is_restricted_target_address(clean_ip):
            return ReverseDNSIntel(
                ip_address=clean_ip,
                ip_version=4 if ":" not in clean_ip else 6,
                reverse_pointer="",
                ptr_records=[],
                status=DNSResponseCode.REFUSED,
            )

        # 2. Parse IP address and build reverse pointer
        try:
            ip_obj = ipaddress.ip_address(clean_ip)
            rev_name = ip_obj.reverse_pointer
            ip_ver = ip_obj.version
        except ValueError:
            return ReverseDNSIntel(
                ip_address=clean_ip,
                ip_version=4,
                reverse_pointer="",
                ptr_records=[],
                status=DNSResponseCode.FORMERR,
            )

        import dns.asyncresolver
        import dns.resolver

        resolver = dns.asyncresolver.Resolver()
        resolver.timeout = timeout
        resolver.lifetime = timeout
        if nameservers:
            resolver.nameservers = list(nameservers)

        ptr_records: list[str] = []
        status = DNSResponseCode.NOERROR

        try:
            ans = await resolver.resolve(rev_name, "PTR")
            for r in ans:
                target = str(r.target).strip().lower().rstrip(".")
                if target and target not in ptr_records:
                    ptr_records.append(target)
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            status = DNSResponseCode.NXDOMAIN
        except dns.resolver.Timeout:
            status = DNSResponseCode.TIMEOUT
        except Exception:
            status = DNSResponseCode.ERROR

        # 3. Optional Forward-Confirmed reverse DNS (FCrDNS)
        forward_confirmed: bool | None = None
        if verify_forward and ptr_records:
            forward_confirmed = False
            for ptr_host in ptr_records:
                try:
                    q_type = "AAAA" if ip_ver == 6 else "A"
                    f_ans = await resolver.resolve(ptr_host, q_type)
                    for r in f_ans:
                        if str(r).strip() == clean_ip:
                            forward_confirmed = True
                            break
                    if forward_confirmed:
                        break
                except Exception:
                    pass

        elapsed_ms = (time.perf_counter() - start) * 1000.0

        return ReverseDNSIntel(
            ip_address=clean_ip,
            ip_version=ip_ver,
            reverse_pointer=rev_name,
            ptr_records=ptr_records,
            forward_confirmed=forward_confirmed,
            resolver=resolver.nameservers[0] if resolver.nameservers else "system",
            duration_ms=round(elapsed_ms, 2),
            status=status,
        )


# Global singleton instance
reverse_dns_analyzer = ReverseDNSAnalyzer()
