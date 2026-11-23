"""ReconX Stage 25 — URL Deduplication & Relationship Mapping Engine.

Preserves discovery provenance across duplicate URL discoveries and maps bidirectional
link, asset, form, and sitemap relationships across the web graph.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Set, Tuple

from reconx.core.crawler.models import DiscoveredResource, FormMetadata, LinkObservation, LinkType
from reconx.core.crawler.normalizer import UrlNormalizer

logger = logging.getLogger("reconx.core.crawler.dedup")


class UrlDeduplicator:
    """Manages unique URL identity while recording multi-source discovery provenance."""

    def __init__(self):
        # normalized_url -> list of discovery evidence tuples (parent_url, source, element, attribute)
        self._provenance: Dict[str, List[Dict[str, Any]]] = {}
        self._canonical_aliases: Dict[str, str] = {}  # alias_url -> canonical_url

    def register(
        self,
        normalized_url: str,
        parent_url: Optional[str] = None,
        source: str = "seed",
        element: Optional[str] = None,
        attribute: Optional[str] = None,
    ) -> bool:
        """Register a discovered URL.
        
        Returns:
            True if this is the first time the normalized URL was discovered, False if duplicate.
        """
        if not normalized_url:
            return False

        evidence = {
            "parent_url": parent_url,
            "source": source,
            "element": element,
            "attribute": attribute,
        }

        if normalized_url in self._provenance:
            self._provenance[normalized_url].append(evidence)
            return False

        self._provenance[normalized_url] = [evidence]
        return True

    def register_canonical_alias(self, alias_url: str, canonical_url: str):
        """Map a variant URL to its declared canonical endpoint."""
        if alias_url and canonical_url and alias_url != canonical_url:
            self._canonical_aliases[alias_url] = canonical_url

    def is_known(self, normalized_url: str) -> bool:
        """Check if normalized URL is already recorded."""
        return normalized_url in self._provenance

    def get_provenance(self, normalized_url: str) -> List[Dict[str, Any]]:
        """Retrieve all discovery evidence records for a normalized URL."""
        return self._provenance.get(normalized_url, [])

    def total_unique_urls(self) -> int:
        """Return count of unique normalized URLs discovered."""
        return len(self._provenance)


class ResourceRelationshipMapper:
    """Constructs and queries relational topology of crawled web pages and assets."""

    def __init__(self):
        self._edges: List[LinkObservation] = []
        self._forms_by_page: Dict[str, List[FormMetadata]] = {}
        self._resources_by_url: Dict[str, DiscoveredResource] = {}

    def add_resource(self, resource: DiscoveredResource):
        """Register an inspected resource node."""
        self._resources_by_url[resource.normalized_url] = resource

    def add_link(self, link: LinkObservation):
        """Register an observed directional edge between resources."""
        self._edges.append(link)

    def add_form(self, form: FormMetadata):
        """Register a form on a specific page."""
        page_url = form.associated_page_url
        if page_url not in self._forms_by_page:
            self._forms_by_page[page_url] = []
        self._forms_by_page[page_url].append(form)

    def get_outgoing_links(self, source_url: str) -> List[LinkObservation]:
        """Retrieve all links originating from source_url."""
        return [e for e in self._edges if e.source_url == source_url]

    def get_incoming_links(self, target_url: str) -> List[LinkObservation]:
        """Retrieve all links pointing to target_url."""
        return [e for e in self._edges if e.normalized_target_url == target_url]

    def get_external_links(self) -> List[LinkObservation]:
        """Retrieve all discovered links pointing to external domains."""
        return [e for e in self._edges if not e.is_internal]

    def get_forms_for_page(self, page_url: str) -> List[FormMetadata]:
        """Retrieve all forms discovered on a specific page."""
        return self._forms_by_page.get(page_url, [])

    def get_all_edges(self) -> List[LinkObservation]:
        """Retrieve all recorded link observations."""
        return list(self._edges)

    def get_all_forms(self) -> List[FormMetadata]:
        """Retrieve all recorded form metadata."""
        all_forms = []
        for flist in self._forms_by_page.values():
            all_forms.extend(flist)
        return all_forms

    def get_all_resources(self) -> List[DiscoveredResource]:
        """Retrieve all recorded resource nodes."""
        return list(self._resources_by_url.values())
