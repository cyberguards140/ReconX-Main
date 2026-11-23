"""ReconX Stage 30 — Application Structure Comparator.

Performs differential comparison between application structure snapshots or between
current observations and historical web archive records (Stage 27) using precise,
evidence-grounded terminology without unfounded deletion assumptions.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional, Set

from reconx.core.app_structure.models import (
    ApplicationPage,
    ApplicationResource,
    ApplicationRoute,
    ApplicationStructureComparison,
    ApplicationStructureSnapshot,
    StructuralChangeType,
)

logger = logging.getLogger("reconx.core.app_structure.comparison")


class ApplicationStructureComparator:
    """Computes differential deltas between application snapshots or historical baselines."""

    @classmethod
    def compare_snapshots(
        cls,
        base_snapshot: ApplicationStructureSnapshot,
        target_snapshot: ApplicationStructureSnapshot,
        base_pages: List[ApplicationPage],
        target_pages: List[ApplicationPage],
        base_resources: List[ApplicationResource],
        target_resources: List[ApplicationResource],
        base_routes: List[ApplicationRoute],
        target_routes: List[ApplicationRoute],
    ) -> ApplicationStructureComparison:
        """Compare two application structure snapshots across pages, routes, resources, and frameworks."""
        base_page_urls = {p.normalized_url for p in base_pages}
        target_page_urls = {p.normalized_url for p in target_pages}

        new_pages = sorted(list(target_page_urls - base_page_urls))
        unobserved_pages = sorted(list(base_page_urls - target_page_urls))

        base_res_urls = {r.normalized_url for r in base_resources}
        target_res_urls = {r.normalized_url for r in target_resources}

        new_resources = sorted(list(target_res_urls - base_res_urls))
        unobserved_resources = sorted(list(base_res_urls - target_res_urls))

        base_route_patterns = {rt.route_pattern for rt in base_routes}
        target_route_patterns = {rt.route_pattern for rt in target_routes}

        new_routes = sorted(list(target_route_patterns - base_route_patterns))
        unobserved_routes = sorted(list(base_route_patterns - target_route_patterns))

        changed_frameworks: Dict[str, Any] = {}
        if base_snapshot.framework != target_snapshot.framework or base_snapshot.architecture != target_snapshot.architecture:
            changed_frameworks = {
                "base_architecture": base_snapshot.architecture.value,
                "target_architecture": target_snapshot.architecture.value,
                "base_framework": base_snapshot.framework,
                "target_framework": target_snapshot.framework,
            }

        comparison = ApplicationStructureComparison(
            base_snapshot_id=base_snapshot.snapshot_id,
            target_snapshot_id=target_snapshot.snapshot_id,
            new_pages=new_pages,
            removed_pages=unobserved_pages,
            new_routes=new_routes,
            removed_routes=unobserved_routes,
            new_resources=new_resources,
            removed_resources=unobserved_resources,
            changed_frameworks=changed_frameworks,
            changes_summary={
                "new_pages_count": len(new_pages),
                "unobserved_pages_count": len(unobserved_pages),
                "new_resources_count": len(new_resources),
                "unobserved_resources_count": len(unobserved_resources),
                "new_routes_count": len(new_routes),
                "unobserved_routes_count": len(unobserved_routes),
                "framework_changed": bool(changed_frameworks),
            },
        )
        return comparison

    @classmethod
    def compare_with_historical_urls(
        cls,
        current_pages: List[ApplicationPage],
        historical_urls: List[str],
    ) -> Dict[str, Any]:
        """Compare current verified pages against Stage 27 historical archive URLs."""
        current_set = {p.normalized_url.lower() for p in current_pages}
        hist_set = {u.lower().strip() for u in historical_urls if u.strip()}

        persistent = sorted(list(current_set.intersection(hist_set)))
        newly_observed = sorted(list(current_set - hist_set))
        not_observed_current = sorted(list(hist_set - current_set))

        return {
            "total_historical_urls": len(hist_set),
            "persistent_pages_count": len(persistent),
            "newly_observed_count": len(newly_observed),
            "not_observed_current_count": len(not_observed_current),
            "persistent_sample": persistent[:10],
            "newly_observed_sample": newly_observed[:10],
            "not_observed_current_sample": not_observed_current[:10],
        }
