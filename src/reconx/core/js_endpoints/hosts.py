"""ReconX Stage 33 — Hostname, Domain & External Service Reference Extraction.

Statically discovers fully-qualified domain names and external hosting endpoints
referenced in ECMAScript bundles, categorizing their boundary relationship to the target.
"""

from __future__ import annotations

import re
import uuid
from typing import Dict, List, Optional, Set
from urllib.parse import urlsplit

from reconx.core.assets.normalizer import AssetIdentityNormalizer
from reconx.core.js_endpoints.models import JsHostReference, JsHostingBoundary


class HostReferenceExtractor:
    """Extracts and classifies hostnames, domains, and SaaS providers referenced in JS source."""

    # Matches absolute HTTP/HTTPS URLs
    URL_HOST_RE = re.compile(
        r'\b(?:https?|wss?)://(?P<host>[a-zA-Z0-9_\-.]+(?::[0-9]+)?)(?:/[^\s"\'`<>)]*)?',
        re.IGNORECASE,
    )

    # Known SaaS & Cloud Service Signatures
    SAAS_SERVICES: Dict[str, str] = {
        "google-analytics.com": "Google Analytics",
        "googletagmanager.com": "Google Tag Manager",
        "sentry.io": "Sentry Error Tracking",
        "stripe.com": "Stripe Payments",
        "paypal.com": "PayPal Payments",
        "hotjar.com": "Hotjar User Analytics",
        "datadoghq.com": "Datadog Monitoring",
        "segment.io": "Segment Analytics",
        "segment.com": "Segment Analytics",
        "intercom.io": "Intercom Chat",
        "mixpanel.com": "Mixpanel Analytics",
        "amazonaws.com": "Amazon Web Services",
        "azure.com": "Microsoft Azure",
        "cloudflare.com": "Cloudflare",
        "fastly.net": "Fastly CDN",
        "akamaihd.net": "Akamai CDN",
        "jsdelivr.net": "jsDelivr CDN",
        "unpkg.com": "unpkg CDN",
        "cdnjs.cloudflare.com": "cdnjs CDN",
    }

    CDN_DOMAINS = {
        "cloudflare.com", "fastly.net", "akamaihd.net", "jsdelivr.net", "unpkg.com",
        "cdnjs.cloudflare.com", "cloudfront.net", "edgekey.net",
    }

    @classmethod
    def extract_from_source(
        cls,
        source: str,
        source_script_url: str,
        target_seed_url: str,
    ) -> List[JsHostReference]:
        """Scan source code for hostnames, domains, and categorize boundary relationships."""
        seed_host = urlsplit(target_seed_url).hostname or ""
        seed_domain = ".".join(seed_host.split(".")[-2:]) if seed_host else ""

        hosts_found: Dict[str, JsHostReference] = {}

        for m in cls.URL_HOST_RE.finditer(source):
            raw_url = m.group(0)
            parsed = urlsplit(raw_url)
            hostname = parsed.hostname
            if not hostname or hostname in ("localhost", "127.0.0.1", "0.0.0.0"):
                continue

            hostname_lower = hostname.lower()
            if hostname_lower not in hosts_found:
                scheme = parsed.scheme.lower()
                port = parsed.port

                # Classify boundary
                boundary = JsHostingBoundary.UNKNOWN
                service_name = None

                for saas_domain, name in cls.SAAS_SERVICES.items():
                    if hostname_lower == saas_domain or hostname_lower.endswith("." + saas_domain):
                        service_name = name
                        break

                if any(hostname_lower == cdn or hostname_lower.endswith("." + cdn) for cdn in cls.CDN_DOMAINS):
                    boundary = JsHostingBoundary.CDN_HOSTED
                elif service_name:
                    boundary = JsHostingBoundary.EXTERNAL_SAAS
                elif seed_host and hostname_lower == seed_host:
                    boundary = JsHostingBoundary.SAME_ORIGIN
                elif seed_domain and (hostname_lower == seed_domain or hostname_lower.endswith("." + seed_domain)):
                    boundary = JsHostingBoundary.SAME_SITE
                else:
                    boundary = JsHostingBoundary.THIRD_PARTY_HOSTED

                ref = JsHostReference(
                    host_id=f"host_{uuid.uuid4().hex[:12]}",
                    hostname=hostname_lower,
                    port=port,
                    scheme=scheme,
                    hosting_classification=boundary,
                    service_name=service_name,
                    source_script_url=source_script_url,
                    reference_count=1,
                )
                hosts_found[hostname_lower] = ref
            else:
                hosts_found[hostname_lower].reference_count += 1

        return list(hosts_found.values())
