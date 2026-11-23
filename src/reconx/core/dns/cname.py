"""
ReconX Stage 12 — Bounded CNAME Chain & Alias Hierarchy Analyzer.
Traces CNAME redirection hierarchies, detects circular loops,
preserves link-by-link TTLs, and identifies final canonical endpoints.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Sequence

from reconx.core.dns.models import CNAMEChain, CNAMELink

logger = logging.getLogger("reconx.core.dns.cname")


class CNAMEChainAnalyzer:
    """Analyzes CNAME redirection chains with bounded recursion and loop detection."""

    def __init__(self, max_depth: int = 10) -> None:
        self.max_depth = max(1, min(20, max_depth))

    async def trace_chain(
        self,
        hostname: str,
        nameservers: Sequence[str] | None = None,
        timeout: float = 3.0,
        max_depth: int | None = None,
    ) -> CNAMEChain:
        """
        Recursively trace CNAME aliases for a hostname up to max_depth.
        Detects circular loops and resolves the final target to IP addresses.
        """
        effective_max_depth = max_depth if max_depth is not None else self.max_depth
        clean_initial = hostname.strip().lower().rstrip(".")
        current = clean_initial
        chain_links: list[CNAMELink] = []
        visited: set[str] = {clean_initial}
        has_loop = False
        is_unresolved = False
        final_target = clean_initial

        import dns.asyncresolver
        import dns.resolver

        resolver = dns.asyncresolver.Resolver()
        resolver.timeout = timeout
        resolver.lifetime = timeout
        if nameservers:
            resolver.nameservers = list(nameservers)

        depth = 0
        while depth < effective_max_depth:
            depth += 1
            try:
                ans = await resolver.resolve(current, "CNAME")
                if not ans:
                    break
                target = str(ans[0].target).strip().lower().rstrip(".")
                ttl = ans.rrset.ttl if ans.rrset else 300

                link = CNAMELink(
                    source=current,
                    target=target,
                    ttl=ttl,
                    link_order=depth,
                )
                chain_links.append(link)

                if target in visited:
                    has_loop = True
                    final_target = target
                    break

                visited.add(target)
                current = target
                final_target = target

            except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
                # No more CNAMEs or unresolvable
                break
            except Exception as exc:
                logger.debug(f"Error tracing CNAME for '{current}': {exc}")
                is_unresolved = True
                break

        # Resolve final canonical target to IPs
        resolved_ips: list[str] = []
        try:
            a_ans = await resolver.resolve(final_target, "A")
            for r in a_ans:
                ip = str(r).strip()
                if ip and ip not in resolved_ips:
                    resolved_ips.append(ip)
        except Exception:
            pass

        try:
            aaaa_ans = await resolver.resolve(final_target, "AAAA")
            for r in aaaa_ans:
                ip = str(r).strip()
                if ip and ip not in resolved_ips:
                    resolved_ips.append(ip)
        except Exception:
            pass

        if not resolved_ips and len(chain_links) > 0:
            is_unresolved = True

        return CNAMEChain(
            initial_hostname=clean_initial,
            chain=chain_links,
            final_target=final_target if chain_links else None,
            resolved_ips=resolved_ips,
            depth=len(chain_links),
            has_loop=has_loop,
            is_unresolved=is_unresolved,
        )

    trace_cname_chain = trace_chain


# Global singleton instance
cname_analyzer = CNAMEChainAnalyzer()
