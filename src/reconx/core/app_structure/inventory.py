"""ReconX Stage 30 — Web Page Inventory Manager.

Aggregates, normalizes, deduplicates, and manages verified application pages
and static resources collected from crawling (Stage 25), HTTP intelligence (Stage 24),
archive intelligence (Stage 27), and content discovery (Stage 28).
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import logging
import re
from typing import Dict, List, Optional, Set
from urllib.parse import urlparse, urlunparse

from reconx.core.app_structure.models import (
    ApplicationBoundary,
    ApplicationPage,
    ApplicationResource,
    ComponentCategory,
    RelationshipProvenance,
)

logger = logging.getLogger("reconx.core.app_structure.inventory")

STATIC_EXTENSIONS = {
    ".js", ".jsx", ".ts", ".tsx", ".css", ".scss", ".less",
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp", ".avif",
    ".woff", ".woff2", ".ttf", ".eot", ".otf",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".zip", ".tar", ".gz",
    ".mp4", ".webm", ".mp3", ".wav", ".ogg",
    ".map", ".json", ".xml"
}


class PageInventoryManager:
    """Maintains normalized inventory of verified application pages and referenced static resources."""

    def __init__(self):
        self._pages: Dict[str, ApplicationPage] = {}  # normalized_url -> ApplicationPage
        self._resources: Dict[str, ApplicationResource] = {}  # normalized_url -> ApplicationResource

    @staticmethod
    def normalize_url(url: str) -> str:
        """Normalize URL for consistent deduplication without stripping functional parameters."""
        if not url:
            return ""
        clean = url.strip()
        if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", clean):
            clean = f"https://{clean}"
        try:
            parsed = urlparse(clean)
            scheme = (parsed.scheme or "https").lower()
            netloc = (parsed.netloc or "").lower()
            # Strip standard port
            if netloc.endswith(":80") and scheme == "http":
                netloc = netloc[:-3]
            elif netloc.endswith(":443") and scheme == "https":
                netloc = netloc[:-4]

            path = parsed.path or "/"
            # Collapse multiple slashes
            path = re.sub(r"/{2,}", "/", path)

            # Preserve query if present, sort parameters deterministically
            query = ""
            if parsed.query:
                params = sorted(parsed.query.split("&"))
                query = "&".join(params)

            return urlunparse((scheme, netloc, path, "", query, ""))
        except Exception:
            return clean

    @classmethod
    def is_static_resource(cls, url: str) -> bool:
        """Determine if a URL references a static asset rather than an HTML page."""
        try:
            path = urlparse(url).path.lower()
            return any(path.endswith(ext) for ext in STATIC_EXTENSIONS)
        except Exception:
            return False

    def add_page(
        self,
        original_url: str,
        boundary_id: Optional[str] = None,
        status_code: int = 200,
        mime_type: Optional[str] = "text/html",
        title: Optional[str] = None,
        canonical_url: Optional[str] = None,
        redirect_chain: Optional[List[str]] = None,
        referencing_page: Optional[str] = None,
        component_category: ComponentCategory = ComponentCategory.CONTENT_PAGE,
        provenance: RelationshipProvenance = RelationshipProvenance.DIRECTLY_OBSERVED,
    ) -> ApplicationPage:
        """Add or update an application page record with deduplication and link back-references."""
        norm_url = self.normalize_url(original_url)
        parsed = urlparse(norm_url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        hostname = parsed.hostname or ""
        path = parsed.path or "/"

        page = self._pages.get(norm_url)
        if not page:
            page = ApplicationPage(
                boundary_id=boundary_id,
                original_url=original_url,
                normalized_url=norm_url,
                origin=origin,
                hostname=hostname,
                path=path,
                status_code=status_code,
                mime_type=mime_type,
                title=title,
                canonical_url=canonical_url,
                redirect_chain=redirect_chain or [],
                component_category=component_category,
                observed_at=datetime.now(timezone.utc),
                provenance=provenance,
            )
            self._pages[norm_url] = page

        if referencing_page:
            norm_ref = self.normalize_url(referencing_page)
            if norm_ref not in page.referencing_pages and norm_ref != norm_url:
                page.referencing_pages.append(norm_ref)

        if title and not page.title:
            page.title = title
        if canonical_url and not page.canonical_url:
            page.canonical_url = canonical_url

        return page

    def add_resource(
        self,
        url: str,
        boundary_id: Optional[str] = None,
        resource_category: str = "static_resource",
        mime_type: Optional[str] = None,
        size_bytes: int = 0,
        content_hash: Optional[str] = None,
        referencing_page: Optional[str] = None,
        provenance: RelationshipProvenance = RelationshipProvenance.DIRECTLY_OBSERVED,
    ) -> ApplicationResource:
        """Add or update a static asset record and track referencing pages."""
        norm_url = self.normalize_url(url)
        res = self._resources.get(norm_url)
        if not res:
            res = ApplicationResource(
                boundary_id=boundary_id,
                url=url,
                normalized_url=norm_url,
                resource_category=resource_category,
                mime_type=mime_type,
                size_bytes=size_bytes,
                content_hash=content_hash,
                provenance=provenance,
            )
            self._resources[norm_url] = res

        if referencing_page:
            norm_ref = self.normalize_url(referencing_page)
            if norm_ref not in res.referencing_pages:
                res.referencing_pages.append(norm_ref)

        # Flag as shared if referenced by multiple distinct pages
        res.is_shared = len(res.referencing_pages) > 1

        return res

    def get_pages(self) -> List[ApplicationPage]:
        """Return all tracked application pages."""
        return list(self._pages.values())

    def get_resources(self) -> List[ApplicationResource]:
        """Return all tracked static resources."""
        return list(self._resources.values())

    def get_page(self, normalized_url: str) -> Optional[ApplicationPage]:
        """Retrieve a specific page by normalized URL."""
        return self._pages.get(normalized_url)
