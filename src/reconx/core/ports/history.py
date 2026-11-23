"""
ReconX Stage 18 — Historical Port Intelligence & Temporal Tracking Subsystem.
Tracks state drift over time, identifies newly exposed ports, distinguishes confirmed
closures from scan timeouts, and preserves historical observation fidelity.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from reconx.core.ports.models import (
    HostPortInventory,
    PortObservation,
    PortProtocol,
    PortState,
    PortTransition,
)

logger = logging.getLogger("reconx.core.ports.history")


class PortHistoryTracker:
    """Detects and records point-in-time state changes across successive port discovery runs."""

    _INVENTORY_STORE: dict[str, list[HostPortInventory]] = {}

    @classmethod
    def record_inventory(cls, inventory: HostPortInventory) -> None:
        """Persist a scan inventory snapshot in the historical store."""
        key = inventory.target.lower()
        if key not in cls._INVENTORY_STORE:
            cls._INVENTORY_STORE[key] = []
        cls._INVENTORY_STORE[key].append(inventory)

    @classmethod
    def get_latest_inventory(cls, target: str) -> Optional[HostPortInventory]:
        """Retrieve the most recent inventory recorded for target."""
        key = target.lower()
        snaps = cls._INVENTORY_STORE.get(key, [])
        return snaps[-1] if snaps else None

    @classmethod
    def compute_transitions(
        cls,
        current: HostPortInventory,
        previous: Optional[HostPortInventory] = None,
    ) -> list[PortTransition]:
        """
        Compare current inventory against previous baseline to identify
        state transitions (NEW_OPEN, CLOSED_CONFIRMED, NOW_FILTERED, etc.).
        """
        transitions: list[PortTransition] = []
        target = current.target
        canonical_ip = current.canonical_ip or target
        now = datetime.now(timezone.utc)

        prev_map: dict[tuple[int, PortProtocol], PortObservation] = {}
        if previous:
            for p_obs in previous.ports:
                prev_map[(p_obs.port, p_obs.protocol)] = p_obs

        for cur_obs in current.ports:
            key = (cur_obs.port, cur_obs.protocol)
            prev_obs = prev_map.get(key)

            if prev_obs is None:
                # Newly probed port
                if cur_obs.state == PortState.OPEN:
                    t_type = "NEW_OPEN"
                    desc = f"Newly discovered open port {cur_obs.port}/{cur_obs.protocol.value}"
                elif cur_obs.state == PortState.CLOSED:
                    t_type = "OBSERVED_CLOSED"
                    desc = f"First observation: port {cur_obs.port}/{cur_obs.protocol.value} is closed"
                else:
                    t_type = "OBSERVED_FILTERED"
                    desc = f"First observation: port {cur_obs.port}/{cur_obs.protocol.value} is {cur_obs.state.value}"

                transitions.append(
                    PortTransition(
                        target=target,
                        canonical_ip=canonical_ip,
                        port=cur_obs.port,
                        protocol=cur_obs.protocol,
                        previous_state=None,
                        current_state=cur_obs.state,
                        transition_type=t_type,
                        first_seen=now,
                        last_seen=now,
                        details=desc,
                    )
                )
            else:
                # Existing port compared against baseline
                if prev_obs.state == cur_obs.state:
                    t_type = "UNCHANGED"
                    desc = f"Port {cur_obs.port}/{cur_obs.protocol.value} remains {cur_obs.state.value}"
                elif prev_obs.state != PortState.OPEN and cur_obs.state == PortState.OPEN:
                    t_type = "NEW_OPEN"
                    desc = f"Port {cur_obs.port}/{cur_obs.protocol.value} changed from {prev_obs.state.value} to OPEN"
                elif prev_obs.state == PortState.OPEN and cur_obs.state == PortState.CLOSED:
                    t_type = "CLOSED_CONFIRMED"
                    desc = f"Port {cur_obs.port}/{cur_obs.protocol.value} changed from OPEN to CLOSED (RST/conn-refused)"
                elif prev_obs.state == PortState.OPEN and cur_obs.state in (PortState.FILTERED, PortState.NO_RESPONSE):
                    t_type = "NOW_FILTERED"
                    desc = f"Port {cur_obs.port}/{cur_obs.protocol.value} changed from OPEN to FILTERED/NO_RESPONSE"
                else:
                    t_type = "STATE_CHANGED"
                    desc = f"Port {cur_obs.port}/{cur_obs.protocol.value} state changed: {prev_obs.state.value} -> {cur_obs.state.value}"

                transitions.append(
                    PortTransition(
                        target=target,
                        canonical_ip=canonical_ip,
                        port=cur_obs.port,
                        protocol=cur_obs.protocol,
                        previous_state=prev_obs.state,
                        current_state=cur_obs.state,
                        transition_type=t_type,
                        first_seen=prev_obs.observed_at,
                        last_seen=now,
                        details=desc,
                    )
                )

        transitions.sort(key=lambda x: x.port)
        return transitions
