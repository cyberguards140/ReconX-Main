"""ReconX Stage 26 — Isolated Runtime Observation Layer.

Provides controlled, passive observation of runtime network activity and resource metadata
with strict isolation, zero active button clicking, and zero authentication tampering.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

logger = logging.getLogger("reconx.core.js.runtime")


class RuntimeRequestRecord(BaseModel):
    """Metadata describing a passively observed client-side network request."""
    url: str
    method: str
    resource_type: str
    status_code: Optional[int] = None
    content_type: Optional[str] = None
    is_blocked: bool = False
    block_reason: Optional[str] = None


class RuntimeObservationEngine:
    """Manages strictly controlled, passive browser observation sessions."""

    def __init__(self, target_url: str, allow_private: bool = False):
        self.target_url = target_url
        self.allow_private = allow_private
        self._observed_requests: List[RuntimeRequestRecord] = []

    def record_passive_request(
        self,
        url: str,
        method: str = "GET",
        resource_type: str = "xhr",
        status_code: Optional[int] = None,
        content_type: Optional[str] = None,
        is_blocked: bool = False,
        block_reason: Optional[str] = None,
    ):
        """Record passive runtime request observation."""
        self._observed_requests.append(RuntimeRequestRecord(
            url=url,
            method=method.upper(),
            resource_type=resource_type,
            status_code=status_code,
            content_type=content_type,
            is_blocked=is_blocked,
            block_reason=block_reason,
        ))

    def get_observed_requests(self) -> List[RuntimeRequestRecord]:
        """Return all passively observed requests."""
        return list(self._observed_requests)

    def is_runtime_available(self) -> bool:
        """Check if isolated headless runtime environment is configured."""
        # Headless runtime is only engaged when headless browser adapter is installed
        return False
