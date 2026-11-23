"""ReconX Stage 25 — Advanced Asynchronous Crawling Engine.

Executes bounded, rate-limited, asynchronous crawling of authorized web targets with
strict anti-SSRF scope verification, robots.txt compliance, XML sitemap ingestion,
HTML link extraction, form harvesting, and graph relationship mapping.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urlsplit, urljoin

import httpx

from reconx.core.crawler.classifier import ResourceClassifier
from reconx.core.crawler.dedup import ResourceRelationshipMapper, UrlDeduplicator
from reconx.core.crawler.extractor import HtmlLinkExtractor
from reconx.core.crawler.forms import FormMetadataExtractor
from reconx.core.crawler.frontier import UrlFrontier
from reconx.core.crawler.models import (
    CrawlConfig,
    CrawlSession,
    DiscoveredResource,
    FormMetadata,
    FrontierItem,
    FrontierStatus,
    LinkObservation,
    LinkType,
    ResourceCategory,
    RobotsTxtObservation,
    ScopeDecision,
    SitemapObservation,
)
from reconx.core.crawler.normalizer import UrlNormalizer
from reconx.core.crawler.robots import RobotsProcessor
from reconx.core.crawler.sitemap import SitemapProcessor
from reconx.core.crawler.scope import ScopeValidator
from reconx.core.http.security import HttpSecurityValidator

logger = logging.getLogger("reconx.core.crawler.engine")


class CrawlerEngine:
    """Asynchronous, bounded web crawling engine."""

    def __init__(self, config: CrawlConfig):
        self.config = config
        self.scope_validator = ScopeValidator(config)
        self.frontier = UrlFrontier(config)
        self.deduplicator = UrlDeduplicator()
        self.relationship_mapper = ResourceRelationshipMapper()
        self.link_extractor = HtmlLinkExtractor(self.scope_validator)

        self._cancelled = asyncio.Event()
        self.session_id = f"crawl_{uuid.uuid4().hex[:12]}"

        # Observations
        self.robots_observation: Optional[RobotsTxtObservation] = None
        self.sitemap_observations: List[SitemapObservation] = []
        self.discovered_resources: List[DiscoveredResource] = []

    def cancel(self):
        """Signal the crawler to halt execution gracefully."""
        self._cancelled.set()

    def is_cancelled(self) -> bool:
        """Return True if cancellation was requested."""
        return self._cancelled.is_set()

    async def _fetch(
        self,
        client: httpx.AsyncClient,
        url: str,
        method: str = "GET",
    ) -> Tuple[int, Dict[str, str], bytes, str, float]:
        """Execute a safe, bounded HTTP request."""
        # Anti-SSRF and scope check
        is_safe, decision = self.scope_validator.evaluate(url)
        if not is_safe:
            logger.warning(f"Aborting fetch to out-of-scope / restricted URL: {url} ({decision})")
            return 0, {}, b"", url, 0.0

        start_t = time.perf_counter()
        try:
            req = client.build_request(method, url)
            resp = await client.send(req, follow_redirects=self.config.follow_redirects)
            duration_ms = (time.perf_counter() - start_t) * 1000.0

            # Bounded content read
            content_bytes = resp.content[: self.config.max_response_size]
            headers_dict = {k.lower(): v for k, v in resp.headers.items()}
            final_url = str(resp.url)

            return resp.status_code, headers_dict, content_bytes, final_url, duration_ms

        except httpx.TimeoutException:
            logger.debug(f"Request timeout for {url}")
            return 0, {}, b"", url, (time.perf_counter() - start_t) * 1000.0
        except Exception as e:
            logger.debug(f"Request transport error for {url}: {e}")
            return 0, {}, b"", url, (time.perf_counter() - start_t) * 1000.0

    async def _process_robots(self, client: httpx.AsyncClient, base_url: str):
        """Fetch and parse /robots.txt if enabled."""
        if not self.config.parse_robots:
            return

        parsed = urlsplit(base_url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

        status, _, body, _, _ = await self._fetch(client, robots_url)
        text_content = body.decode("utf-8", errors="replace") if body else ""
        self.robots_observation = RobotsProcessor.parse(text_content, robots_url, status)

        # Enqueue discovered sitemaps
        if self.config.parse_sitemaps and self.robots_observation.sitemaps:
            for sm_url in self.robots_observation.sitemaps:
                await self._process_sitemap(client, sm_url)

    async def _process_sitemap(self, client: httpx.AsyncClient, sitemap_url: str):
        """Fetch and process an XML sitemap."""
        if not self.config.parse_sitemaps:
            return

        status, _, body, _, _ = await self._fetch(client, sitemap_url)
        if status != 200 or not body:
            return

        sm_obs = SitemapProcessor.parse_sitemap(
            body,
            sitemap_url,
            status,
            scope_validator=self.scope_validator,
        )
        self.sitemap_observations.append(sm_obs)

        # Enqueue discovered in-scope sitemap URLs into frontier
        for sm_entry in sm_obs.urls:
            if self.frontier.can_enqueue(sm_entry.loc, depth=1):
                self.frontier.add(
                    url=sm_entry.loc,
                    depth=1,
                    parent_url=sitemap_url,
                    discovery_source="sitemap",
                )
                self.deduplicator.register(
                    normalized_url=sm_entry.loc,
                    parent_url=sitemap_url,
                    source="sitemap",
                )

        # Recursively process sub-sitemaps (bounded)
        for sub_sm in sm_obs.sub_sitemaps[:5]:
            if not self.is_cancelled():
                await self._process_sitemap(client, sub_sm)

    async def crawl(self) -> Tuple[
        CrawlSession,
        List[DiscoveredResource],
        List[LinkObservation],
        List[FormMetadata],
        Optional[RobotsTxtObservation],
        List[SitemapObservation],
    ]:
        """Execute the complete crawl workflow."""
        start_time = datetime.now(timezone.utc)
        start_perf = time.perf_counter()

        seed_norm = UrlNormalizer.normalize(self.config.target)
        if not seed_norm:
            session = CrawlSession(
                session_id=self.session_id,
                target=self.config.target,
                config=self.config,
                status="failed",
                start_time=start_time,
                end_time=datetime.now(timezone.utc),
                duration_seconds=0.0,
                error_message="Invalid target URL or failed normalization",
            )
            return session, [], [], [], None, []

        # Validate seed URL scope
        is_safe, decision = self.scope_validator.evaluate(seed_norm)
        if not is_safe:
            session = CrawlSession(
                session_id=self.session_id,
                target=self.config.target,
                config=self.config,
                status="failed",
                start_time=start_time,
                end_time=datetime.now(timezone.utc),
                duration_seconds=0.0,
                error_message=f"Target URL out of scope or blocked by anti-SSRF boundary ({decision})",
            )
            return session, [], [], [], None, []

        # Seed the frontier
        self.frontier.add(seed_norm, depth=0, discovery_source="seed")
        self.deduplicator.register(seed_norm, source="seed")

        limits = httpx.Limits(
            max_connections=self.config.concurrency * 2,
            max_keepalive_connections=self.config.concurrency,
        )

        headers = {"User-Agent": self.config.user_agent}
        headers.update(self.config.headers)

        proxy_mounts = None
        if self.config.proxy:
            proxy_mounts = {
                "http://": httpx.AsyncHTTPTransport(proxy=self.config.proxy),
                "https://": httpx.AsyncHTTPTransport(proxy=self.config.proxy),
            }

        urls_processed = 0
        urls_skipped = 0
        failed_count = 0
        out_of_scope_count = 0
        cat_counts: Dict[str, int] = {}

        sem = asyncio.Semaphore(self.config.concurrency)
        rate_delay = 1.0 / self.config.rate_limit_rps if self.config.rate_limit_rps > 0 else 0.0

        async with httpx.AsyncClient(
            limits=limits,
            headers=headers,
            timeout=self.config.timeout,
            mounts=proxy_mounts,
            verify=False,
        ) as client:

            # 1. Process Robots.txt
            await self._process_robots(client, seed_norm)

            # 2. Process Default Sitemap
            if self.config.parse_sitemaps and not self.sitemap_observations:
                parsed_root = urlsplit(seed_norm)
                default_sm = f"{parsed_root.scheme}://{parsed_root.netloc}/sitemap.xml"
                await self._process_sitemap(client, default_sm)

            # 3. Main Frontier Crawl Loop
            while not self.frontier.is_empty() and not self.is_cancelled():
                if self.frontier.total_processed() >= self.config.max_urls:
                    logger.info("Maximum URL budget reached; ending crawl loop")
                    break

                item = self.frontier.get_next()
                if not item:
                    break

                # Robots.txt policy check
                if self.robots_observation and self.config.parse_robots:
                    parsed_item = urlsplit(item.normalized_url)
                    if not RobotsProcessor.is_allowed(self.robots_observation, self.config.user_agent, parsed_item.path):
                        logger.debug(f"Skipping {item.normalized_url} per robots.txt disallow rule")
                        self.frontier.mark_completed(item, FrontierStatus.SKIPPED)
                        urls_skipped += 1
                        continue

                async with sem:
                    if rate_delay > 0:
                        await asyncio.sleep(rate_delay)

                    status, resp_headers, body, final_url, dur_ms = await self._fetch(
                        client, item.normalized_url
                    )

                if status == 0:
                    self.frontier.mark_completed(item, FrontierStatus.FAILED)
                    failed_count += 1
                    continue

                urls_processed += 1
                self.frontier.mark_completed(item, FrontierStatus.COMPLETED)

                # Classify resource
                ct = resp_headers.get("content-type", "")
                cat = ResourceClassifier.classify(item.normalized_url, content_type=ct, initial_bytes=body)
                cat_counts[cat.value] = cat_counts.get(cat.value, 0) + 1

                # Extract title and body hash
                title = None
                body_hash = hashlib.sha256(body).hexdigest() if body else None

                forms_on_page = []
                links_on_page = []

                if cat == ResourceCategory.HTML_PAGE:
                    html_str = body.decode("utf-8", errors="replace") if body else ""

                    # Extract title
                    import re
                    m = re.search(r"<title[^>]*>(.*?)</title>", html_str, re.IGNORECASE | re.DOTALL)
                    if m:
                        title = m.group(1).strip()[:200]

                    # Extract forms if enabled
                    if self.config.collect_forms:
                        forms_on_page = FormMetadataExtractor.extract_forms(html_str, item.normalized_url)
                        for f in forms_on_page:
                            self.relationship_mapper.add_form(f)

                    # Extract links if depth permits
                    if item.depth < self.config.max_depth:
                        extracted_links, _ = self.link_extractor.extract_links(html_str, item.normalized_url)
                        for link in extracted_links:
                            self.relationship_mapper.add_link(link)
                            links_on_page.append(link)

                            if link.is_internal:
                                # Candidate for enqueueing
                                added = self.frontier.add(
                                    url=link.normalized_target_url,
                                    depth=item.depth + 1,
                                    parent_url=item.normalized_url,
                                    discovery_source="html",
                                    discovery_element=link.element,
                                    discovery_attribute=link.attribute,
                                )
                                if added:
                                    self.deduplicator.register(
                                        normalized_url=link.normalized_target_url,
                                        parent_url=item.normalized_url,
                                        source="html",
                                        element=link.element,
                                        attribute=link.attribute,
                                    )
                            else:
                                out_of_scope_count += 1

                # Create DiscoveredResource node
                res_node = DiscoveredResource(
                    resource_id=f"res_{uuid.uuid4().hex[:12]}",
                    url=item.url,
                    normalized_url=item.normalized_url,
                    final_url=final_url,
                    status_code=status,
                    content_type=ct,
                    category=cat,
                    depth=item.depth,
                    parent_url=item.parent_url,
                    discovery_source=item.discovery_source,
                    discovery_element=item.discovery_element,
                    discovery_attribute=item.discovery_attribute,
                    duration_ms=dur_ms,
                    size_bytes=len(body),
                    title=title,
                    hash_sha256=body_hash,
                    is_internal=True,
                    forms_count=len(forms_on_page),
                    links_count=len(links_on_page),
                )
                self.discovered_resources.append(res_node)
                self.relationship_mapper.add_resource(res_node)

        # Crawl completion stats
        end_time = datetime.now(timezone.utc)
        duration_sec = time.perf_counter() - start_perf
        status_str = "cancelled" if self.is_cancelled() else "completed"

        session = CrawlSession(
            session_id=self.session_id,
            target=self.config.target,
            config=self.config,
            status=status_str,
            start_time=start_time,
            end_time=end_time,
            duration_seconds=round(duration_sec, 2),
            urls_discovered=self.deduplicator.total_unique_urls(),
            urls_processed=urls_processed,
            urls_skipped=urls_skipped,
            out_of_scope_count=out_of_scope_count,
            failed_count=failed_count,
            resources_by_category=cat_counts,
        )

        return (
            session,
            self.discovered_resources,
            self.relationship_mapper.get_all_edges(),
            self.relationship_mapper.get_all_forms(),
            self.robots_observation,
            self.sitemap_observations,
        )
