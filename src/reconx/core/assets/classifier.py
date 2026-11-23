"""ReconX Stage 31 — Web Asset Classification & MIME Signature Intelligence.

Provides multi-signal asset classification across extensions, declared MIME headers,
and byte magic signatures with conflict detection and calibrated confidence scoring.
"""

from __future__ import annotations

import re
from typing import List, Optional, Tuple
from urllib.parse import urlsplit

from reconx.core.assets.models import (
    AssetCategory,
    AssetClassification,
    AssetSubtype,
)
from reconx.core.assets.normalizer import AssetIdentityNormalizer


class MimeSignatureInspector:
    """Inspects file byte signatures (magic bytes) for format identification."""

    @classmethod
    def identify_magic_bytes(cls, sample: bytes) -> Optional[Tuple[AssetCategory, AssetSubtype, str]]:
        """Identify format from initial byte sample (returns Category, Subtype, detected format)."""
        if not sample or len(sample) < 4:
            return None

        # PNG
        if sample.startswith(b"\x89PNG\r\n\x1a\n"):
            return (AssetCategory.IMAGE, AssetSubtype.PNG, "image/png")

        # JPEG
        if sample.startswith(b"\xff\xd8\xff"):
            return (AssetCategory.IMAGE, AssetSubtype.JPEG, "image/jpeg")

        # GIF
        if sample.startswith(b"GIF87a") or sample.startswith(b"GIF89a"):
            return (AssetCategory.IMAGE, AssetSubtype.GIF, "image/gif")

        # WebP: RIFF....WEBP
        if sample.startswith(b"RIFF") and len(sample) >= 12 and sample[8:12] == b"WEBP":
            return (AssetCategory.IMAGE, AssetSubtype.WEBP, "image/webp")

        # AVIF: ftypavif in first 16 bytes
        if len(sample) >= 16 and b"ftypavif" in sample[:16]:
            return (AssetCategory.IMAGE, AssetSubtype.AVIF, "image/avif")

        # ICO: \x00\x00\x01\x00
        if sample.startswith(b"\x00\x00\x01\x00"):
            return (AssetCategory.ICON, AssetSubtype.ICO, "image/x-icon")

        # PDF: %PDF-
        if sample.startswith(b"%PDF-"):
            return (AssetCategory.DOCUMENT, AssetSubtype.PDF, "application/pdf")

        # WOFF: wOFF
        if sample.startswith(b"wOFF"):
            return (AssetCategory.FONT, AssetSubtype.WOFF, "font/woff")

        # WOFF2: wOF2
        if sample.startswith(b"wOF2"):
            return (AssetCategory.FONT, AssetSubtype.WOFF2, "font/woff2")

        # TTF: \x00\x01\x00\x00
        if sample.startswith(b"\x00\x01\x00\x00"):
            return (AssetCategory.FONT, AssetSubtype.TTF, "font/ttf")

        # OTF: OTTO
        if sample.startswith(b"OTTO"):
            return (AssetCategory.FONT, AssetSubtype.OTF, "font/otf")

        # WebAssembly: \x00asm
        if sample.startswith(b"\x00asm"):
            return (AssetCategory.WASM, AssetSubtype.WASM, "application/wasm")

        # ZIP / Office OpenXML
        if sample.startswith(b"PK\x03\x04"):
            return (AssetCategory.DOCUMENT, AssetSubtype.ARCHIVE, "application/zip")

        # SVG: XML or SVG tag in text header
        sample_head = sample[:256].strip()
        if sample_head.startswith(b"<?xml") or sample_head.startswith(b"<svg") or b"<svg" in sample_head:
            return (AssetCategory.IMAGE, AssetSubtype.SVG, "image/svg+xml")

        return None


class AssetClassifier:
    """Classifies web assets into categories, subtypes, and MIME types."""

    EXTENSION_MAP = {
        # JavaScript
        ".js": (AssetCategory.JAVASCRIPT, AssetSubtype.JAVASCRIPT, "application/javascript"),
        ".mjs": (AssetCategory.JAVASCRIPT, AssetSubtype.ES_MODULE, "application/javascript"),
        ".cjs": (AssetCategory.JAVASCRIPT, AssetSubtype.JAVASCRIPT, "application/javascript"),
        ".min.js": (AssetCategory.JAVASCRIPT, AssetSubtype.MINIFIED_JS, "application/javascript"),
        ".bundle.js": (AssetCategory.JAVASCRIPT, AssetSubtype.BUNDLED_JS, "application/javascript"),
        ".chunk.js": (AssetCategory.JAVASCRIPT, AssetSubtype.APP_CHUNK, "application/javascript"),
        ".worker.js": (AssetCategory.JAVASCRIPT, AssetSubtype.WORKER_SCRIPT, "application/javascript"),

        # CSS
        ".css": (AssetCategory.CSS, AssetSubtype.STYLESHEET, "text/css"),
        ".min.css": (AssetCategory.CSS, AssetSubtype.MINIFIED_CSS, "text/css"),
        ".theme.css": (AssetCategory.CSS, AssetSubtype.THEME_CSS, "text/css"),

        # Images
        ".png": (AssetCategory.IMAGE, AssetSubtype.PNG, "image/png"),
        ".jpg": (AssetCategory.IMAGE, AssetSubtype.JPEG, "image/jpeg"),
        ".jpeg": (AssetCategory.IMAGE, AssetSubtype.JPEG, "image/jpeg"),
        ".gif": (AssetCategory.IMAGE, AssetSubtype.GIF, "image/gif"),
        ".webp": (AssetCategory.IMAGE, AssetSubtype.WEBP, "image/webp"),
        ".avif": (AssetCategory.IMAGE, AssetSubtype.AVIF, "image/avif"),
        ".svg": (AssetCategory.IMAGE, AssetSubtype.SVG, "image/svg+xml"),
        ".ico": (AssetCategory.ICON, AssetSubtype.ICO, "image/x-icon"),
        ".bmp": (AssetCategory.IMAGE, AssetSubtype.BMP, "image/bmp"),

        # Fonts
        ".woff": (AssetCategory.FONT, AssetSubtype.WOFF, "font/woff"),
        ".woff2": (AssetCategory.FONT, AssetSubtype.WOFF2, "font/woff2"),
        ".ttf": (AssetCategory.FONT, AssetSubtype.TTF, "font/ttf"),
        ".otf": (AssetCategory.FONT, AssetSubtype.OTF, "font/otf"),
        ".eot": (AssetCategory.FONT, AssetSubtype.EOT, "application/vnd.ms-fontobject"),

        # Documents & Data
        ".pdf": (AssetCategory.DOCUMENT, AssetSubtype.PDF, "application/pdf"),
        ".txt": (AssetCategory.DOCUMENT, AssetSubtype.TXT, "text/plain"),
        ".xml": (AssetCategory.DATA_JSON_XML, AssetSubtype.XML, "application/xml"),
        ".json": (AssetCategory.DATA_JSON_XML, AssetSubtype.JSON, "application/json"),
        ".csv": (AssetCategory.DOCUMENT, AssetSubtype.CSV, "text/csv"),
        ".doc": (AssetCategory.DOCUMENT, AssetSubtype.OFFICE_DOC, "application/msword"),
        ".docx": (AssetCategory.DOCUMENT, AssetSubtype.OFFICE_DOC, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        ".xls": (AssetCategory.DOCUMENT, AssetSubtype.OFFICE_DOC, "application/vnd.ms-excel"),
        ".xlsx": (AssetCategory.DOCUMENT, AssetSubtype.OFFICE_DOC, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        ".zip": (AssetCategory.DOCUMENT, AssetSubtype.ARCHIVE, "application/zip"),
        ".tar.gz": (AssetCategory.DOCUMENT, AssetSubtype.ARCHIVE, "application/gzip"),

        # Media
        ".mp3": (AssetCategory.MEDIA, AssetSubtype.AUDIO, "audio/mpeg"),
        ".wav": (AssetCategory.MEDIA, AssetSubtype.AUDIO, "audio/wav"),
        ".ogg": (AssetCategory.MEDIA, AssetSubtype.AUDIO, "audio/ogg"),
        ".mp4": (AssetCategory.MEDIA, AssetSubtype.VIDEO, "video/mp4"),
        ".webm": (AssetCategory.MEDIA, AssetSubtype.VIDEO, "video/webm"),
        ".m3u8": (AssetCategory.MEDIA, AssetSubtype.STREAMING_MANIFEST, "application/vnd.apple.mpegurl"),
        ".mpd": (AssetCategory.MEDIA, AssetSubtype.STREAMING_MANIFEST, "application/dash+xml"),

        # Other Web Standards
        ".webmanifest": (AssetCategory.MANIFEST, AssetSubtype.WEB_MANIFEST, "application/manifest+json"),
        ".map": (AssetCategory.SOURCE_MAP, AssetSubtype.SOURCE_MAP, "application/json"),
        ".wasm": (AssetCategory.WASM, AssetSubtype.WASM, "application/wasm"),
    }

    MIME_MAP = {
        "application/javascript": (AssetCategory.JAVASCRIPT, AssetSubtype.JAVASCRIPT),
        "text/javascript": (AssetCategory.JAVASCRIPT, AssetSubtype.JAVASCRIPT),
        "application/x-javascript": (AssetCategory.JAVASCRIPT, AssetSubtype.JAVASCRIPT),
        "text/css": (AssetCategory.CSS, AssetSubtype.STYLESHEET),
        "image/png": (AssetCategory.IMAGE, AssetSubtype.PNG),
        "image/jpeg": (AssetCategory.IMAGE, AssetSubtype.JPEG),
        "image/gif": (AssetCategory.IMAGE, AssetSubtype.GIF),
        "image/webp": (AssetCategory.IMAGE, AssetSubtype.WEBP),
        "image/avif": (AssetCategory.IMAGE, AssetSubtype.AVIF),
        "image/svg+xml": (AssetCategory.IMAGE, AssetSubtype.SVG),
        "image/x-icon": (AssetCategory.ICON, AssetSubtype.ICO),
        "image/vnd.microsoft.icon": (AssetCategory.ICON, AssetSubtype.ICO),
        "font/woff": (AssetCategory.FONT, AssetSubtype.WOFF),
        "font/woff2": (AssetCategory.FONT, AssetSubtype.WOFF2),
        "font/ttf": (AssetCategory.FONT, AssetSubtype.TTF),
        "font/otf": (AssetCategory.FONT, AssetSubtype.OTF),
        "application/vnd.ms-fontobject": (AssetCategory.FONT, AssetSubtype.EOT),
        "application/pdf": (AssetCategory.DOCUMENT, AssetSubtype.PDF),
        "application/json": (AssetCategory.DATA_JSON_XML, AssetSubtype.JSON),
        "application/xml": (AssetCategory.DATA_JSON_XML, AssetSubtype.XML),
        "text/xml": (AssetCategory.DATA_JSON_XML, AssetSubtype.XML),
        "application/manifest+json": (AssetCategory.MANIFEST, AssetSubtype.WEB_MANIFEST),
        "application/wasm": (AssetCategory.WASM, AssetSubtype.WASM),
    }

    @classmethod
    def classify(
        cls,
        url: str,
        declared_content_type: Optional[str] = None,
        sample_bytes: Optional[bytes] = None,
    ) -> AssetClassification:
        """Classify asset based on extension, declared Content-Type, and optional magic bytes."""
        ext = AssetIdentityNormalizer.extract_extension(url)
        clean_mime = ""
        if declared_content_type:
            clean_mime = declared_content_type.split(";")[0].strip().lower()

        evidence: List[str] = []
        conflicts: List[str] = []

        # 1. Inspect magic bytes if provided
        magic_match = MimeSignatureInspector.identify_magic_bytes(sample_bytes) if sample_bytes else None
        if magic_match:
            evidence.append(f"Magic bytes signature matched format '{magic_match[2]}'")

        # 2. Check Extension mapping
        ext_match = cls.EXTENSION_MAP.get(ext)
        if ext_match:
            evidence.append(f"Extension '{ext}' maps to category '{ext_match[0].value}'")

        # 3. Check Declared MIME mapping
        mime_match = cls.MIME_MAP.get(clean_mime)
        if mime_match:
            evidence.append(f"Declared Content-Type '{clean_mime}' maps to category '{mime_match[0].value}'")

        # 4. Synthesize classification with conflict checking
        if magic_match:
            cat, sub, mime = magic_match
            confidence = 1.0
            if ext_match and ext_match[0] != cat:
                conflicts.append(f"File extension '{ext}' suggests '{ext_match[0].value}' but byte signature confirms '{cat.value}'")
                confidence = 0.88
            if clean_mime and clean_mime != mime:
                conflicts.append(f"Server header '{clean_mime}' contradicts verified byte signature '{mime}'")
                confidence = 0.88
            return AssetClassification(
                category=cat,
                subtype=sub,
                mime_type=mime,
                detected_format=mime,
                confidence=confidence,
                evidence=evidence,
                format_conflicts=conflicts,
            )

        if ext_match and mime_match:
            if ext_match[0] == mime_match[0]:
                evidence.append("Extension and server Content-Type agree")
                return AssetClassification(
                    category=ext_match[0],
                    subtype=ext_match[1],
                    mime_type=clean_mime or ext_match[2],
                    detected_format=ext_match[2],
                    confidence=0.92,
                    evidence=evidence,
                    format_conflicts=conflicts,
                )
            else:
                conflicts.append(f"Extension '{ext}' ({ext_match[0].value}) conflicts with server header '{clean_mime}' ({mime_match[0].value})")
                # Extension generally more reliable for static files
                return AssetClassification(
                    category=ext_match[0],
                    subtype=ext_match[1],
                    mime_type=ext_match[2],
                    detected_format=ext_match[2],
                    confidence=0.75,
                    evidence=evidence,
                    format_conflicts=conflicts,
                )

        if ext_match:
            return AssetClassification(
                category=ext_match[0],
                subtype=ext_match[1],
                mime_type=clean_mime or ext_match[2],
                detected_format=ext_match[2],
                confidence=0.82,
                evidence=evidence,
                format_conflicts=conflicts,
            )

        if mime_match:
            return AssetClassification(
                category=mime_match[0],
                subtype=mime_match[1],
                mime_type=clean_mime,
                detected_format=clean_mime,
                confidence=0.78,
                evidence=evidence,
                format_conflicts=conflicts,
            )

        # Fallback for unknown resources
        evidence.append(f"Resource has unmapped extension '{ext}' and MIME '{clean_mime}'")
        return AssetClassification(
            category=AssetCategory.OTHER,
            subtype=AssetSubtype.UNKNOWN_RESOURCE,
            mime_type=clean_mime or "application/octet-stream",
            detected_format="unknown",
            confidence=0.50,
            evidence=evidence,
            format_conflicts=conflicts,
        )
