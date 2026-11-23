"""ReconX Stage 31 — Safe Asset Metadata Extraction.

Extracts structured technical metadata from JavaScript, CSS, image headers,
font definitions, and document headers without arbitrary code execution.
"""

from __future__ import annotations

import hashlib
import re
import struct
from typing import Any, Dict, List, Optional


class AssetMetadataExtractor:
    """Extracts non-sensitive technical metadata from asset text or byte buffers."""

    @classmethod
    def compute_sha256(cls, content: bytes) -> str:
        """Compute SHA-256 digest of binary content."""
        return hashlib.sha256(content).hexdigest()

    @classmethod
    def extract_js_metadata(cls, text: str) -> Dict[str, Any]:
        """Extract module, bundler, chunk, and worker metadata from JavaScript text."""
        meta: Dict[str, Any] = {
            "is_minified": len(text) > 500 and (text.count("\n") / max(len(text), 1)) < 0.005,
            "has_es_modules": bool(re.search(r"\b(import\s+.*?from\s+['\"]|export\s+(default|const|let|var|function|class)\b)", text)),
            "bundler": None,
            "source_map_url": None,
            "has_web_worker": bool(re.search(r"new\s+Worker\(", text)),
            "has_service_worker": bool(re.search(r"navigator\.serviceWorker\.register\(", text)),
            "dynamic_imports_count": len(re.findall(r"import\s*\(\s*['\"][^'\"]+['\"]\s*\)", text)),
        }

        # Bundler signature checks
        if "webpackChunk" in text or "__webpack_require__" in text:
            meta["bundler"] = "Webpack"
        elif "__vite__" in text or "vite/preload" in text:
            meta["bundler"] = "Vite"
        elif "rollupId" in text or "_rollup" in text:
            meta["bundler"] = "Rollup"
        elif "parcelRequire" in text:
            meta["bundler"] = "Parcel"

        # Source map extraction
        sm_match = re.search(r"//[#@]\s*sourceMappingURL=([^\s]+)", text)
        if not sm_match:
            sm_match = re.search(r"/\*[#@]\s*sourceMappingURL=([^\s]+)\s*\*/", text)
        if sm_match:
            meta["source_map_url"] = sm_match.group(1).strip()

        return meta

    @classmethod
    def extract_css_metadata(cls, text: str) -> Dict[str, Any]:
        """Extract imports, font-face rules, image references, and framework markers from CSS text."""
        meta: Dict[str, Any] = {
            "is_minified": len(text) > 500 and (text.count("\n") / max(len(text), 1)) < 0.005,
            "imports": [],
            "font_references": [],
            "image_references": [],
            "media_queries_count": len(re.findall(r"@media\b", text)),
            "css_framework": None,
        }

        # Extract @import rules
        imports = re.findall(r"@import\s+(?:url\(['\"]?([^'\")]+)['\"]?\)|['\"]([^'\"]+)['\"])", text)
        for imp in imports:
            clean_imp = imp[0] or imp[1]
            if clean_imp and clean_imp not in meta["imports"]:
                meta["imports"].append(clean_imp)

        # Extract url(...) references
        urls = re.findall(r"url\(['\"]?([^'\")]+)['\"]?\)", text)
        for u in urls:
            u_clean = u.strip()
            if u_clean.startswith("data:"):
                continue
            lower_u = u_clean.lower()
            if any(lower_u.endswith(ext) for ext in (".woff", ".woff2", ".ttf", ".otf", ".eot")):
                if u_clean not in meta["font_references"]:
                    meta["font_references"].append(u_clean)
            elif any(lower_u.endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".svg", ".ico")):
                if u_clean not in meta["image_references"]:
                    meta["image_references"].append(u_clean)

        # Detect CSS framework
        if ".container-fluid" in text or ".navbar-expand" in text or ".btn-primary" in text:
            meta["css_framework"] = "Bootstrap"
        elif re.search(r"\b(flex|grid|hidden|text-center|items-center|bg-blue-[0-9]+)\b", text) and len(text) > 1000:
            meta["css_framework"] = "Tailwind CSS"
        elif ".is-primary" in text and ".columns" in text:
            meta["css_framework"] = "Bulma"

        return meta

    @classmethod
    def extract_image_dimensions(cls, sample: bytes) -> Dict[str, Any]:
        """Extract width and height dimensions safely from binary image headers."""
        meta: Dict[str, Any] = {"width": None, "height": None, "format": None}

        # PNG: bytes 16-24 contain width (4 bytes big-endian) and height (4 bytes big-endian)
        if sample.startswith(b"\x89PNG\r\n\x1a\n") and len(sample) >= 24:
            meta["format"] = "PNG"
            width, height = struct.unpack(">II", sample[16:24])
            meta["width"] = width
            meta["height"] = height
            return meta

        # GIF: bytes 6-10 contain width (2 bytes little-endian) and height (2 bytes little-endian)
        if (sample.startswith(b"GIF87a") or sample.startswith(b"GIF89a")) and len(sample) >= 10:
            meta["format"] = "GIF"
            width, height = struct.unpack("<HH", sample[6:10])
            meta["width"] = width
            meta["height"] = height
            return meta

        # SVG: parse width, height, or viewBox from text XML header
        if b"<svg" in sample[:1024].lower():
            meta["format"] = "SVG"
            try:
                head_str = sample[:1024].decode("utf-8", errors="ignore")
                vb_match = re.search(r'viewBox=["\'][\d.]+\s+[\d.]+\s+([\d.]+)\s+([\d.]+)["\']', head_str)
                if vb_match:
                    meta["width"] = int(float(vb_match.group(1)))
                    meta["height"] = int(float(vb_match.group(2)))
                else:
                    w_match = re.search(r'width=["\']([\d.]+)p?x?["\']', head_str)
                    h_match = re.search(r'height=["\']([\d.]+)p?x?["\']', head_str)
                    if w_match:
                        meta["width"] = int(float(w_match.group(1)))
                    if h_match:
                        meta["height"] = int(float(h_match.group(2)))
            except Exception:
                pass
            return meta

        return meta

    @classmethod
    def extract_document_metadata(cls, sample: bytes) -> Dict[str, Any]:
        """Extract basic document header properties safely without arbitrary parsing."""
        meta: Dict[str, Any] = {"format": None, "estimated_pages": None, "pdf_version": None}

        if sample.startswith(b"%PDF-"):
            meta["format"] = "PDF"
            ver_match = re.search(rb"%PDF-(\d+\.\d+)", sample[:20])
            if ver_match:
                meta["pdf_version"] = ver_match.group(1).decode("ascii", errors="ignore")

            # Fast page count approximation by counting /Type\s*/Page\b
            page_tokens = len(re.findall(rb"/Type\s*/Page\b", sample))
            if page_tokens > 0:
                meta["estimated_pages"] = page_tokens

        return meta
