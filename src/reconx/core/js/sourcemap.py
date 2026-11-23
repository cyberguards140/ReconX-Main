"""ReconX Stage 26 — Source Map Intelligence Engine.

Discovers source map references and safely inspects project file structures
without exposing confidential application source code in standard reports.
"""

from __future__ import annotations

import json
import logging
import uuid
from typing import List, Optional, Tuple

import httpx

from reconx.core.crawler.normalizer import UrlNormalizer
from reconx.core.crawler.scope import ScopeValidator
from reconx.core.js.models import SourceMapObservation

logger = logging.getLogger("reconx.core.js.sourcemap")

MAX_SOURCEMAP_SIZE = 10 * 1024 * 1024  # 10MB limit


class SourceMapIntelligenceEngine:
    """Discovers source map URLs and parses project source file layouts."""

    @classmethod
    def resolve_source_map_url(cls, raw_map_ref: str, script_url: str) -> Optional[str]:
        """Resolve a sourceMappingURL comment relative to the script location."""
        if not raw_map_ref or not raw_map_ref.strip():
            return None
        # Handle data: URIs (inline source maps) safely
        if raw_map_ref.startswith("data:"):
            return None
        return UrlNormalizer.normalize(raw_map_ref.strip(), base_url=script_url)

    @classmethod
    def parse_source_map_content(
        cls,
        map_json_str: Optional[str] = None,
        source_map_url: Optional[str] = None,
        source_script_url: Optional[str] = None,
        content: Optional[str] = None,
        map_url: Optional[str] = None,
        script_url: Optional[str] = None,
    ) -> SourceMapObservation:
        """Parse source map JSON and extract source file directory tree."""
        raw_json = map_json_str or content or ""
        map_u = source_map_url or map_url or ""
        script_u = source_script_url or script_url or ""

        if not raw_json or not raw_json.strip():
            return SourceMapObservation(
                source_map_id=f"smap_{uuid.uuid4().hex[:12]}",
                source_script_url=script_u,
                source_map_url=map_u,
                file_size=0,
                is_collected=False,
            )

        try:
            data = json.loads(raw_json)
            version = data.get("version")
            raw_sources = data.get("sources", [])

            clean_sources: List[str] = []
            for s in raw_sources:
                if isinstance(s, str) and s.strip():
                    # Clean webpack:/// or vite:/// prefixes
                    cleaned = s.replace("webpack:///", "").replace("vite:///", "").strip()
                    clean_sources.append(cleaned[:120])

            return SourceMapObservation(
                source_map_id=f"smap_{uuid.uuid4().hex[:12]}",
                source_script_url=script_u,
                source_map_url=map_u,
                file_size=len(raw_json),
                map_version=version,
                source_files_count=len(clean_sources),
                source_paths=clean_sources[:100],  # Bounded to top 100 paths
                is_collected=True,
            )

        except Exception as e:
            logger.debug(f"Failed to parse source map JSON from {map_u}: {e}")
            return SourceMapObservation(
                source_map_id=f"smap_{uuid.uuid4().hex[:12]}",
                source_script_url=script_u,
                source_map_url=map_u,
                file_size=len(raw_json),
                is_collected=False,
            )

    @classmethod
    async def collect_source_map(
        cls,
        source_map_url: str,
        source_script_url: str,
        client: httpx.AsyncClient,
        scope_validator: Optional[ScopeValidator] = None,
    ) -> Optional[SourceMapObservation]:
        """Safely fetch and parse an external source map."""
        if scope_validator:
            in_scope, _ = scope_validator.evaluate(source_map_url)
            if not in_scope:
                logger.debug(f"Source map URL out of scope: {source_map_url}")
                return None

        try:
            resp = await client.get(source_map_url)
            if resp.status_code != 200:
                return None

            content_text = resp.text[:MAX_SOURCEMAP_SIZE]
            return cls.parse_source_map_content(content_text, source_map_url, source_script_url)

        except Exception as e:
            logger.debug(f"Error fetching source map {source_map_url}: {e}")
            return None
