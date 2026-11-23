"""ReconX Stage 25 — HTML Parser & Link Extraction Engine.

Safely parses HTML documents using BeautifulSoup without script execution, extracting
links, script references, media, frames, canonical URLs, and metadata relationships.
"""

from __future__ import annotations

import logging
import re
from typing import List, Optional, Tuple
from bs4 import BeautifulSoup

from reconx.core.crawler.models import LinkObservation, LinkType, ScopeDecision
from reconx.core.crawler.normalizer import UrlNormalizer
from reconx.core.crawler.scope import ScopeValidator

logger = logging.getLogger("reconx.core.crawler.extractor")

IGNORED_SCHEMES = ("mailto:", "tel:", "javascript:", "data:", "sms:", "whatsapp:", "callto:")


class HtmlLinkExtractor:
    """Safe HTML reference extraction and normalization engine."""

    def __init__(self, scope_validator: Optional[ScopeValidator] = None):
        self.scope_validator = scope_validator

    def _parse_html(self, html_content: str) -> Optional[BeautifulSoup]:
        """Safely parse HTML with lxml or standard html.parser."""
        if not html_content or not html_content.strip():
            return None
        try:
            return BeautifulSoup(html_content, "lxml")
        except Exception:
            try:
                return BeautifulSoup(html_content, "html.parser")
            except Exception as e:
                logger.debug(f"Failed to parse HTML document: {e}")
                return None

    def _clean_url(self, raw: str) -> Optional[str]:
        """Sanitize raw extracted URL attribute."""
        if not raw:
            return None
        cleaned = raw.strip()
        if not cleaned or cleaned.startswith("#"):
            return None
        for sch in IGNORED_SCHEMES:
            if cleaned.lower().startswith(sch):
                return None
        return cleaned

    def _parse_srcset(self, srcset: str) -> List[str]:
        """Parse comma-separated image URLs from srcset attributes."""
        urls = []
        if not srcset:
            return urls
        entries = srcset.split(",")
        for entry in entries:
            parts = entry.strip().split()
            if parts:
                c = self._clean_url(parts[0])
                if c:
                    urls.append(c)
        return urls

    def extract_links(
        self,
        html_content: str,
        current_url: str,
    ) -> Tuple[List[LinkObservation], Optional[str]]:
        """Extract all outgoing links, assets, and canonical references from HTML.
        
        Args:
            html_content: Raw response HTML string.
            current_url: Effective URL of the page containing the HTML.
            
        Returns:
            Tuple of (list of LinkObservation items, optional base_href).
        """
        soup = self._parse_html(html_content)
        if not soup:
            return [], None

        base_url = current_url
        base_tag = soup.find("base", href=True)
        if base_tag and base_tag.get("href"):
            b_clean = self._clean_url(base_tag["href"])
            if b_clean:
                base_url = UrlNormalizer.resolve_url(b_clean, current_url)

        observations: List[LinkObservation] = []
        seen_targets: set[str] = set()

        def add_obs(raw_dest: str, link_type: LinkType, element: str, attribute: str, text: Optional[str] = None):
            cleaned = self._clean_url(raw_dest)
            if not cleaned:
                return

            normalized = UrlNormalizer.normalize(cleaned, base_url=base_url)
            if not normalized or normalized in seen_targets:
                return
            seen_targets.add(normalized)

            is_internal = True
            decision = ScopeDecision.IN_SCOPE
            if self.scope_validator:
                in_scope, decision = self.scope_validator.evaluate(normalized)
                is_internal = in_scope

            observations.append(LinkObservation(
                source_url=current_url,
                target_url=cleaned,
                normalized_target_url=normalized,
                link_type=link_type,
                element=element,
                attribute=attribute,
                anchor_text=text[:100] if text else None,
                is_internal=is_internal,
                scope_decision=decision,
            ))

        # 1. Anchor & Area links (<a href>, <area href>)
        for tag in soup.find_all(["a", "area"], href=True):
            add_obs(tag["href"], LinkType.ANCHOR if tag.name == "a" else LinkType.AREA, tag.name, "href", tag.get_text(strip=True))

        # 2. Link tags (<link href>)
        for tag in soup.find_all("link", href=True):
            rel = tag.get("rel", [])
            rel_str = " ".join(rel) if isinstance(rel, list) else str(rel)
            rel_lower = rel_str.lower()
            if "canonical" in rel_lower:
                l_type = LinkType.CANONICAL
            elif "alternate" in rel_lower:
                l_type = LinkType.ALTERNATE
            elif "preload" in rel_lower:
                l_type = LinkType.PRELOAD
            elif "prefetch" in rel_lower:
                l_type = LinkType.PREFETCH
            else:
                l_type = LinkType.LINK_TAG
            add_obs(tag["href"], l_type, "link", "href")

        # 3. Scripts (<script src>)
        for tag in soup.find_all("script", src=True):
            add_obs(tag["src"], LinkType.SCRIPT_SRC, "script", "src")

        # 4. Images (<img src>, <img srcset>)
        for tag in soup.find_all("img"):
            if tag.get("src"):
                add_obs(tag["src"], LinkType.IMG_SRC, "img", "src", tag.get("alt"))
            if tag.get("srcset"):
                for src_url in self._parse_srcset(tag["srcset"]):
                    add_obs(src_url, LinkType.IMG_SRC, "img", "srcset")

        # 5. Media Sources (<source src>, <source srcset>)
        for tag in soup.find_all("source"):
            if tag.get("src"):
                add_obs(tag["src"], LinkType.SOURCE_SRC, "source", "src")
            if tag.get("srcset"):
                for src_url in self._parse_srcset(tag["srcset"]):
                    add_obs(src_url, LinkType.SOURCE_SRC, "source", "srcset")

        # 6. Frames (<iframe src>, <frame src>)
        for tag in soup.find_all(["iframe", "frame"], src=True):
            l_type = LinkType.IFRAME_SRC if tag.name == "iframe" else LinkType.FRAME_SRC
            add_obs(tag["src"], l_type, tag.name, "src")

        # 7. Audio & Video (<video src>, <audio src>, <track src>)
        for tag in soup.find_all("video", src=True):
            add_obs(tag["src"], LinkType.VIDEO_SRC, "video", "src")
        for tag in soup.find_all("audio", src=True):
            add_obs(tag["src"], LinkType.AUDIO_SRC, "audio", "src")
        for tag in soup.find_all("track", src=True):
            add_obs(tag["src"], LinkType.TRACK_SRC, "track", "src")

        # 8. Objects & Embeds (<object data>, <embed src>)
        for tag in soup.find_all("object", data=True):
            add_obs(tag["data"], LinkType.OBJECT_DATA, "object", "data")
        for tag in soup.find_all("embed", src=True):
            add_obs(tag["src"], LinkType.EMBED_SRC, "embed", "src")

        # 9. Form actions (<form action>)
        for tag in soup.find_all("form", action=True):
            add_obs(tag["action"], LinkType.FORM_ACTION, "form", "action")

        return observations, (base_url if base_url != current_url else None)
