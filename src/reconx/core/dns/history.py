"""
ReconX Stage 13 — DNS Historical State & Change Detection Engine.
Tracks temporal changes across scans, detecting added, removed, and modified
DNS records, TTL changes, and response status churn.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from reconx.core.dns.models import DNSDiffResult, NormalizedDNSRecord

logger = logging.getLogger("reconx.core.dns.history")


class DNSChangeDetector:
    """Detects differences and mutations between DNS observation sets."""

    @staticmethod
    def compare_observations(
        target: str,
        current_records: list[NormalizedDNSRecord],
        previous_records: list[NormalizedDNSRecord],
    ) -> DNSDiffResult:
        """
        Compare current records against previous historical records for a target.
        """
        current_map = {(r.record_type.value, r.record_value): r for r in current_records}
        previous_map = {(r.record_type.value, r.record_value): r for r in previous_records}

        new_records: list[NormalizedDNSRecord] = []
        removed_records: list[NormalizedDNSRecord] = []
        modified_records: list[dict[str, Any]] = []
        ttl_changes: list[dict[str, Any]] = []
        rcode_changes: list[dict[str, Any]] = []

        # Find new records
        for key, rec in current_map.items():
            if key not in previous_map:
                new_records.append(rec)
            else:
                prev_rec = previous_map[key]
                # Check for TTL change
                if rec.ttl != prev_rec.ttl:
                    ttl_changes.append({
                        "record_type": rec.record_type.value,
                        "value": rec.record_value,
                        "old_ttl": prev_rec.ttl,
                        "new_ttl": rec.ttl,
                    })
                # Check for RCODE change
                if rec.response_code != prev_rec.response_code:
                    rcode_changes.append({
                        "record_type": rec.record_type.value,
                        "value": rec.record_value,
                        "old_rcode": prev_rec.response_code.value,
                        "new_rcode": rec.response_code.value,
                    })

        # Find removed records
        for key, rec in previous_map.items():
            if key not in current_map:
                removed_records.append(rec)

        # Detect modified record groups (e.g. IP address change for same record type)
        curr_types = {r.record_type.value for r in current_records}
        prev_types = {r.record_type.value for r in previous_records}
        common_types = curr_types.intersection(prev_types)

        for rtype in common_types:
            curr_vals = sorted([r.record_value for r in current_records if r.record_type.value == rtype])
            prev_vals = sorted([r.record_value for r in previous_records if r.record_type.value == rtype])
            if curr_vals != prev_vals:
                modified_records.append({
                    "record_type": rtype,
                    "previous_values": prev_vals,
                    "current_values": curr_vals,
                })

        has_changes = bool(new_records or removed_records or modified_records or rcode_changes)

        return DNSDiffResult(
            target=target,
            new_records=new_records,
            removed_records=removed_records,
            modified_records=modified_records,
            ttl_changes=ttl_changes,
            rcode_changes=rcode_changes,
            has_changes=has_changes,
            detected_at=datetime.now(timezone.utc),
        )


class DNSHistoryManager:
    """Manages in-memory snapshots and historical retrieval for DNS changes."""

    def __init__(self) -> None:
        # target -> list of snapshots (ordered by timestamp)
        self._history: dict[str, list[dict[str, Any]]] = {}

    def record_snapshot(
        self,
        target: str,
        records: list[NormalizedDNSRecord],
        scan_id: str | None = None,
    ) -> None:
        """Store a point-in-time snapshot of DNS records for a target."""
        clean = (target or "").strip().lower()
        if not clean:
            return

        snapshot = {
            "timestamp": datetime.now(timezone.utc),
            "scan_id": scan_id or "default",
            "records": records,
        }

        if clean not in self._history:
            self._history[clean] = []
        self._history[clean].append(snapshot)

    def get_latest_snapshot(self, target: str) -> list[NormalizedDNSRecord] | None:
        """Retrieve the most recent historical snapshot of records."""
        clean = (target or "").strip().lower()
        snapshots = self._history.get(clean, [])
        if not snapshots:
            return None
        return snapshots[-1]["records"]

    def detect_changes(
        self,
        target: str,
        current_records: list[NormalizedDNSRecord],
    ) -> DNSDiffResult:
        """Compare current records against the latest historical snapshot."""
        clean = (target or "").strip().lower()
        prev = self.get_latest_snapshot(clean) or []
        diff = DNSChangeDetector.compare_observations(clean, current_records, prev)
        # Store current as latest snapshot
        self.record_snapshot(clean, current_records)
        return diff


dns_history_manager = DNSHistoryManager()
