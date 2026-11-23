"""
ReconX Stage 15 — Cloud & Hosting Provider Catalogue.
Authoritative reference directory of recognized hyperscalers, hosting platforms,
CDN edge networks, and modern application hosting services.
"""

from __future__ import annotations

import logging
from typing import Optional

from reconx.core.cloud.models import (
    CloudProviderCategory,
    CloudProviderDefinition,
    CloudServiceCategory,
)

logger = logging.getLogger("reconx.core.cloud.catalogue")

# Comprehensive built-in catalog of recognized providers
PROVIDERS: dict[str, CloudProviderDefinition] = {
    # -----------------------------------------------------------------------
    # Major Cloud Providers
    # -----------------------------------------------------------------------
    "aws": CloudProviderDefinition(
        provider_id="aws",
        name="Amazon Web Services",
        aliases=["amazon", "amazon web services", "amazon.com", "aws ec2", "aws cloudfront"],
        category=CloudProviderCategory.CLOUD_INFRASTRUCTURE,
        website="https://aws.amazon.com",
        doc_url="https://docs.aws.amazon.com",
        asn_list=[16509, 14618],
        published_ranges_url="https://ip-ranges.amazonaws.com/ip-ranges.json",
        service_categories=[
            CloudServiceCategory.VIRTUAL_MACHINE,
            CloudServiceCategory.OBJECT_STORAGE,
            CloudServiceCategory.CDN_EDGE_DELIVERY,
            CloudServiceCategory.LOAD_BALANCER,
            CloudServiceCategory.SERVERLESS,
            CloudServiceCategory.MANAGED_DATABASE,
            CloudServiceCategory.KUBERNETES_CONTAINER,
            CloudServiceCategory.MANAGED_DNS,
        ],
        attribution_notes="AWS IP ownership does NOT indicate application ownership.",
    ),
    "azure": CloudProviderDefinition(
        provider_id="azure",
        name="Microsoft Azure",
        aliases=["microsoft", "microsoft azure", "msft", "azure cloud"],
        category=CloudProviderCategory.CLOUD_INFRASTRUCTURE,
        website="https://azure.microsoft.com",
        doc_url="https://learn.microsoft.com/en-us/azure/",
        asn_list=[8075],
        published_ranges_url="https://download.microsoft.com/download/0/1/8/018E52E0-B383-4C59-8B58-9EACAC2B0262/ServiceTags_Public.json",
        service_categories=[
            CloudServiceCategory.VIRTUAL_MACHINE,
            CloudServiceCategory.OBJECT_STORAGE,
            CloudServiceCategory.CDN_EDGE_DELIVERY,
            CloudServiceCategory.LOAD_BALANCER,
            CloudServiceCategory.SERVERLESS,
            CloudServiceCategory.MANAGED_DATABASE,
            CloudServiceCategory.KUBERNETES_CONTAINER,
            CloudServiceCategory.MANAGED_DNS,
        ],
        attribution_notes="Azure public IPs are dynamically pooled across enterprise tenants.",
    ),
    "gcp": CloudProviderDefinition(
        provider_id="gcp",
        name="Google Cloud Platform",
        aliases=["google", "google cloud", "google cloud platform", "gcp"],
        category=CloudProviderCategory.CLOUD_INFRASTRUCTURE,
        website="https://cloud.google.com",
        doc_url="https://cloud.google.com/docs",
        asn_list=[15169, 396982],
        published_ranges_url="https://www.gstatic.com/ipranges/cloud.json",
        service_categories=[
            CloudServiceCategory.VIRTUAL_MACHINE,
            CloudServiceCategory.OBJECT_STORAGE,
            CloudServiceCategory.CDN_EDGE_DELIVERY,
            CloudServiceCategory.LOAD_BALANCER,
            CloudServiceCategory.SERVERLESS,
            CloudServiceCategory.MANAGED_DATABASE,
            CloudServiceCategory.KUBERNETES_CONTAINER,
            CloudServiceCategory.MANAGED_DNS,
        ],
        attribution_notes="Shared Google infrastructure terminates both Google consumer apps and GCP customer workloads.",
    ),
    "oracle": CloudProviderDefinition(
        provider_id="oracle",
        name="Oracle Cloud Infrastructure",
        aliases=["oracle", "oci", "oracle cloud"],
        category=CloudProviderCategory.CLOUD_INFRASTRUCTURE,
        website="https://www.oracle.com/cloud/",
        doc_url="https://docs.oracle.com/en-us/iaas/",
        asn_list=[31898],
        published_ranges_url="https://docs.oracle.com/en-us/iaas/tools/public_ip_ranges.json",
        service_categories=[
            CloudServiceCategory.VIRTUAL_MACHINE,
            CloudServiceCategory.MANAGED_DATABASE,
            CloudServiceCategory.KUBERNETES_CONTAINER,
        ],
    ),
    "alibaba": CloudProviderDefinition(
        provider_id="alibaba",
        name="Alibaba Cloud",
        aliases=["alibaba", "aliyun", "alibaba cloud"],
        category=CloudProviderCategory.CLOUD_INFRASTRUCTURE,
        website="https://www.alibabacloud.com",
        doc_url="https://www.alibabacloud.com/help",
        asn_list=[37963, 45102],
        published_ranges_url=None,
        service_categories=[
            CloudServiceCategory.VIRTUAL_MACHINE,
            CloudServiceCategory.OBJECT_STORAGE,
            CloudServiceCategory.CDN_EDGE_DELIVERY,
        ],
    ),

    # -----------------------------------------------------------------------
    # Hosting & VPS Platforms
    # -----------------------------------------------------------------------
    "digitalocean": CloudProviderDefinition(
        provider_id="digitalocean",
        name="DigitalOcean",
        aliases=["digitalocean", "digital ocean", "droplet"],
        category=CloudProviderCategory.HOSTING_PLATFORM,
        website="https://www.digitalocean.com",
        doc_url="https://docs.digitalocean.com",
        asn_list=[14061],
        published_ranges_url="http://digitalocean.com/geo/google.csv",
        service_categories=[
            CloudServiceCategory.VIRTUAL_MACHINE,
            CloudServiceCategory.OBJECT_STORAGE,
            CloudServiceCategory.KUBERNETES_CONTAINER,
            CloudServiceCategory.MANAGED_DATABASE,
        ],
    ),
    "hetzner": CloudProviderDefinition(
        provider_id="hetzner",
        name="Hetzner Online",
        aliases=["hetzner", "hetzner online gmbh", "hetzner cloud"],
        category=CloudProviderCategory.HOSTING_PLATFORM,
        website="https://www.hetzner.com",
        doc_url="https://docs.hetzner.com",
        asn_list=[24940],
        published_ranges_url=None,
        service_categories=[
            CloudServiceCategory.VIRTUAL_MACHINE,
            CloudServiceCategory.OBJECT_STORAGE,
        ],
    ),
    "ovh": CloudProviderDefinition(
        provider_id="ovh",
        name="OVHcloud",
        aliases=["ovh", "ovh sas", "ovhcloud"],
        category=CloudProviderCategory.HOSTING_PLATFORM,
        website="https://www.ovhcloud.com",
        doc_url="https://docs.ovh.com",
        asn_list=[16276],
        published_ranges_url=None,
        service_categories=[
            CloudServiceCategory.VIRTUAL_MACHINE,
            CloudServiceCategory.OBJECT_STORAGE,
        ],
    ),
    "vultr": CloudProviderDefinition(
        provider_id="vultr",
        name="Vultr",
        aliases=["vultr", "choopa", "the constant company"],
        category=CloudProviderCategory.HOSTING_PLATFORM,
        website="https://www.vultr.com",
        doc_url="https://www.vultr.com/docs/",
        asn_list=[20473],
        published_ranges_url=None,
        service_categories=[
            CloudServiceCategory.VIRTUAL_MACHINE,
            CloudServiceCategory.MANAGED_DATABASE,
        ],
    ),
    "linode": CloudProviderDefinition(
        provider_id="linode",
        name="Linode / Akamai Connected Cloud",
        aliases=["linode", "linode, llc", "akamai cloud"],
        category=CloudProviderCategory.HOSTING_PLATFORM,
        website="https://www.linode.com",
        doc_url="https://www.linode.com/docs/",
        asn_list=[63949],
        published_ranges_url="https://geoip.linode.com/",
        service_categories=[
            CloudServiceCategory.VIRTUAL_MACHINE,
            CloudServiceCategory.OBJECT_STORAGE,
        ],
    ),

    # -----------------------------------------------------------------------
    # CDN & Edge Delivery Providers
    # -----------------------------------------------------------------------
    "cloudflare": CloudProviderDefinition(
        provider_id="cloudflare",
        name="Cloudflare",
        aliases=["cloudflare", "cloudflarenet", "cloudflare, inc."],
        category=CloudProviderCategory.CDN_EDGE,
        website="https://www.cloudflare.com",
        doc_url="https://developers.cloudflare.com",
        asn_list=[13335],
        published_ranges_url="https://www.cloudflare.com/ips-v4/",
        service_categories=[
            CloudServiceCategory.CDN_EDGE_DELIVERY,
            CloudServiceCategory.MANAGED_DNS,
            CloudServiceCategory.SERVERLESS,
            CloudServiceCategory.OBJECT_STORAGE,
            CloudServiceCategory.API_GATEWAY,
        ],
        attribution_notes="Cloudflare proxies mask the underlying origin hosting server.",
    ),
    "fastly": CloudProviderDefinition(
        provider_id="fastly",
        name="Fastly",
        aliases=["fastly", "fastly, inc."],
        category=CloudProviderCategory.CDN_EDGE,
        website="https://www.fastly.com",
        doc_url="https://docs.fastly.com",
        asn_list=[54113],
        published_ranges_url="https://api.fastly.com/public-ip-list",
        service_categories=[
            CloudServiceCategory.CDN_EDGE_DELIVERY,
            CloudServiceCategory.SERVERLESS,
        ],
        attribution_notes="Fastly edge CDN acts as a reverse proxy fronting origin backends.",
    ),
    "akamai": CloudProviderDefinition(
        provider_id="akamai",
        name="Akamai Technologies",
        aliases=["akamai", "akamai technologies", "edgekey"],
        category=CloudProviderCategory.CDN_EDGE,
        website="https://www.akamai.com",
        doc_url="https://techdocs.akamai.com",
        asn_list=[20940, 16625],
        published_ranges_url=None,
        service_categories=[
            CloudServiceCategory.CDN_EDGE_DELIVERY,
            CloudServiceCategory.MANAGED_DNS,
        ],
        attribution_notes="Akamai edge terminates client traffic on behalf of enterprise origins.",
    ),

    # -----------------------------------------------------------------------
    # Application Hosting Platforms
    # -----------------------------------------------------------------------
    "vercel": CloudProviderDefinition(
        provider_id="vercel",
        name="Vercel",
        aliases=["vercel", "zeit"],
        category=CloudProviderCategory.APPLICATION_PLATFORM,
        website="https://vercel.com",
        doc_url="https://vercel.com/docs",
        asn_list=[],
        published_ranges_url=None,
        service_categories=[
            CloudServiceCategory.APPLICATION_PLATFORM,
            CloudServiceCategory.SERVERLESS,
            CloudServiceCategory.STATIC_WEB,
        ],
        attribution_notes="Vercel runs on AWS and Cloudflare edge infrastructure.",
    ),
    "netlify": CloudProviderDefinition(
        provider_id="netlify",
        name="Netlify",
        aliases=["netlify"],
        category=CloudProviderCategory.APPLICATION_PLATFORM,
        website="https://www.netlify.com",
        doc_url="https://docs.netlify.com",
        asn_list=[],
        published_ranges_url=None,
        service_categories=[
            CloudServiceCategory.APPLICATION_PLATFORM,
            CloudServiceCategory.SERVERLESS,
            CloudServiceCategory.STATIC_WEB,
        ],
        attribution_notes="Netlify deploys to AWS, Google Cloud, and global edge points.",
    ),
    "heroku": CloudProviderDefinition(
        provider_id="heroku",
        name="Heroku",
        aliases=["heroku", "salesforce heroku"],
        category=CloudProviderCategory.APPLICATION_PLATFORM,
        website="https://www.heroku.com",
        doc_url="https://devcenter.heroku.com",
        asn_list=[],
        published_ranges_url=None,
        service_categories=[
            CloudServiceCategory.APPLICATION_PLATFORM,
            CloudServiceCategory.MANAGED_DATABASE,
        ],
        attribution_notes="Heroku dynos operate entirely on AWS EC2 instances.",
    ),
    "github_pages": CloudProviderDefinition(
        provider_id="github_pages",
        name="GitHub Pages",
        aliases=["github pages", "github"],
        category=CloudProviderCategory.APPLICATION_PLATFORM,
        website="https://pages.github.com",
        doc_url="https://docs.github.com/pages",
        asn_list=[36459],
        published_ranges_url="https://api.github.com/meta",
        service_categories=[
            CloudServiceCategory.STATIC_WEB,
            CloudServiceCategory.CDN_EDGE_DELIVERY,
        ],
    ),
}


class CloudProviderCatalogue:
    """Manages the authoritative registry of cloud and hosting providers."""

    def __init__(self) -> None:
        self._providers = PROVIDERS
        self._asn_to_provider: dict[int, str] = {}
        self._alias_to_provider: dict[str, str] = {}
        self._rebuild_indices()

    def _rebuild_indices(self) -> None:
        """Build reverse lookups for ASNs and aliases."""
        self._asn_to_provider.clear()
        self._alias_to_provider.clear()

        for pid, p in self._providers.items():
            for asn in p.asn_list:
                self._asn_to_provider[asn] = pid
            for alias in p.aliases:
                self._alias_to_provider[alias.lower().strip()] = pid
            self._alias_to_provider[p.name.lower().strip()] = pid
            self._alias_to_provider[pid] = pid

    def get_provider(self, provider_id: str) -> Optional[CloudProviderDefinition]:
        """Lookup provider definition by canonical provider ID."""
        return self._providers.get((provider_id or "").lower().strip())

    def list_providers(self, category: Optional[CloudProviderCategory] = None) -> list[CloudProviderDefinition]:
        """List registered providers, optionally filtered by category."""
        all_provs = list(self._providers.values())
        if category:
            return [p for p in all_provs if p.category == category]
        return all_provs

    def find_by_asn(self, asn: int) -> Optional[CloudProviderDefinition]:
        """Identify provider by associated Autonomous System Number (ASN)."""
        pid = self._asn_to_provider.get(asn)
        if pid:
            return self.get_provider(pid)
        return None

    def match_name_or_alias(self, text: str) -> Optional[CloudProviderDefinition]:
        """Fuzzy/substring match provider by organization name, AS name, or brand alias."""
        clean = (text or "").lower().strip()
        if not clean:
            return None

        # Exact alias match
        if clean in self._alias_to_provider:
            return self.get_provider(self._alias_to_provider[clean])

        # Substring search
        for alias, pid in self._alias_to_provider.items():
            if len(alias) >= 3 and alias in clean:
                return self.get_provider(pid)

        return None


cloud_catalogue = CloudProviderCatalogue()
