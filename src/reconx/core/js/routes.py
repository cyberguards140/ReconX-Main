"""ReconX Stage 26 — Frontend Client-Side Route Discovery Engine.

Statically discovers Single-Page Application (SPA) routing structures and navigation patterns
across React Router, Vue Router, Next.js, Nuxt, Angular, and SvelteKit.
"""

from __future__ import annotations

import logging
import re
import uuid
from typing import List, Optional, Set

from reconx.core.js.models import ClientSideRoute, FrontendFramework

logger = logging.getLogger("reconx.core.js.routes")

# Route pattern matchers
REACT_ROUTER_PATTERNS = [
    r"""<Route[^>]*?\spath=["'](?P<path>/[^"'#\s]*)["']""",
    r"""path:\s*["'](?P<path>/[^"'#\s]*)["']""",
    r"""to=["'](?P<path>/[^"'#\s]*)["']""",
]

NEXT_JS_ROUTER_PATTERNS = [
    r"""(?:href|as)=["'](?P<path>/[^"'#\s]*)["']""",
    r"""router\.push\(\s*["'](?P<path>/[^"'#\s]*)["']""",
    r"""router\.replace\(\s*["'](?P<path>/[^"'#\s]*)["']""",
]

VUE_ROUTER_PATTERNS = [
    r"""path:\s*["'](?P<path>/[^"'#\s]*)["'],\s*(?:name|component)""",
    r"""router\.push\(\s*["'](?P<path>/[^"'#\s]*)["']""",
]


class FrontendRouteExtractor:
    """Statically extracts frontend SPA routes from client-side bundles."""

    @classmethod
    def extract_routes(
        cls,
        js_code: Optional[str] = None,
        source_script_url: str = "",
        source_page_url: Optional[str] = None,
        code: Optional[str] = None,
        script_url: Optional[str] = None,
    ) -> List[ClientSideRoute]:
        """Extract client-side SPA routes and dynamic parameter templates.
        
        Args:
            js_code: Raw JavaScript code text (or code).
            source_script_url: Location of the source bundle (or script_url).
            source_page_url: Optional page embedding the script.
            
        Returns:
            List of ClientSideRoute records.
        """
        code_str = js_code or code or ""
        src_url = source_script_url or script_url or ""
        if not code_str or not code_str.strip():
            return []

        routes: List[ClientSideRoute] = []
        seen_paths: Set[str] = set()

        all_patterns = [
            (REACT_ROUTER_PATTERNS, FrontendFramework.REACT),
            (NEXT_JS_ROUTER_PATTERNS, FrontendFramework.NEXTJS),
            (VUE_ROUTER_PATTERNS, FrontendFramework.VUE),
        ]

        for pat_list, default_framework in all_patterns:
            for pat in pat_list:
                for match in re.finditer(pat, code_str):
                    raw_path = match.group("path").strip()
                    if not raw_path or raw_path in seen_paths:
                        continue

                    # Filter out static assets or file paths masquerading as routes
                    if raw_path.endswith((".js", ".css", ".png", ".jpg", ".svg", ".json")):
                        continue

                    seen_paths.add(raw_path)

                    # Dynamic segment extraction (e.g. :id, [slug], *rest)
                    dynamic_segments = []
                    is_dynamic = False

                    # Check for :param
                    colon_params = re.findall(r":([a-zA-Z0-9_]+)", raw_path)
                    if colon_params:
                        dynamic_segments.extend(colon_params)
                        is_dynamic = True

                    # Check for [param]
                    bracket_params = re.findall(r"\[([a-zA-Z0-9_]+)\]", raw_path)
                    if bracket_params:
                        dynamic_segments.extend(bracket_params)
                        is_dynamic = True

                    # Check for wildcard *
                    if "*" in raw_path:
                        dynamic_segments.append("*")
                        is_dynamic = True

                    routes.append(ClientSideRoute(
                        route_id=f"route_{uuid.uuid4().hex[:12]}",
                        path_pattern=raw_path,
                        framework=default_framework,
                        is_dynamic=is_dynamic,
                        dynamic_segments=dynamic_segments,
                        source_script_url=src_url,
                        source_page_url=source_page_url,
                    ))

        return routes
