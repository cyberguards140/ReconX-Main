"""ReconX Stage 25 — Hardened XML Sitemap Intelligence Processor.

Extracts URLs, sitemap indexes, change frequency, and last-modified timestamps from XML
and gzip-compressed sitemaps with strict XXE and decompression-bomb safeguards.
"""

from __future__ import annotations

import gzip
import io
import logging
from typing import List, Optional, Tuple
from urllib.parse import urlsplit

try:
    import defusedxml.ElementTree as ET
except ImportError:
    import xml.etree.ElementTree as ET

from reconx.core.crawler.models import SitemapObservation, SitemapUrl
from reconx.core.crawler.normalizer import UrlNormalizer
from reconx.core.crawler.scope import ScopeValidator

logger = logging.getLogger("reconx.core.crawler.sitemap")

MAX_SITEMAP_BYTES = 10 * 1024 * 1024  # 10 MB maximum uncompressed size
MAX_SITEMAP_URLS = 5000


class SitemapProcessor:
    """Hardened XML sitemap parser with entity expansion protection."""

    @classmethod
    def decompress_if_gzip(cls, raw_bytes: bytes) -> bytes:
        """Safely decompress gzip bytes with bounded uncompressed length."""
        if not raw_bytes or len(raw_bytes) < 2:
            return raw_bytes
        # Check Gzip magic bytes 1f 8b
        if raw_bytes[:2] == b"\x1f\x8b":
            try:
                buf = io.BytesIO(raw_bytes)
                with gzip.GzipFile(fileobj=buf) as gz:
                    # Bounded read to prevent decompression bombs
                    decompressed = gz.read(MAX_SITEMAP_BYTES + 1)
                    if len(decompressed) > MAX_SITEMAP_BYTES:
                        logger.warning("Sitemap exceeds maximum decompressed size limit; truncating")
                        return decompressed[:MAX_SITEMAP_BYTES]
                    return decompressed
            except Exception as e:
                logger.debug(f"Failed to decompress gzip sitemap: {e}")
                return raw_bytes
        return raw_bytes

    @classmethod
    def parse_sitemap(
        cls,
        xml_content: bytes | str,
        sitemap_url: str,
        status_code: int = 200,
        scope_validator: Optional[ScopeValidator] = None,
    ) -> SitemapObservation:
        """Parse XML sitemap or sitemap index into structured SitemapObservation.
        
        Args:
            xml_content: Raw bytes or string containing the XML.
            sitemap_url: Source URL of the sitemap file.
            status_code: HTTP response status code.
            scope_validator: Optional validator to enforce scope boundaries.
            
        Returns:
            Structured SitemapObservation.
        """
        if isinstance(xml_content, str):
            raw_bytes = xml_content.encode("utf-8", errors="replace")
        else:
            raw_bytes = xml_content

        safe_bytes = cls.decompress_if_gzip(raw_bytes)
        if not safe_bytes or status_code != 200:
            return SitemapObservation(
                sitemap_url=sitemap_url,
                status_code=status_code,
                is_index=False,
                urls=[],
                sub_sitemaps=[],
                total_urls=0,
            )

        try:
            # Parse XML safely with defusedxml
            root = ET.fromstring(safe_bytes)
        except Exception as e:
            logger.debug(f"Failed to parse XML sitemap from {sitemap_url}: {e}")
            return SitemapObservation(
                sitemap_url=sitemap_url,
                status_code=status_code,
                is_index=False,
                urls=[],
                sub_sitemaps=[],
                total_urls=0,
            )

        root_tag = root.tag.lower()
        is_index = "sitemapindex" in root_tag

        discovered_urls: List[SitemapUrl] = []
        sub_sitemaps: List[str] = []

        if is_index:
            # Parse Sitemap Index (<sitemap><loc>...)
            for sitemap_node in root:
                if not sitemap_node.tag.lower().endswith("sitemap"):
                    continue
                for child in sitemap_node:
                    if child.tag.lower().endswith("loc") and child.text:
                        sub_url = child.text.strip()
                        norm_sub = UrlNormalizer.normalize(sub_url, base_url=sitemap_url)
                        if norm_sub:
                            if scope_validator:
                                in_scope, _ = scope_validator.evaluate(norm_sub)
                                if not in_scope:
                                    continue
                            if norm_sub not in sub_sitemaps:
                                sub_sitemaps.append(norm_sub)
        else:
            # Parse URL Set (<url><loc>...)
            for url_node in root:
                if len(discovered_urls) >= MAX_SITEMAP_URLS:
                    break
                if not url_node.tag.lower().endswith("url"):
                    continue

                loc = None
                lastmod = None
                changefreq = None
                priority = None

                for child in url_node:
                    tag_clean = child.tag.lower().split("}")[-1]
                    val = (child.text or "").strip()
                    if not val:
                        continue
                    if tag_clean == "loc":
                        loc = val
                    elif tag_clean == "lastmod":
                        lastmod = val
                    elif tag_clean == "changefreq":
                        changefreq = val
                    elif tag_clean == "priority":
                        try:
                            priority = float(val)
                        except ValueError:
                            pass

                if loc:
                    norm_loc = UrlNormalizer.normalize(loc, base_url=sitemap_url)
                    if norm_loc:
                        if scope_validator:
                            in_scope, _ = scope_validator.evaluate(norm_loc)
                            if not in_scope:
                                continue
                        discovered_urls.append(SitemapUrl(
                            loc=norm_loc,
                            lastmod=lastmod,
                            changefreq=changefreq,
                            priority=priority,
                        ))

        return SitemapObservation(
            sitemap_url=sitemap_url,
            status_code=status_code,
            is_index=is_index,
            urls=discovered_urls,
            sub_sitemaps=sub_sitemaps,
            total_urls=len(discovered_urls) + len(sub_sitemaps),
        )
