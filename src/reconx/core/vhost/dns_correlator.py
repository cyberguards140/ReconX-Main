"""ReconX Stage 29 — DNS and IP Virtual Host Correlator.

Maps candidate hostnames to resolved IPv4 and IPv6 addresses, correlates shared-IP
hosting patterns, tracks CNAME alias relationships, and verifies whether hostnames
point directly to the target network infrastructure.
"""

from __future__ import annotations

import asyncio
import logging
import socket
from typing import Dict, List, Optional, Set
from pydantic import BaseModel, Field

logger = logging.getLogger("reconx.core.vhost.dns_correlator")


class DnsCorrelationRecord(BaseModel):
    """DNS resolution and shared IP correlation record for a candidate hostname."""
    hostname: str
    ipv4_addresses: List[str] = Field(default_factory=list)
    ipv6_addresses: List[str] = Field(default_factory=list)
    cnames: List[str] = Field(default_factory=list)
    is_resolved: bool = False
    matches_target_ip: bool = False
    shared_with_hostnames: List[str] = Field(default_factory=list)
    error: Optional[str] = None


class VirtualHostDnsCorrelator:
    """Correlates candidate hostnames with target IP addresses via DNS resolution."""

    def __init__(self, target_ip: Optional[str] = None, timeout: float = 5.0):
        self.target_ip = target_ip.strip() if target_ip else None
        self.timeout = timeout

    async def resolve_hostname(self, hostname: str) -> DnsCorrelationRecord:
        """Asynchronously resolve A, AAAA, and canonical name for a candidate hostname."""
        record = DnsCorrelationRecord(hostname=hostname)
        loop = asyncio.get_running_loop()

        def _sync_resolve():
            ips_v4 = []
            ips_v6 = []
            cname = None
            try:
                # getaddrinfo resolves both IPv4 and IPv6
                addr_info = socket.getaddrinfo(hostname, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
                for family, _, _, canonname, sockaddr in addr_info:
                    ip = sockaddr[0]
                    if family == socket.AF_INET and ip not in ips_v4:
                        ips_v4.append(ip)
                    elif family == socket.AF_INET6 and ip not in ips_v6:
                        ips_v6.append(ip)
                    if canonname and not cname and canonname.lower() != hostname.lower():
                        cname = canonname
            except socket.gaierror as e:
                return ips_v4, ips_v6, cname, str(e)
            except Exception as e:
                return ips_v4, ips_v6, cname, str(e)

            return ips_v4, ips_v6, cname, None

        try:
            v4, v6, cname, err = await asyncio.wait_for(
                loop.run_in_executor(None, _sync_resolve),
                timeout=self.timeout
            )
            record.ipv4_addresses = v4
            record.ipv6_addresses = v6
            if cname:
                record.cnames.append(cname)
            record.is_resolved = bool(v4 or v6)
            record.error = err

            if self.target_ip:
                all_ips = set(v4 + v6)
                record.matches_target_ip = self.target_ip in all_ips

        except asyncio.TimeoutError:
            record.error = f"DNS resolution timed out after {self.timeout}s"
        except Exception as e:
            record.error = f"DNS error: {str(e)}"

        return record

    async def correlate_candidates(
        self,
        hostnames: List[str],
        concurrency: int = 10
    ) -> Dict[str, DnsCorrelationRecord]:
        """Resolve a batch of candidate hostnames and correlate shared IP groupings."""
        semaphore = asyncio.Semaphore(concurrency)

        async def _bounded_resolve(host: str) -> DnsCorrelationRecord:
            async with semaphore:
                return await self.resolve_hostname(host)

        tasks = [_bounded_resolve(h) for h in hostnames]
        results = await asyncio.gather(*tasks, return_exceptions=False)

        records_map: Dict[str, DnsCorrelationRecord] = {r.hostname: r for r in results}

        # Build IP -> Hostnames map to identify shared IP hosting
        ip_to_hosts: Dict[str, Set[str]] = {}
        for r in results:
            for ip in (r.ipv4_addresses + r.ipv6_addresses):
                if ip not in ip_to_hosts:
                    ip_to_hosts[ip] = set()
                ip_to_hosts[ip].add(r.hostname)

        # Cross-annotate shared hostnames
        for r in results:
            shared: Set[str] = set()
            for ip in (r.ipv4_addresses + r.ipv6_addresses):
                for other_host in ip_to_hosts.get(ip, set()):
                    if other_host != r.hostname:
                        shared.add(other_host)
            r.shared_with_hostnames = sorted(list(shared))

        return records_map
