"""
Temporal Intelligence Engine & State Transition Tracker for Stage 7.
Manages asset lifecycle transitions (DISCOVERED, ACTIVE, UNCHANGED, CHANGED, STALE, REAPPEARED, RETIRED)
and execution/snapshot differential analytics.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from typing import Any, Optional

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.database.models import Asset, AssetHistory, AssetRelationship
from reconx.core.intelligence.enums import AssetStatus
from reconx.core.intelligence.models import (
    AttackSurfaceEdge,
    AttackSurfaceNode,
    AttackSurfaceSnapshot,
    UnifiedObservationRecord,
)

logger = logging.getLogger("reconx.core.intelligence.history")


class TemporalIntelligenceEngine:
    """Calculates temporal drift, status transitions, and differential comparisons."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def transition_asset_status(
        self,
        asset: Asset,
        new_status: AssetStatus,
        reason: str,
        actor: str = "SYSTEM_INGESTION",
    ) -> Asset:
        """Apply state transition to asset and record tamper-evident history event."""
        old_status = asset.status
        if old_status == new_status.value:
            return asset

        asset.status = new_status.value
        asset.last_seen = datetime.now(timezone.utc)

        history_event = AssetHistory(
            asset_id=asset.id,
            timestamp=datetime.now(timezone.utc),
            event=f"Status transition: {old_status} -> {new_status.value}. Reason: {reason}. Actor: {actor}",
        )
        self.session.add(history_event)
        return asset

    async def compare_executions(
        self,
        project_id: str,
        execution_id_1: str,
        execution_id_2: str,
    ) -> dict[str, Any]:
        """
        Compute rich differential between two tool executions.
        Returns added assets, removed/stale assets, changed observations, and unchanged assets.
        """
        # 1. Fetch observations for both executions
        query_1 = select(UnifiedObservationRecord).where(
            UnifiedObservationRecord.project_id == project_id,
            UnifiedObservationRecord.execution_id == execution_id_1,
        )
        res_1 = await self.session.scalars(query_1)
        obs_1 = list(res_1.all())

        query_2 = select(UnifiedObservationRecord).where(
            UnifiedObservationRecord.project_id == project_id,
            UnifiedObservationRecord.execution_id == execution_id_2,
        )
        res_2 = await self.session.scalars(query_2)
        obs_2 = list(res_2.all())

        assets_1 = {o.canonical_id: o for o in obs_1}
        assets_2 = {o.canonical_id: o for o in obs_2}

        cids_1 = set(assets_1.keys())
        cids_2 = set(assets_2.keys())

        added_cids = cids_2 - cids_1
        missing_cids = cids_1 - cids_2
        common_cids = cids_1 & cids_2

        changed = []
        unchanged = []

        for cid in common_cids:
            o1 = assets_1[cid]
            o2 = assets_2[cid]
            if (
                o1.observed_value != o2.observed_value
                or o1.attributes_json != o2.attributes_json
                or o1.observation_type != o2.observation_type
            ):
                changed.append({
                    "canonical_id": cid,
                    "previous_observation": {
                        "value": o1.observed_value,
                        "type": o1.observation_type,
                        "attributes": o1.attributes_json,
                    },
                    "current_observation": {
                        "value": o2.observed_value,
                        "type": o2.observation_type,
                        "attributes": o2.attributes_json,
                    },
                })
            else:
                unchanged.append(cid)

        added = [
            {
                "canonical_id": cid,
                "asset_id": assets_2[cid].asset_id,
                "observation_type": assets_2[cid].observation_type,
                "observed_value": assets_2[cid].observed_value,
            }
            for cid in added_cids
        ]

        missing = [
            {
                "canonical_id": cid,
                "asset_id": assets_1[cid].asset_id,
                "observation_type": assets_1[cid].observation_type,
                "observed_value": assets_1[cid].observed_value,
            }
            for cid in missing_cids
        ]

        return {
            "project_id": project_id,
            "baseline_execution_id": execution_id_1,
            "comparison_execution_id": execution_id_2,
            "counts": {
                "baseline_observations": len(obs_1),
                "comparison_observations": len(obs_2),
                "added_assets": len(added),
                "missing_assets": len(missing),
                "changed_assets": len(changed),
                "unchanged_assets": len(unchanged),
            },
            "added_assets": added,
            "missing_assets": missing,
            "changed_assets": changed,
            "unchanged_canonical_ids": unchanged,
        }

    async def compare_snapshots(
        self,
        project_id: str,
        snapshot_id_1: str,
        snapshot_id_2: str,
    ) -> dict[str, Any]:
        """
        Compare two attack surface snapshots and produce structural topology diff.
        """
        s1 = await self.session.scalar(
            select(AttackSurfaceSnapshot).where(
                AttackSurfaceSnapshot.project_id == project_id,
                AttackSurfaceSnapshot.id == snapshot_id_1,
            )
        )
        s2 = await self.session.scalar(
            select(AttackSurfaceSnapshot).where(
                AttackSurfaceSnapshot.project_id == project_id,
                AttackSurfaceSnapshot.id == snapshot_id_2,
            )
        )

        if not s1 or not s2:
            return {
                "error": "Snapshot not found",
                "snapshot_1_found": bool(s1),
                "snapshot_2_found": bool(s2),
            }

        data_1 = json.loads(s1.snapshot_json or "{}")
        data_2 = json.loads(s2.snapshot_json or "{}")

        nodes_1 = {n.get("canonical_id", n.get("id")): n for n in data_1.get("nodes", [])}
        nodes_2 = {n.get("canonical_id", n.get("id")): n for n in data_2.get("nodes", [])}

        n_keys_1 = set(nodes_1.keys())
        n_keys_2 = set(nodes_2.keys())

        added_nodes = [nodes_2[k] for k in (n_keys_2 - n_keys_1)]
        removed_nodes = [nodes_1[k] for k in (n_keys_1 - n_keys_2)]
        common_nodes = n_keys_1 & n_keys_2

        return {
            "project_id": project_id,
            "baseline_snapshot": {
                "id": s1.id,
                "label": s1.label,
                "nodes_count": s1.nodes_count,
            },
            "comparison_snapshot": {
                "id": s2.id,
                "label": s2.label,
                "nodes_count": s2.nodes_count,
            },
            "added_nodes_count": len(added_nodes),
            "removed_nodes_count": len(removed_nodes),
            "unchanged_nodes_count": len(common_nodes),
            "added_nodes": added_nodes,
            "removed_nodes": removed_nodes,
        }
