"""ReconX Stage 28 — HTTP Response Fingerprinting & Comparison Engine.

Computes stable, normalized fingerprints across status codes, response headers,
page titles, body checksums, and calculates response similarity scores.
"""

from __future__ import annotations

import hashlib
import re
from typing import Dict, Optional
from reconx.core.content.models import ResponseFingerprint


TITLE_REGEX = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
VOLATILE_HEADERS = {
    "date", "expires", "last-modified", "set-cookie", "x-request-id",
    "cf-ray", "cf-cache-status", "age", "x-amz-request-id", "x-amz-id-2",
    "etag", "x-runtime", "x-timer", "x-served-by", "fastly-restarts",
}


class ResponseFingerprinter:
    """Builds reproducible, normalized response fingerprints and similarity scores."""

    @classmethod
    def compute_fingerprint(
        cls,
        status_code: int,
        headers: Dict[str, str],
        body_sample: bytes | str,
    ) -> ResponseFingerprint:
        """Construct a stable fingerprint from response components."""
        # Normalize body
        if isinstance(body_sample, str):
            body_bytes = body_sample.encode("utf-8", errors="replace")
            body_str = body_sample
        else:
            body_bytes = body_sample
            body_str = body_sample.decode("utf-8", errors="replace")

        # Bounded body sample hash (first 64KB)
        sample = body_bytes[:65536]
        body_hash = hashlib.sha256(sample).hexdigest()

        # Extract title
        title_match = TITLE_REGEX.search(body_str[:16384])
        page_title = title_match.group(1).strip() if title_match else None
        if page_title and len(page_title) > 120:
            page_title = page_title[:120] + "..."

        # Normalize headers
        norm_headers: Dict[str, str] = {}
        for k, v in headers.items():
            k_lower = k.lower().strip()
            if k_lower not in VOLATILE_HEADERS:
                norm_headers[k_lower] = v.strip()

        header_str = "\n".join(f"{k}:{norm_headers[k]}" for k in sorted(norm_headers.keys()))
        header_hash = hashlib.sha256(header_str.encode()).hexdigest()

        content_type = norm_headers.get("content-type", "").split(";")[0].strip().lower()
        server_header = norm_headers.get("server", None)

        words = len(body_str.split())
        lines = body_str.count("\n") + 1 if body_str else 0

        return ResponseFingerprint(
            status_code=status_code,
            content_type=content_type,
            content_length=len(body_bytes),
            body_hash=body_hash,
            page_title=page_title,
            server_header=server_header,
            header_hash=header_hash,
            word_count=words,
            line_count=lines,
        )

    @classmethod
    def calculate_similarity(
        cls,
        fp1: ResponseFingerprint,
        fp2: ResponseFingerprint,
        length_tolerance: float = 0.05,
    ) -> float:
        """Compute a normalized similarity score (0.0 to 1.0) between two fingerprints."""
        score = 0.0

        # Status code match (25%)
        if fp1.status_code == fp2.status_code:
            score += 0.25

        # Body hash exact match (40%)
        if fp1.body_hash and fp2.body_hash and fp1.body_hash == fp2.body_hash:
            score += 0.40
        else:
            # Word count similarity if hash differs
            if fp1.word_count > 0 and fp2.word_count > 0:
                diff = abs(fp1.word_count - fp2.word_count) / max(fp1.word_count, fp2.word_count)
                if diff <= 0.1:
                    score += 0.20

        # Title match (15%)
        if fp1.page_title and fp2.page_title and fp1.page_title.lower() == fp2.page_title.lower():
            score += 0.15

        # Content length within tolerance (10%)
        if fp1.content_length > 0 and fp2.content_length > 0:
            ratio = abs(fp1.content_length - fp2.content_length) / max(fp1.content_length, fp2.content_length)
            if ratio <= length_tolerance:
                score += 0.10

        # Content type match (10%)
        if fp1.content_type and fp2.content_type and fp1.content_type == fp2.content_type:
            score += 0.10

        return min(1.0, score)
