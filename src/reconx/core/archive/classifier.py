"""ReconX Stage 27 — Historical Resource Classifier.

Classifies historical archive URLs into structured reconnaissance categories based on
URL extensions, path segments, MIME types, and response headers without performing
vulnerability inferences or intrusive inspection.
"""

from __future__ import annotations

import posixpath
import re
from typing import Optional
from urllib.parse import urlsplit

from reconx.core.archive.models import HistoricalResourceCategory


class HistoricalResourceClassifier:
    """Classifies archived URLs into 17 standard reconnaissance categories."""

    # File extension mappings
    IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico", ".bmp", ".tiff", ".avif"}
    FONT_EXTS = {".woff", ".woff2", ".ttf", ".otf", ".eot"}
    MEDIA_EXTS = {".mp4", ".mp3", ".webm", ".avi", ".mov", ".mkv", ".flac", ".ogg", ".wav"}
    DOCUMENT_EXTS = {".txt", ".rtf", ".odt", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".csv"}
    CONFIG_EXTS = {".env", ".yml", ".yaml", ".ini", ".conf", ".config", ".properties", ".toml"}
    STATIC_EXTS = {".map", ".swf", ".wasm"}

    # Path regex patterns
    LOGIN_PATTERNS = re.compile(r"/(login|signin|sign-in|auth|authenticate|sso|saml)/?", re.IGNORECASE)
    ADMIN_PATTERNS = re.compile(r"/(admin|administrator|cpanel|dashboard|portal|manage|management)/?", re.IGNORECASE)
    DOCS_PATTERNS = re.compile(r"/(docs|documentation|swagger|openapi|redoc|apidocs)/?", re.IGNORECASE)
    API_PATTERNS = re.compile(r"/(api|v[0-9]+|rest|graphql|oauth|service|webhook)/", re.IGNORECASE)

    @classmethod
    def classify(
        cls,
        url: str,
        path: str,
        mime_type: Optional[str] = None,
        http_status: Optional[int] = None,
    ) -> HistoricalResourceCategory:
        """Deterministically determine the category of an archived resource."""
        path_lower = path.lower()
        mime_lower = (mime_type or "").lower()

        # 1. Source Maps
        if path_lower.endswith(".map") or "sourcemap" in mime_lower:
            return HistoricalResourceCategory.SOURCE_MAP

        # 2. JavaScript
        if path_lower.endswith((".js", ".mjs", ".jsx", ".ts", ".tsx")) or "javascript" in mime_lower:
            return HistoricalResourceCategory.JAVASCRIPT

        # 3. CSS
        if path_lower.endswith((".css", ".scss", ".sass", ".less")) or "text/css" in mime_lower:
            return HistoricalResourceCategory.CSS

        # 4. Images
        ext = posixpath.splitext(path_lower)[1]
        if ext in cls.IMAGE_EXTS or "image/" in mime_lower:
            return HistoricalResourceCategory.IMAGE

        # 5. Fonts
        if ext in cls.FONT_EXTS or "font/" in mime_lower or "application/x-font" in mime_lower:
            return HistoricalResourceCategory.FONT

        # 6. Media
        if ext in cls.MEDIA_EXTS or "video/" in mime_lower or "audio/" in mime_lower:
            return HistoricalResourceCategory.MEDIA

        # 7. PDF
        if path_lower.endswith(".pdf") or "application/pdf" in mime_lower:
            return HistoricalResourceCategory.PDF

        # 8. Documents
        if ext in cls.DOCUMENT_EXTS:
            return HistoricalResourceCategory.DOCUMENT

        # 9. Configuration Files
        if any(path_lower.endswith(cfg_ext) for cfg_ext in cls.CONFIG_EXTS) or path_lower.endswith((".git/config", "web.config")):
            return HistoricalResourceCategory.CONFIGURATION

        # 10. Explicit JSON / XML by file extension
        if path_lower.endswith((".json", ".xml")):
            return HistoricalResourceCategory.JSON_XML

        # 11. Login / Authentication
        if cls.LOGIN_PATTERNS.search(path_lower):
            return HistoricalResourceCategory.LOGIN_AUTH

        # 12. Admin Portals
        if cls.ADMIN_PATTERNS.search(path_lower):
            return HistoricalResourceCategory.ADMIN_PORTAL

        # 13. API Endpoints
        if cls.API_PATTERNS.search(path_lower):
            return HistoricalResourceCategory.API_ENDPOINT

        # 14. Documentation / Spec
        if cls.DOCS_PATTERNS.search(path_lower):
            return HistoricalResourceCategory.DOCUMENTATION

        # 15. JSON / XML by MIME type if not categorized above
        if "application/json" in mime_lower or "application/xml" in mime_lower:
            return HistoricalResourceCategory.JSON_XML

        # 16. HTML Pages
        if path_lower.endswith((".html", ".htm", ".xhtml", ".php", ".asp", ".aspx", ".jsp")) or "text/html" in mime_lower:
            return HistoricalResourceCategory.HTML_PAGE

        # Path ending in slash or without extension is typically an HTML page
        if not ext and (path_lower.endswith("/") or len(path_lower) > 1):
            return HistoricalResourceCategory.HTML_PAGE

        return HistoricalResourceCategory.UNKNOWN
