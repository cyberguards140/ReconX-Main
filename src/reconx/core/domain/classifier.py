"""
ReconX Stage 9 — Evidence-Based Domain Classification Engine.
Classifies domain entities into architectural roles, operational tiers,
cloud/CDN infrastructure, and environment scopes based on naming patterns and DNS evidence.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from reconx.core.domain.models import DomainCategory, DomainClassificationResult
from reconx.core.domain.normalizer import domain_normalizer

logger = logging.getLogger("reconx.core.domain.classifier")


class DomainClassifier:
    """Classifies domains into semantic categories and environmental tiers."""

    DEV_PATTERNS = re.compile(
        r"(?:^|[\.-])(dev|devel|development|test|testing|qa|uat|sandbox|local|demo|lab)(?:[\.-]|$)",
        re.IGNORECASE,
    )
    STAGING_PATTERNS = re.compile(
        r"(?:^|[\.-])(stage|staging|preprod|canary|beta|rc[0-9]*)(?:[\.-]|$)",
        re.IGNORECASE,
    )
    AUTH_PATTERNS = re.compile(
        r"(?:^|[\.-])(auth|login|signin|sso|idp|oauth|account|accounts|identity|keycloak|cas)(?:[\.-]|$)",
        re.IGNORECASE,
    )
    API_PATTERNS = re.compile(
        r"(?:^|[\.-])(api|apis|rest|graphql|grpc|gw|gateway|v[0-9]+|services?|backend)(?:[\.-]|$)",
        re.IGNORECASE,
    )
    STATIC_PATTERNS = re.compile(
        r"(?:^|[\.-])(static|assets?|img|images?|media|cdn|files?|download|s3|storage)(?:[\.-]|$)",
        re.IGNORECASE,
    )
    ADMIN_PATTERNS = re.compile(
        r"(?:^|[\.-])(admin|administrator|dashboard|manage|management|portal|cpanel|whm|control)(?:[\.-]|$)",
        re.IGNORECASE,
    )
    MAIL_PATTERNS = re.compile(
        r"(?:^|[\.-])(mail|email|smtp|imap|pop[0-9]?|webmail|mta|mx[0-9]*)(?:[\.-]|$)",
        re.IGNORECASE,
    )
    NS_PATTERNS = re.compile(
        r"(?:^|[\.-])(ns[0-9]*|dns[0-9]*|nameserver[0-9]*|bind)(?:[\.-]|$)",
        re.IGNORECASE,
    )

    CDN_INDICATORS = [
        "cloudflare",
        "cloudfront.net",
        "fastly.net",
        "akamai.net",
        "akamaiedge.net",
        "edgekey.net",
        "azureedge.net",
        "cdn77.org",
        "incapdns.net",
        "imperva",
    ]

    CLOUD_INDICATORS = [
        "amazonaws.com",
        "elasticbeanstalk.com",
        "appspot.com",
        "azurewebsites.net",
        "blob.core.windows.net",
        "cloudapp.net",
        "trafficmanager.net",
        "digitaloceanspaces.com",
        "herokuapp.com",
        "fly.dev",
        "vercel.app",
        "netlify.app",
    ]

    CATEGORY_PRIORITIES = [
        DomainCategory.AUTH_PORTAL,
        DomainCategory.ADMIN_PORTAL,
        DomainCategory.API_ENDPOINT,
        DomainCategory.DEV_ENV,
        DomainCategory.STAGING_ENV,
        DomainCategory.MAIL_INFRASTRUCTURE,
        DomainCategory.NAMESERVER_INFRASTRUCTURE,
        DomainCategory.CDN,
        DomainCategory.CLOUD_HOSTED,
        DomainCategory.STATIC_ASSET,
        DomainCategory.PRODUCTION,
        DomainCategory.ROOT_DOMAIN,
        DomainCategory.SUBDOMAIN,
    ]

    def classify(
        self,
        domain_str: str,
        dns_records: dict[str, list[str]] | None = None,
        cnames: list[str] | None = None,
        ips: list[str] | None = None,
    ) -> DomainClassificationResult:
        """
        Classify domain into primary category and secondary tags based on heuristics and evidence.
        """
        norm_info = domain_normalizer.normalize(domain_str)
        canonical = norm_info.normalized_domain
        sub = norm_info.subdomain.lower()

        categories: list[DomainCategory] = []
        tags: list[str] = []
        evidence: list[str] = []

        # 1. Structural hierarchy (Root vs Subdomain)
        if norm_info.is_root:
            categories.append(DomainCategory.ROOT_DOMAIN)
            tags.append("root_domain")
            evidence.append("Registered domain matching Public Suffix List boundary")
        else:
            categories.append(DomainCategory.SUBDOMAIN)
            tags.append("subdomain")
            evidence.append(f"Subdomain prefix: '{norm_info.subdomain}'")

        # 2. Name-based heuristics
        if self.DEV_PATTERNS.search(canonical):
            categories.append(DomainCategory.DEV_ENV)
            tags.append("development_environment")
            evidence.append(f"Hostname matches development pattern: '{canonical}'")

        if self.STAGING_PATTERNS.search(canonical):
            categories.append(DomainCategory.STAGING_ENV)
            tags.append("staging_environment")
            evidence.append(f"Hostname matches staging/preprod pattern: '{canonical}'")

        if self.AUTH_PATTERNS.search(canonical):
            categories.append(DomainCategory.AUTH_PORTAL)
            tags.append("auth_portal")
            evidence.append("Hostname indicates authentication, SSO, or IDP service")

        if self.API_PATTERNS.search(canonical):
            categories.append(DomainCategory.API_ENDPOINT)
            tags.append("api_service")
            evidence.append("Hostname indicates API or microservice gateway")

        if self.STATIC_PATTERNS.search(canonical):
            categories.append(DomainCategory.STATIC_ASSET)
            tags.append("static_assets")
            evidence.append("Hostname indicates static asset hosting or media distribution")

        if self.ADMIN_PATTERNS.search(canonical):
            categories.append(DomainCategory.ADMIN_PORTAL)
            tags.append("administrative_portal")
            evidence.append("Hostname indicates administrative interface or management dashboard")

        if self.MAIL_PATTERNS.search(canonical):
            categories.append(DomainCategory.MAIL_INFRASTRUCTURE)
            tags.append("mail_host")
            evidence.append("Hostname indicates email or MTA infrastructure")

        if self.NS_PATTERNS.search(canonical):
            categories.append(DomainCategory.NAMESERVER_INFRASTRUCTURE)
            tags.append("nameserver")
            evidence.append("Hostname indicates nameserver or DNS resolver")

        # 3. DNS records and CNAME analysis
        all_cnames: list[str] = list(cnames or [])
        if dns_records and "CNAME" in dns_records:
            all_cnames.extend(dns_records["CNAME"])

        for cname in all_cnames:
            cname_lower = cname.lower()
            for cdn_ind in self.CDN_INDICATORS:
                if cdn_ind in cname_lower:
                    if DomainCategory.CDN not in categories:
                        categories.append(DomainCategory.CDN)
                        tags.append("cdn_routed")
                        evidence.append(f"CNAME points to CDN provider: {cname}")

            for cloud_ind in self.CLOUD_INDICATORS:
                if cloud_ind in cname_lower:
                    if DomainCategory.CLOUD_HOSTED not in categories:
                        categories.append(DomainCategory.CLOUD_HOSTED)
                        tags.append("cloud_hosted")
                        evidence.append(f"CNAME points to cloud service: {cname}")

        # Check MX records if passed
        if dns_records and dns_records.get("MX"):
            if DomainCategory.MAIL_INFRASTRUCTURE not in categories:
                categories.append(DomainCategory.MAIL_INFRASTRUCTURE)
                tags.append("handles_mail")
                evidence.append(f"Domain possesses MX records: {dns_records['MX']}")

        # Check NS records if passed
        if dns_records and dns_records.get("NS"):
            tags.append("has_nameservers")

        # Production check: if root or www or app and not dev/staging
        is_dev_or_staging = any(
            c in (DomainCategory.DEV_ENV, DomainCategory.STAGING_ENV) for c in categories
        )
        if not is_dev_or_staging and (norm_info.is_root or sub in ("www", "app")):
            if DomainCategory.PRODUCTION not in categories:
                categories.append(DomainCategory.PRODUCTION)
                tags.append("production_tier")
                evidence.append("Identified as production asset tier")

        # Select primary category based on priority ranking
        primary = DomainCategory.UNKNOWN
        for cat in self.CATEGORY_PRIORITIES:
            if cat in categories:
                primary = cat
                break
        if primary == DomainCategory.UNKNOWN and categories:
            primary = categories[0]

        is_infra = any(
            c in (
                DomainCategory.MAIL_INFRASTRUCTURE,
                DomainCategory.NAMESERVER_INFRASTRUCTURE,
                DomainCategory.CDN,
                DomainCategory.CLOUD_HOSTED,
            )
            for c in categories
        )

        confidence_score = 0.95 if evidence and len(evidence) >= 2 else (0.80 if evidence else 0.50)

        return DomainClassificationResult(
            domain=canonical,
            primary_category=primary,
            all_categories=categories,
            tags=sorted(list(set(tags))),
            evidence=evidence,
            confidence_score=confidence_score,
            is_internal_dev_staging=is_dev_or_staging,
            is_infrastructure=is_infra,
        )


# Global singleton instance
domain_classifier = DomainClassifier()
