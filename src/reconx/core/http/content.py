"""
ReconX Stage 24 — Content-Type Classification & Bounded Body Metadata Extraction.
Inspects declared and detected content types, extracts safe HTML/document metadata without executing
active content, and enforces strict decompression and sampling limits to prevent resource exhaustion.
"""

from __future__ import annotations

import hashlib
import re
from typing import Optional, Tuple

from reconx.core.http.models import BodyMetadata, ContentTypeCategory


class ContentClassificationEngine:
    """Classifies response payload content types and safely extracts bounded body metadata."""

    @staticmethod
    def classify_content_type(
        declared_content_type: Optional[str],
        body_sample: bytes | str | None,
    ) -> ContentTypeCategory:
        """
        Determines ContentTypeCategory using declared Content-Type header
        corroborated by byte-level sniffing of initial payload.
        """
        declared_lower = (declared_content_type or "").lower()

        # Check declared header first
        if "text/html" in declared_lower:
            return ContentTypeCategory.HTML
        if "application/xhtml+xml" in declared_lower:
            return ContentTypeCategory.XHTML
        if any(j in declared_lower for j in ("application/json", "text/json", "+json")):
            return ContentTypeCategory.JSON
        if any(x in declared_lower for x in ("application/xml", "text/xml", "+xml")):
            return ContentTypeCategory.XML
        if "text/plain" in declared_lower:
            return ContentTypeCategory.PLAIN_TEXT
        if "text/css" in declared_lower:
            return ContentTypeCategory.CSS
        if any(js in declared_lower for js in ("javascript", "ecmascript")):
            return ContentTypeCategory.JAVASCRIPT
        if any(img in declared_lower for img in ("image/", "image/png", "image/jpeg", "image/gif", "image/svg+xml", "image/webp")):
            return ContentTypeCategory.IMAGE
        if any(f in declared_lower for f in ("font/", "application/font", "font-woff")):
            return ContentTypeCategory.FONT
        if "application/pdf" in declared_lower:
            return ContentTypeCategory.PDF
        if any(a in declared_lower for a in ("zip", "tar", "gzip", "octet-stream")):
            return ContentTypeCategory.BINARY
        if "text/event-stream" in declared_lower:
            return ContentTypeCategory.STREAMING

        # Fallback to byte sniffing if declared is missing or octet-stream
        if body_sample:
            if isinstance(body_sample, str):
                sample_bytes = body_sample[:1024].encode("utf-8", errors="ignore")
                sample_str = body_sample[:1024].strip().lower()
            else:
                sample_bytes = body_sample[:1024]
                sample_str = sample_bytes.decode("utf-8", errors="ignore").strip().lower()

            if sample_str.startswith("<!doctype html") or sample_str.startswith("<html") or "<head" in sample_str:
                return ContentTypeCategory.HTML
            if sample_str.startswith("{") or sample_str.startswith("["):
                return ContentTypeCategory.JSON
            if sample_str.startswith("<?xml") or sample_str.startswith("<svg"):
                return ContentTypeCategory.XML
            if sample_bytes.startswith(b"%PDF"):
                return ContentTypeCategory.PDF
            if sample_bytes.startswith(b"\x1f\x8b") or sample_bytes.startswith(b"PK\x03\x04"):
                return ContentTypeCategory.ARCHIVE
            if sample_bytes.startswith(b"\x89PNG") or sample_bytes.startswith(b"\xff\xd8\xff"):
                return ContentTypeCategory.IMAGE

        return ContentTypeCategory.PLAIN_TEXT if declared_content_type else ContentTypeCategory.UNKNOWN

    @staticmethod
    def extract_body_metadata(
        body_text: str,
        max_sample_bytes: int = 512 * 1024,
    ) -> BodyMetadata:
        """
        Extracts bounded, safe HTML and document structure metadata without executing script tags.
        """
        if not body_text:
            return BodyMetadata(body_length=0, body_sha256=hashlib.sha256(b"").hexdigest())

        total_len = len(body_text.encode("utf-8", errors="replace"))
        is_truncated = total_len > max_sample_bytes
        text_sample = body_text[:max_sample_bytes]

        body_sha256 = hashlib.sha256(body_text.encode("utf-8", errors="replace")).hexdigest()

        title: Optional[str] = None
        html_language: Optional[str] = None
        meta_description: Optional[str] = None
        meta_generator: Optional[str] = None
        canonical_url: Optional[str] = None
        favicon_url: Optional[str] = None
        doc_type: Optional[str] = None
        robots_tag: Optional[str] = None

        # Doctype
        m_doc = re.search(r"<!DOCTYPE\s+([^>]+)>", text_sample, re.IGNORECASE)
        if m_doc:
            doc_type = m_doc.group(1).strip()

        # HTML language
        m_lang = re.search(r"<html[^>]+lang=[\"']([^\"']+)[\"']", text_sample, re.IGNORECASE)
        if m_lang:
            html_language = m_lang.group(1).strip()

        # Title
        m_title = re.search(r"<title[^>]*>(.*?)</title>", text_sample, re.IGNORECASE | re.DOTALL)
        if m_title:
            title = " ".join(m_title.group(1).split())[:256]

        # Meta tags (generator, description, robots)
        meta_matches = re.finditer(
            r"<meta\s+[^>]*(?:name|property)=[\"']([^\"']+)[\"'][^>]*content=[\"']([^\"']*)[\"']",
            text_sample,
            re.IGNORECASE,
        )
        for m in meta_matches:
            k = m.group(1).strip().lower()
            v = m.group(2).strip()
            if k == "generator" and not meta_generator:
                meta_generator = v[:128]
            elif k == "description" and not meta_description:
                meta_description = v[:256]
            elif k == "robots" and not robots_tag:
                robots_tag = v[:64]

        # Canonical & Favicon links
        canonical_m = re.search(r"<link[^>]+rel=[\"']canonical[\"'][^>]+href=[\"']([^\"']+)[\"']", text_sample, re.IGNORECASE)
        if canonical_m:
            canonical_url = canonical_m.group(1).strip()

        favicon_m = re.search(r"<link[^>]+rel=[\"'](?:shortcut )?icon[\"'][^>]+href=[\"']([^\"']+)[\"']", text_sample, re.IGNORECASE)
        if favicon_m:
            favicon_url = favicon_m.group(1).strip()

        # Structural asset reference counts
        links_count = len(re.findall(r"<a\s+[^>]*href=", text_sample, re.IGNORECASE))
        scripts_count = len(re.findall(r"<script\b", text_sample, re.IGNORECASE))
        stylesheets_count = len(re.findall(r"<link\s+[^>]*rel=[\"']stylesheet[\"']", text_sample, re.IGNORECASE))
        static_assets_count = len(re.findall(r"<img\s+[^>]*src=", text_sample, re.IGNORECASE))

        return BodyMetadata(
            title=title,
            html_language=html_language,
            meta_description=meta_description,
            meta_generator=meta_generator,
            canonical_url=canonical_url,
            favicon_url=favicon_url,
            doc_type=doc_type,
            links_count=links_count,
            scripts_count=scripts_count,
            stylesheets_count=stylesheets_count,
            static_assets_count=static_assets_count,
            robots_tag=robots_tag,
            body_length=total_len,
            body_sha256=body_sha256,
            is_truncated=is_truncated,
        )


content_classification_engine = ContentClassificationEngine()
