"""ReconX Stage 32 — Source Map Reference Identification & Auditing.

Identifies source map comments, HTTP headers, and manifest references
without automatic retrieval of original source archives.
"""

from __future__ import annotations

import re
from typing import Dict, Optional, Tuple
from urllib.parse import urljoin


class SourceMapReferenceAuditor:
    """Discovers and resolves source map references from script comments and HTTP headers."""

    SM_LINE_REGEX = re.compile(r'//[#@]\s*sourceMappingURL=([^\s]+)')
    SM_BLOCK_REGEX = re.compile(r'/\*[#@]\s*sourceMappingURL=([^\s]+)\s*\*/')

    @classmethod
    def audit_sourcemap(
        cls,
        script_url: str,
        script_content: Optional[str] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """Identify if a source map reference exists, its resolved URL, and discovery method."""
        # 1. Check HTTP response headers
        if headers:
            headers_lower = {k.lower(): v for k, v in headers.items()}
            sm_header = headers_lower.get("sourcemap") or headers_lower.get("x-sourcemap")
            if sm_header:
                resolved_url = urljoin(script_url, sm_header.strip())
                return True, resolved_url, "http_header"

        # 2. Check source comment in script text (usually in the last 2048 bytes)
        if script_content:
            tail_sample = script_content[-4096:] if len(script_content) > 4096 else script_content
            line_match = cls.SM_LINE_REGEX.search(tail_sample)
            if line_match:
                raw_sm = line_match.group(1).strip()
                resolved_url = urljoin(script_url, raw_sm)
                return True, resolved_url, "inline_comment_line"

            block_match = cls.SM_BLOCK_REGEX.search(tail_sample)
            if block_match:
                raw_sm = block_match.group(1).strip()
                resolved_url = urljoin(script_url, raw_sm)
                return True, resolved_url, "inline_comment_block"

        return False, None, None
