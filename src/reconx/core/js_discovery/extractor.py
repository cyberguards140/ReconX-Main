"""ReconX Stage 32 — HTML JavaScript Reference & Inline Script Extractor.

Extracts script elements, inline script blocks, modulepreloads, preloads, and import maps
from HTML content with full attribute fidelity and document base resolution.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin

from reconx.core.assets.normalizer import AssetIdentityNormalizer
from reconx.core.js_discovery.models import (
    InlineScriptBlock,
    JsProvenanceSource,
    ScriptAttributeMetadata,
    ScriptLifecycleStatus,
)


class HtmlScriptExtractor:
    """Discovers external scripts, inline scripts, modulepreloads, and import maps from HTML."""

    BASE_TAG_REGEX = re.compile(r'<base\b[^>]*?\bhref=["\']([^"\']+)["\']', re.IGNORECASE)
    SCRIPT_TAG_REGEX = re.compile(r'<script\b([^>]*)>(.*?)</script>', re.IGNORECASE | re.DOTALL)
    SCRIPT_SELF_CLOSING = re.compile(r'<script\b([^>]*?)(?:/>|(?=>))', re.IGNORECASE)
    PRELOAD_REGEX = re.compile(r'<link\b([^>]*?)>', re.IGNORECASE)
    MODULE_SYNTAX_REGEX = re.compile(r'\b(import\s+.*?from\s+[\'"]|export\s+(default|const|let|var|function|class)\b|import\s*\()')
    SOURCEMAP_COMMENT_REGEX = re.compile(r'//[#@]\s*sourceMappingURL=([^\s]+)')

    @classmethod
    def extract_document_base(cls, html_text: str, fallback_page_url: str) -> str:
        """Resolve base URL from <base href="..."> if present, else fallback_page_url."""
        match = cls.BASE_TAG_REGEX.search(html_text)
        if match:
            raw_base = match.group(1).strip()
            return urljoin(fallback_page_url, raw_base)
        return fallback_page_url

    @classmethod
    def _parse_attributes(cls, attr_str: str) -> Dict[str, str]:
        """Parse HTML element attributes safely via regex."""
        attrs: Dict[str, str] = {}
        # Matches key="value", key='value', or standalone boolean attributes
        pattern = re.compile(r'([a-zA-Z0-9_\-]+)(?:\s*=\s*(?:["\']([^"\']*)["\']|([^\s>]+)))?')
        for match in pattern.finditer(attr_str):
            key = match.group(1).lower()
            val = match.group(2) if match.group(2) is not None else (match.group(3) if match.group(3) is not None else "")
            attrs[key] = val
        return attrs

    @classmethod
    def extract_scripts_and_blocks(
        cls,
        html_text: str,
        page_url: str,
    ) -> Tuple[List[Tuple[str, ScriptAttributeMetadata, JsProvenanceSource]], List[InlineScriptBlock], List[str]]:
        """Extract all external scripts, inline script blocks, and import map URLs."""
        effective_base = cls.extract_document_base(html_text, page_url)
        external_scripts: List[Tuple[str, ScriptAttributeMetadata, JsProvenanceSource]] = []
        inline_blocks: List[InlineScriptBlock] = []
        import_map_urls: List[str] = []

        # 1. Process <script ...>...</script>
        pos_index = 0
        for match in cls.SCRIPT_TAG_REGEX.finditer(html_text):
            attr_raw = match.group(1)
            body = match.group(2)
            attrs = cls._parse_attributes(attr_raw)

            src_val = attrs.get("src", "").strip()
            script_type = attrs.get("type", "text/javascript").lower().strip()
            is_module = script_type == "module"
            is_async = "async" in attrs
            is_defer = "defer" in attrs
            is_nomodule = "nomodule" in attrs
            integrity = attrs.get("integrity")
            crossorigin = attrs.get("crossorigin")
            referrerpolicy = attrs.get("referrerpolicy")
            has_nonce = "nonce" in attrs  # Boolean presence only
            id_attr = attrs.get("id")
            class_attr = attrs.get("class")

            meta = ScriptAttributeMetadata(
                src=src_val or None,
                script_type=script_type,
                is_module=is_module,
                is_async=is_async,
                is_defer=is_defer,
                is_nomodule=is_nomodule,
                integrity=integrity,
                crossorigin=crossorigin,
                referrerpolicy=referrerpolicy,
                has_nonce=has_nonce,
                id_attr=id_attr,
                class_attr=class_attr,
            )

            # Check for importmap
            if script_type == "importmap":
                try:
                    importmap_data = json.loads(body.strip())
                    imports = importmap_data.get("imports", {})
                    for mod_name, mod_url in imports.items():
                        resolved_mod = urljoin(effective_base, mod_url)
                        import_map_urls.append(resolved_mod)
                except Exception:
                    pass
                continue

            if src_val:
                # External script
                resolved_url = urljoin(effective_base, src_val)
                external_scripts.append((resolved_url, meta, JsProvenanceSource.HTML_SCRIPT_ELEMENT))
            else:
                # Inline script block
                clean_body = body.strip()
                if clean_body:
                    body_bytes = clean_body.encode("utf-8")
                    sha256 = hashlib.sha256(body_bytes).hexdigest()
                    has_module = bool(cls.MODULE_SYNTAX_REGEX.search(clean_body))
                    sm_match = cls.SOURCEMAP_COMMENT_REGEX.search(clean_body)
                    sm_url = sm_match.group(1).strip() if sm_match else None

                    inline_block = InlineScriptBlock(
                        inline_id=f"inline_{uuid.uuid4().hex[:12]}",
                        source_page_url=page_url,
                        position_index=pos_index,
                        script_type=script_type,
                        char_length=len(clean_body),
                        byte_length=len(body_bytes),
                        hash_sha256=sha256,
                        has_module_syntax=has_module,
                        has_source_map_url=bool(sm_url),
                        source_map_url=sm_url,
                        raw_snippet=clean_body[:120].replace("\n", " ").strip(),
                        status=ScriptLifecycleStatus.PARSED_RESOURCE,
                    )
                    inline_blocks.append(inline_block)
                    pos_index += 1

        # 2. Process <link rel="modulepreload"> and <link rel="preload" as="script">
        for match in cls.PRELOAD_REGEX.finditer(html_text):
            attrs = cls._parse_attributes(match.group(1))
            rel = attrs.get("rel", "").lower()
            href = attrs.get("href", "").strip()
            as_attr = attrs.get("as", "").lower()

            if href:
                resolved_url = urljoin(effective_base, href)
                if "modulepreload" in rel:
                    meta = ScriptAttributeMetadata(
                        src=href,
                        script_type="module",
                        is_module=True,
                        integrity=attrs.get("integrity"),
                        crossorigin=attrs.get("crossorigin"),
                    )
                    external_scripts.append((resolved_url, meta, JsProvenanceSource.HTML_MODULEPRELOAD))
                elif "preload" in rel and as_attr == "script":
                    meta = ScriptAttributeMetadata(
                        src=href,
                        script_type="text/javascript",
                        integrity=attrs.get("integrity"),
                        crossorigin=attrs.get("crossorigin"),
                    )
                    external_scripts.append((resolved_url, meta, JsProvenanceSource.HTML_PRELOAD))

        return external_scripts, inline_blocks, import_map_urls
