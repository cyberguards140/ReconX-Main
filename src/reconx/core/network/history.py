"""
ReconX Stage 14 — Network Intelligence History & Drift Manager.
Tracks temporal changes across network infrastructure observations: ASN shifts,
prefix migrations, registrant mutations, and routing changes.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any, Optional

from reconx.core.network.models import (
    ASNInfo,
    CIDRInfo,
    NetworkChangeRecord,
    RDAPNetworkInfo,
)

logger = logging.getLogger("reconx.core.network.history")


class NetworkHistoryManager:
    """Records historical snapshots of IP attributes and evaluates infrastructure drift."""

    def __init__(self) -> None:
        self._snapshots: dict[str, list[dict[str, Any]]] = {}

    def record_snapshot(
        self,
        ip: str,
        asn_info: Optional[ASNInfo] = None,
        cidr_info: Optional[CIDRInfo] = None,
        rdap_info: Optional[RDAPNetworkInfo] = None,
    ) -> list[NetworkChangeRecord]:
        """Record current state for an IP and return any detected changes compared to past state."""
        clean = (ip or "").strip()
        if not clean:
            return []

        now = datetime.now(timezone.utc)
        current_state = {
            "timestamp": now,
            "asn": asn_info.asn if asn_info else None,
            "as_name": asn_info.as_name if asn_info else None,
            "cidr": cidr_info.cidr if cidr_info else None,
            "org": rdap_info.org_name if rdap_info else (asn_info.org_name if asn_info else None),
        }

        changes: list[NetworkChangeRecord] = []
        past_snapshots = self._snapshots.get(clean, [])

        if past_snapshots:
            last = past_snapshots[-1]
            if current_state["asn"] != last.get("asn"):
                changes.append(NetworkChangeRecord(
                    ip=clean,
                    change_type="ASN_CHANGED",
                    previous_value=last.get("asn"),
                    current_value=current_state["asn"],
                    detected_at=now,
                ))
            if current_state["cidr"] != last.get("cidr"):
                changes.append(NetworkChangeRecord(
                    ip=clean,
                    change_type="CIDR_CHANGED",
                    previous_value=last.get("cidr"),
                    current_value=current_state["cidr"],
                    detected_at=now,
                ))
            if current_state["org"] != last.get("org"):
                changes.append(NetworkChangeRecord(
                    ip=clean,
                    change_type="ORG_CHANGED",
                    previous_value=last.get("org"),
                    current_value=current_state["org"],
                    detected_at=now,
                ))

        if clean not in self._snapshots:
            self._snapshots[clean] = []
        self._snapshots[clean].append(current_state)

        return changes


network_history_manager = NetworkHistoryManager()
