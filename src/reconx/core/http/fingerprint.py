"""
ReconX Stage 24 — Web Server & Technology Fingerprinting Engine.
Collects evidence-based technology observations across headers, cookies, meta tags, and body structures,
explicitly tracking evidence provenance, matched patterns, and confidence scores without false inferences.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from reconx.core.http.models import (
    BodyMetadata,
    CookieMetadata,
    TechnologyCategory,
    TechnologyObservation,
)

# Authoritative evidence-based fingerprint catalogue
FINGERPRINT_RULES: List[Dict[str, Any]] = [
    # --- WEB SERVERS ---
    {
        "name": "Nginx",
        "category": TechnologyCategory.WEB_SERVER,
        "headers": [("server", r"^nginx(?:/([\d.]+))?", 1.0)],
        "body_patterns": [r"Welcome to nginx!", r"<center>nginx</center>"],
    },
    {
        "name": "Apache HTTP Server",
        "category": TechnologyCategory.WEB_SERVER,
        "headers": [("server", r"^Apache(?:/([\d.]+))?", 1.0)],
        "body_patterns": [r"Apache Server at", r"It works! Apache"],
    },
    {
        "name": "Microsoft-IIS",
        "category": TechnologyCategory.WEB_SERVER,
        "headers": [("server", r"^Microsoft-IIS(?:/([\d.]+))?", 1.0), ("x-powered-by", r"ASP\.NET", 0.9)],
        "body_patterns": [r"iisstart\.htm", r"Microsoft Internet Information Services"],
    },
    {
        "name": "LiteSpeed",
        "category": TechnologyCategory.WEB_SERVER,
        "headers": [("server", r"LiteSpeed", 1.0)],
        "body_patterns": [r"Proudly Powered by LiteSpeed Web Server"],
    },
    {
        "name": "Caddy",
        "category": TechnologyCategory.WEB_SERVER,
        "headers": [("server", r"^Caddy", 1.0)],
        "body_patterns": [],
    },
    {
        "name": "Traefik",
        "category": TechnologyCategory.REVERSE_PROXY,
        "headers": [("server", r"^traefik", 1.0)],
        "body_patterns": [],
    },
    {
        "name": "Envoy",
        "category": TechnologyCategory.REVERSE_PROXY,
        "headers": [("server", r"^envoy", 1.0)],
        "body_patterns": [],
    },
    {
        "name": "Uvicorn",
        "category": TechnologyCategory.APP_SERVER,
        "headers": [("server", r"^uvicorn", 1.0)],
        "body_patterns": [],
    },
    {
        "name": "Gunicorn",
        "category": TechnologyCategory.APP_SERVER,
        "headers": [("server", r"^gunicorn(?:/([\d.]+))?", 1.0)],
        "body_patterns": [],
    },
    {
        "name": "Werkzeug",
        "category": TechnologyCategory.APP_SERVER,
        "headers": [("server", r"^Werkzeug(?:/([\d.]+))?", 1.0)],
        "body_patterns": [],
    },

    # --- CDNs & REVERSE PROXIES ---
    {
        "name": "Cloudflare",
        "category": TechnologyCategory.CDN,
        "headers": [
            ("server", r"^cloudflare", 1.0),
            ("cf-ray", r".+", 0.95),
            ("cf-cache-status", r".+", 0.95),
        ],
        "cookies": ["__cf_bm", "__cfduid", "cf_clearance"],
        "body_patterns": [r"cdnjs\.cloudflare\.com"],
    },
    {
        "name": "AWS CloudFront",
        "category": TechnologyCategory.CDN,
        "headers": [("x-amz-cf-id", r".+", 1.0), ("via", r"CloudFront", 0.95)],
        "body_patterns": [],
    },
    {
        "name": "Fastly",
        "category": TechnologyCategory.CDN,
        "headers": [("x-fastly-request-id", r".+", 1.0), ("via", r"varnish.*fastly", 0.95)],
        "body_patterns": [],
    },
    {
        "name": "Akamai",
        "category": TechnologyCategory.CDN,
        "headers": [("x-akamai-transformed", r".+", 1.0), ("server", r"AkamaiGHost", 1.0)],
        "body_patterns": [],
    },
    {
        "name": "Varnish Cache",
        "category": TechnologyCategory.REVERSE_PROXY,
        "headers": [("via", r"varnish", 0.95), ("x-varnish", r"\d+", 0.95)],
        "body_patterns": [],
    },

    # --- FRAMEWORKS & RUNTIMES ---
    {
        "name": "Next.js",
        "category": TechnologyCategory.WEB_FRAMEWORK,
        "headers": [("x-powered-by", r"Next\.js", 1.0)],
        "body_patterns": [r"/_next/static/", r"__NEXT_DATA__", r"/_next/data/"],
    },
    {
        "name": "React",
        "category": TechnologyCategory.JS_LIBRARY,
        "headers": [],
        "body_patterns": [r"data-reactroot", r"react-dom", r"react\.production\.min\.js"],
    },
    {
        "name": "Vue.js",
        "category": TechnologyCategory.WEB_FRAMEWORK,
        "headers": [],
        "body_patterns": [r"data-v-[a-f0-9]{6,8}", r"vue\.global\.js", r"vue\.runtime"],
    },
    {
        "name": "Django",
        "category": TechnologyCategory.WEB_FRAMEWORK,
        "cookies": ["csrftoken", "sessionid"],
        "body_patterns": [r"csrfmiddlewaretoken", r"__admin_media_prefix__"],
    },
    {
        "name": "Flask",
        "category": TechnologyCategory.WEB_FRAMEWORK,
        "headers": [("server", r"Werkzeug", 0.8)],
        "cookies": ["session"],
        "body_patterns": [],
    },
    {
        "name": "Laravel",
        "category": TechnologyCategory.WEB_FRAMEWORK,
        "cookies": ["laravel_session", "XSRF-TOKEN"],
        "headers": [("x-powered-by", r"PHP", 0.7)],
        "body_patterns": [],
    },
    {
        "name": "Express",
        "category": TechnologyCategory.WEB_FRAMEWORK,
        "headers": [("x-powered-by", r"^Express", 1.0)],
        "body_patterns": [],
    },
    {
        "name": "ASP.NET",
        "category": TechnologyCategory.WEB_FRAMEWORK,
        "headers": [("x-powered-by", r"ASP\.NET", 1.0), ("x-aspnet-version", r".+", 1.0)],
        "cookies": ["ASP.NET_SessionId"],
        "body_patterns": [r"__VIEWSTATE", r"__EVENTVALIDATION"],
    },
    {
        "name": "PHP",
        "category": TechnologyCategory.PROGRAMMING_LANGUAGE,
        "headers": [("x-powered-by", r"PHP(?:/([\d.]+))?", 1.0)],
        "cookies": ["PHPSESSID"],
        "body_patterns": [],
    },
    {
        "name": "Spring Boot",
        "category": TechnologyCategory.WEB_FRAMEWORK,
        "headers": [("x-application-context", r".+", 0.9)],
        "cookies": ["JSESSIONID"],
        "body_patterns": [r"Whitelabel Error Page"],
    },

    # --- CMS PLATFORMS ---
    {
        "name": "WordPress",
        "category": TechnologyCategory.CMS,
        "headers": [("x-powered-by", r"WordPress", 1.0), ("link", r"wp-json", 0.9)],
        "meta_generator": [r"WordPress(?: ([\d.]+))?"],
        "body_patterns": [r"/wp-content/themes/", r"/wp-includes/js/", r"/wp-json/"],
    },
    {
        "name": "Drupal",
        "category": TechnologyCategory.CMS,
        "headers": [("x-generator", r"Drupal(?: ([\d.]+))?", 1.0), ("x-drupal-cache", r".+", 0.9)],
        "meta_generator": [r"Drupal(?: ([\d.]+))?"],
        "body_patterns": [r"Drupal\.settings", r"/sites/default/files/"],
    },
    {
        "name": "Joomla",
        "category": TechnologyCategory.CMS,
        "headers": [],
        "meta_generator": [r"Joomla!(?: ([\d.]+))?"],
        "body_patterns": [r"/media/system/js/", r"/administrator/"],
    },
    {
        "name": "Shopify",
        "category": TechnologyCategory.CMS,
        "headers": [("x-shopid", r".+", 1.0), ("server", r"cloudflare", 0.5)],
        "body_patterns": [r"cdn\.shopify\.com", r"Shopify\.theme"],
    },

    # --- CSS FRAMEWORKS ---
    {
        "name": "Tailwind CSS",
        "category": TechnologyCategory.CSS_FRAMEWORK,
        "body_patterns": [r"class=\"[^\"]*(?:flex|grid|hidden|text-|bg-|p-|m-)[^\"]*\""],
    },
    {
        "name": "Bootstrap",
        "category": TechnologyCategory.CSS_FRAMEWORK,
        "body_patterns": [r"bootstrap(?:\.min)?\.(?:css|js)", r"class=\"[^\"]*(?:container|row|col-|btn-)[^\"]*\""],
    },
]


class TechnologyFingerprintEngine:
    """Matches evidence from response headers, cookies, and HTML structures against technology fingerprints."""

    def fingerprint(
        self,
        headers: Dict[str, str],
        cookies: List[CookieMetadata],
        body_text: str = "",
        body_metadata: Optional[BodyMetadata] = None,
    ) -> List[TechnologyObservation]:
        """Runs rule-based technology fingerprinting with confidence scoring."""
        observations: List[TechnologyObservation] = []
        observed_names: set[str] = set()

        cookie_names = {c.name.lower() for c in cookies}
        norm_headers = {k.lower(): v for k, v in headers.items()}
        generator_tag = (body_metadata.meta_generator if body_metadata else "") or ""

        for rule in FINGERPRINT_RULES:
            name = rule["name"]
            category = rule["category"]

            # 1. Header checks
            for h_rule in rule.get("headers", []):
                h_name, h_pattern, conf = h_rule
                if h_name in norm_headers:
                    h_val = norm_headers[h_name]
                    match = re.search(h_pattern, h_val, re.IGNORECASE)
                    if match:
                        version_hint = match.group(1) if match.groups() else None
                        if name not in observed_names:
                            observations.append(
                                TechnologyObservation(
                                    technology_name=name,
                                    category=category,
                                    confidence=conf,
                                    evidence_source="HEADER",
                                    matched_pattern=f"{h_name}: {h_val}",
                                    version_hint=version_hint,
                                )
                            )
                            observed_names.add(name)
                        break

            # 2. Cookie checks
            if name not in observed_names:
                for c_target in rule.get("cookies", []):
                    if c_target.lower() in cookie_names:
                        observations.append(
                            TechnologyObservation(
                                technology_name=name,
                                category=category,
                                confidence=0.9,
                                evidence_source="COOKIE",
                                matched_pattern=f"cookie: {c_target}",
                            )
                        )
                        observed_names.add(name)
                        break

            # 3. Meta generator tag
            if name not in observed_names and generator_tag:
                for gen_pattern in rule.get("meta_generator", []):
                    m_gen = re.search(gen_pattern, generator_tag, re.IGNORECASE)
                    if m_gen:
                        version_hint = m_gen.group(1) if m_gen.groups() else None
                        observations.append(
                            TechnologyObservation(
                                technology_name=name,
                                category=category,
                                confidence=0.95,
                                evidence_source="META_TAG",
                                matched_pattern=f"meta[name=generator]: {generator_tag}",
                                version_hint=version_hint,
                            )
                        )
                        observed_names.add(name)
                        break

            # 4. Body patterns
            if name not in observed_names and body_text:
                for b_pattern in rule.get("body_patterns", []):
                    if re.search(b_pattern, body_text[:256 * 1024], re.IGNORECASE):
                        observations.append(
                            TechnologyObservation(
                                technology_name=name,
                                category=category,
                                confidence=0.85,
                                evidence_source="BODY_PATTERN",
                                matched_pattern=b_pattern,
                            )
                        )
                        observed_names.add(name)
                        break

        return observations


technology_fingerprint_engine = TechnologyFingerprintEngine()
