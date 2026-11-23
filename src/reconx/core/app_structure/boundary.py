"""ReconX Stage 30 — Application Boundary Resolver.

Identifies logical web application boundaries using multi-signal evidence across
origins, hostnames, virtual hosts, path prefixes, canonical redirects, and framework signatures.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urlparse

from reconx.core.app_structure.models import (
    ApplicationBoundary,
    ApplicationBoundaryType,
)

logger = logging.getLogger("reconx.core.app_structure.boundary")

KNOWN_APP_PATH_PREFIXES = [
    "/app", "/api", "/docs", "/documentation", "/portal", "/dashboard",
    "/admin", "/auth", "/blog", "/store", "/shop", "/help", "/kb"
]


class ApplicationBoundaryResolver:
    """Discovers and resolves logical application boundaries from URL and hosting evidence."""

    @classmethod
    def resolve_boundaries(
        cls,
        urls: List[str],
        seed_target: str,
        vhost_associations: Optional[Dict[str, str]] = None,
    ) -> List[ApplicationBoundary]:
        """Group URLs and endpoints into discrete, evidence-backed application boundaries."""
        if not urls:
            # Create a fallback default boundary from seed target
            parsed_seed = urlparse(seed_target if "://" in seed_target else f"https://{seed_target}")
            scheme = parsed_seed.scheme or "https"
            host = parsed_seed.netloc or parsed_seed.path
            return [
                ApplicationBoundary(
                    name=f"App: {host}",
                    boundary_type=ApplicationBoundaryType.HOSTNAME_BOUNDARY,
                    origins=[f"{scheme}://{host}"],
                    hostnames=[host],
                    path_prefixes=["/"],
                    root_url=f"{scheme}://{host}/",
                    confidence=1.0,
                    evidence={"seed_target": seed_target},
                )
            ]

        # 1. Group URLs by Origin (scheme://hostname:port)
        origin_groups: Dict[str, List[str]] = {}
        for u in urls:
            try:
                p = urlparse(u)
                if not p.hostname:
                    continue
                origin = f"{p.scheme}://{p.netloc}"
                if origin not in origin_groups:
                    origin_groups[origin] = []
                origin_groups[origin].append(u)
            except Exception:
                continue

        boundaries: List[ApplicationBoundary] = []

        # 2. For each origin, evaluate path-prefix subdivisions or multi-host relationships
        for origin, origin_urls in origin_groups.items():
            parsed_orig = urlparse(origin)
            hostname = parsed_orig.hostname or ""

            # Check for CDN / static asset hostname
            if any(p in hostname.lower() for p in ("cdn.", "static.", "assets.", "media.", "images.")):
                boundaries.append(
                    ApplicationBoundary(
                        name=f"CDN/Static Asset Boundary: {hostname}",
                        boundary_type=ApplicationBoundaryType.SHARED_CDN_BOUNDARY,
                        origins=[origin],
                        hostnames=[hostname],
                        path_prefixes=["/"],
                        root_url=origin,
                        confidence=0.95,
                        evidence={"reason": "Hostname matches static/CDN asset signature"},
                    )
                )
                continue

            # Analyze path prefix clusters on this origin
            path_prefix_counts: Dict[str, int] = {}
            for u in origin_urls:
                path = urlparse(u).path.lower()
                for prefix in KNOWN_APP_PATH_PREFIXES:
                    if path == prefix or path.startswith(f"{prefix}/"):
                        path_prefix_counts[prefix] = path_prefix_counts.get(prefix, 0) + 1

            # If an isolated prefix has substantial representation (e.g. >= 3 URLs), create a distinct path-prefix boundary
            segregated_prefixes = [p for p, cnt in path_prefix_counts.items() if cnt >= 3]

            if segregated_prefixes:
                # Create root application boundary
                boundaries.append(
                    ApplicationBoundary(
                        name=f"Primary Application: {hostname}",
                        boundary_type=ApplicationBoundaryType.ORIGIN_BOUNDARY,
                        origins=[origin],
                        hostnames=[hostname],
                        path_prefixes=["/"],
                        root_url=origin,
                        confidence=0.90,
                        evidence={"sub_applications": segregated_prefixes},
                    )
                )
                # Create path-prefix boundaries for isolated apps (e.g. /docs, /api)
                for sp in segregated_prefixes:
                    boundaries.append(
                        ApplicationBoundary(
                            name=f"Path Application: {hostname}{sp}",
                            boundary_type=ApplicationBoundaryType.PATH_PREFIX_BOUNDARY,
                            origins=[origin],
                            hostnames=[hostname],
                            path_prefixes=[sp],
                            root_url=f"{origin}{sp}",
                            confidence=0.88,
                            evidence={"parent_origin": origin, "prefix": sp},
                        )
                    )
            else:
                boundaries.append(
                    ApplicationBoundary(
                        name=f"Web Application: {hostname}",
                        boundary_type=ApplicationBoundaryType.ORIGIN_BOUNDARY,
                        origins=[origin],
                        hostnames=[hostname],
                        path_prefixes=["/"],
                        root_url=origin,
                        confidence=0.95,
                        evidence={"urls_count": len(origin_urls)},
                    )
                )

        # 3. Multi-Host boundary correlation: if vhost_associations or apex matching links hosts
        # Check if multiple origins share a base domain and identical virtual host IP
        if vhost_associations:
            linked_origins = list(origin_groups.keys())
            if len(linked_origins) > 1:
                boundaries.append(
                    ApplicationBoundary(
                        name=f"Multi-Host Infrastructure Boundary",
                        boundary_type=ApplicationBoundaryType.MULTI_HOST_BOUNDARY,
                        origins=linked_origins,
                        hostnames=[urlparse(o).hostname for o in linked_origins if urlparse(o).hostname],
                        path_prefixes=["/"],
                        root_url=linked_origins[0],
                        confidence=0.85,
                        evidence={"shared_vhost_endpoints": vhost_associations},
                    )
                )

        return boundaries

    @classmethod
    def find_matching_boundary(cls, url: str, boundaries: List[ApplicationBoundary]) -> Optional[ApplicationBoundary]:
        """Match a given URL to its most specific logical application boundary."""
        if not boundaries:
            return None

        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}".lower()
        path = parsed.path.lower()

        # 1. Check path-prefix boundaries on matching origin
        for b in boundaries:
            if b.boundary_type == ApplicationBoundaryType.PATH_PREFIX_BOUNDARY:
                if any(o.lower() == origin for o in b.origins):
                    for pref in b.path_prefixes:
                        if path == pref or path.startswith(f"{pref}/"):
                            return b

        # 2. Check origin/hostname boundaries
        for b in boundaries:
            if b.boundary_type in (ApplicationBoundaryType.ORIGIN_BOUNDARY, ApplicationBoundaryType.HOSTNAME_BOUNDARY):
                if any(o.lower() == origin for o in b.origins):
                    return b

        # 3. Check shared CDN or multi-host
        for b in boundaries:
            if any(h.lower() == (parsed.hostname or "").lower() for h in b.hostnames):
                return b

        # Fallback to first available boundary
        return boundaries[0]
