import json
import logging
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.intelligence.graph import AttackSurfaceGraph
from reconx.core.intelligence.models import (
    AttackSurfaceEdge,
    AttackSurfaceNode,
    AttackSurfaceSnapshot,
)

logger = logging.getLogger("reconx.core.intelligence.historical")


class HistoricalIntelligenceEngine:
    """Tracks project evolution over time through immutable snapshots and differential analytics."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.graph = AttackSurfaceGraph(session)

    async def create_snapshot(
        self,
        project_id: str,
        label: str | None = None,
        tenant_id: str = "default-tenant",
    ) -> AttackSurfaceSnapshot:
        """Capture an immutable point-in-time snapshot of the project attack-surface graph."""
        now = datetime.now(timezone.utc)
        clean_label = label or f"Snapshot {now.strftime('%Y-%m-%d %H:%M:%S UTC')}"

        # Get full graph
        surface = await self.graph.get_attack_surface(project_id, limit=5000)

        snapshot = AttackSurfaceSnapshot(
            project_id=project_id,
            tenant_id=tenant_id,
            label=clean_label,
            nodes_count=surface["nodes_count"],
            edges_count=surface["edges_count"],
            snapshot_json=json.dumps(surface),
            created_at=now,
        )
        self.session.add(snapshot)
        await self.session.commit()
        return snapshot

    async def list_snapshots(
        self,
        project_id: str,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """List historical snapshots for a project."""
        stmt = (
            select(AttackSurfaceSnapshot)
            .where(AttackSurfaceSnapshot.project_id == project_id)
            .order_by(desc(AttackSurfaceSnapshot.created_at))
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        snapshots = res.scalars().all()
        return [
            {
                "id": s.id,
                "project_id": s.project_id,
                "label": s.label,
                "nodes_count": s.nodes_count,
                "edges_count": s.edges_count,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in snapshots
        ]

    async def compare_snapshots(
        self,
        project_id: str,
        base_snapshot_id: str,
        compare_snapshot_id: str,
    ) -> dict[str, Any]:
        """Perform a differential comparison between two historical snapshots."""
        base_snap = await self.session.scalar(
            select(AttackSurfaceSnapshot).where(
                AttackSurfaceSnapshot.project_id == project_id,
                AttackSurfaceSnapshot.id == base_snapshot_id,
            )
        )
        comp_snap = await self.session.scalar(
            select(AttackSurfaceSnapshot).where(
                AttackSurfaceSnapshot.project_id == project_id,
                AttackSurfaceSnapshot.id == compare_snapshot_id,
            )
        )

        if not base_snap or not comp_snap:
            raise ValueError("One or both snapshot IDs not found for this project")

        base_data = json.loads(base_snap.snapshot_json) if base_snap.snapshot_json else {}
        comp_data = json.loads(comp_snap.snapshot_json) if comp_snap.snapshot_json else {}

        base_nodes_map = {n["canonical_id"]: n for n in base_data.get("nodes", [])}
        comp_nodes_map = {n["canonical_id"]: n for n in comp_data.get("nodes", [])}

        base_keys = set(base_nodes_map.keys())
        comp_keys = set(comp_nodes_map.keys())

        # New nodes in compare_snapshot (discovered after base)
        new_node_keys = comp_keys - base_keys
        # Disappeared nodes in compare_snapshot (present in base, absent in comp)
        disappeared_node_keys = base_keys - comp_keys
        # Retained nodes
        common_keys = base_keys & comp_keys

        new_assets = []
        new_services = []
        new_endpoints = []
        new_technologies = []
        new_findings = []

        for k in new_node_keys:
            node = comp_nodes_map[k]
            etype = node.get("entity_type")
            if etype in ("DOMAIN", "SUBDOMAIN", "IP", "HOST"):
                new_assets.append(node)
            elif etype == "SERVICE":
                new_services.append(node)
            elif etype == "ENDPOINT":
                new_endpoints.append(node)
            elif etype == "TECHNOLOGY":
                new_technologies.append(node)
            elif etype == "FINDING":
                new_findings.append(node)

        disappeared_assets = []
        findings_not_observed = []
        for k in disappeared_node_keys:
            node = base_nodes_map[k]
            etype = node.get("entity_type")
            if etype in ("DOMAIN", "SUBDOMAIN", "IP", "HOST", "SERVICE", "ENDPOINT"):
                disappeared_assets.append(node)
            elif etype == "FINDING":
                # Important architectural rule: not observed != confirmed remediated
                findings_not_observed.append(
                    {
                        **node,
                        "remediation_verdict": "NOT_OBSERVED_IN_CURRENT_SCAN",
                        "note": "Finding was not detected in this execution; manual verification required before marking fixed.",
                    }
                )

        return {
            "project_id": project_id,
            "base_snapshot": {
                "id": base_snap.id,
                "label": base_snap.label,
                "created_at": base_snap.created_at.isoformat() if base_snap.created_at else None,
                "nodes_count": base_snap.nodes_count,
            },
            "compare_snapshot": {
                "id": comp_snap.id,
                "label": comp_snap.label,
                "created_at": comp_snap.created_at.isoformat() if comp_snap.created_at else None,
                "nodes_count": comp_snap.nodes_count,
            },
            "diff_summary": {
                "total_new_nodes": len(new_node_keys),
                "total_disappeared_nodes": len(disappeared_node_keys),
                "retained_nodes": len(common_keys),
            },
            "new_discoveries": {
                "assets": new_assets,
                "services": new_services,
                "endpoints": new_endpoints,
                "technologies": new_technologies,
                "findings": new_findings,
            },
            "disappeared_or_unobserved": {
                "disappeared_assets": disappeared_assets,
                "findings_not_observed": findings_not_observed,
            },
        }

    async def get_project_timeline(
        self,
        project_id: str,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Retrieve chronological stream of reconnaissance observations and state changes."""
        nodes_stmt = (
            select(AttackSurfaceNode)
            .where(AttackSurfaceNode.project_id == project_id)
            .order_by(desc(AttackSurfaceNode.first_seen))
            .limit(limit)
        )
        res = await self.session.execute(nodes_stmt)
        nodes = res.scalars().all()

        timeline = []
        for n in nodes:
            timeline.append(
                {
                    "timestamp": n.first_seen.isoformat() if n.first_seen else None,
                    "event_type": f"DISCOVERED_{n.entity_type}",
                    "canonical_id": n.canonical_id,
                    "value": n.canonical_value,
                    "confidence": n.confidence_level,
                    "source": json.loads(n.metadata_json).get("source_tool", "correlator") if n.metadata_json else "correlator",
                }
            )

        # Sort chronological descending
        timeline.sort(key=lambda x: x["timestamp"] or "", reverse=True)
        return timeline[:limit]

    async def bridge_to_stage45_comparison(
        self,
        project_id: str,
        base_snapshot_id: str,
        compare_snapshot_id: str,
        *,
        workspace_id: Optional[str] = None,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        """Bridge Stage 7 AttackSurfaceSnapshot records into Stage 45's full comparison engine."""
        from reconx.core.evolution.models import SnapshotCompleteness
        from reconx.core.evolution.service import evolution_service

        base_snap = await self.session.scalar(
            select(AttackSurfaceSnapshot).where(
                AttackSurfaceSnapshot.project_id == project_id,
                AttackSurfaceSnapshot.id == base_snapshot_id,
            )
        )
        comp_snap = await self.session.scalar(
            select(AttackSurfaceSnapshot).where(
                AttackSurfaceSnapshot.project_id == project_id,
                AttackSurfaceSnapshot.id == compare_snapshot_id,
            )
        )
        if not base_snap or not comp_snap:
            raise ValueError("One or both snapshot IDs not found for this project")

        ws = workspace_id or str(project_id)
        scope = f"stage7:{project_id}"

        def _convert_entities(raw_snap: AttackSurfaceSnapshot) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
            payload = json.loads(raw_snap.snapshot_json) if raw_snap.snapshot_json else {}
            entities: list[dict[str, Any]] = []
            for node in payload.get("nodes", []):
                meta = node.get("metadata") or {}
                if isinstance(meta, str):
                    try:
                        meta = json.loads(meta)
                    except Exception:
                        meta = {}
                cid = str(node.get("canonical_id") or "")
                etype = str(node.get("entity_type") or "asset").lower()
                val = str(node.get("canonical_value") or cid)
                entities.append(
                    {
                        "canonical_id": cid,
                        "entity_type": etype,
                        "canonical_value": val,
                        "attributes": meta if isinstance(meta, dict) else {},
                        "confidence": 0.7,
                        "source_tools": [str(meta.get("source_tool") or "stage7_graph")] if isinstance(meta, dict) else ["stage7_graph"],
                        "observed_at": raw_snap.created_at,
                    }
                )
            rels: list[dict[str, Any]] = []
            for edge in payload.get("edges", []):
                rels.append(
                    {
                        "source_canonical_id": str(edge.get("source_id") or edge.get("source_canonical_id") or ""),
                        "target_canonical_id": str(edge.get("target_id") or edge.get("target_canonical_id") or ""),
                        "relationship_type": str(edge.get("relationship_type") or "related_to").lower(),
                        "confidence_score": 0.7,
                    }
                )
            return entities, rels

        b_ents, b_rels = _convert_entities(base_snap)
        c_ents, c_rels = _convert_entities(comp_snap)

        s45_base = evolution_service.create_snapshot(
            workspace_id=ws,
            target_scope=scope,
            entities=b_ents,
            relationships=b_rels,
            execution_id=f"stage7:{base_snap.id}",
            collection_status="partial",
            completeness_override=SnapshotCompleteness.PARTIAL,
            source_tools=["stage7_graph"],
            collection_started_at=base_snap.created_at,
            collection_ended_at=base_snap.created_at,
        )
        s45_curr = evolution_service.create_snapshot(
            workspace_id=ws,
            target_scope=scope,
            entities=c_ents,
            relationships=c_rels,
            execution_id=f"stage7:{comp_snap.id}",
            collection_status="partial",
            completeness_override=SnapshotCompleteness.PARTIAL,
            source_tools=["stage7_graph"],
            collection_started_at=comp_snap.created_at,
            collection_ended_at=comp_snap.created_at,
        )
        return evolution_service.compare_snapshots(
            workspace_id=ws,
            baseline_snapshot_id=s45_base.snapshot_id,
            current_snapshot_id=s45_curr.snapshot_id,
            dry_run=dry_run,
        )
