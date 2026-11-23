"""ReconX Stage 25 — URL Frontier & Crawl Scheduler.

Maintains a bounded queue of discovered targets with priority scheduling, per-host limits,
depth enforcement, and duplicate suppression.
"""

from __future__ import annotations

import logging
import uuid
from typing import Dict, List, Optional, Set
from urllib.parse import urlsplit

from reconx.core.crawler.models import CrawlConfig, CrawlStrategy, FrontierItem, FrontierStatus
from reconx.core.crawler.normalizer import UrlNormalizer

logger = logging.getLogger("reconx.core.crawler.frontier")


class UrlFrontier:
    """Bounded, priority-aware crawl scheduling queue."""

    def __init__(self, config: CrawlConfig):
        self.config = config
        self.max_depth = config.max_depth
        self.max_urls = config.max_urls
        self.max_urls_per_host = config.max_urls_per_host
        self.strategy = config.strategy

        self._queue: List[FrontierItem] = []
        self._items_by_id: Dict[str, FrontierItem] = {}
        self._visited: Set[str] = set()
        self._enqueued: Set[str] = set()
        self._host_counts: Dict[str, int] = {}

    def is_empty(self) -> bool:
        """Return True if frontier has no pending items."""
        return len(self._queue) == 0

    def size(self) -> int:
        """Return count of items currently pending in frontier."""
        return len(self._queue)

    def total_processed(self) -> int:
        """Return count of visited / processed URLs."""
        return len(self._visited)

    def can_enqueue(self, normalized_url: str, depth: int) -> bool:
        """Check if URL satisfies depth, budget, and per-host constraints."""
        if not normalized_url:
            return False

        if depth > self.max_depth:
            return False

        if len(self._visited) + len(self._enqueued) >= self.max_urls:
            return False

        if normalized_url in self._visited or normalized_url in self._enqueued:
            return False

        # Host-level budget check
        parsed = urlsplit(normalized_url)
        host = (parsed.hostname or "").lower()
        if host:
            current_count = self._host_counts.get(host, 0)
            if current_count >= self.max_urls_per_host:
                return False

        return True

    def add(
        self,
        url: str,
        depth: int = 0,
        parent_url: Optional[str] = None,
        priority: int = 0,
        discovery_source: str = "seed",
        discovery_element: Optional[str] = None,
        discovery_attribute: Optional[str] = None,
    ) -> Optional[FrontierItem]:
        """Add a candidate URL to the frontier if within bounds."""
        norm_url = UrlNormalizer.normalize(
            url,
            base_url=parent_url,
            query_policy=self.config.query_handling,
        )

        if not self.can_enqueue(norm_url, depth):
            return None

        parsed = urlsplit(norm_url)
        host = (parsed.hostname or "").lower()
        self._host_counts[host] = self._host_counts.get(host, 0) + 1

        item_id = f"item_{uuid.uuid4().hex[:12]}"
        item = FrontierItem(
            item_id=item_id,
            url=url,
            normalized_url=norm_url,
            depth=depth,
            parent_url=parent_url,
            priority=priority,
            status=FrontierStatus.QUEUED,
            discovery_source=discovery_source,
            discovery_element=discovery_element,
            discovery_attribute=discovery_attribute,
        )

        self._enqueued.add(norm_url)
        self._items_by_id[item_id] = item

        if self.strategy == CrawlStrategy.PRIORITY:
            # Insert maintaining priority order (higher priority first)
            inserted = False
            for i, existing in enumerate(self._queue):
                if priority > existing.priority:
                    self._queue.insert(i, item)
                    inserted = True
                    break
            if not inserted:
                self._queue.append(item)
        elif self.strategy == CrawlStrategy.DEPTH_FIRST:
            self._queue.append(item)  # LIFO pop from end
        else:
            # Breadth-first: append to end, pop from front
            self._queue.append(item)

        return item

    def get_next(self) -> Optional[FrontierItem]:
        """Retrieve the next item according to configured scheduling strategy."""
        if not self._queue:
            return None

        if self.strategy == CrawlStrategy.DEPTH_FIRST:
            item = self._queue.pop()
        else:
            item = self._queue.pop(0)

        item.status = FrontierStatus.FETCHING
        return item

    def mark_completed(self, item: FrontierItem, status: FrontierStatus = FrontierStatus.COMPLETED):
        """Mark an item as processed or failed."""
        item.status = status
        self._enqueued.discard(item.normalized_url)
        self._visited.add(item.normalized_url)
