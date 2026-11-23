"""ReconX Stage 32 — JavaScript Origin & Hosting Boundary Classification.

Classifies scripts as same-origin, same-site, first-party, third-party,
CDN-hosted, or external provider with evidence-backed boundary checks.
"""

from __future__ import annotations

import re
from typing import Optional, Tuple
from urllib.parse import urlsplit

from reconx.core.assets.cdn import CdnHostingCorrelator
from reconx.core.assets.models import HostingRelationshipType
from reconx.core.js_discovery.models import HostingClassification


class JsHostingClassifier:
    """Classifies script hosting relationships relative to the target application origin."""

    EXTERNAL_PROVIDERS = [
        ("Google Tag Manager", re.compile(r'googletagmanager\.com', re.IGNORECASE)),
        ("Google Analytics", re.compile(r'google-analytics\.com', re.IGNORECASE)),
        ("Stripe", re.compile(r'js\.stripe\.com', re.IGNORECASE)),
        ("Sentry", re.compile(r'browser\.sentry-cdn\.com', re.IGNORECASE)),
        ("Intercom", re.compile(r'widget\.intercom\.io', re.IGNORECASE)),
        ("Hotjar", re.compile(r'static\.hotjar\.com', re.IGNORECASE)),
        ("Facebook Pixel", re.compile(r'connect\.facebook\.net', re.IGNORECASE)),
    ]

    @classmethod
    def classify_hosting(
        cls,
        script_url: str,
        target_root_url: str,
    ) -> Tuple[HostingClassification, Optional[str], list[str]]:
        """Classify script origin relation to target application."""
        evidence: list[str] = []
        parsed_script = urlsplit(script_url)
        parsed_target = urlsplit(target_root_url)

        script_host = (parsed_script.hostname or "").lower()
        target_host = (parsed_target.hostname or "").lower()

        # 1. Exact same-origin match (scheme, host, port)
        if (
            parsed_script.scheme.lower() == parsed_target.scheme.lower()
            and script_host == target_host
            and parsed_script.port == parsed_target.port
        ):
            evidence.append(f"Script URL shares exact scheme, host, and port with target ({script_host})")
            return HostingClassification.SAME_ORIGIN, None, evidence

        # 2. Known external SaaS / widget providers
        for provider_name, pattern in cls.EXTERNAL_PROVIDERS:
            if pattern.search(script_host):
                evidence.append(f"Script hosted by external third-party provider ({provider_name})")
                return HostingClassification.EXTERNAL_PROVIDER, None, evidence

        # 3. Check CDN via Stage 31 CdnHostingCorrelator
        cdn_rel = CdnHostingCorrelator.correlate_hosting("temp", script_url, target_host)
        if cdn_rel.hosting_type == HostingRelationshipType.CDN_HOSTED:
            evidence.append(f"Script delivered through CDN ({cdn_rel.cdn_provider})")
            return HostingClassification.CDN_HOSTED, cdn_rel.cdn_provider, evidence

        # 4. Same-site / First-party subdomain check
        clean_target = target_host
        if clean_target.startswith("www."):
            clean_target = clean_target[4:]

        clean_script = script_host
        if clean_script.startswith("www."):
            clean_script = clean_script[4:]

        if clean_script == clean_target or clean_script.endswith(f".{clean_target}"):
            evidence.append(f"Script hosted on authorized target domain/subdomain ({clean_script})")
            return HostingClassification.FIRST_PARTY_HOSTED, None, evidence

        # 5. External third-party
        evidence.append(f"Script hosted on external unmanaged domain ({script_host})")
        return HostingClassification.THIRD_PARTY_HOSTED, None, evidence
