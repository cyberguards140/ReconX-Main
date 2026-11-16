"""ReconX JavaScript Intelligence Subsystem.

Harvests and analyzes client-side JavaScript bundles to extract API routes,
source maps, parameter references, internal hosts, and configuration patterns.
All discovered items are strictly treated as unverified static observations.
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

logger = logging.getLogger("reconx.core.recon.js_intel")


class JavaScriptIntelligenceEngine:
    """Extracts deep attack surface intelligence from client-side JavaScript bundles."""

    def __init__(self, timeout: float = 5.0):
        self.timeout = timeout
        self.client = SafeHttpClient(timeout=timeout)

    async def analyze_script_url(self, script_url: str) -> dict[str, Any]:
        """Download and analyze an individual JavaScript file."""
        res: dict[str, Any] = {
            "script_url": script_url,
            "filename": urlsplit(script_url).path.split("/")[-1] or "script.js",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "sha256": None,
            "size_bytes": 0,
            "has_source_map": False,
            "source_map_url": None,
            "extracted_endpoints": [],
            "extracted_routes": [],
            "extracted_parameters": [],
            "extracted_hosts": [],
            "detected_libraries": [],
            "config_keys": [],
            "classification": "UNVERIFIED_STATIC_OBSERVATION",
        }

        try:
            resp = await self.client.get(script_url)
            if not resp or resp.get("status") != 200:
                res["error"] = f"HTTP {resp.get('status') if resp else 'No response'}"
                return res

            content = resp.get("text", "") or ""
            res["size_bytes"] = len(content)
            res["sha256"] = hashlib.sha256(content.encode("utf-8", errors="replace")).hexdigest()

            # 1. Source Map Detection
            m_map = re.search(r"//[#@]\s*sourceMappingURL=([^\s]+)", content)
            if m_map:
                res["has_source_map"] = True
                res["source_map_url"] = urljoin(script_url, m_map.group(1).strip())

            # 2. Extract API Endpoints
            endpoint_patterns = [
                r"[\"'](/(?:api|v[0-9]|rest|graphql|oauth|auth)/[a-zA-Z0-9_\-\./]*)[\"']",
                r"[\"'](https?://[a-zA-Z0-9_\-\.]+/(?:api|v[0-9]|rest|graphql)[a-zA-Z0-9_\-\./]*)[\"']",
            ]
            endpoints: set[str] = set()
            for pat in endpoint_patterns:
                for match in re.findall(pat, content):
                    if len(match) > 3 and not match.endswith((".js", ".css", ".png", ".jpg")):
                        endpoints.add(match)
            res["extracted_endpoints"] = sorted(list(endpoints))[:100]

            # 3. Client-Side Route Patterns (e.g. path: "/users", Route path="/settings")
            route_matches = re.findall(
                r"(?:path|route|to)=[\"'](/[^\"'#\s]+)[\"']", content, re.IGNORECASE
            )
            res["extracted_routes"] = [
                {
                    "route": r,
                    "status": "UNVERIFIED_STATIC_OBSERVATION",
                    "is_accessible": None,
                    "requires_active_verification": True,
                }
                for r in sorted(list(set(route_matches)))[:100]
            ]

            # 4. Parameter Names from fetch / axios / param objects
            param_matches = re.findall(
                r"(?:params|queryParams|data):\s*\{([^}]+)\}", content
            )
            params: set[str] = set()
            for block in param_matches:
                keys = re.findall(r"([a-zA-Z0-9_]+)\s*:", block)
                for k in keys:
                    if len(k) > 1 and k not in ("true", "false", "null", "undefined", "return"):
                        params.add(k)
            res["extracted_parameters"] = sorted(list(params))[:50]

            # 5. Referenced Internal Hosts / Domains
            host_matches = re.findall(
                r"https?://([a-zA-Z0-9_\-\.]+\.[a-zA-Z]{2,6})(?::[0-9]+)?", content
            )
            res["extracted_hosts"] = sorted(list(set(h.lower() for h in host_matches)))[:50]

            # 6. Library Signatures
            libs = []
            if "webpackJsonp" in content or "__webpack_require__" in content:
                libs.append("Webpack")
            if "__vite__" in content or "import.meta" in content:
                libs.append("Vite")
            if "React" in content or "createElement" in content:
                libs.append("React")
            if "Vue" in content or "_createVNode" in content:
                libs.append("Vue")
            if "axios" in content or "Axios" in content:
                libs.append("Axios")
            res["detected_libraries"] = libs

            # 7. Configuration Keys
            config_matches = re.findall(
                r"[\"']?([a-zA-Z0-9_]*(?:apiKey|authDomain|projectId|storageBucket|appId|clientId|secretKey))[\"']?\s*:\s*[\"']([^\"']+)[\"']",
                content,
                re.IGNORECASE,
            )
            for k, v in config_matches:
                v_hash = hashlib.sha256(v.encode("utf-8")).hexdigest()[:12]
                res["config_keys"].append({
                    "key": k,
                    "value_preview": f"[REDACTED_SECRET_HASH:{v_hash}]",
                    "secret_hash": hashlib.sha256(v.encode("utf-8")).hexdigest(),
                    "length": len(v),
                    "status": "UNVERIFIED_STATIC_OBSERVATION",
                })

        except Exception as e:
            logger.debug(f"Failed analyzing JavaScript {script_url}: {e}")
            res["error"] = str(e)

        return res

    async def analyze_script_batch(
        self,
        script_urls: list[str],
        concurrency: int = 5,
    ) -> list[dict[str, Any]]:
        """Analyze multiple script URLs concurrently with rate limiting."""
        sem = asyncio.Semaphore(concurrency)

        async def _bounded(u: str):
            async with sem:
                return await self.analyze_script_url(u)

        tasks = [_bounded(u) for u in script_urls[:30]]
        return await asyncio.gather(*tasks)
