"""
ReconX Stage 14 — Autonomous System Number (ASN) Intelligence Service.
Provides authoritative IP-to-ASN mapping, BGP origin resolution, and curated
infrastructure attribution via Team Cymru DNS, RIR feeds, and offline databases.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import ipaddress
import logging
from typing import Optional

from reconx.core.network.models import ASNInfo

logger = logging.getLogger("reconx.core.network.asn")

# Curated reference database of major global cloud & CDN ASNs for fast offline resolution
CURATED_ASN_REGISTRY = {
    13335: {"as_name": "CLOUDFLARENET", "org_name": "Cloudflare, Inc.", "country": "US", "registry": "ARIN"},
    15169: {"as_name": "GOOGLE", "org_name": "Google LLC", "country": "US", "registry": "ARIN"},
    16509: {"as_name": "AMAZON-02", "org_name": "Amazon.com, Inc.", "country": "US", "registry": "ARIN"},
    14618: {"as_name": "AMAZON-AES", "org_name": "Amazon.com, Inc.", "country": "US", "registry": "ARIN"},
    8075: {"as_name": "MICROSOFT-CORP", "org_name": "Microsoft Corporation", "country": "US", "registry": "ARIN"},
    54113: {"as_name": "FASTLY", "org_name": "Fastly, Inc.", "country": "US", "registry": "ARIN"},
    20940: {"as_name": "AKAMAI-ASN1", "org_name": "Akamai International B.V.", "country": "NL", "registry": "RIPE"},
    14061: {"as_name": "DIGITALOCEAN-ASN", "org_name": "DigitalOcean, LLC", "country": "US", "registry": "ARIN"},
    24940: {"as_name": "HETZNER-AS", "org_name": "Hetzner Online GmbH", "country": "DE", "registry": "RIPE"},
    16276: {"as_name": "OVH", "org_name": "OVH SAS", "country": "FR", "registry": "RIPE"},
    31898: {"as_name": "ORACLE-BMC-31898", "org_name": "Oracle Corporation", "country": "US", "registry": "ARIN"},
    2635: {"as_name": "AUTOMATTIC", "org_name": "Automattic, Inc.", "country": "US", "registry": "ARIN"},
    7018: {"as_name": "ATT-INTERNET4", "org_name": "AT&T Services, Inc.", "country": "US", "registry": "ARIN"},
    3356: {"as_name": "LEVEL3", "org_name": "Lumen Technologies", "country": "US", "registry": "ARIN"},
    174: {"as_name": "COGENT-174", "org_name": "Cogent Communications", "country": "US", "registry": "ARIN"},
    1299: {"as_name": "Arelion", "org_name": "Arelion Sweden AB", "country": "SE", "registry": "RIPE"},
}

# Known well-defined IPv4 prefixes for curated lookups
CURATED_PREFIX_MAP = [
    ("1.1.1.0/24", 13335),
    ("1.0.0.0/24", 13335),
    ("104.16.0.0/12", 13335),
    ("172.64.0.0/13", 13335),
    ("8.8.8.0/24", 15169),
    ("8.8.4.0/24", 15169),
    ("93.184.216.0/24", 15169),  # Example.com / Edgecast
    ("13.32.0.0/15", 16509),     # AWS CloudFront
    ("52.0.0.0/11", 16509),      # AWS EC2
    ("20.0.0.0/11", 8075),       # Microsoft Azure
    ("151.101.0.0/16", 54113),   # Fastly CDN
]


class ASNIntelligenceService:
    """Provides IP-to-ASN resolution, autonomous system metadata, and origin routing."""

    def __init__(self) -> None:
        self._curated_asns = CURATED_ASN_REGISTRY
        self._curated_prefixes = [(ipaddress.ip_network(p), asn) for p, asn in CURATED_PREFIX_MAP]

    async def lookup_ip_asn(self, ip_str: str) -> Optional[ASNInfo]:
        """
        Map an IP address to its origin ASN using Cymru DNS TXT lookup with offline fallback.
        """
        clean = (ip_str or "").strip()
        if not clean:
            return None

        try:
            ip_obj = ipaddress.ip_address(clean)
        except ValueError:
            return None

        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_reserved:
            return None

        # 1. Try Live Team Cymru DNS TXT resolution
        cymru_res = await self._query_cymru_dns(ip_obj)
        if cymru_res:
            return cymru_res

        # 2. Offline Curated Prefix Fallback
        if ip_obj.version == 4:
            for net, asn in self._curated_prefixes:
                if ip_obj in net:
                    meta = self._curated_asns.get(asn, {})
                    return ASNInfo(
                        asn=asn,
                        as_name=meta.get("as_name", f"AS{asn}"),
                        org_name=meta.get("org_name", f"AS{asn} Organization"),
                        country=meta.get("country", "US"),
                        registry=meta.get("registry", "ARIN"),
                        announced_prefixes=[str(net)],
                        source="curated_dataset",
                    )

        return None

    async def lookup_asn_details(self, asn: int) -> Optional[ASNInfo]:
        """Retrieve autonomous system details by ASN number."""
        if asn in self._curated_asns:
            meta = self._curated_asns[asn]
            return ASNInfo(
                asn=asn,
                as_name=meta.get("as_name", f"AS{asn}"),
                org_name=meta.get("org_name", f"AS{asn} Organization"),
                country=meta.get("country", "US"),
                registry=meta.get("registry", "ARIN"),
                source="curated_registry",
            )

        # Query Cymru ASN info: AS<asn>.asn.cymru.com
        try:
            import dns.asyncresolver
            resolver = dns.asyncresolver.Resolver()
            resolver.timeout = 2.5
            resolver.lifetime = 2.5
            ans = await resolver.resolve(f"AS{asn}.asn.cymru.com", "TXT")
            if ans:
                raw_txt = str(ans[0]).strip('"')
                parts = [p.strip() for p in raw_txt.split("|")]
                if len(parts) >= 5:
                    return ASNInfo(
                        asn=asn,
                        as_name=parts[4],
                        org_name=parts[4],
                        country=parts[1],
                        registry=parts[2],
                        allocated_date=parts[3],
                        source="cymru_dns",
                    )
        except Exception as e:
            logger.debug("Cymru ASN lookup failed for AS%d: %s", asn, e)

        return ASNInfo(
            asn=asn,
            as_name=f"AS{asn}",
            org_name=f"AS{asn} Autonomous System",
            source="inferred",
        )

    async def _query_cymru_dns(self, ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> Optional[ASNInfo]:
        """Query origin.asn.cymru.com or origin6.asn.cymru.com for IP-to-ASN mapping."""
        try:
            import dns.asyncresolver
            resolver = dns.asyncresolver.Resolver()
            resolver.timeout = 2.5
            resolver.lifetime = 2.5

            if ip_obj.version == 4:
                octets = str(ip_obj).split(".")[::-1]
                query_name = f"{'.'.join(octets)}.origin.asn.cymru.com"
            else:
                nibbles = ip_obj.exploded.replace(":", "")[::-1]
                query_name = f"{'.'.join(list(nibbles))}.origin6.asn.cymru.com"

            ans = await resolver.resolve(query_name, "TXT")
            if not ans:
                return None

            raw_txt = str(ans[0]).strip('"')
            parts = [p.strip() for p in raw_txt.split("|")]
            if len(parts) >= 3:
                asn_str = parts[0].split()[0]
                asn_num = int(asn_str)
                prefix = parts[1]
                country = parts[2]
                registry = parts[3] if len(parts) > 3 else "UNKNOWN"
                alloc_date = parts[4] if len(parts) > 4 else None

                # Enrich with curated AS name if present
                meta = self._curated_asns.get(asn_num, {})
                as_name = meta.get("as_name", f"AS{asn_num}")
                org_name = meta.get("org_name", f"AS{asn_num} Network")

                return ASNInfo(
                    asn=asn_num,
                    as_name=as_name,
                    org_name=org_name,
                    country=country or meta.get("country"),
                    registry=registry,
                    allocated_date=alloc_date,
                    announced_prefixes=[prefix] if prefix else [],
                    source="cymru_dns",
                )
        except Exception as exc:
            logger.debug("Team Cymru DNS query failed for %s: %s", str(ip_obj), exc)
            return None


asn_service = ASNIntelligenceService()
