"""
ReconX Stage 19 — Multi-Source Service Correlation & Consensus Engine.
Compares service observations across multiple detectors (Native Prober, Nmap, ZGrab),
identifies discrepancies, resolves consensus, and flags conflicts.
"""

from __future__ import annotations

import logging
from typing import Optional

from reconx.core.services.models import (
    MultiSourceServiceComparison,
    ServiceObservation,
    ServiceState,
)
from reconx.core.services.normalizer import ServiceNormalizer

logger = logging.getLogger("reconx.core.services.correlation")


class ServiceCorrelator:
    """Correlates multi-source service detections and detects telemetry conflicts."""

    @classmethod
    def correlate_port(
        cls,
        target: str,
        port: int,
        transport: str,
        observations: list[ServiceObservation],
    ) -> MultiSourceServiceComparison:
        """Compare observations from multiple tools for a single port and compute consensus."""
        if not observations:
            return MultiSourceServiceComparison(
                target=target,
                port=port,
                transport=transport,
                observations=[],
                consensus_protocol="unknown",
                consensus_service="Unknown Service",
                has_conflict=False,
                confidence=0.10,
            )

        if len(observations) == 1:
            obs = observations[0]
            return MultiSourceServiceComparison(
                target=target,
                port=port,
                transport=transport,
                observations=observations,
                consensus_protocol=obs.protocol,
                consensus_service=obs.service_name,
                has_conflict=False,
                confidence=obs.confidence_score,
            )

        # Multiple observations: sort by confidence score descending
        sorted_obs = sorted(observations, key=lambda x: x.confidence_score, reverse=True)
        top = sorted_obs[0]

        # Check for conflicts among identified services
        identified = [o for o in observations if o.state == ServiceState.IDENTIFIED]
        distinct_protos = set(ServiceNormalizer.normalize_protocol_id(o.protocol) for o in identified if o.protocol != "unknown")

        has_conflict = len(distinct_protos) > 1
        conflict_msg = None
        if has_conflict:
            proto_details = ", ".join(f"{o.tool_id}: {o.protocol}" for o in observations)
            conflict_msg = f"Discrepancy detected across tools ({proto_details})"

        return MultiSourceServiceComparison(
            target=target,
            port=port,
            transport=transport,
            observations=observations,
            consensus_protocol=top.protocol,
            consensus_service=top.service_name,
            has_conflict=has_conflict,
            conflict_details=conflict_msg,
            confidence=top.confidence_score,
        )
