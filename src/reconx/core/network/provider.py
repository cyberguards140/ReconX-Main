"""
ReconX Stage 14 — Network Organization & Provider Intelligence Resolver.
Attributes infrastructure entities (Cloud, CDN, Transit, Hosting, ISP) while maintaining
strict architectural separation between network operator and legal application owner.
"""

from __future__ import annotations

import logging
from typing import Optional

from reconx.core.network.models import (
    ASNInfo,
    NetworkProviderInfo,
    NetworkProviderType,
    RDAPNetworkInfo,
)

logger = logging.getLogger("reconx.core.network.provider")

# Signature patterns for cloud and CDN infrastructure detection
CLOUD_SIGNATURES = [
    ("amazon", "Amazon Web Services", NetworkProviderType.CLOUD_PROVIDER, "AWS"),
    ("aws", "Amazon Web Services", NetworkProviderType.CLOUD_PROVIDER, "AWS"),
    ("google", "Google Cloud Platform", NetworkProviderType.CLOUD_PROVIDER, "GCP"),
    ("microsoft", "Microsoft Azure", NetworkProviderType.CLOUD_PROVIDER, "Azure"),
    ("azure", "Microsoft Azure", NetworkProviderType.CLOUD_PROVIDER, "Azure"),
    ("cloudflare", "Cloudflare CDN", NetworkProviderType.CDN_PROVIDER, "Cloudflare"),
    ("fastly", "Fastly Edge Cloud", NetworkProviderType.CDN_PROVIDER, "Fastly"),
    ("akamai", "Akamai Technologies", NetworkProviderType.CDN_PROVIDER, "Akamai"),
    ("digitalocean", "DigitalOcean Cloud", NetworkProviderType.HOSTING_PROVIDER, "DigitalOcean"),
    ("hetzner", "Hetzner Online", NetworkProviderType.HOSTING_PROVIDER, "Hetzner"),
    ("ovh", "OVHcloud", NetworkProviderType.HOSTING_PROVIDER, "OVH"),
    ("oracle", "Oracle Cloud Infrastructure", NetworkProviderType.CLOUD_PROVIDER, "OCI"),
    ("linode", "Linode / Akamai", NetworkProviderType.HOSTING_PROVIDER, "Linode"),
    ("level3", "Lumen / Level3", NetworkProviderType.TRANSIT_OPERATOR, None),
    ("lumen", "Lumen Technologies", NetworkProviderType.TRANSIT_OPERATOR, None),
    ("cogent", "Cogent Communications", NetworkProviderType.TRANSIT_OPERATOR, None),
    ("arelion", "Arelion (Telia)", NetworkProviderType.TRANSIT_OPERATOR, None),
]


class NetworkOrganizationResolver:
    """Classifies network operators, cloud platforms, and CDNs."""

    @staticmethod
    def resolve_provider(
        asn_info: Optional[ASNInfo] = None,
        rdap_info: Optional[RDAPNetworkInfo] = None,
    ) -> NetworkProviderInfo:
        """
        Synthesize provider attribution from ASN metadata and RDAP registration.
        """
        combined_text = ""
        asn_operator = None
        registered_org = None

        if asn_info:
            asn_operator = asn_info.as_name or asn_info.org_name
            combined_text += f" {asn_info.as_name} {asn_info.org_name}"
        if rdap_info:
            registered_org = rdap_info.org_name or rdap_info.name
            combined_text += f" {rdap_info.name} {rdap_info.org_name or ''}"

        combined_lower = combined_text.lower()

        provider_type = NetworkProviderType.UNKNOWN
        provider_name = asn_operator or registered_org or "Unknown Provider"
        cloud_platform = None

        for needle, p_name, p_type, c_plat in CLOUD_SIGNATURES:
            if needle in combined_lower:
                provider_type = p_type
                provider_name = p_name
                cloud_platform = c_plat
                break

        return NetworkProviderInfo(
            provider_type=provider_type,
            provider_name=provider_name,
            asn_operator=asn_operator,
            hosting_organization=provider_name,
            registered_organization=registered_org,
            cloud_platform=cloud_platform,
            confidence=1.0 if cloud_platform else 0.8,
        )


provider_resolver = NetworkOrganizationResolver()
