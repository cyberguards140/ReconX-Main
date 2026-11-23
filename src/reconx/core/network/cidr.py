"""
ReconX Stage 14 — CIDR Network Range Intelligence & Aggregation Engine.
Handles prefix normalization, containment, overlap detection, prefix summarization,
and longest-prefix matching without expanding large networks into memory.
"""

from __future__ import annotations

import ipaddress
import logging
from typing import Optional

from reconx.core.network.models import CIDRInfo, IPVersion

logger = logging.getLogger("reconx.core.network.cidr")


class CIDRService:
    """Provides authoritative CIDR block analysis, containment verification, and summarization."""

    @staticmethod
    def parse_cidr(cidr_str: str) -> Optional[CIDRInfo]:
        """
        Normalize and calculate network properties for a CIDR prefix string.
        """
        clean = (cidr_str or "").strip()
        if not clean:
            return None

        try:
            net = ipaddress.ip_network(clean, strict=False)
        except ValueError as exc:
            logger.debug("Failed to parse CIDR %s: %exc", clean, exc)
            return None

        version = IPVersion.IPV4 if net.version == 4 else IPVersion.IPV6
        broadcast = str(net.broadcast_address) if net.version == 4 else None

        total = net.num_addresses
        if net.version == 4:
            if net.prefixlen == 32:
                usable = 1
            elif net.prefixlen == 31:
                usable = 2
            else:
                usable = max(0, total - 2)
        else:
            if net.prefixlen == 128:
                usable = 1
            elif net.prefixlen == 127:
                usable = 2
            else:
                usable = total

        return CIDRInfo(
            cidr=str(net),
            version=version,
            network_address=str(net.network_address),
            broadcast_address=broadcast,
            netmask=str(net.netmask),
            prefix_length=net.prefixlen,
            total_addresses=total,
            usable_addresses=usable,
            is_private=net.is_private,
        )

    @staticmethod
    def contains_ip(cidr_str: str, ip_str: str) -> bool:
        """Verify whether an IP address falls within a CIDR prefix."""
        try:
            net = ipaddress.ip_network(cidr_str.strip(), strict=False)
            ip = ipaddress.ip_address(ip_str.strip())
            return ip in net
        except ValueError:
            return False

    @staticmethod
    def contains_network(parent_cidr: str, child_cidr: str) -> bool:
        """Verify whether child_cidr is fully subnetted within parent_cidr."""
        try:
            parent = ipaddress.ip_network(parent_cidr.strip(), strict=False)
            child = ipaddress.ip_network(child_cidr.strip(), strict=False)
            return child.subnet_of(parent)
        except ValueError:
            return False

    @staticmethod
    def overlaps(cidr_a: str, cidr_b: str) -> bool:
        """Verify whether two CIDR prefixes intersect or overlap."""
        try:
            net_a = ipaddress.ip_network(cidr_a.strip(), strict=False)
            net_b = ipaddress.ip_network(cidr_b.strip(), strict=False)
            return net_a.overlaps(net_b)
        except ValueError:
            return False

    @staticmethod
    def summarize_networks(cidr_list: list[str]) -> list[str]:
        """
        Collapse and aggregate redundant or contiguous IP prefixes into minimal CIDR supernets.
        """
        networks = []
        for c in cidr_list:
            clean = (c or "").strip()
            if not clean:
                continue
            try:
                networks.append(ipaddress.ip_network(clean, strict=False))
            except ValueError:
                continue

        if not networks:
            return []

        collapsed = ipaddress.collapse_addresses(networks)
        return [str(net) for net in collapsed]

    @staticmethod
    def find_longest_prefix(ip_str: str, prefix_list: list[str]) -> Optional[str]:
        """
        Identify the most specific (longest prefix length) matching CIDR for an IP.
        """
        try:
            ip = ipaddress.ip_address(ip_str.strip())
        except ValueError:
            return None

        matching: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
        for p in prefix_list:
            clean = (p or "").strip()
            if not clean:
                continue
            try:
                net = ipaddress.ip_network(clean, strict=False)
                if ip in net:
                    matching.append(net)
            except ValueError:
                continue

        if not matching:
            return None

        # Sort by prefix length descending (longest prefix match)
        matching.sort(key=lambda n: n.prefixlen, reverse=True)
        return str(matching[0])


cidr_service = CIDRService()
