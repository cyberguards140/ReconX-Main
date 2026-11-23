"""ReconX Stage 32 — Framework Build Manifest & Entry Point Intelligence.

Discovers and inspects build manifests from Webpack, Vite, Next.js, Nuxt, Angular,
and SvelteKit to reconstruct chunk hierarchies and entry-point route mappings.
"""

from __future__ import annotations

import json
import re
import uuid
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

from reconx.core.js_discovery.models import (
    BuildToolType,
    ManifestAssetReference,
)


class BuildManifestDetector:
    """Detects and parses framework build manifests to extract chunk dependencies."""

    NEXT_BUILD_MANIFEST_REGEX = re.compile(r'self\.__BUILD_MANIFEST\s*=\s*(\{.*?\});', re.DOTALL)
    NEXT_DATA_REGEX = re.compile(r'<script\b[^>]*?id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.IGNORECASE | re.DOTALL)
    NUXT_DATA_REGEX = re.compile(r'window\.__NUXT__\s*=\s*(\{.*?\});', re.DOTALL)
    WEBPACK_CHUNK_MAP_REGEX = re.compile(r'__webpack_require__\.u\s*=\s*function\b[^\{]*\{.*?return\s*["\']([^"\']+)["\']')
    VITE_PRELOAD_REGEX = re.compile(r'const\s+__vite_preload\s*=\s*')

    @classmethod
    def inspect_html_manifests(
        cls,
        html_text: str,
        page_url: str,
    ) -> List[ManifestAssetReference]:
        """Inspect HTML content for embedded build metadata like __NEXT_DATA__."""
        manifests: List[ManifestAssetReference] = []

        # 1. Next.js __NEXT_DATA__
        next_data_match = cls.NEXT_DATA_REGEX.search(html_text)
        if next_data_match:
            try:
                data = json.loads(next_data_match.group(1).strip())
                build_id = data.get("buildId", "")
                page = data.get("page", "")
                manifests.append(
                    ManifestAssetReference(
                        manifest_id=f"man_next_{uuid.uuid4().hex[:12]}",
                        manifest_type=BuildToolType.NEXTJS,
                        manifest_url=page_url,
                        referenced_chunks=[f"/_next/static/{build_id}/pages/{page.lstrip('/')}.js"] if build_id and page else [],
                        entry_points=[f"/_next/static/{build_id}/pages/_app.js"] if build_id else [],
                        routes_map={page: [f"/_next/static/{build_id}/pages/{page.lstrip('/')}.js"]} if page else {},
                        evidence=[f"Found Next.js __NEXT_DATA__ embedded payload (Build ID: '{build_id}')"],
                    )
                )
            except Exception:
                pass

        return manifests

    @classmethod
    def inspect_script_manifest(
        cls,
        script_url: str,
        script_content: str,
    ) -> Optional[ManifestAssetReference]:
        """Inspect a downloaded JavaScript file to identify if it is a framework build manifest."""
        if not script_content:
            return None

        # 1. Next.js _buildManifest.js
        if "_buildManifest.js" in script_url or "self.__BUILD_MANIFEST" in script_content:
            match = cls.NEXT_BUILD_MANIFEST_REGEX.search(script_content)
            routes_map: Dict[str, List[str]] = {}
            all_chunks: List[str] = []
            if match:
                raw_json = match.group(1)
                # Clean up typical JS variable assignments inside buildManifest
                try:
                    # Often uses JS objects: parse routes and chunks via regex
                    route_matches = re.findall(r'["\'](/[^"\']*)["\']\s*:\s*\[([^\]]*)\]', raw_json)
                    for route, chunks_str in route_matches:
                        chunk_urls = [c.strip().strip("'\"") for c in chunks_str.split(",") if c.strip().strip("'\"")]
                        routes_map[route] = chunk_urls
                        all_chunks.extend(chunk_urls)
                except Exception:
                    pass

            return ManifestAssetReference(
                manifest_id=f"man_next_{uuid.uuid4().hex[:12]}",
                manifest_type=BuildToolType.NEXTJS,
                manifest_url=script_url,
                referenced_chunks=list(set(all_chunks)),
                entry_points=["/_next/static/chunks/main.js", "/_next/static/chunks/webpack.js"],
                routes_map=routes_map,
                evidence=["Matched Next.js self.__BUILD_MANIFEST chunk manifest"],
            )

        # 2. Vite manifest or preload helper
        if "vite/preload" in script_content or cls.VITE_PRELOAD_REGEX.search(script_content):
            chunks = re.findall(r'["\']([a-zA-Z0-9_\-\./]+\.(?:js|css))["\']', script_content[:4096])
            js_chunks = [c for c in chunks if c.endswith(".js")]
            return ManifestAssetReference(
                manifest_id=f"man_vite_{uuid.uuid4().hex[:12]}",
                manifest_type=BuildToolType.VITE,
                manifest_url=script_url,
                referenced_chunks=list(set(js_chunks)),
                entry_points=[],
                routes_map={},
                evidence=["Found Vite preload helper (__vite_preload) and dynamic chunk references"],
            )

        # 3. Webpack runtime manifest
        if "webpackChunk" in script_content or "__webpack_require__.e" in script_content:
            chunks = re.findall(r'["\']([a-zA-Z0-9_\-\./]+\.chunk\.js)["\']', script_content)
            return ManifestAssetReference(
                manifest_id=f"man_webpack_{uuid.uuid4().hex[:12]}",
                manifest_type=BuildToolType.WEBPACK,
                manifest_url=script_url,
                referenced_chunks=list(set(chunks)),
                entry_points=[],
                routes_map={},
                evidence=["Found Webpack runtime chunk loader (__webpack_require__.e)"],
            )

        return None
