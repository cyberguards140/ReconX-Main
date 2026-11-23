"""
ReconX Stage 15 — Cloud Infrastructure History & Drift Manager.
Tracks temporal changes across hosting providers, CDN fronting adoption,
and cloud service category migrations.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any, Optional

from reconx.core.cloud.models import (
    CloudAssetClassification,
    CloudDriftRecord,
    CloudProviderCategory,
    InfrastructureRole,
)

logger = logging.getLogger("reconx.core.cloud.history")


class CloudHistoryManager:
    """Records historical snapshots of cloud infrastructure and evaluates temporal drift."""

    def __init__(self) -> None:
        self._snapshots: dict[str, list[dict[str, Any]]] = {}

    def record_snapshot(self, classification: CloudAssetClassification) -> list[CloudDriftRecord]:
        """
        Record point-in-time state for an asset and return any detected infrastructure drift.
        """
        target = classification.target
        if not target:
            return []

        now = datetime.now(timezone.utc)
        has_cdn = (InfrastructureRole.CDN_REVERSE_PROXY in classification.infrastructure_roles)

        current_state = {
            "timestamp": now,
            "primary_provider": classification.primary_provider,
            "provider_name": classification.provider_name,
            "category": classification.provider_category,
            "service_categories": [s.value for s in classification.service_categories],
            "has_cdn": has_cdn,
        }

        changes: list[CloudDriftRecord] = []
        past_snapshots = self._snapshots.get(target, [])

        if past_snapshots:
            last = past_snapshots[-1]

            # 1. Provider Migration
            if current_state["primary_provider"] != last.get("primary_provider"):
                changes.append(CloudDriftRecord(
                    target=target,
                    change_type="PROVIDER_MIGRATED",
                    previous_provider=last.get("primary_provider"),
                    current_provider=current_state["primary_provider"],
                    previous_category=last.get("category"),
                    current_category=current_state["category"],
                    detected_at=now,
                ))

            # 2. CDN Adoption or Removal
            if current_state["has_cdn"] != last.get("has_cdn"):
                c_type = "CDN_ADDED" if current_state["has_cdn"] else "CDN_REMOVED"
                changes.append(CloudDriftRecord(
                    target=target,
                    change_type=c_type,
                    previous_provider=last.get("primary_provider"),
                    current_provider=current_state["primary_provider"],
                    detected_at=now,
                ))

            # 3. Service Category Shift
            if set(current_state["service_categories"]) != set(last.get("service_categories", [])):
                changes.append(CloudDriftRecord(
                    target=target,
                    change_type="SERVICE_CHANGED",
                    previous_provider=last.get("primary_provider"),
                    current_provider=current_state["primary_provider"],
                    detected_at=now,
                ))

        if target not in self._snapshots:
            self._snapshots[target] = []
        self._snapshots[target].append(current_state)

        return changes

    def get_history(self, target: str) -> list[dict[str, Any]]:
        """Retrieve historical snapshot timeline for a target."""
        clean = (target or "").strip().lower()
        return self._snapshots.get(clean, [])


cloud_history_manager = CloudHistoryManager()
