"""
ReconX Stage 19 — Temporal Drift & Historical Service Transition Engine.
Tracks service identity changes, protocol mutations, product updates,
and unresponsiveness across sequential scans over time.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from reconx.core.services.models import HostServiceDossier, ServiceObservation, ServiceState, ServiceTransition

logger = logging.getLogger("reconx.core.services.history")


class ServiceHistoryTracker:
    """Tracks point-in-time drift across sequential service identification runs."""

    _DOSSIER_STORE: dict[str, list[HostServiceDossier]] = {}

    @classmethod
    def record_dossier(cls, dossier: HostServiceDossier) -> None:
        """Persist a service dossier snapshot into the historical store."""
        key = dossier.target.lower()
        if key not in cls._DOSSIER_STORE:
            cls._DOSSIER_STORE[key] = []
        cls._DOSSIER_STORE[key].append(dossier)

    @classmethod
    def get_latest_dossier(cls, target: str) -> Optional[HostServiceDossier]:
        """Retrieve the latest service dossier recorded for target."""
        key = target.lower()
        dossiers = cls._DOSSIER_STORE.get(key, [])
        return dossiers[-1] if dossiers else None

    @classmethod
    def detect_transitions(
        cls,
        previous_observations: list[ServiceObservation],
        current_observations: list[ServiceObservation],
    ) -> list[ServiceTransition]:
        """
        Compare historical and current service observations to identify drift transitions.
        """
        prev_map: dict[tuple[str, int, str], ServiceObservation] = {
            (o.canonical_ip, o.port, o.transport): o for o in previous_observations
        }
        curr_map: dict[tuple[str, int, str], ServiceObservation] = {
            (o.canonical_ip, o.port, o.transport): o for o in current_observations
        }

        transitions: list[ServiceTransition] = []
        now = datetime.now(timezone.utc)

        # Check current observations against previous
        for key, curr in curr_map.items():
            ip, port, transport = key
            if key not in prev_map:
                # Brand new service detected
                transitions.append(
                    ServiceTransition(
                        target=curr.target,
                        port=port,
                        transport=transport,
                        previous_service=None,
                        previous_protocol=None,
                        current_service=curr.service_name,
                        current_protocol=curr.protocol,
                        transition_type="NEW_SERVICE",
                        first_seen=curr.observed_at,
                        last_seen=now,
                        details=f"Discovered new service {curr.service_name} on port {port}/{transport}",
                    )
                )
            else:
                prev = prev_map[key]
                if prev.protocol != curr.protocol and curr.protocol != "unknown" and prev.protocol != "unknown":
                    transitions.append(
                        ServiceTransition(
                            target=curr.target,
                            port=port,
                            transport=transport,
                            previous_service=prev.service_name,
                            previous_protocol=prev.protocol,
                            current_service=curr.service_name,
                            current_protocol=curr.protocol,
                            transition_type="PROTOCOL_CHANGED",
                            first_seen=prev.observed_at,
                            last_seen=now,
                            details=f"Protocol changed from {prev.protocol} to {curr.protocol}",
                        )
                    )
                elif prev.product != curr.product and curr.product and prev.product:
                    transitions.append(
                        ServiceTransition(
                            target=curr.target,
                            port=port,
                            transport=transport,
                            previous_service=prev.service_name,
                            previous_protocol=prev.protocol,
                            current_service=curr.service_name,
                            current_protocol=curr.protocol,
                            transition_type="SERVICE_CHANGED",
                            first_seen=prev.observed_at,
                            last_seen=now,
                            details=f"Service software changed from {prev.product} to {curr.product}",
                        )
                    )
                elif prev.state != curr.state:
                    transitions.append(
                        ServiceTransition(
                            target=curr.target,
                            port=port,
                            transport=transport,
                            previous_service=prev.service_name,
                            previous_protocol=prev.protocol,
                            current_service=curr.service_name,
                            current_protocol=curr.protocol,
                            transition_type="STATE_CHANGED",
                            first_seen=prev.observed_at,
                            last_seen=now,
                            details=f"Service state shifted from {prev.state.value} to {curr.state.value}",
                        )
                    )
                else:
                    transitions.append(
                        ServiceTransition(
                            target=curr.target,
                            port=port,
                            transport=transport,
                            previous_service=prev.service_name,
                            previous_protocol=prev.protocol,
                            current_service=curr.service_name,
                            current_protocol=curr.protocol,
                            transition_type="UNCHANGED",
                            first_seen=prev.observed_at,
                            last_seen=now,
                            details="Service identity confirmed stable",
                        )
                    )

        # Check for previously active services that have disappeared or become unresponsive
        for key, prev in prev_map.items():
            if key not in curr_map:
                ip, port, transport = key
                transitions.append(
                    ServiceTransition(
                        target=prev.target,
                        port=port,
                        transport=transport,
                        previous_service=prev.service_name,
                        previous_protocol=prev.protocol,
                        current_service="none",
                        current_protocol="none",
                        transition_type="UNRESPONSIVE",
                        first_seen=prev.observed_at,
                        last_seen=now,
                        details=f"Service {prev.service_name} on {port}/{transport} is no longer responding",
                    )
                )

        return transitions
