"""ReconX Deep Crawling & Endpoint Discovery Subsystem.

Discovers internal and external links, URL paths, query parameters, HTML forms,
input fields, API routes, GraphQL schemas, and WebSocket endpoint references.
"""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import parse_qs, urljoin, urlparse, urlsplit

from reconx.core.utils.http import HttpClient as SafeHttpClient

logger = logging.getLogger("reconx.core.recon.crawler_discovery")

STATIC_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp", ".bmp",
    ".css", ".scss", ".less",
    ".woff", ".woff2", ".ttf", ".eot", ".otf",
    ".mp4", ".mp3", ".webm", ".avi",
    ".pdf", ".zip", ".tar", ".gz",
}

PARAMETER_CLASSIFICATIONS = {
    "search_query": {"q", "s", "search", "query", "keyword", "keywords", "term", "terms"},
    "identifier": {"id", "user_id", "uid", "account", "order_id", "item_id", "pid", "uuid", "key"},
    "navigation_redirect": {"next", "return", "redirect", "url", "dest", "destination", "callback", "continue", "to", "out", "view", "ref"},
    "pagination": {"page", "limit", "offset", "size", "p", "per_page", "start"},
    "file_path": {"file", "path", "doc", "folder", "template", "include", "cat", "dir"},
    "authentication": {"token", "auth", "api_key", "apikey", "secret", "sig", "signature", "session", "pass", "code"},
}


class CrawlerDiscoveryEngine:
    """Provides structured HTML crawling and deep attack surface endpoint harvesting."""

    @classmethod
    def classify_parameter(cls, param_name: str) -> str:
        """Categorize parameter name into reconnaissance classification."""
        name_clean = param_name.strip().lower()
        for category, terms in PARAMETER_CLASSIFICATIONS.items():
            if name_clean in terms or any(t in name_clean for t in terms if len(t) > 3):
                return category
        return "general_parameter"

    def __init__(self, timeout: float = 4.0, max_pages: int = 50, max_depth: int = 2):
        self.timeout = timeout
        self.max_pages = max_pages
        self.max_depth = max_depth
        self.client = SafeHttpClient(timeout=timeout)

    async def crawl(self, root_url: str) -> dict[str, Any]:
        """Execute a depth-bounded crawl starting from root_url."""
        url = root_url.strip()
        if not url.startswith("http://") and not url.startswith("https://"):
            url = f"https://{url}"

        parsed_root = urlsplit(url)
        target_netloc = parsed_root.netloc.lower()

        visited: set[str] = set()
        queue: list[tuple[str, int]] = [(url, 0)]  # (url, current_depth)

        discovered_endpoints: dict[str, dict[str, Any]] = {}
        discovered_forms: list[dict[str, Any]] = []
        discovered_scripts: set[str] = set()
        discovered_api_routes: set[str] = set()
        discovered_parameters: dict[str, set[str]] = {}  # endpoint -> set(param_names)
        external_links: set[str] = set()
        static_assets: set[str] = set()

        while queue and len(visited) < self.max_pages:
            current_url, depth = queue.pop(0)
            canonical_current = self._canonical_url(current_url)

            if canonical_current in visited:
                continue
            visited.add(canonical_current)

            try:
                resp = await self.client.get(current_url)
                if not resp or resp.get("status") not in (200, 204, 301, 302):
                    continue

                html = resp.get("text", "") or ""
                status_code = resp.get("status")

                # Store endpoint
                parsed_u = urlsplit(current_url)
                ep_key = f"GET:{parsed_u.path or '/'}"
                discovered_endpoints[ep_key] = {
                    "method": "GET",
                    "path": parsed_u.path or "/",
                    "url": current_url,
                    "status_code": status_code,
                    "depth": depth,
                    "first_seen": datetime.now(timezone.utc).isoformat(),
                }

                # Extract Query Parameters
                if parsed_u.query:
                    qs = parse_qs(parsed_u.query)
                    if ep_key not in discovered_parameters:
                        discovered_parameters[ep_key] = set()
                    for p in qs.keys():
                        discovered_parameters[ep_key].add(p)

                # Parse Page Content: Links, Forms, Scripts
                links, forms, scripts, apis = self._extract_page_elements(html, current_url, target_netloc)

                for scr in scripts:
                    discovered_scripts.add(scr)

                for api in apis:
                    discovered_api_routes.add(api)

                for f in forms:
                    discovered_forms.append(f)

                # Queue internal links for next depth
                if depth < self.max_depth:
                    for lk in links:
                        split_lk = urlsplit(lk)
                        path_lower = split_lk.path.lower()
                        if any(path_lower.endswith(ext) for ext in STATIC_EXTENSIONS):
                            static_assets.add(lk)
                            continue
                        if split_lk.netloc.lower() == target_netloc:
                            can_lk = self._canonical_url(lk)
                            if can_lk not in visited:
                                queue.append((lk, depth + 1))
                        else:
                            external_links.add(lk)

            except Exception as e:
                logger.debug(f"Crawler error on {current_url}: {e}")

        # Format parameters
        formatted_endpoints = []
        for ep_key, data in discovered_endpoints.items():
            params = sorted(list(discovered_parameters.get(ep_key, set())))
            data["parameters"] = params
            data["parameter_details"] = [
                {"name": p, "category": self.classify_parameter(p)} for p in params
            ]
            formatted_endpoints.append(data)

        return {
            "root_url": url,
            "target_host": target_netloc,
            "pages_crawled_count": len(visited),
            "endpoints_count": len(formatted_endpoints),
            "endpoints": formatted_endpoints,
            "forms": discovered_forms,
            "javascript_files": sorted(list(discovered_scripts)),
            "api_routes": sorted(list(discovered_api_routes)),
            "static_assets_count": len(static_assets),
            "static_assets": sorted(list(static_assets))[:100],
            "external_links_count": len(external_links),
            "external_links": sorted(list(external_links))[:100],
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def _canonical_url(url: str) -> str:
        s = urlsplit(url)
        path = re.sub(r"/+", "/", s.path or "/")
        return f"{s.scheme}://{s.netloc.lower()}{path}"

    @classmethod
    def _extract_page_elements(
        cls,
        html: str,
        base_url: str,
        target_netloc: str,
    ) -> tuple[set[str], list[dict[str, Any]], set[str], set[str]]:
        links: set[str] = set()
        forms: list[dict[str, Any]] = []
        scripts: set[str] = set()
        apis: set[str] = set()

        # 1. Links: href="..."
        raw_hrefs = re.findall(r"href=[\"']([^\"'#>]+)[\"']", html, re.IGNORECASE)
        for h in raw_hrefs:
            full = urljoin(base_url, h.strip())
            if full.startswith(("http://", "https://")):
                links.add(full)
            elif h.startswith(("/api/", "/v1/", "/v2/", "/graphql")):
                apis.add(h)

        # 2. Scripts: src="...js"
        raw_scripts = re.findall(r"<script[^>]+src=[\"']([^\"']+)[\"']", html, re.IGNORECASE)
        for s in raw_scripts:
            full_s = urljoin(base_url, s.strip())
            if full_s.startswith(("http://", "https://")):
                scripts.add(full_s)

        # 3. HTML Forms: <form action="..." method="...">
        form_blocks = re.findall(r"<form\b([^>]*)>(.*?)</form>", html, re.IGNORECASE | re.DOTALL)
        for form_tag, fb in form_blocks:
            m_act = re.search(r"action=[\"']([^\"']*)[\"']", form_tag, re.IGNORECASE)
            action = urljoin(base_url, m_act.group(1)) if m_act else base_url
            m_method = re.search(r"method=[\"']([^\"']*)[\"']", form_tag, re.IGNORECASE)
            method = (m_method.group(1).upper() if m_method else "POST")

            inputs = []
            input_matches = re.finditer(
                r"<input\b[^>]*name=[\"']([^\"']+)[\"'][^>]*>", fb, re.IGNORECASE
            )
            for inp in input_matches:
                tag = inp.group(0)
                name = inp.group(1)
                m_type = re.search(r"type=[\"']([^\"']+)[\"']", tag, re.IGNORECASE)
                itype = m_type.group(1).lower() if m_type else "text"
                inputs.append({"name": name, "type": itype})

            forms.append({
                "action": action,
                "method": method,
                "inputs": inputs,
                "input_count": len(inputs),
            })

        # 4. Embedded API path strings in JS/HTML
        api_matches = re.findall(r"[\"'](/(?:api|v[0-9]|rest|graphql)/[a-zA-Z0-9_\-\./]*)[\"']", html)
        for a in api_matches:
            apis.add(a)

        return links, forms, scripts, apis
