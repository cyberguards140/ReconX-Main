"""
ReconX Stage 15 — Hostname & DNS Pattern Intelligence Matcher.
Identifies cloud providers, CDN platforms, load balancers, object storage, and serverless
endpoints from CNAME targets, hostname naming conventions, and nameserver delegations.
Enforces ReDoS-safe prefix and suffix matching without unbounded regular expressions.
"""

from __future__ import annotations

import logging
import re
from typing import Optional

from reconx.core.cloud.models import (
    CloudEvidenceItem,
    CloudEvidenceType,
    CloudServiceCategory,
    HostnamePatternRule,
)

logger = logging.getLogger("reconx.core.cloud.patterns")

# Authoritative catalog of ReDoS-safe pattern rules
PATTERN_RULES: list[HostnamePatternRule] = [
    # -----------------------------------------------------------------------
    # Amazon Web Services (AWS)
    # -----------------------------------------------------------------------
    HostnamePatternRule(
        rule_id="aws_cloudfront_cname",
        provider_id="aws",
        pattern_type="suffix",
        pattern=".cloudfront.net",
        service_category=CloudServiceCategory.CDN_EDGE_DELIVERY,
        confidence_weight=0.95,
        description="Amazon CloudFront CDN Distribution Target",
    ),
    HostnamePatternRule(
        rule_id="aws_s3_cname",
        provider_id="aws",
        pattern_type="suffix",
        pattern=".s3.amazonaws.com",
        service_category=CloudServiceCategory.OBJECT_STORAGE,
        confidence_weight=0.95,
        description="Amazon S3 Object Storage Bucket",
    ),
    HostnamePatternRule(
        rule_id="aws_s3_website_cname",
        provider_id="aws",
        pattern_type="regex",
        pattern=r"\.s3-website[-.][a-z0-9-]+\.amazonaws\.com$",
        service_category=CloudServiceCategory.STATIC_WEB,
        confidence_weight=0.95,
        description="Amazon S3 Static Website Hosting Endpoint",
    ),
    HostnamePatternRule(
        rule_id="aws_elb_cname",
        provider_id="aws",
        pattern_type="suffix",
        pattern=".elb.amazonaws.com",
        service_category=CloudServiceCategory.LOAD_BALANCER,
        confidence_weight=0.95,
        description="Amazon Elastic Load Balancer (ALB/NLB/CLB)",
    ),
    HostnamePatternRule(
        rule_id="aws_elasticbeanstalk_cname",
        provider_id="aws",
        pattern_type="suffix",
        pattern=".elasticbeanstalk.com",
        service_category=CloudServiceCategory.APPLICATION_PLATFORM,
        confidence_weight=0.90,
        description="AWS Elastic Beanstalk Application Environment",
    ),
    HostnamePatternRule(
        rule_id="aws_apigateway_cname",
        provider_id="aws",
        pattern_type="regex",
        pattern=r"\.execute-api\.[a-z0-9-]+\.amazonaws\.com$",
        service_category=CloudServiceCategory.API_GATEWAY,
        confidence_weight=0.95,
        description="Amazon API Gateway Execution Endpoint",
    ),

    # -----------------------------------------------------------------------
    # Microsoft Azure
    # -----------------------------------------------------------------------
    HostnamePatternRule(
        rule_id="azure_frontdoor_cname",
        provider_id="azure",
        pattern_type="suffix",
        pattern=".azurefd.net",
        service_category=CloudServiceCategory.CDN_EDGE_DELIVERY,
        confidence_weight=0.95,
        description="Azure Front Door CDN & Routing Service",
    ),
    HostnamePatternRule(
        rule_id="azure_cdn_cname",
        provider_id="azure",
        pattern_type="suffix",
        pattern=".azureedge.net",
        service_category=CloudServiceCategory.CDN_EDGE_DELIVERY,
        confidence_weight=0.95,
        description="Azure CDN Edge Endpoint",
    ),
    HostnamePatternRule(
        rule_id="azure_blob_cname",
        provider_id="azure",
        pattern_type="suffix",
        pattern=".blob.core.windows.net",
        service_category=CloudServiceCategory.OBJECT_STORAGE,
        confidence_weight=0.95,
        description="Azure Blob Object Storage Container",
    ),
    HostnamePatternRule(
        rule_id="azure_appservice_cname",
        provider_id="azure",
        pattern_type="suffix",
        pattern=".azurewebsites.net",
        service_category=CloudServiceCategory.APPLICATION_PLATFORM,
        confidence_weight=0.95,
        description="Azure App Service Web Application",
    ),
    HostnamePatternRule(
        rule_id="azure_trafficmanager_cname",
        provider_id="azure",
        pattern_type="suffix",
        pattern=".trafficmanager.net",
        service_category=CloudServiceCategory.LOAD_BALANCER,
        confidence_weight=0.90,
        description="Azure Traffic Manager DNS Load Balancer",
    ),

    # -----------------------------------------------------------------------
    # Google Cloud Platform (GCP)
    # -----------------------------------------------------------------------
    HostnamePatternRule(
        rule_id="gcp_appengine_cname",
        provider_id="gcp",
        pattern_type="suffix",
        pattern=".appspot.com",
        service_category=CloudServiceCategory.APPLICATION_PLATFORM,
        confidence_weight=0.95,
        description="Google App Engine Platform",
    ),
    HostnamePatternRule(
        rule_id="gcp_gcs_cname",
        provider_id="gcp",
        pattern_type="suffix",
        pattern="storage.googleapis.com",
        service_category=CloudServiceCategory.OBJECT_STORAGE,
        confidence_weight=0.95,
        description="Google Cloud Storage Bucket",
    ),

    # -----------------------------------------------------------------------
    # Cloudflare
    # -----------------------------------------------------------------------
    HostnamePatternRule(
        rule_id="cloudflare_cdn_cname",
        provider_id="cloudflare",
        pattern_type="suffix",
        pattern=".cloudflare.net",
        service_category=CloudServiceCategory.CDN_EDGE_DELIVERY,
        confidence_weight=0.95,
        description="Cloudflare Edge Proxy Target",
    ),
    HostnamePatternRule(
        rule_id="cloudflare_workers_cname",
        provider_id="cloudflare",
        pattern_type="suffix",
        pattern=".workers.dev",
        service_category=CloudServiceCategory.SERVERLESS,
        confidence_weight=0.95,
        description="Cloudflare Workers Serverless Script",
    ),
    HostnamePatternRule(
        rule_id="cloudflare_pages_cname",
        provider_id="cloudflare",
        pattern_type="suffix",
        pattern=".pages.dev",
        service_category=CloudServiceCategory.STATIC_WEB,
        confidence_weight=0.95,
        description="Cloudflare Pages Static Site Deployment",
    ),

    # -----------------------------------------------------------------------
    # Fastly & Akamai
    # -----------------------------------------------------------------------
    HostnamePatternRule(
        rule_id="fastly_cdn_cname",
        provider_id="fastly",
        pattern_type="suffix",
        pattern=".fastly.net",
        service_category=CloudServiceCategory.CDN_EDGE_DELIVERY,
        confidence_weight=0.95,
        description="Fastly Global Edge Cloud Target",
    ),
    HostnamePatternRule(
        rule_id="akamai_edgekey_cname",
        provider_id="akamai",
        pattern_type="suffix",
        pattern=".edgekey.net",
        service_category=CloudServiceCategory.CDN_EDGE_DELIVERY,
        confidence_weight=0.95,
        description="Akamai EdgeKey TLS Caching Network",
    ),
    HostnamePatternRule(
        rule_id="akamai_edgesuite_cname",
        provider_id="akamai",
        pattern_type="suffix",
        pattern=".edgesuite.net",
        service_category=CloudServiceCategory.CDN_EDGE_DELIVERY,
        confidence_weight=0.95,
        description="Akamai EdgeSuite Content Distribution Network",
    ),

    # -----------------------------------------------------------------------
    # Application Hosting Platforms
    # -----------------------------------------------------------------------
    HostnamePatternRule(
        rule_id="vercel_app_cname",
        provider_id="vercel",
        pattern_type="suffix",
        pattern=".vercel.app",
        service_category=CloudServiceCategory.APPLICATION_PLATFORM,
        confidence_weight=0.95,
        description="Vercel Edge Application Deployment",
    ),
    HostnamePatternRule(
        rule_id="netlify_app_cname",
        provider_id="netlify",
        pattern_type="suffix",
        pattern=".netlify.app",
        service_category=CloudServiceCategory.APPLICATION_PLATFORM,
        confidence_weight=0.95,
        description="Netlify Jamstack Application Target",
    ),
    HostnamePatternRule(
        rule_id="heroku_app_cname",
        provider_id="heroku",
        pattern_type="suffix",
        pattern=".herokuapp.com",
        service_category=CloudServiceCategory.APPLICATION_PLATFORM,
        confidence_weight=0.95,
        description="Heroku Dyno Router Target",
    ),
    HostnamePatternRule(
        rule_id="github_pages_cname",
        provider_id="github_pages",
        pattern_type="suffix",
        pattern=".github.io",
        service_category=CloudServiceCategory.STATIC_WEB,
        confidence_weight=0.95,
        description="GitHub Pages Static Repository Site",
    ),
]


class HostnamePatternMatcher:
    """Safe pattern matcher for cloud CNAMEs, hostnames, and NS records."""

    def __init__(self) -> None:
        self._rules = PATTERN_RULES
        self._compiled_regexes: dict[str, re.Pattern[str]] = {}
        for r in self._rules:
            if r.pattern_type == "regex":
                try:
                    self._compiled_regexes[r.rule_id] = re.compile(r.pattern, re.IGNORECASE)
                except re.error as e:
                    logger.error("Failed to compile pattern regex %s: %s", r.rule_id, e)

    def match_hostname_or_cname(self, hostname: str) -> list[CloudEvidenceItem]:
        """
        Evaluate a target hostname or CNAME target against all active cloud pattern rules.
        """
        clean = (hostname or "").lower().strip().rstrip(".")
        if not clean:
            return []

        evidence: list[CloudEvidenceItem] = []

        for rule in self._rules:
            is_match = False
            if rule.pattern_type == "suffix":
                needle = rule.pattern.lower().rstrip(".")
                if needle.startswith("."):
                    if clean.endswith(needle) or clean == needle.lstrip("."):
                        is_match = True
                else:
                    if clean.endswith(needle):
                        is_match = True
            elif rule.pattern_type == "regex":
                reg = self._compiled_regexes.get(rule.rule_id)
                if reg and reg.search(clean):
                    is_match = True

            if is_match:
                evidence.append(CloudEvidenceItem(
                    evidence_type=CloudEvidenceType.CNAME_PATTERN,
                    indicator=clean,
                    provider_id=rule.provider_id,
                    weight=rule.confidence_weight,
                    service_hint=rule.service_category,
                    details=rule.description,
                ))

        return evidence

    def match_nameserver(self, ns_hostname: str) -> Optional[CloudEvidenceItem]:
        """
        Identify managed DNS hosting from authoritative nameserver domain names.
        """
        clean = (ns_hostname or "").lower().strip().rstrip(".")
        if not clean:
            return None

        if "awsdns-" in clean:
            return CloudEvidenceItem(
                evidence_type=CloudEvidenceType.NS_PATTERN,
                indicator=clean,
                provider_id="aws",
                weight=0.95,
                service_hint=CloudServiceCategory.MANAGED_DNS,
                details="Amazon Route 53 Managed DNS Server",
            )
        elif "cloudflare.com" in clean:
            return CloudEvidenceItem(
                evidence_type=CloudEvidenceType.NS_PATTERN,
                indicator=clean,
                provider_id="cloudflare",
                weight=0.95,
                service_hint=CloudServiceCategory.MANAGED_DNS,
                details="Cloudflare Authoritative DNS Server",
            )
        elif "azure-dns" in clean:
            return CloudEvidenceItem(
                evidence_type=CloudEvidenceType.NS_PATTERN,
                indicator=clean,
                provider_id="azure",
                weight=0.95,
                service_hint=CloudServiceCategory.MANAGED_DNS,
                details="Microsoft Azure DNS Server",
            )
        elif "googledomains.com" in clean or "googlecloudops" in clean:
            return CloudEvidenceItem(
                evidence_type=CloudEvidenceType.NS_PATTERN,
                indicator=clean,
                provider_id="gcp",
                weight=0.95,
                service_hint=CloudServiceCategory.MANAGED_DNS,
                details="Google Cloud DNS Server",
            )

        return None


pattern_matcher = HostnamePatternMatcher()
