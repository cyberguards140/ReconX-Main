"""
ReconX Stage 20 — Historical Version Intelligence & Temporal Drift Subsystem.
Tracks product changes, version upgrades/downgrades, banner mutations,
and version suppression over time across sequential scans.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

from reconx.core.versions.models import (
    HostVersionDossier,
    ServiceVersionObservation,
    VersionTransition,
)

logger = logging.getLogger("reconx.core.versions.history")


class VersionHistoryTracker:
    """Tracks point-in-time version drift across sequential reconnaissance scans."""

    _DOSSIER_STORE: dict[str, list[HostVersionDossier]] = {}

    @classmethod
    def record_dossier(cls, dossier: HostVersionDossier) -> None:
        """Persist a version dossier snapshot into the historical store."""
        key = dossier.target.lower()
        if key not in cls._DOSSIER_STORE:
            cls._DOSSIER_STORE[key] = []
        cls._DOSSIER_STORE[key].append(dossier)

    @classmethod
    def get_latest_dossier(cls, target: str) -> Optional[HostVersionDossier]:
        """Retrieve the latest version dossier recorded for target."""
        key = target.lower()
        dossiers = cls._DOSSIER_STORE.get(key, [])
        return dossiers[-1] if dossiers else None

    @classmethod
    def detect_transitions(
        cls,
        previous_observations: list[ServiceVersionObservation],
        current_observations: list[ServiceVersionObservation],
    ) -> list[VersionTransition]:
        """
        Compare historical and current version observations to identify temporal drift.
        """
        prev_map: dict[tuple[str, int, str], ServiceVersionObservation] = {
            (o.canonical_ip, o.port, o.transport): o for o in previous_observations
        }
        curr_map: dict[tuple[str, int, str], ServiceVersionObservation] = {
            (o.canonical_ip, o.port, o.transport): o for o in current_observations
        }

        transitions: list[VersionTransition] = []
        now = datetime.now(timezone.utc)

        for key, curr in curr_map.items():
            ip, port, transport = key
            if key not in prev_map:
                transitions.append(
                    VersionTransition(
                        target=curr.target,
                        port=port,
                        transport=transport,
                        previous_product=None,
                        previous_version=None,
                        previous_banner=None,
                        current_product=curr.product,
                        current_version=curr.original_version,
                        current_banner=curr.banner_raw,
                        transition_type="NEW_PRODUCT",
                        first_seen=curr.observed_at,
                        last_seen=now,
                        details=f"Discovered new product '{curr.product}' ({curr.original_version or 'version masked'}) on {port}/{transport}",
                    )
                )
            else:
                prev = prev_map[key]

                # Check product shift
                if prev.product != curr.product and prev.product and curr.product:
                    transitions.append(
                        VersionTransition(
                            target=curr.target,
                            port=port,
                            transport=transport,
                            previous_product=prev.product,
                            previous_version=prev.original_version,
                            previous_banner=prev.banner_raw,
                            current_product=curr.product,
                            current_version=curr.original_version,
                            current_banner=curr.banner_raw,
                            transition_type="PRODUCT_CHANGED",
                            first_seen=prev.observed_at,
                            last_seen=now,
                            details=f"Software product shifted from '{prev.product}' to '{curr.product}'",
                        )
                    )
                # Check version shift
                elif prev.original_version != curr.original_version:
                    if prev.original_version and not curr.original_version:
                        transitions.append(
                            VersionTransition(
                                target=curr.target,
                                port=port,
                                transport=transport,
                                previous_product=prev.product,
                                previous_version=prev.original_version,
                                previous_banner=prev.banner_raw,
                                current_product=curr.product,
                                current_version=curr.original_version,
                                current_banner=curr.banner_raw,
                                transition_type="VERSION_MASKED",
                                first_seen=prev.observed_at,
                                last_seen=now,
                                details=f"Version '{prev.original_version}' was previously disclosed but is now masked/suppressed",
                            )
                        )
                    elif not prev.original_version and curr.original_version:
                        transitions.append(
                            VersionTransition(
                                target=curr.target,
                                port=port,
                                transport=transport,
                                previous_product=prev.product,
                                previous_version=prev.original_version,
                                previous_banner=prev.banner_raw,
                                current_product=curr.product,
                                current_version=curr.original_version,
                                current_banner=curr.banner_raw,
                                transition_type="NEW_VERSION",
                                first_seen=prev.observed_at,
                                last_seen=now,
                                details=f"New version '{curr.original_version}' now disclosed for '{curr.product}'",
                            )
                        )
                    else:
                        transitions.append(
                            VersionTransition(
                                target=curr.target,
                                port=port,
                                transport=transport,
                                previous_product=prev.product,
                                previous_version=prev.original_version,
                                previous_banner=prev.banner_raw,
                                current_product=curr.product,
                                current_version=curr.original_version,
                                current_banner=curr.banner_raw,
                                transition_type="VERSION_CHANGED",
                                first_seen=prev.observed_at,
                                last_seen=now,
                                details=f"Version shifted from '{prev.original_version}' to '{curr.original_version}'",
                            )
                        )
                elif prev.banner_raw != curr.banner_raw and prev.banner_raw and curr.banner_raw:
                    transitions.append(
                        VersionTransition(
                            target=curr.target,
                            port=port,
                            transport=transport,
                            previous_product=prev.product,
                            previous_version=prev.original_version,
                            previous_banner=prev.banner_raw,
                            current_product=curr.product,
                            current_version=curr.original_version,
                            current_banner=curr.banner_raw,
                            transition_type="BANNER_CHANGED",
                            first_seen=prev.observed_at,
                            last_seen=now,
                            details="Server response banner text mutated while version remained constant",
                        )
                    )
                else:
                    transitions.append(
                        VersionTransition(
                            target=curr.target,
                            port=port,
                            transport=transport,
                            previous_product=prev.product,
                            previous_version=prev.original_version,
                            previous_banner=prev.banner_raw,
                            current_product=curr.product,
                            current_version=curr.original_version,
                            current_banner=curr.banner_raw,
                            transition_type="UNCHANGED",
                            first_seen=prev.observed_at,
                            last_seen=now,
                            details="Product and version confirmed stable",
                        )
                    )

        # Check for unresponsive endpoints
        for key, prev in prev_map.items():
            if key not in curr_map:
                ip, port, transport = key
                transitions.append(
                    VersionTransition(
                        target=prev.target,
                        port=port,
                        transport=transport,
                        previous_product=prev.product,
                        previous_version=prev.original_version,
                        previous_banner=prev.banner_raw,
                        current_product=None,
                        current_version=None,
                        current_banner=None,
                        transition_type="UNRESPONSIVE",
                        first_seen=prev.observed_at,
                        last_seen=now,
                        details=f"Service '{prev.product}' on {port}/{transport} is no longer responding",
                    )
                )

        return transitions
