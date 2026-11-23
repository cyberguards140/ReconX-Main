"""
ReconX Stage 16 — Email Topology & Graph Relationship Builder.
Constructs canonical graph vertices and directed edges linking domains, MX endpoints,
mail service providers, SPF include dependencies, and DMARC reporting authorities.
"""

from __future__ import annotations

from typing import Any, Sequence

from reconx.core.email.models import (
    DKIMKeyInfo,
    DMARCPolicyInfo,
    MTASTSPolicyInfo,
    MXHostInfo,
    SPFPolicyInfo,
)


class EmailRelationshipBuilder:
    """Extracts typed graph relationships from email infrastructure dossiers."""

    def build_relationships(
        self,
        domain: str,
        mx_hosts: Sequence[MXHostInfo],
        spf_policy: SPFPolicyInfo | None,
        dmarc_policy: DMARCPolicyInfo | None,
        dkim_keys: Sequence[DKIMKeyInfo],
        mta_sts: MTASTSPolicyInfo | None,
    ) -> list[dict[str, Any]]:
        """
        Construct Stage 7 graph relationship dictionaries for domain.
        """
        clean_domain = domain.strip().lower().rstrip(".")
        relationships: list[dict[str, Any]] = []

        # 1. MX Routing & Resolution Edges
        for mx in mx_hosts:
            if mx.is_null_mx:
                relationships.append({
                    "source": clean_domain,
                    "relation": "HAS_NULL_MX",
                    "target": "RFC7505_NULL_MX",
                    "properties": {"preference": 0},
                })
                continue

            relationships.append({
                "source": clean_domain,
                "relation": "HAS_MX",
                "target": mx.hostname,
                "properties": {
                    "preference": mx.preference,
                    "is_resolvable": mx.is_resolvable,
                },
            })

            # Mail provider attribution
            if mx.provider_id:
                relationships.append({
                    "source": clean_domain,
                    "relation": "SERVICED_BY_MAIL_PROVIDER",
                    "target": mx.provider_name or mx.provider_id,
                    "properties": {
                        "provider_id": mx.provider_id,
                        "via": mx.hostname,
                    },
                })

            # MX to IP resolution edges
            for ip in mx.ipv4_addresses:
                relationships.append({
                    "source": mx.hostname,
                    "relation": "RESOLVES_TO_IPV4",
                    "target": ip,
                    "properties": {"ip_version": 4},
                })

            for ip in mx.ipv6_addresses:
                relationships.append({
                    "source": mx.hostname,
                    "relation": "RESOLVES_TO_IPV6",
                    "target": ip,
                    "properties": {"ip_version": 6},
                })

        # 2. SPF Include Edges
        if spf_policy:
            for inc in spf_policy.includes:
                relationships.append({
                    "source": clean_domain,
                    "relation": "USES_SPF_INCLUDE",
                    "target": inc.strip().lower().rstrip("."),
                    "properties": {},
                })
            if spf_policy.redirect_domain:
                relationships.append({
                    "source": clean_domain,
                    "relation": "USES_SPF_REDIRECT",
                    "target": spf_policy.redirect_domain.strip().lower().rstrip("."),
                    "properties": {},
                })

        # 3. DMARC External Reporting Edges
        if dmarc_policy:
            for ext in dmarc_policy.external_reporting_domains:
                relationships.append({
                    "source": clean_domain,
                    "relation": "REPORTS_DMARC_TO",
                    "target": ext.strip().lower().rstrip("."),
                    "properties": {"policy": dmarc_policy.policy.value},
                })

        # 4. DKIM Key Edges
        for k in dkim_keys:
            if not k.is_revoked:
                relationships.append({
                    "source": clean_domain,
                    "relation": "PUBLISHES_DKIM_KEY",
                    "target": k.dns_host,
                    "properties": {
                        "selector": k.selector,
                        "key_type": k.key_type,
                        "key_bits": k.key_bits_approx,
                    },
                })

        # 5. MTA-STS Policy Edge
        if mta_sts and mta_sts.has_dns_record:
            relationships.append({
                "source": clean_domain,
                "relation": "SECURED_BY_MTA_STS",
                "target": f"mta-sts.{clean_domain}",
                "properties": {
                    "mode": mta_sts.policy_mode.value,
                    "max_age": mta_sts.max_age_seconds,
                },
            })

        return relationships


# Global singleton instance
email_relationship_builder = EmailRelationshipBuilder()
