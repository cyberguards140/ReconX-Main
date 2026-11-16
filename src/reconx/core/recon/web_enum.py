"""ReconX HTTP & Web Technology Enumeration Subsystem.

Enumerates web services, HTTP headers, cookies, redirect chains, HTML metadata,
frameworks, CMS, server fingerprints, robots.txt, sitemap.xml, and security.txt.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlsplit

from reconx.core.utils.http import HttpClient as SafeHttpClient

logger = logging.getLogger("reconx.core.recon.web_enum")

COMMON_FRAMEWORK_SIGNATURES: dict[str, dict[str, Any]] = {
    "Next.js": {
        "headers": ["x-powered-by: next.js"],
        "body_patterns": [r"/_next/static/", r"/_next/", r"__NEXT_DATA__"],
        "category": "Framework",
    },
    "React": {
        "headers": [],
        "body_patterns": [r"data-reactroot", r"react-dom", r"/_next/", r"react\.production\.min\.js"],
        "category": "JavaScript Library",
    },
    "Vue.js": {
        "headers": [],
        "body_patterns": [r"data-v-[a-f0-9]{8}", r"vue\.global\.js", r"vue\.runtime"],
        "category": "Framework",
    },
    "WordPress": {
        "headers": ["x-powered-by: wordpress"],
        "body_patterns": [r"/wp-content/", r"/wp-includes/", r"wp-json"],
        "category": "CMS",
    },
    "Drupal": {
        "headers": ["x-generator: drupal", "x-drupal-cache"],
        "body_patterns": [r"Drupal\.settings", r"/sites/default/files/"],
        "category": "CMS",
    },
    "Django": {
        "headers": [],
        "body_patterns": [r"csrfmiddlewaretoken", r"__admin_media_prefix__"],
        "category": "Framework",
    },
    "Laravel": {
        "headers": ["x-powered-by: php"],
        "body_patterns": [r"laravel_session", r"XSRF-TOKEN"],
        "category": "Framework",
    },
    "Nginx": {
        "headers": ["server: nginx"],
        "body_patterns": [],
        "category": "Web Server",
    },
    "Apache": {
        "headers": ["server: apache"],
        "body_patterns": [],
        "category": "Web Server",
    },
    "Cloudflare": {
        "headers": ["server: cloudflare", "cf-ray"],
        "body_patterns": [],
        "category": "CDN / Reverse Proxy",
    },
    "Tailwind CSS": {
        "headers": [],
        "body_patterns": [r"class=\"[^\"]*(?:flex|grid|hidden|text-|bg-|p-|m-)[^\"]*\""],
        "category": "CSS Framework",
    },
    "Bootstrap": {
        "headers": [],
        "body_patterns": [r"bootstrap(?:\.min)?\.(?:css|js)", r"class=\"[^\"]*(?:container|row|col-|btn-)[^\"]*\""],
        "category": "CSS Framework",
    },
}


class WebEnumerationEngine:
    """Performs deep HTTP probing, technology detection, and metadata harvesting."""

    def __init__(self, timeout: float = 5.0):
        self.timeout = timeout
        self.client = SafeHttpClient(timeout=timeout)

    async def probe_url(self, target_url: str) -> dict[str, Any]:
        """Perform comprehensive HTTP/HTTPS enumeration of a web origin."""
        url = target_url.strip()
        if not url.startswith("http://") and not url.startswith("https://"):
            url = f"https://{url}"

        split = urlsplit(url)
        origin = f"{split.scheme}://{split.netloc}"

        probe_result: dict[str, Any] = {
            "origin": origin,
            "target_url": url,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status_code": None,
            "reason": None,
            "headers": {},
            "cookies": [],
            "title": None,
            "meta_tags": {},
            "security_headers": {},
            "technologies": [],
            "robots_paths": [],
            "sitemap_urls": [],
            "security_txt": None,
            "content_type": None,
            "content_length": 0,
            "body_hash": None,
            "http_methods": [],
        }

        # 1. Primary GET Request
        try:
            resp = await self.client.get(url)
            probe_result["status_code"] = resp.get("status")
            probe_result["headers"] = resp.get("headers", {})
            text = resp.get("text", "") or ""
            probe_result["content_length"] = len(text)
            probe_result["body_hash"] = hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()

            # Content type
            for hname, hval in probe_result["headers"].items():
                if hname.lower() == "content-type":
                    probe_result["content_type"] = hval
                    break

            # Title extraction
            m_title = re.search(r"<title[^>]*>(.*?)</title>", text, re.IGNORECASE | re.DOTALL)
            if m_title:
                probe_result["title"] = " ".join(m_title.group(1).split())

            # Meta tags extraction
            meta_matches = re.finditer(
                r"<meta\s+[^>]*(?:name|property)=[\"']([^\"']+)[\"'][^>]*content=[\"']([^\"']*)[\"']",
                text,
                re.IGNORECASE,
            )
            for m in meta_matches:
                k, v = m.group(1).strip().lower(), m.group(2).strip()
                if len(k) < 64:
                    probe_result["meta_tags"][k] = v[:256]

            # Security Headers Evaluation
            probe_result["security_headers"] = self._audit_security_headers(probe_result["headers"])

            # Technology Fingerprinting
            probe_result["technologies"] = self._detect_technologies(probe_result["headers"], text)

            # Cookie Inspection
            set_cookie_headers = [
                v for k, v in probe_result["headers"].items() if k.lower() == "set-cookie"
            ]
            for sc in set_cookie_headers:
                probe_result["cookies"].append(self._parse_cookie(sc))

        except Exception as e:
            logger.debug(f"HTTP GET probe failed for {url}: {e}")
            probe_result["error"] = str(e)
            return probe_result

        # 2. Query Allowed Methods (OPTIONS)
        try:
            opts_resp = await self.client.request("OPTIONS", url)
            headers = opts_resp.get("headers", {})
            allow_hdr = headers.get("allow") or headers.get("Allow") or ""
            if allow_hdr:
                probe_result["http_methods"] = [m.strip().upper() for m in allow_hdr.split(",") if m.strip()]
        except Exception:
            pass

        # 3. Discovery Files (robots.txt, sitemap.xml, security.txt)
        robots_url = urljoin(origin, "/robots.txt")
        try:
            r_resp = await self.client.get(robots_url)
            if r_resp.get("status") == 200:
                probe_result["robots_paths"] = self._parse_robots_txt(r_resp.get("text", "") or "")
        except Exception:
            pass

        sitemap_url = urljoin(origin, "/sitemap.xml")
        try:
            s_resp = await self.client.get(sitemap_url)
            if s_resp.get("status") == 200:
                probe_result["sitemap_urls"] = self._parse_sitemap_xml(s_resp.get("text", "") or "")
        except Exception:
            pass

        sectxt_url = urljoin(origin, "/.well-known/security.txt")
        try:
            sec_resp = await self.client.get(sectxt_url)
            if sec_resp.get("status") == 200:
                probe_result["security_txt"] = (sec_resp.get("text", "") or "")[:1024]
        except Exception:
            pass

        return probe_result

    @staticmethod
    def _audit_security_headers(headers: dict[str, str]) -> dict[str, Any]:
        """Check presence and value of industry standard security headers."""
        h_lower = {k.lower(): v for k, v in headers.items()}
        return {
            "hsts": h_lower.get("strict-transport-security"),
            "csp": h_lower.get("content-security-policy"),
            "x_frame_options": h_lower.get("x-frame-options"),
            "x_content_type_options": h_lower.get("x-content-type-options"),
            "referrer_policy": h_lower.get("referrer-policy"),
            "permissions_policy": h_lower.get("permissions-policy"),
        }

    @staticmethod
    def _detect_technologies(headers: dict[str, str], body: str) -> list[dict[str, Any]]:
        """Match observed headers and HTML against signature rules."""
        detected: list[dict[str, Any]] = []
        h_str = " ".join(f"{k.lower()}: {v.lower()}" for k, v in headers.items())

        for name, sig in COMMON_FRAMEWORK_SIGNATURES.items():
            matched = False
            evidence = ""

            for h_pattern in sig["headers"]:
                if h_pattern.lower() in h_str:
                    matched = True
                    evidence = f"Header: {h_pattern}"
                    break

            if not matched and sig["body_patterns"]:
                for b_pat in sig["body_patterns"]:
                    if re.search(b_pat, body, re.IGNORECASE):
                        matched = True
                        evidence = f"Body pattern: {b_pat}"
                        break

            if matched:
                detected.append({
                    "name": name,
                    "category": sig["category"],
                    "confidence": "HIGH",
                    "evidence": evidence,
                })

        return detected

    @staticmethod
    def _parse_cookie(cookie_str: str) -> dict[str, Any]:
        """Parse Set-Cookie string into structured flags."""
        parts = [p.strip() for p in cookie_str.split(";")]
        name_val = parts[0].split("=", 1) if parts else ["", ""]
        name = name_val[0].strip()
        val_hash = hashlib.sha256(name_val[1].encode()).hexdigest()[:16] if len(name_val) > 1 else None

        flags = {p.lower() for p in parts[1:]}
        samesite = "None"
        for p in parts[1:]:
            if p.lower().startswith("samesite="):
                samesite = p.split("=", 1)[1].strip()

        return {
            "name": name,
            "value_hash": val_hash,
            "secure": "secure" in flags,
            "httponly": "httponly" in flags,
            "samesite": samesite,
        }

    @staticmethod
    def _parse_robots_txt(content: str) -> list[str]:
        """Extract paths from robots.txt."""
        paths = []
        for line in content.splitlines():
            clean = line.strip()
            if clean.lower().startswith(("disallow:", "allow:", "sitemap:")):
                parts = clean.split(":", 1)
                if len(parts) > 1 and parts[1].strip():
                    paths.append(parts[1].strip())
        return sorted(list(set(paths)))[:100]

    @staticmethod
    def _parse_sitemap_xml(content: str) -> list[str]:
        """Extract URLs from sitemap XML."""
        urls = re.findall(r"<loc>(https?://[^<]+)</loc>", content, re.IGNORECASE)
        return sorted(list(set(urls)))[:100]
