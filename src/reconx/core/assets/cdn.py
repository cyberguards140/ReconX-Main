"""ReconX Stage 31 — CDN & Hosting Infrastructure Correlation.

Correlates asset hostnames, DNS patterns, and HTTP response headers with known
CDN providers and classifies hosting relationships into first-party, third-party, and CDN-hosted.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional
from urllib.parse import urlsplit

from reconx.core.assets.models import (
    AssetHostingRelationship,
    HostingRelationshipType,
)


class CdnHostingCorrelator:
    """Correlates web assets with content delivery networks and edge hosting infrastructure."""

    CDN_HOSTNAME_PATTERNS = [
        ("Cloudflare", re.compile(r"(?:cdnjs\.cloudflare\.com|\.cloudflare\.com)$", re.IGNORECASE)),
        ("AWS CloudFront", re.compile(r"\.cloudfront\.net$", re.IGNORECASE)),
        ("Akamai", re.compile(r"(?:\.akamai\.net|\.akamaiedge\.net|\.edgekey\.net)$", re.IGNORECASE)),
        ("Fastly", re.compile(r"\.fastly\.net$", re.IGNORECASE)),
        ("jsDelivr", re.compile(r"cdn\.jsdelivr\.net$", re.IGNORECASE)),
        ("unpkg", re.compile(r"unpkg\.com$", re.IGNORECASE)),
        ("Google Cloud CDN", re.compile(r"(?:\.googleusercontent\.com|ajax\.googleapis\.com)$", re.IGNORECASE)),
        ("Azure CDN", re.compile(r"(?:\.azureedge\.net|\.vo\.msecnd\.net)$", re.IGNORECASE)),
    ]

    CDN_HEADER_SIGNATURES = [
        ("Cloudflare", ["cf-ray", "cf-cache-status"]),
        ("AWS CloudFront", ["x-amz-cf-id", "x-amz-cf-pop"]),
        ("Akamai", ["x-akamai-transformed", "akamai-origin-hop"]),
        ("Fastly", ["fastly-debug-digest", "x-served-by"]),
    ]

    @classmethod
    def correlate_hosting(
        cls,
        asset_id: str,
        asset_url: str,
        target_root_host: str,
        headers: Optional[Dict[str, str]] = None,
        ip_address: Optional[str] = None,
        asn: Optional[int] = None,
    ) -> AssetHostingRelationship:
        """Classify asset hosting into FIRST_PARTY, THIRD_PARTY, or CDN_HOSTED."""
        parsed = urlsplit(asset_url)
        asset_host = parsed.hostname or ""
        evidence: List[str] = []
        cdn_provider: Optional[str] = None

        # 1. Inspect hostname for known CDN domains
        for provider, pattern in cls.CDN_HOSTNAME_PATTERNS:
            if pattern.search(asset_host):
                cdn_provider = provider
                evidence.append(f"Hostname matches {provider} domain signature")
                break

        # 2. Inspect response headers for CDN markers
        if headers:
            headers_lower = {k.lower(): v for k, v in headers.items()}
            server_header = headers_lower.get("server", "").lower()

            if "cloudflare" in server_header:
                cdn_provider = cdn_provider or "Cloudflare"
                evidence.append("Server header identifies Cloudflare")

            for provider, sig_headers in cls.CDN_HEADER_SIGNATURES:
                for sig in sig_headers:
                    if sig in headers_lower:
                        cdn_provider = cdn_provider or provider
                        evidence.append(f"Response header '{sig}' indicates {provider}")

        # 3. Determine base domains for first-party check
        clean_target = target_root_host.lower()
        if clean_target.startswith("www."):
            clean_target = clean_target[4:]

        clean_asset = asset_host.lower()
        if clean_asset.startswith("www."):
            clean_asset = clean_asset[4:]

        is_same_domain = clean_asset == clean_target or clean_asset.endswith(f".{clean_target}")

        if cdn_provider:
            hosting_type = HostingRelationshipType.CDN_HOSTED
            evidence.append(f"Resource is fronted or hosted by CDN ({cdn_provider})")
        elif is_same_domain:
            hosting_type = HostingRelationshipType.FIRST_PARTY
            evidence.append(f"Hostname '{asset_host}' belongs to target domain '{clean_target}'")
        else:
            hosting_type = HostingRelationshipType.THIRD_PARTY
            evidence.append(f"Hostname '{asset_host}' is external to target domain '{clean_target}'")

        return AssetHostingRelationship(
            asset_id=asset_id,
            hostname=asset_host,
            ip_address=ip_address,
            asn=asn,
            cdn_provider=cdn_provider,
            hosting_provider=cdn_provider or ("First-Party Host" if is_same_domain else "Third-Party Host"),
            hosting_type=hosting_type,
            evidence=evidence,
        )
