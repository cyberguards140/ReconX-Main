"""
ReconX Stage 10 — Base Subdomain Collector Interface.
Abstract base class defining standardized collection contracts, timeout handling,
and raw finding emission.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
import logging
from typing import Any

from reconx.core.subdomains.models import RawSubdomainFinding, SubdomainSourceType

logger = logging.getLogger("reconx.core.subdomains.collectors.base")


class BaseSubdomainCollector(ABC):
    """Abstract contract for all passive, active, CT, and tool subdomain collectors."""

    def __init__(
        self,
        source_id: str,
        source_name: str,
        source_type: SubdomainSourceType,
        reliability_weight: float = 0.85,
    ) -> None:
        self.source_id = source_id
        self.source_name = source_name
        self.source_type = source_type
        self.reliability_weight = reliability_weight

    @abstractmethod
    async def collect(
        self,
        target: str,
        root_domain: str,
        timeout: float = 30.0,
        **kwargs: Any,
    ) -> list[RawSubdomainFinding]:
        """
        Execute collection against target zone and return raw normalized observations.
        Must handle its own internal network timeouts and exceptions gracefully.
        """
        pass
