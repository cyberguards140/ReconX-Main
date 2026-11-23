"""ReconX Stage 25 — Historical Crawl Comparison Engine.

Compares crawl sessions across time, identifying newly discovered endpoints, unobserved
resources, status code regressions, form modifications, and content classification drift.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional, Set

from reconx.core.crawler.models import CrawlComparison, DiscoveredResource, FormMetadata

logger = logging.getLogger("reconx.core.crawler.history")


class CrawlHistoryEngine:
    """Computes differential deltas between historical crawl sessions."""

    @classmethod
    def compare_sessions(
        cls,
        session_a_id: str,
        session_b_id: str,
        target: str,
        resources_a: List[DiscoveredResource],
        resources_b: List[DiscoveredResource],
        forms_a: Optional[List[FormMetadata]] = None,
        forms_b: Optional[List[FormMetadata]] = None,
    ) -> CrawlComparison:
        """Compare baseline session A against subsequent session B.
        
        Args:
            session_a_id: Baseline session identifier.
            session_b_id: Current session identifier.
            target: Subject target host or domain.
            resources_a: List of resources discovered in session A.
            resources_b: List of resources discovered in session B.
            forms_a: Optional forms discovered in session A.
            forms_b: Optional forms discovered in session B.
            
        Returns:
            CrawlComparison delta object.
        """
        urls_a: Dict[str, DiscoveredResource] = {r.normalized_url: r for r in resources_a}
        urls_b: Dict[str, DiscoveredResource] = {r.normalized_url: r for r in resources_b}

        set_a = set(urls_a.keys())
        set_b = set(urls_b.keys())

        new_urls = sorted(list(set_b - set_a))
        removed_urls = sorted(list(set_a - set_b))
        retained_urls = sorted(list(set_a & set_b))

        status_changed: Dict[str, Dict[str, int]] = {}
        for u in retained_urls:
            status_a = urls_a[u].status_code
            status_b = urls_b[u].status_code
            if status_a != status_b:
                status_changed[u] = {"previous": status_a, "current": status_b}

        # Compare forms
        forms_a_keys: Set[str] = set()
        if forms_a:
            for f in forms_a:
                forms_a_keys.add(f"{f.method}:{f.normalized_action}")

        forms_b_keys: Set[str] = set()
        if forms_b:
            for f in forms_b:
                forms_b_keys.add(f"{f.method}:{f.normalized_action}")

        new_forms = sorted(list(forms_b_keys - forms_a_keys))
        removed_forms = sorted(list(forms_a_keys - forms_b_keys))

        # Calculate category drift
        cat_counts_a: Dict[str, int] = {}
        for r in resources_a:
            cat = str(r.category.value)
            cat_counts_a[cat] = cat_counts_a.get(cat, 0) + 1

        cat_counts_b: Dict[str, int] = {}
        for r in resources_b:
            cat = str(r.category.value)
            cat_counts_b[cat] = cat_counts_b.get(cat, 0) + 1

        all_cats = set(cat_counts_a.keys()) | set(cat_counts_b.keys())
        category_drift: Dict[str, int] = {}
        for c in sorted(all_cats):
            drift = cat_counts_b.get(c, 0) - cat_counts_a.get(c, 0)
            if drift != 0:
                category_drift[c] = drift

        return CrawlComparison(
            session_a_id=session_a_id,
            session_b_id=session_b_id,
            target=target,
            new_urls=new_urls,
            removed_urls=removed_urls,
            retained_urls=retained_urls,
            status_changed_urls=status_changed,
            new_forms=new_forms,
            removed_forms=removed_forms,
            category_drift=category_drift,
        )
