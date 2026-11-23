"""ReconX Stage 28 — Directory Hierarchy Reconstruction Engine.

Builds deterministic tree models representing discovered URL path structures,
aggregating descendant counts, depth levels, status codes, and resource categories.
"""

from __future__ import annotations

from typing import Dict, List, Optional
from reconx.core.content.models import (
    ContentObservation,
    ContentResource,
    DirectoryHierarchyNode,
)


class DirectoryHierarchyBuilder:
    """Constructs and queries hierarchical URL tree representations."""

    @classmethod
    def build_tree(
        cls,
        observations: List[ContentObservation],
    ) -> DirectoryHierarchyNode:
        """Construct full directory tree from list of observations."""
        root = DirectoryHierarchyNode(
            path="/",
            segment="/",
            depth=0,
            is_directory=True,
            children={},
            status_distribution={},
            resource_categories={},
        )

        for obs in observations:
            clean_path = obs.path.strip()
            if not clean_path.startswith("/"):
                clean_path = f"/{clean_path}"

            segments = [seg for seg in clean_path.strip("/").split("/") if seg]
            current = root

            # Update root metrics
            root.status_distribution[obs.status_code] = root.status_distribution.get(obs.status_code, 0) + 1
            cat_name = obs.resource_category.value
            root.resource_categories[cat_name] = root.resource_categories.get(cat_name, 0) + 1

            accumulated = ""
            for idx, seg in enumerate(segments):
                accumulated += f"/{seg}"
                is_last = (idx == len(segments) - 1)
                is_dir = not is_last or clean_path.endswith("/") or "." not in seg

                if seg not in current.children:
                    current.children[seg] = DirectoryHierarchyNode(
                        path=accumulated + ("/" if is_dir and not accumulated.endswith("/") else ""),
                        segment=seg,
                        depth=idx + 1,
                        is_directory=is_dir,
                        children={},
                        status_distribution={},
                        resource_categories={},
                    )

                node = current.children[seg]
                node.status_distribution[obs.status_code] = node.status_distribution.get(obs.status_code, 0) + 1
                node.resource_categories[cat_name] = node.resource_categories.get(cat_name, 0) + 1
                current = node

        # Post-process counts recursively
        cls._calculate_descendants(root)
        return root

    @classmethod
    def _calculate_descendants(cls, node: DirectoryHierarchyNode) -> int:
        """Compute direct and total descendants recursively."""
        node.direct_children_count = len(node.children)
        total = len(node.children)
        for child in node.children.values():
            total += cls._calculate_descendants(child)
        node.total_descendants_count = total
        return total
