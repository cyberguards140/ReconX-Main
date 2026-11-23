"""
ReconX Stage 20 — Multi-Source Version Correlation & Consensus Engine.
Compares version observations from Native Probers and Nmap -sV,
identifies product/version discrepancies, and resolves consensus.
"""

from __future__ import annotations

import logging
from typing import Optional

from reconx.core.versions.models import (
    ServiceVersionObservation,
    VersionComparison,
    VersionConfidence,
)

logger = logging.getLogger("reconx.core.versions.correlation")


class VersionCorrelationEngine:
    """Correlates version observations across multiple detector tools."""

    @classmethod
    def correlate_endpoint(
        cls,
        target: str,
        port: int,
        transport: str,
        observations: list[ServiceVersionObservation],
    ) -> VersionComparison:
        """Compare observations from multiple tools for a single port and compute consensus."""
        if not observations:
            return VersionComparison(
                target=target,
                port=port,
                transport=transport,
                observations=[],
                consensus_product=None,
                consensus_vendor=None,
                consensus_version=None,
                has_conflict=False,
                confidence_score=0.10,
            )

        if len(observations) == 1:
            obs = observations[0]
            return VersionComparison(
                target=target,
                port=port,
                transport=transport,
                observations=observations,
                consensus_product=obs.product,
                consensus_vendor=obs.vendor,
                consensus_version=obs.original_version,
                has_conflict=False,
                confidence_score=obs.confidence_score,
            )

        # Sort by confidence score descending
        sorted_obs = sorted(observations, key=lambda x: x.confidence_score, reverse=True)
        top = sorted_obs[0]

        # Check for discrepancies
        distinct_products = set(o.product.lower() for o in observations if o.product and o.product != "Unknown Product")
        distinct_versions = set(o.original_version for o in observations if o.original_version)

        has_conflict = False
        conflict_parts = []

        if len(distinct_products) > 1:
            has_conflict = True
            conflict_parts.append(f"Product discrepancy ({', '.join(f'{o.tool_id}: {o.product}' for o in observations)})")

        if len(distinct_versions) > 1:
            has_conflict = True
            conflict_parts.append(f"Version discrepancy ({', '.join(f'{o.tool_id}: {o.original_version}' for o in observations)})")

        return VersionComparison(
            target=target,
            port=port,
            transport=transport,
            observations=observations,
            consensus_product=top.product,
            consensus_vendor=top.vendor,
            consensus_version=top.original_version,
            has_conflict=has_conflict,
            conflict_details="; ".join(conflict_parts) if conflict_parts else None,
            confidence_score=top.confidence_score,
        )
