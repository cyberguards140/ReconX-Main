"""ReconX Stage 30 — Resource Relationship Extractor.

Extracts, normalizes, and connects evidence-backed relationship links between
web pages, scripts, stylesheets, images, client-side routes, API endpoints, and forms.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin, urlparse

from reconx.core.app_structure.models import (
    ApplicationApiReference,
    ApplicationBoundary,
    ApplicationForm,
    ApplicationPage,
    ApplicationReference,
    ApplicationResource,
    ApplicationRoute,
    RelationshipProvenance,
    ResourceRelationshipType,
)

logger = logging.getLogger("reconx.core.app_structure.relationships")

SCRIPT_SRC_REGEX = re.compile(r"""<script[^>]+src=["']([^"']+)["']""", re.IGNORECASE)
LINK_CSS_REGEX = re.compile(r"""<link[^>]+(?:rel=["']stylesheet["'][^>]+href=["']([^"']+)["']|href=["']([^"']+)["'][^>]+rel=["']stylesheet["'])""", re.IGNORECASE)
IMG_SRC_REGEX = re.compile(r"""<img[^>]+src=["']([^"']+)["']""", re.IGNORECASE)
A_HREF_REGEX = re.compile(r"""<a[^>]+href=["']([^"']+)["']""", re.IGNORECASE)
IFRAME_SRC_REGEX = re.compile(r"""<iframe[^>]+src=["']([^"']+)["']""", re.IGNORECASE)
CANONICAL_REGEX = re.compile(r"""<link[^>]+rel=["']canonical["'][^>]+href=["']([^"']+)["']""", re.IGNORECASE)
FORM_REGEX = re.compile(r"""<form([^>]*)>(.*?)</form>""", re.IGNORECASE | re.DOTALL)
INPUT_REGEX = re.compile(r"""<input([^>]*)>""", re.IGNORECASE)


class ResourceRelationshipExtractor:
    """Extracts explicit and inferred relationship links between web application entities."""

    @classmethod
    def extract_from_html(
        cls,
        page_url: str,
        html_content: str,
        boundary_id: Optional[str] = None,
    ) -> Tuple[List[ApplicationReference], List[ApplicationForm]]:
        """Extract script, style, image, iframe, canonical, and link references from raw HTML."""
        references: List[ApplicationReference] = []
        forms: List[ApplicationForm] = []

        if not html_content or not page_url:
            return references, forms

        def resolve_ref(ref: str) -> Optional[str]:
            if not ref or ref.startswith(("javascript:", "mailto:", "tel:", "#", "data:")):
                return None
            try:
                return urljoin(page_url, ref.strip())
            except Exception:
                return None

        # 1. Scripts
        for match in SCRIPT_SRC_REGEX.finditer(html_content):
            src = resolve_ref(match.group(1))
            if src:
                references.append(
                    ApplicationReference(
                        boundary_id=boundary_id,
                        source_id=page_url,
                        destination_id=src,
                        relationship_type=ResourceRelationshipType.PAGE_REFERENCES_SCRIPT,
                        provenance=RelationshipProvenance.DIRECTLY_OBSERVED,
                        confidence=1.0,
                        discovery_method="html_script_tag",
                    )
                )

        # 2. Stylesheets
        for match in LINK_CSS_REGEX.finditer(html_content):
            raw_href = match.group(1) or match.group(2)
            href = resolve_ref(raw_href)
            if href:
                references.append(
                    ApplicationReference(
                        boundary_id=boundary_id,
                        source_id=page_url,
                        destination_id=href,
                        relationship_type=ResourceRelationshipType.PAGE_REFERENCES_STYLESHEET,
                        provenance=RelationshipProvenance.DIRECTLY_OBSERVED,
                        confidence=1.0,
                        discovery_method="html_link_tag",
                    )
                )

        # 3. Images
        for match in IMG_SRC_REGEX.finditer(html_content):
            src = resolve_ref(match.group(1))
            if src:
                references.append(
                    ApplicationReference(
                        boundary_id=boundary_id,
                        source_id=page_url,
                        destination_id=src,
                        relationship_type=ResourceRelationshipType.PAGE_REFERENCES_IMAGE,
                        provenance=RelationshipProvenance.DIRECTLY_OBSERVED,
                        confidence=1.0,
                        discovery_method="html_img_tag",
                    )
                )

        # 4. Iframes
        for match in IFRAME_SRC_REGEX.finditer(html_content):
            src = resolve_ref(match.group(1))
            if src:
                references.append(
                    ApplicationReference(
                        boundary_id=boundary_id,
                        source_id=page_url,
                        destination_id=src,
                        relationship_type=ResourceRelationshipType.PAGE_REFERENCES_IFRAME,
                        provenance=RelationshipProvenance.DIRECTLY_OBSERVED,
                        confidence=1.0,
                        discovery_method="html_iframe_tag",
                    )
                )

        # 5. Canonical
        canon_match = CANONICAL_REGEX.search(html_content)
        if canon_match:
            c_href = resolve_ref(canon_match.group(1))
            if c_href:
                references.append(
                    ApplicationReference(
                        boundary_id=boundary_id,
                        source_id=page_url,
                        destination_id=c_href,
                        relationship_type=ResourceRelationshipType.PAGE_REFERENCES_CANONICAL,
                        provenance=RelationshipProvenance.DIRECTLY_OBSERVED,
                        confidence=1.0,
                        discovery_method="html_canonical_tag",
                    )
                )

        # 6. Page Links (<a>)
        for match in A_HREF_REGEX.finditer(html_content):
            href = resolve_ref(match.group(1))
            if href and href != page_url:
                references.append(
                    ApplicationReference(
                        boundary_id=boundary_id,
                        source_id=page_url,
                        destination_id=href,
                        relationship_type=ResourceRelationshipType.PAGE_REFERENCES_PAGE,
                        provenance=RelationshipProvenance.DIRECTLY_OBSERVED,
                        confidence=0.95,
                        discovery_method="html_anchor_tag",
                    )
                )

        # 7. Forms metadata (no submission)
        for form_match in FORM_REGEX.finditer(html_content):
            form_attrs = form_match.group(1)
            form_inner = form_match.group(2)

            action_match = re.search(r"""action=["']([^"']*)["']""", form_attrs, re.IGNORECASE)
            method_match = re.search(r"""method=["']([^"']*)["']""", form_attrs, re.IGNORECASE)

            action_raw = action_match.group(1) if action_match else ""
            action_url = resolve_ref(action_raw) or page_url
            method = (method_match.group(1) if method_match else "GET").upper()

            # Inspect input elements
            fields = []
            is_auth = False
            for in_match in INPUT_REGEX.finditer(form_inner):
                in_attrs = in_match.group(1)
                name_m = re.search(r"""name=["']([^"']+)["']""", in_attrs, re.IGNORECASE)
                type_m = re.search(r"""type=["']([^"']+)["']""", in_attrs, re.IGNORECASE)
                f_name = name_m.group(1) if name_m else "unnamed"
                f_type = type_m.group(1).lower() if type_m else "text"
                fields.append({"name": f_name, "type": f_type})
                if f_type == "password" or any(k in f_name.lower() for k in ("password", "passwd", "auth", "token")):
                    is_auth = True

            form_record = ApplicationForm(
                boundary_id=boundary_id,
                page_url=page_url,
                action_url=action_url,
                method=method,
                field_count=len(fields),
                fields=fields,
                is_auth_related=is_auth,
            )
            forms.append(form_record)

        return references, forms

    @classmethod
    def ingest_js_intelligence(
        cls,
        js_endpoints: List[Any],
        client_routes: List[Any],
        boundary_id: Optional[str] = None,
    ) -> Tuple[List[ApplicationReference], List[ApplicationRoute], List[ApplicationApiReference]]:
        """Integrate Stage 26 JavaScript intelligence into application structure relationships."""
        references: List[ApplicationReference] = []
        routes: List[ApplicationRoute] = []
        apis: List[ApplicationApiReference] = []

        # Client-side routes
        for r in client_routes:
            pattern = getattr(r, "route_pattern", None) or (r if isinstance(r, str) else "")
            framework = getattr(r, "framework", None)
            source_script = getattr(r, "source_script_url", "")
            is_dyn = getattr(r, "is_dynamic", ":" in pattern or "*" in pattern or "{" in pattern)
            params = getattr(r, "parameters", [])

            route_obj = ApplicationRoute(
                boundary_id=boundary_id,
                route_pattern=pattern,
                framework=framework,
                is_dynamic=is_dyn,
                parameters=params,
                source_resource_url=source_script,
                confidence=0.92,
                provenance=RelationshipProvenance.STATICALLY_EXTRACTED,
            )
            routes.append(route_obj)

            if source_script:
                references.append(
                    ApplicationReference(
                        boundary_id=boundary_id,
                        source_id=source_script,
                        destination_id=pattern,
                        relationship_type=ResourceRelationshipType.PAGE_REFERENCES_PAGE,
                        provenance=RelationshipProvenance.STATICALLY_EXTRACTED,
                        confidence=0.90,
                        discovery_method="js_router_pattern",
                    )
                )

        # API references
        for ep in js_endpoints:
            raw_url = getattr(ep, "normalized_url", None) or getattr(ep, "raw_reference", "") or str(ep)
            method = getattr(ep, "http_method", None)
            source_script = getattr(ep, "source_script_url", "")

            parsed = urlparse(raw_url)
            base_path = f"{parsed.scheme}://{parsed.netloc}" if parsed.netloc else ""

            api_obj = ApplicationApiReference(
                boundary_id=boundary_id,
                raw_url=raw_url,
                normalized_url=raw_url,
                base_path=base_path,
                http_method=method,
                referencing_resources=[source_script] if source_script else [],
                confidence=0.88,
                provenance=RelationshipProvenance.STATICALLY_EXTRACTED,
            )
            apis.append(api_obj)

            if source_script:
                references.append(
                    ApplicationReference(
                        boundary_id=boundary_id,
                        source_id=source_script,
                        destination_id=raw_url,
                        relationship_type=ResourceRelationshipType.PAGE_REFERENCES_API,
                        provenance=RelationshipProvenance.STATICALLY_EXTRACTED,
                        confidence=0.88,
                        discovery_method="js_api_fetch_call",
                    )
                )

        return references, routes, apis
