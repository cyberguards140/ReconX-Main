"""ReconX Stage 28 — HTTP Response & Resource Classification Engine.

Integrates response metadata, status codes, content-types, headers, and baseline
similarity to classify web responses and resources into deterministic categories.
"""

from __future__ import annotations

import posixpath
import re
from typing import Dict, Optional

from reconx.core.content.models import (
    ContentResourceCategory,
    HttpResponseClassification,
    ResponseFingerprint,
)


class ContentResponseClassifier:
    """Classifies HTTP responses and categorizes discovered web resources."""

    IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico", ".bmp", ".tiff", ".avif"}
    FONT_EXTS = {".woff", ".woff2", ".ttf", ".otf", ".eot"}
    MEDIA_EXTS = {".mp4", ".mp3", ".webm", ".avi", ".mov", ".flac", ".ogg", ".wav"}
    DOCUMENT_EXTS = {".txt", ".rtf", ".odt", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".csv", ".pdf"}
    CONFIG_EXTS = {".env", ".yml", ".yaml", ".ini", ".conf", ".config", ".properties", ".toml"}
    ARCHIVE_EXTS = {".zip", ".tar", ".gz", ".tgz", ".7z", ".rar", ".bak", ".old", ".backup"}

    LOGIN_PATTERNS = re.compile(r"/(login|signin|sign-in|auth|authenticate|sso|saml)/?", re.IGNORECASE)
    ADMIN_PATTERNS = re.compile(r"/(admin|administrator|cpanel|dashboard|portal|manage|management)/?", re.IGNORECASE)
    API_PATTERNS = re.compile(r"/(api|v[0-9]+|rest|graphql|oauth|service|webhook)/", re.IGNORECASE)

    @classmethod
    def classify_response(
        cls,
        status_code: int,
        path: str,
        content_length: int,
        content_type: str,
        is_soft_404: bool = False,
        is_wildcard: bool = False,
        body_text: str = "",
    ) -> HttpResponseClassification:
        """Classify HTTP response based on status, semantics, and baseline flags."""
        if is_soft_404:
            return HttpResponseClassification.SOFT_404
        if is_wildcard:
            return HttpResponseClassification.WILDCARD_RESPONSE

        if status_code == 200:
            if content_length == 0 and not body_text:
                return HttpResponseClassification.EMPTY_RESPONSE
            if path.endswith("/") or "Index of /" in body_text[:1024]:
                return HttpResponseClassification.ACCESSIBLE_DIRECTORY
            ext = posixpath.splitext(path.lower())[1]
            if ext and ext not in (".html", ".htm", ".php", ".asp", ".aspx", ".jsp"):
                return HttpResponseClassification.ACCESSIBLE_FILE
            return HttpResponseClassification.ACCESSIBLE_PAGE

        if status_code in (301, 302, 303, 307, 308):
            return HttpResponseClassification.REDIRECT
        if status_code in (401, 407):
            return HttpResponseClassification.AUTH_REQUIRED
        if status_code == 403:
            return HttpResponseClassification.FORBIDDEN
        if status_code in (404, 410):
            return HttpResponseClassification.NOT_FOUND
        if status_code == 429:
            return HttpResponseClassification.RATE_LIMITED
        if status_code >= 500:
            return HttpResponseClassification.SERVER_ERROR

        return HttpResponseClassification.UNKNOWN

    @classmethod
    def categorize_resource(
        cls,
        path: str,
        mime_type: Optional[str] = None,
        http_status: Optional[int] = None,
    ) -> ContentResourceCategory:
        """Deterministically determine the resource category of a discovered path."""
        path_lower = path.lower()
        mime_lower = (mime_type or "").lower()
        ext = posixpath.splitext(path_lower)[1]

        # 1. Source Maps
        if path_lower.endswith(".map") or "sourcemap" in mime_lower:
            return ContentResourceCategory.SOURCE_MAP

        # 2. JavaScript
        if path_lower.endswith((".js", ".mjs", ".jsx", ".ts", ".tsx")) or "javascript" in mime_lower:
            return ContentResourceCategory.JAVASCRIPT

        # 3. CSS
        if path_lower.endswith((".css", ".scss", ".sass", ".less")) or "text/css" in mime_lower:
            return ContentResourceCategory.CSS

        # 4. Images
        if ext in cls.IMAGE_EXTS or "image/" in mime_lower:
            return ContentResourceCategory.IMAGE

        # 5. Fonts
        if ext in cls.FONT_EXTS or "font/" in mime_lower:
            return ContentResourceCategory.FONT

        # 6. Media
        if ext in cls.MEDIA_EXTS or "video/" in mime_lower or "audio/" in mime_lower:
            return ContentResourceCategory.MEDIA

        # 7. Archives / Backups
        if ext in cls.ARCHIVE_EXTS:
            return ContentResourceCategory.ARCHIVE

        # 8. Configuration
        if any(path_lower.endswith(cfg) for cfg in cls.CONFIG_EXTS) or path_lower.endswith((".git/config", "web.config")):
            return ContentResourceCategory.CONFIGURATION

        # 9. JSON & XML
        if path_lower.endswith((".json", ".xml")):
            return ContentResourceCategory.JSON if path_lower.endswith(".json") else ContentResourceCategory.XML

        # 10. Login / Authentication
        if cls.LOGIN_PATTERNS.search(path_lower):
            return ContentResourceCategory.LOGIN_AUTH

        # 11. Admin Portals
        if cls.ADMIN_PATTERNS.search(path_lower):
            return ContentResourceCategory.ADMIN_PORTAL

        # 12. API Endpoints
        if cls.API_PATTERNS.search(path_lower):
            return ContentResourceCategory.API_ENDPOINT

        # 13. Documents
        if ext in cls.DOCUMENT_EXTS or "application/pdf" in mime_lower:
            return ContentResourceCategory.DOCUMENT

        # 14. HTML Pages
        if path_lower.endswith((".html", ".htm", ".xhtml", ".php", ".asp", ".aspx", ".jsp")) or "text/html" in mime_lower:
            return ContentResourceCategory.HTML

        if "application/json" in mime_lower:
            return ContentResourceCategory.JSON
        if "application/xml" in mime_lower:
            return ContentResourceCategory.XML

        # Default static resource or HTML
        if ext:
            return ContentResourceCategory.STATIC_RESOURCE

        return ContentResourceCategory.HTML if path.endswith("/") else ContentResourceCategory.UNKNOWN
