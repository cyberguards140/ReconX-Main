"""ReconX Stage 31 — Asset Fingerprinting & Duplicate Detection.

Calculates cryptographic and normalized digests, identifies identical resources
served from multiple distinct URLs, and tracks shared assets across pages and applications.
"""

from __future__ import annotations

import hashlib
import re
from typing import Dict, List, Optional

from reconx.core.assets.models import AssetFingerprint, WebAsset


class AssetFingerprintManager:
    """Manages content digests, structural fingerprints, and duplicate asset correlation."""

    @classmethod
    def compute_fingerprint(
        cls,
        content: bytes,
        headers: Optional[Dict[str, str]] = None,
    ) -> AssetFingerprint:
        """Compute full SHA-256 and normalized digest for binary or text asset."""
        sha256_digest = hashlib.sha256(content).hexdigest()
        file_size = len(content)

        etag: Optional[str] = None
        last_modified: Optional[str] = None
        if headers:
            etag = headers.get("etag") or headers.get("ETag")
            last_modified = headers.get("last-modified") or headers.get("Last-Modified")

        # Normalized hash: strip whitespace and comment lines for text content
        normalized_hash: Optional[str] = None
        try:
            text = content.decode("utf-8", errors="ignore")
            # Strip single line comments and whitespace
            clean_lines = [
                line.strip() for line in text.splitlines()
                if line.strip() and not line.strip().startswith(("//", "/*", "*"))
            ]
            normalized_text = "\n".join(clean_lines)
            normalized_hash = hashlib.sha256(normalized_text.encode("utf-8")).hexdigest()
        except Exception:
            normalized_hash = sha256_digest

        return AssetFingerprint(
            sha256=sha256_digest,
            file_size=file_size,
            etag=etag,
            last_modified=last_modified,
            normalized_hash=normalized_hash,
            structural_hash=sha256_digest[:16],
        )

    @classmethod
    def find_exact_duplicates(cls, assets: List[WebAsset]) -> Dict[str, List[str]]:
        """Identify duplicate assets sharing identical SHA-256 hashes across different URLs."""
        hash_to_urls: Dict[str, List[str]] = {}
        for a in assets:
            if a.hash_sha256:
                hash_to_urls.setdefault(a.hash_sha256, []).append(a.url)

        return {h: urls for h, urls in hash_to_urls.items() if len(urls) > 1}

    @classmethod
    def find_shared_assets(cls, assets: List[WebAsset]) -> Dict[str, List[str]]:
        """Identify assets referenced by multiple distinct application pages."""
        shared: Dict[str, List[str]] = {}
        for a in assets:
            if len(a.referencing_pages) > 1:
                shared[a.url] = a.referencing_pages
        return shared
