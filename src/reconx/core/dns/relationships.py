"""
ReconX Stage 12 — DNS Relationship Analysis Engine.
Constructs evidence-backed topological relationships between domains,
hostnames, IPv4/IPv6 addresses, mail exchangers, nameservers, and certificate policies.
"""

from __future__ import annotations

import logging
from typing import Any, Sequence

from reconx.core.dns.models import (
    CNAMEChain,
    DNSRecordType,
    EmailInfrastructureIntel,
    NormalizedDNSRecord,
    ReverseDNSIntel,
)
from reconx.core.intelligence.enums import AssetType, RelationshipType

logger = logging.getLogger("reconx.core.dns.relationships")


class DNSRelationshipAnalyzer:
    """Extracts explicit, evidence-backed graph relationships from DNS intelligence."""

    def extract_relationships(
        self,
        domain: str,
        records: Sequence[NormalizedDNSRecord],
        cname_chain: CNAMEChain | None = None,
        email_intel: EmailInfrastructureIntel | None = None,
        reverse_records: Sequence[ReverseDNSIntel] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Derive directed graph relationships with evidence references and confidence levels.
        """
        clean_d = domain.strip().lower().rstrip(".")
        relationships: list[dict[str, Any]] = []

        # 1. IP Resolutions (Domain -> A/AAAA -> IP)
        for r in records:
            if r.record_type == DNSRecordType.A:
                relationships.append({
                    "source_type": AssetType.DOMAIN.value,
                    "source_value": r.query_name,
                    "relationship_type": RelationshipType.RESOLVES_TO.value,
                    "target_type": AssetType.IPV4.value,
                    "target_value": r.record_value,
                    "evidence": f"DNS A record (TTL {r.ttl}) via {r.resolver}",
                    "confidence": 0.95,
                    "is_inferred": False,
                })
            elif r.record_type == DNSRecordType.AAAA:
                relationships.append({
                    "source_type": AssetType.DOMAIN.value,
                    "source_value": r.query_name,
                    "relationship_type": RelationshipType.RESOLVES_TO.value,
                    "target_type": AssetType.IPV6.value,
                    "target_value": r.record_value,
                    "evidence": f"DNS AAAA record (TTL {r.ttl}) via {r.resolver}",
                    "confidence": 0.95,
                    "is_inferred": False,
                })
            elif r.record_type == DNSRecordType.NS:
                relationships.append({
                    "source_type": AssetType.DOMAIN.value,
                    "source_value": r.query_name,
                    "relationship_type": RelationshipType.HAS_NS.value,
                    "target_type": AssetType.NAMESERVER.value,
                    "target_value": r.record_value,
                    "evidence": f"DNS NS record (TTL {r.ttl}) via {r.resolver}",
                    "confidence": 0.95,
                    "is_inferred": False,
                })
            elif r.record_type == DNSRecordType.MX:
                exch = r.parsed_fields.get("exchange", r.record_value)
                relationships.append({
                    "source_type": AssetType.DOMAIN.value,
                    "source_value": r.query_name,
                    "relationship_type": RelationshipType.HAS_MX.value,
                    "target_type": AssetType.MAIL_SERVER.value,
                    "target_value": exch,
                    "evidence": f"DNS MX record (pref {r.parsed_fields.get('preference', 10)}) via {r.resolver}",
                    "confidence": 0.95,
                    "is_inferred": False,
                })

        # 2. CNAME Aliases
        if cname_chain:
            for link in cname_chain.chain:
                relationships.append({
                    "source_type": AssetType.SUBDOMAIN.value,
                    "source_value": link.source,
                    "relationship_type": RelationshipType.REDIRECTS_TO.value,
                    "target_type": AssetType.DOMAIN.value,
                    "target_value": link.target,
                    "evidence": f"CNAME redirection link #{link.link_order} (TTL {link.ttl})",
                    "confidence": 0.95,
                    "is_inferred": False,
                })

        # 3. Mail server IP resolutions
        if email_intel and email_intel.resolved_mail_ips:
            for srv, ips in email_intel.resolved_mail_ips.items():
                for ip in ips:
                    relationships.append({
                        "source_type": AssetType.MAIL_SERVER.value,
                        "source_value": srv,
                        "relationship_type": RelationshipType.RESOLVES_TO.value,
                        "target_type": AssetType.IPV4.value if ":" not in ip else AssetType.IPV6.value,
                        "target_value": ip,
                        "evidence": f"Forward A/AAAA lookup for MX {srv}",
                        "confidence": 0.95,
                        "is_inferred": False,
                    })

        # 4. Reverse DNS (PTR)
        if reverse_records:
            for ptr in reverse_records:
                for target_host in ptr.ptr_records:
                    relationships.append({
                        "source_type": AssetType.IPV4.value if ptr.ip_version == 4 else AssetType.IPV6.value,
                        "source_value": ptr.ip_address,
                        "relationship_type": "PTR_POINTS_TO",
                        "target_type": AssetType.DOMAIN.value,
                        "target_value": target_host,
                        "evidence": f"PTR lookup {ptr.reverse_pointer} via {ptr.resolver} (FCrDNS: {ptr.forward_confirmed})",
                        "confidence": 0.90 if ptr.forward_confirmed else 0.70,
                        "is_inferred": False,
                    })

        # Deduplicate relationships by key
        deduped: list[dict[str, Any]] = []
        seen: set[str] = set()
        for rel in relationships:
            k = f"{rel['source_type']}:{rel['source_value']}->{rel['relationship_type']}->{rel['target_type']}:{rel['target_value']}"
            if k not in seen:
                seen.add(k)
                deduped.append(rel)

        return deduped


# Global singleton instance
dns_relationship_analyzer = DNSRelationshipAnalyzer()
