"""ReconX Stage 31 — Third-Party Library and Framework Identification.

Fingerprints frontend client libraries and web frameworks from asset URLs,
banner comments, and runtime structural patterns with calibrated confidence scoring.
"""

from __future__ import annotations

import re
import uuid
from typing import List, Optional

from reconx.core.assets.models import AssetLibraryIdentification


class ThirdPartyLibraryIdentifier:
    """Detects third-party libraries and frameworks from asset URLs and source content."""

    LIBRARY_RULES = [
        {
            "name": "jQuery",
            "banner_regex": re.compile(r"/\*!\s*jQuery\s+v([0-9.]+)", re.IGNORECASE),
            "url_regex": re.compile(r"jquery[-.]([0-9.]+)(?:\.min)?\.js", re.IGNORECASE),
            "fallback_url": re.compile(r"/jquery(?:\.min)?\.js", re.IGNORECASE),
            "pattern_regex": re.compile(r"\bjQuery\s*=\s*window\.jQuery\b"),
        },
        {
            "name": "React",
            "banner_regex": re.compile(r"/\*!.*?\bReact\s+v([0-9.]+)", re.IGNORECASE),
            "url_regex": re.compile(r"react@([0-9.]+)/", re.IGNORECASE),
            "fallback_url": re.compile(r"/react(?:\.production\.min)?\.js", re.IGNORECASE),
            "pattern_regex": re.compile(r"__REACT_DEVTOOLS_GLOBAL_HOOK__|react\.production\.min\.js"),
        },
        {
            "name": "Vue.js",
            "banner_regex": re.compile(r"/\*!\s*Vue\.js\s+v([0-9.]+)", re.IGNORECASE),
            "url_regex": re.compile(r"vue@([0-9.]+)/", re.IGNORECASE),
            "fallback_url": re.compile(r"/vue(?:\.runtime)?(?:\.min)?\.js", re.IGNORECASE),
            "pattern_regex": re.compile(r"__VUE__|\bVue\.component\b"),
        },
        {
            "name": "Angular",
            "banner_regex": re.compile(r"@angular/core.*?v([0-9.]+)", re.IGNORECASE),
            "url_regex": re.compile(r"@angular/core@([0-9.]+)/", re.IGNORECASE),
            "fallback_url": re.compile(r"/angular(?:\.min)?\.js", re.IGNORECASE),
            "pattern_regex": re.compile(r"ng-version=['\"]([0-9.]+)['\"]"),
        },
        {
            "name": "Bootstrap",
            "banner_regex": re.compile(r"/\*!\s*Bootstrap\s+v([0-9.]+)", re.IGNORECASE),
            "url_regex": re.compile(r"bootstrap[-.]([0-9.]+)(?:\.min)?\.(?:js|css)", re.IGNORECASE),
            "fallback_url": re.compile(r"/bootstrap(?:\.min)?\.(?:js|css)", re.IGNORECASE),
            "pattern_regex": re.compile(r"\.bootstrap-switch|\.btn-primary|\.navbar-expand"),
        },
        {
            "name": "Tailwind CSS",
            "banner_regex": None,
            "url_regex": re.compile(r"tailwind[-.]([0-9.]+)(?:\.min)?\.css", re.IGNORECASE),
            "fallback_url": re.compile(r"/tailwind(?:\.min)?\.css", re.IGNORECASE),
            "pattern_regex": re.compile(r"tailwindcss/|\.tw-"),
        },
        {
            "name": "Lodash",
            "banner_regex": re.compile(r"/\*!\s*Lodash\s+v([0-9.]+)", re.IGNORECASE),
            "url_regex": re.compile(r"lodash[-.]([0-9.]+)(?:\.min)?\.js", re.IGNORECASE),
            "fallback_url": re.compile(r"/lodash(?:\.min)?\.js", re.IGNORECASE),
            "pattern_regex": re.compile(r"\b_\.VERSION\s*=\s*['\"]([0-9.]+)['\"]"),
        },
        {
            "name": "Axios",
            "banner_regex": re.compile(r"/\*!\s*axios\s+v([0-9.]+)", re.IGNORECASE),
            "url_regex": re.compile(r"axios[-.]([0-9.]+)(?:\.min)?\.js", re.IGNORECASE),
            "fallback_url": re.compile(r"/axios(?:\.min)?\.js", re.IGNORECASE),
            "pattern_regex": re.compile(r"\baxios\.create\b|\baxios/lib/"),
        },
        {
            "name": "Moment.js",
            "banner_regex": re.compile(r"/\*!\s*version\s*:\s*([0-9.]+)\s*-\s*momentjs", re.IGNORECASE),
            "url_regex": re.compile(r"moment[-.]([0-9.]+)(?:\.min)?\.js", re.IGNORECASE),
            "fallback_url": re.compile(r"/moment(?:\.min)?\.js", re.IGNORECASE),
            "pattern_regex": re.compile(r"moment\.duration|moment\.utc"),
        },
        {
            "name": "Chart.js",
            "banner_regex": re.compile(r"/\*!\s*Chart\.js\s+v([0-9.]+)", re.IGNORECASE),
            "url_regex": re.compile(r"chart[-.]([0-9.]+)(?:\.min)?\.js", re.IGNORECASE),
            "fallback_url": re.compile(r"/chart(?:\.min)?\.js", re.IGNORECASE),
            "pattern_regex": re.compile(r"\bChart\.register\b|\bChart\.defaults\b"),
        },
        {
            "name": "FontAwesome",
            "banner_regex": re.compile(r"Font\s+Awesome\s+Free\s+([0-9.]+)", re.IGNORECASE),
            "url_regex": re.compile(r"font-awesome[-.]([0-9.]+)", re.IGNORECASE),
            "fallback_url": re.compile(r"/all(?:\.min)?\.css|/font-awesome", re.IGNORECASE),
            "pattern_regex": re.compile(r"\.fa-[a-z0-9-]+::before"),
        },
        {
            "name": "Alpine.js",
            "banner_regex": re.compile(r"/\*!\s*Alpine\.js\s+v([0-9.]+)", re.IGNORECASE),
            "url_regex": re.compile(r"alpinejs@([0-9.]+)/", re.IGNORECASE),
            "fallback_url": re.compile(r"/alpine(?:\.min)?\.js", re.IGNORECASE),
            "pattern_regex": re.compile(r"\bAlpine\.data\b|\bAlpine\.start\b"),
        },
        {
            "name": "Sentry",
            "banner_regex": re.compile(r"@sentry/browser\s+([0-9.]+)", re.IGNORECASE),
            "url_regex": re.compile(r"sentry[-.]([0-9.]+)", re.IGNORECASE),
            "fallback_url": re.compile(r"bundle\.tracing\.min\.js|sentry", re.IGNORECASE),
            "pattern_regex": re.compile(r"__SENTRY__|\bSentry\.init\b"),
        },
        {
            "name": "Google Analytics",
            "banner_regex": None,
            "url_regex": re.compile(r"(?:google-analytics\.com/analytics\.js|googletagmanager\.com/gtm\.js)", re.IGNORECASE),
            "fallback_url": re.compile(r"googletagmanager\.com", re.IGNORECASE),
            "pattern_regex": re.compile(r"\bgtag\s*\(|google-analytics\.com"),
        },
    ]

    @classmethod
    def identify_libraries(
        cls,
        asset_id: str,
        asset_url: str,
        content_text: Optional[str] = None,
    ) -> List[AssetLibraryIdentification]:
        """Inspect asset URL and optional source text for third-party libraries."""
        identifications: List[AssetLibraryIdentification] = []

        for rule in cls.LIBRARY_RULES:
            name = rule["name"]
            version: Optional[str] = None
            evidence: List[str] = []
            confidence = 0.70

            # 1. Try banner comment regex if content is available
            if content_text and rule.get("banner_regex"):
                b_match = rule["banner_regex"].search(content_text[:4096])
                if b_match:
                    version = b_match.group(1)
                    evidence.append(f"Matched official banner comment with version: '{version}'")
                    confidence = 0.98

            # 2. Try URL regex with version
            if not version and rule.get("url_regex"):
                u_match = rule["url_regex"].search(asset_url)
                if u_match:
                    version = u_match.group(1)
                    evidence.append(f"Asset URL contains library and version marker: '{version}'")
                    confidence = max(confidence, 0.90)

            # 3. Try pattern regex in content
            if content_text and rule.get("pattern_regex"):
                p_match = rule["pattern_regex"].search(content_text[:8192])
                if p_match:
                    evidence.append(f"Content contains unique library runtime signature: '{p_match.group(0)[:60]}'")
                    confidence = max(confidence, 0.85)
                    if not version and p_match.lastindex and p_match.lastindex >= 1:
                        version = p_match.group(1)

            # 4. Fallback URL filename matching
            if not evidence and rule.get("fallback_url"):
                if rule["fallback_url"].search(asset_url):
                    evidence.append(f"Asset URL matches known library filename pattern")
                    confidence = 0.75

            if evidence:
                identifications.append(
                    AssetLibraryIdentification(
                        identification_id=f"lib_{uuid.uuid4().hex[:12]}",
                        asset_id=asset_id,
                        name=name,
                        version=version,
                        confidence=confidence,
                        evidence=evidence,
                        detection_method="signature",
                        dataset_name="reconx_asset_fingerprint_rules",
                        rule_version="1.0.0",
                    )
                )

        return identifications
