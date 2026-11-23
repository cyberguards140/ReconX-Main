"""
ReconX Stage 14 — Network Relationship Analyzer.
Extracts topological graph edges connecting Domains, IPs, CIDR prefixes,
ASNs, and network organizations.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from reconx.core.intelligence.enums import RelationshipType
from reconx.core.network.models import (
    ASNInfo,
    CIDRInfo,
    NormalizedIPAddress,
    RDAPNetworkInfo,
)

logger = logging.getLogger("reconx.core.network.relationships")


class NetworkRelationshipAnalyzer:
    """Analyzes and builds topological infrastructure graph relationships."""

    @staticmethod
    def extract_relationships(
        ip_info: NormalizedIPAddress,
        asn_info: Optional[ASNInfo] = None,
        cidr_info: Optional[CIDRInfo] = None,
        rdap_info: Optional[RDAPNetworkInfo] = None,
        associated_domains: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Extract graph relationships for an IP address and its associated assets."""
        edges: list[dict[str, Any]] = []
        ip = ip_info.canonical_ip

        # 1. Domain -> IP (RESOLVES_TO)
        if associated_domains:
            for domain in associated_domains:
                edges.append({
                    "source": domain,
                    "target": ip,
                    "type": RelationshipType.RESOLVES_TO.value,
                    "confidence": 1.0,
                    "description": f"Domain {domain} resolves to network address {ip}",
                })

        # 2. IP -> CIDR (PART_OF_CIDR)
        if cidr_info:
            edges.append({
                "source": ip,
                "target": cidr_info.cidr,
                "type": RelationshipType.PART_OF_CIDR.value,
                "confidence": 1.0,
                "description": f"IP {ip} is contained within prefix {cidr_info.cidr}",
            })

        # 3. IP -> ASN (PART_OF_ASN)
        if asn_info:
            asn_label = f"AS{asn_info.asn}"
            edges.append({
                "source": ip,
                "target": asn_label,
                "type": RelationshipType.PART_OF_ASN.value,
                "confidence": 1.0,
                "description": f"IP {ip} is routed within autonomous system {asn_label} ({asn_info.as_name})",
            })

            # 4. ASN -> Organization (BELONGS_TO_ORG)
            if asn_info.org_name:
                edges.append({
                    "source": asn_label,
                    "target": asn_info.org_name,
                    "type": RelationshipType.BELONGS_TO_ORG.value,
                    "confidence": 0.9,
                    "description": f"Autonomous system {asn_label} is registered to {asn_info.org_name}",
                })

        return edges


network_relationship_analyzer = NetworkRelationshipAnalyzer()
