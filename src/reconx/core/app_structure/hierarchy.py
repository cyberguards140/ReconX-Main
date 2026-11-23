"""ReconX Stage 30 — URL and Path Hierarchy Builder.

Reconstructs structured URL path trees, directory depth distributions, parent-child
nesting relationships, and resource groupings for web applications.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
from pydantic import BaseModel, Field

from reconx.core.app_structure.models import ApplicationPage, ApplicationResource

logger = logging.getLogger("reconx.core.app_structure.hierarchy")


class HierarchyNode(BaseModel):
    """Hierarchical node representing a path segment within an application structure."""
    segment: str
    full_path: str
    depth: int = 0
    pages_count: int = 0
    resources_count: int = 0
    pages: List[str] = Field(default_factory=list)
    resources: List[str] = Field(default_factory=list)
    children: Dict[str, HierarchyNode] = Field(default_factory=dict)


class UrlHierarchyBuilder:
    """Builds multi-level URL path hierarchies from page and resource inventories."""

    @classmethod
    def build_hierarchy(
        cls,
        pages: List[ApplicationPage],
        resources: Optional[List[ApplicationResource]] = None,
        root_path: str = "/",
    ) -> HierarchyNode:
        """Construct a nested HierarchyNode tree from discovered pages and resources."""
        root = HierarchyNode(segment="", full_path="/", depth=0)

        # 1. Ingest Pages
        for p in pages:
            parsed = urlparse(p.normalized_url)
            path = parsed.path.strip("/")
            segments = [s for s in path.split("/") if s]

            current = root
            root.pages_count += 1
            current_path = ""

            for i, seg in enumerate(segments):
                current_path += f"/{seg}"
                if seg not in current.children:
                    current.children[seg] = HierarchyNode(
                        segment=seg,
                        full_path=current_path,
                        depth=i + 1,
                    )
                current = current.children[seg]
                current.pages_count += 1

            current.pages.append(p.normalized_url)

        # 2. Ingest Resources if provided
        if resources:
            for r in resources:
                parsed = urlparse(r.normalized_url)
                path = parsed.path.strip("/")
                segments = [s for s in path.split("/") if s]

                current = root
                root.resources_count += 1
                current_path = ""

                for i, seg in enumerate(segments):
                    current_path += f"/{seg}"
                    if seg not in current.children:
                        current.children[seg] = HierarchyNode(
                            segment=seg,
                            full_path=current_path,
                            depth=i + 1,
                        )
                    current = current.children[seg]
                    current.resources_count += 1

                current.resources.append(r.normalized_url)

        return root

    @classmethod
    def to_summary_dict(cls, node: HierarchyNode, max_depth: int = 3) -> Dict[str, Any]:
        """Convert HierarchyNode to a JSON-serializable summary tree bounded by depth."""
        res: Dict[str, Any] = {
            "segment": node.segment or "/",
            "full_path": node.full_path,
            "depth": node.depth,
            "pages_count": node.pages_count,
            "resources_count": node.resources_count,
        }
        if node.depth < max_depth and node.children:
            res["children"] = [
                cls.to_summary_dict(child, max_depth=max_depth)
                for child in node.children.values()
            ]
        return res
