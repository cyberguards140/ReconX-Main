"""ReconX Stage 25 — Resource Classification Engine.

Classifies discovered web resources into structured categories (Pages, Static assets,
Documents, and Application resources) using MIME headers, URL extensions, and byte sniffing.
"""

from __future__ import annotations

import os
from typing import Optional
from urllib.parse import urlsplit

from reconx.core.crawler.models import ResourceCategory

EXTENSION_MAP = {
    # HTML Pages
    ".html": ResourceCategory.HTML_PAGE,
    ".htm": ResourceCategory.HTML_PAGE,
    ".php": ResourceCategory.HTML_PAGE,
    ".asp": ResourceCategory.HTML_PAGE,
    ".aspx": ResourceCategory.HTML_PAGE,
    ".jsp": ResourceCategory.HTML_PAGE,
    ".do": ResourceCategory.HTML_PAGE,
    ".action": ResourceCategory.HTML_PAGE,
    # Static Assets
    ".js": ResourceCategory.STATIC_JAVASCRIPT,
    ".mjs": ResourceCategory.STATIC_JAVASCRIPT,
    ".css": ResourceCategory.STATIC_CSS,
    ".png": ResourceCategory.STATIC_IMAGE,
    ".jpg": ResourceCategory.STATIC_IMAGE,
    ".jpeg": ResourceCategory.STATIC_IMAGE,
    ".gif": ResourceCategory.STATIC_IMAGE,
    ".svg": ResourceCategory.STATIC_IMAGE,
    ".ico": ResourceCategory.STATIC_IMAGE,
    ".webp": ResourceCategory.STATIC_IMAGE,
    ".bmp": ResourceCategory.STATIC_IMAGE,
    ".woff": ResourceCategory.STATIC_FONT,
    ".woff2": ResourceCategory.STATIC_FONT,
    ".ttf": ResourceCategory.STATIC_FONT,
    ".eot": ResourceCategory.STATIC_FONT,
    ".otf": ResourceCategory.STATIC_FONT,
    ".mp4": ResourceCategory.STATIC_MEDIA,
    ".webm": ResourceCategory.STATIC_MEDIA,
    ".mp3": ResourceCategory.STATIC_MEDIA,
    ".wav": ResourceCategory.STATIC_MEDIA,
    ".ogg": ResourceCategory.STATIC_MEDIA,
    # Documents
    ".pdf": ResourceCategory.DOCUMENT_PDF,
    ".xml": ResourceCategory.DOCUMENT_XML,
    ".json": ResourceCategory.DOCUMENT_JSON,
    ".txt": ResourceCategory.DOCUMENT_TEXT,
    ".log": ResourceCategory.DOCUMENT_TEXT,
    ".zip": ResourceCategory.DOCUMENT_ARCHIVE,
    ".tar": ResourceCategory.DOCUMENT_ARCHIVE,
    ".gz": ResourceCategory.DOCUMENT_ARCHIVE,
    ".tgz": ResourceCategory.DOCUMENT_ARCHIVE,
    ".7z": ResourceCategory.DOCUMENT_ARCHIVE,
    ".rar": ResourceCategory.DOCUMENT_ARCHIVE,
    ".doc": ResourceCategory.DOCUMENT_OFFICE,
    ".docx": ResourceCategory.DOCUMENT_OFFICE,
    ".xls": ResourceCategory.DOCUMENT_OFFICE,
    ".xlsx": ResourceCategory.DOCUMENT_OFFICE,
    ".ppt": ResourceCategory.DOCUMENT_OFFICE,
    ".pptx": ResourceCategory.DOCUMENT_OFFICE,
    # Application & Development
    ".map": ResourceCategory.APPLICATION_SOURCE_MAP,
}


class ResourceClassifier:
    """Classifies discovered web URLs and resources into semantic categories."""

    @classmethod
    def classify(
        cls,
        url: str,
        content_type: Optional[str] = None,
        initial_bytes: Optional[bytes] = None,
    ) -> ResourceCategory:
        """Classify a resource by MIME header, path extension, and payload content."""
        parsed = urlsplit(url)
        path = parsed.path.lower()
        _, ext = os.path.splitext(path)

        # 1. Check for specific application manifest & service worker names
        if path.endswith("manifest.json") or path.endswith("manifest.webmanifest") or path.endswith("asset-manifest.json"):
            return ResourceCategory.APPLICATION_MANIFEST
        if path.endswith("service-worker.js") or path.endswith("sw.js"):
            return ResourceCategory.APPLICATION_SERVICE_WORKER

        # 2. Check Content-Type header if provided
        ct_clean = (content_type or "").lower().split(";")[0].strip()
        if ct_clean:
            if "text/html" in ct_clean or "application/xhtml+xml" in ct_clean:
                return ResourceCategory.HTML_PAGE
            elif "javascript" in ct_clean:
                return ResourceCategory.STATIC_JAVASCRIPT
            elif "text/css" in ct_clean:
                return ResourceCategory.STATIC_CSS
            elif ct_clean.startswith("image/"):
                return ResourceCategory.STATIC_IMAGE
            elif ct_clean.startswith("font/") or "font" in ct_clean:
                return ResourceCategory.STATIC_FONT
            elif ct_clean.startswith("video/") or ct_clean.startswith("audio/"):
                return ResourceCategory.STATIC_MEDIA
            elif "application/pdf" in ct_clean:
                return ResourceCategory.DOCUMENT_PDF
            elif "application/json" in ct_clean:
                if "/api/" in path or "/graphql" in path or "/v1/" in path or "/v2/" in path:
                    return ResourceCategory.APPLICATION_API
                return ResourceCategory.DOCUMENT_JSON
            elif "xml" in ct_clean:
                return ResourceCategory.DOCUMENT_XML
            elif "text/plain" in ct_clean:
                return ResourceCategory.DOCUMENT_TEXT

        # 3. Check file extension
        if ext in EXTENSION_MAP:
            return EXTENSION_MAP[ext]

        # 4. Check API route patterns
        if "/api/" in path or path.startswith("/api") or "/graphql" in path or "/v1/" in path or "/v2/" in path:
            return ResourceCategory.APPLICATION_API

        # 5. Check initial bytes if provided
        if initial_bytes:
            sample = initial_bytes[:512].strip().lower()
            if sample.startswith(b"<!doctype html") or sample.startswith(b"<html") or b"<head" in sample:
                return ResourceCategory.HTML_PAGE
            elif sample.startswith(b"%pdf-"):
                return ResourceCategory.DOCUMENT_PDF
            elif sample.startswith(b"<?xml") or sample.startswith(b"<rss") or sample.startswith(b"<urlset"):
                return ResourceCategory.DOCUMENT_XML
            elif sample.startswith(b"{") or sample.startswith(b"["):
                return ResourceCategory.DOCUMENT_JSON

        # 6. Default: if no extension and path looks like a web route, classify as HTML_PAGE
        if not ext or ext in (".", ""):
            return ResourceCategory.HTML_PAGE

        return ResourceCategory.UNKNOWN
