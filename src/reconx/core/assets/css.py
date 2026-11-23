"""ReconX Stage 31 — CSS Asset Intelligence & Static Dependency Mapping.

Parses CSS stylesheets to extract imported stylesheets, referenced typography fonts,
and background images without executing client CSS or unbounded recursive fetching.
"""

from __future__ import annotations

import re
import uuid
from typing import List

from reconx.core.assets.models import (
    AssetDependency,
    AssetRelationshipType,
    ProvenanceType,
)
from reconx.core.assets.normalizer import AssetIdentityNormalizer


class CssAssetAnalyzer:
    """Extracts font, image, and imported stylesheet dependencies from CSS text."""

    IMPORT_REGEX = re.compile(r"@import\s+(?:url\(['\"]?([^'\")]+)['\"]?\)|['\"]([^'\"]+)['\"])")
    URL_REGEX = re.compile(r"url\(['\"]?([^'\")]+)['\"]?\)")

    FONT_EXTENSIONS = {".woff", ".woff2", ".ttf", ".otf", ".eot"}
    IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".svg", ".ico"}

    @classmethod
    def extract_dependencies(cls, css_content: str, stylesheet_url: str) -> List[AssetDependency]:
        """Extract imported stylesheets, fonts, and images referenced in CSS."""
        dependencies: List[AssetDependency] = []
        seen_targets = set()

        def add_dep(target_raw: str, rel_type: AssetRelationshipType, ctx: str = ""):
            norm_target = AssetIdentityNormalizer.normalize_url(target_raw, stylesheet_url)
            if norm_target and norm_target not in seen_targets and norm_target != stylesheet_url:
                seen_targets.add(norm_target)
                dependencies.append(
                    AssetDependency(
                        dependency_id=f"dep_css_{uuid.uuid4().hex[:12]}",
                        source_url=stylesheet_url,
                        target_url=norm_target,
                        relationship_type=rel_type,
                        context=ctx,
                        is_dynamic=False,
                        confidence=0.95,
                        provenance=ProvenanceType.CSS_PARSED,
                    )
                )

        # 1. @import references
        for match in cls.IMPORT_REGEX.finditer(css_content):
            target = match.group(1) or match.group(2)
            if target and not target.startswith("data:"):
                add_dep(target.strip(), AssetRelationshipType.IMPORTS_STYLESHEET, ctx="@import")

        # 2. url(...) references
        for match in cls.URL_REGEX.finditer(css_content):
            target = match.group(1).strip()
            if not target or target.startswith("data:") or target.startswith("#"):
                continue

            lower_target = target.lower()
            if any(lower_target.endswith(ext) for ext in cls.FONT_EXTENSIONS):
                add_dep(target, AssetRelationshipType.REFERENCES_FONT, ctx="font_face")
            elif any(lower_target.endswith(ext) for ext in cls.IMAGE_EXTENSIONS):
                add_dep(target, AssetRelationshipType.REFERENCES_IMAGE, ctx="background_image")
            else:
                add_dep(target, AssetRelationshipType.REFERENCES_ASSET, ctx="css_url")

        return dependencies
