"""
ReconX Stage 18 — Multi-Tool Port Correlation Subsystem.
Correlates port observations across disparate discovery engines (Nmap, Naabu, Native),
detects conflicting states, preserves all tool evidence, and applies a transparent confidence model.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Optional

from reconx.core.ports.models import (
    MultiToolComparison,
    PortObservation,
    PortProtocol,
    PortState,
)

logger = logging.getLogger("reconx.core.ports.correlation")


class PortCorrelationEngine:
    """Correlates multiple tool discoveries without overwriting or fabricating consensus."""

    @classmethod
    def correlate_observations(
        cls,
        observations: list[PortObservation],
    ) -> list[MultiToolComparison]:
        """
        Group observations by target/port/protocol, evaluate tool consensus,
        and highlight conflicting states.
        """
        # Group by (target, canonical_ip, port, protocol)
        grouped: dict[tuple[str, str, int, PortProtocol], list[PortObservation]] = defaultdict(list)
        for obs in observations:
            key = (obs.target, obs.canonical_ip, obs.port, obs.protocol)
            grouped[key].append(obs)

        comparisons: list[MultiToolComparison] = []

        for (target, ip, port, proto), obs_list in grouped.items():
            if not obs_list:
                continue

            unique_states = {o.state for o in obs_list}
            tools_involved = {o.tool_id for o in obs_list}

            if len(unique_states) == 1:
                # Full consensus
                state = obs_list[0].state
                comp = MultiToolComparison(
                    target=target,
                    port=port,
                    protocol=proto,
                    observations=obs_list,
                    consensus_state=state,
                    has_conflict=False,
                    conflict_details=None,
                    confidence=max(o.confidence for o in obs_list),
                )
            else:
                # Conflict detected
                has_open = any(o.state == PortState.OPEN for o in obs_list)
                has_closed = any(o.state == PortState.CLOSED for o in obs_list)
                has_filtered = any(o.state in (PortState.FILTERED, PortState.OPEN_FILTERED) for o in obs_list)

                tool_details = [
                    f"{o.tool_id} ({o.scan_technique.value}) reported '{o.state.value}' [reason: {o.reason}]"
                    for o in obs_list
                ]
                conflict_str = f"Disagreement among {len(tools_involved)} tools: " + " vs ".join(tool_details)

                # Deterministic confidence resolution
                # An affirmative TCP 3-way handshake or syn-ack is strong positive proof of open
                if has_open and has_filtered:
                    consensus = PortState.OPEN
                    conf = 0.80
                    conflict_str += " (Resolved to OPEN: positive handshake confirmed; filtering likely caused packet drop on other probe)"
                elif has_open and has_closed:
                    # Time drift or rate limiting/firewall RST
                    consensus = PortState.OPEN
                    conf = 0.65
                    conflict_str += " (Divergence: one tool observed OPEN while another observed CLOSED/RST. Temporal drift or active firewall suspected)"
                elif has_filtered and has_closed:
                    consensus = PortState.FILTERED
                    conf = 0.70
                else:
                    consensus = PortState.UNKNOWN
                    conf = 0.50

                comp = MultiToolComparison(
                    target=target,
                    port=port,
                    protocol=proto,
                    observations=obs_list,
                    consensus_state=consensus,
                    has_conflict=True,
                    conflict_details=conflict_str,
                    confidence=conf,
                )

            comparisons.append(comp)

        # Sort by port number
        comparisons.sort(key=lambda x: x.port)
        return comparisons
