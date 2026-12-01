"""
Intelligence Query & Graph Retrieval Service for Stage 7.
Provides multi-dimensional filtering, pagination, depth-bounded graph traversal,
and cryptographic evidence verification across the unified intelligence model.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime
import json
import logging
from typing import Any, Optional

from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.database.models import Asset, AssetRelationship
from reconx.core.intelligence.enums import AssetType, ObservationType, RelationshipType
from reconx.core.intelligence.models import (
    AttackSurfaceEdge,
    AttackSurfaceEvidenceLink,
    AttackSurfaceNode,
    UnifiedObservationRecord,
    UnifiedProvenanceRecord,
)
from reconx.core.intelligence.provenance import ProvenanceManager

logger = logging.getLogger("reconx.core.intelligence.query")


class IntelligenceQueryService:
    """Authoritative retrieval and relationship traversal service for ReconX intelligence."""

    def __init__(self, session: AsyncSession):
        self.session = session

    # =========================================================================
    # 1. ASSET RETRIEVAL & FILTERING
    # =========================================================================
    async def query_assets(
        self,
        project_id: str,
        asset_type: str | None = None,
        scope_status: str | None = None,
        status: str | None = None,
        confidence: str | None = None,
        source: str | None = None,
        search: str | None = None,
        limit: int = 100,
        offset: int = 0,
        sort_by: str = "last_seen",
        descending: bool = True,
    ) -> dict[str, Any]:
        """Query assets with rich multi-parameter filtering and pagination."""
        conditions = [Asset.project_id == project_id]

        if asset_type:
            atype_enum = AssetType.from_str(asset_type)
            conditions.append(Asset.asset_type == atype_enum.value)
        if scope_status:
            conditions.append(Asset.scope_status == scope_status.upper())
        if status:
            conditions.append(Asset.status == status.upper())
        if confidence:
            conditions.append(Asset.confidence == confidence.upper())
        if source:
            conditions.append(Asset.source == source)
        if search:
            search_pattern = f"%{search.strip().lower()}%"
            conditions.append(
                or_(
                    Asset.normalized_value.like(search_pattern),
                    Asset.value.ilike(search_pattern),
                )
            )

        # Count total matches
        count_stmt = select(func.count(Asset.id)).where(and_(*conditions))
        total = await self.session.scalar(count_stmt) or 0

        # Build order
        sort_col = getattr(Asset, sort_by, Asset.last_seen)
        order = desc(sort_col) if descending else sort_col

        stmt = select(Asset).where(and_(*conditions)).order_by(order).limit(limit).offset(offset)
        res = await self.session.scalars(stmt)
        items = list(res.all())

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "count": len(items),
            "assets": [
                {
                    "id": a.id,
                    "project_id": a.project_id,
                    "asset_type": a.asset_type,
                    "value": a.value,
                    "normalized_value": a.normalized_value,
                    "scope_status": a.scope_status,
                    "status": a.status,
                    "confidence": a.confidence,
                    "source": a.source,
                    "first_seen": a.first_seen.isoformat() if a.first_seen else None,
                    "last_seen": a.last_seen.isoformat() if a.last_seen else None,
                    "metadata": json.loads(a.metadata_json or "{}") if a.metadata_json else {},
                }
                for a in items
            ],
        }

    # =========================================================================
    # 2. OBSERVATION RETRIEVAL & FILTERING
    # =========================================================================
    async def query_observations(
        self,
        project_id: str,
        asset_id: str | None = None,
        canonical_id: str | None = None,
        observation_type: str | None = None,
        source_tool_id: str | None = None,
        execution_id: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> dict[str, Any]:
        """Query unified observations with filtering."""
        conditions = [UnifiedObservationRecord.project_id == project_id]

        if asset_id:
            conditions.append(UnifiedObservationRecord.asset_id == asset_id)
        if canonical_id:
            conditions.append(UnifiedObservationRecord.canonical_id == canonical_id)
        if observation_type:
            conditions.append(UnifiedObservationRecord.observation_type == observation_type)
        if source_tool_id:
            conditions.append(UnifiedObservationRecord.source_tool_id == source_tool_id)
        if execution_id:
            conditions.append(UnifiedObservationRecord.execution_id == execution_id)

        count_stmt = select(func.count(UnifiedObservationRecord.id)).where(and_(*conditions))
        total = await self.session.scalar(count_stmt) or 0

        stmt = (
            select(UnifiedObservationRecord)
            .where(and_(*conditions))
            .order_by(desc(UnifiedObservationRecord.last_observed_at))
            .limit(limit)
            .offset(offset)
        )
        res = await self.session.scalars(stmt)
        items = list(res.all())

        return {
            "total": total,
            "limit": limit,
            "offset": offset,
            "count": len(items),
            "observations": [
                {
                    "id": o.id,
                    "project_id": o.project_id,
                    "asset_id": o.asset_id,
                    "canonical_id": o.canonical_id,
                    "observation_type": o.observation_type,
                    "observed_value": o.observed_value,
                    "source_tool_id": o.source_tool_id,
                    "source_tool_version": o.source_tool_version,
                    "source_adapter_id": o.source_adapter_id,
                    "execution_id": o.execution_id,
                    "confidence": o.confidence,
                    "confidence_score": o.confidence_score,
                    "evidence_ref": o.evidence_ref,
                    "first_observed_at": o.first_observed_at.isoformat() if o.first_observed_at else None,
                    "last_observed_at": o.last_observed_at.isoformat() if o.last_observed_at else None,
                    "attributes": json.loads(o.attributes_json or "{}") if o.attributes_json else {},
                }
                for o in items
            ],
        }

    # =========================================================================
    # 3. RELATIONSHIPS & DEPTH-BOUNDED GRAPH TRAVERSAL
    # =========================================================================
    async def get_asset_relationships(
        self,
        asset_id: str,
        direction: str = "both",
    ) -> list[dict[str, Any]]:
        """Retrieve immediate semantic relationships for an asset."""
        results: list[dict[str, Any]] = []

        if direction in ("outgoing", "both"):
            stmt_out = select(AssetRelationship).where(AssetRelationship.parent_asset_id == asset_id)
            res_out = await self.session.scalars(stmt_out)
            for rel in res_out.all():
                results.append({
                    "id": rel.id,
                    "direction": "outgoing",
                    "relationship_type": rel.relationship_type,
                    "parent_asset_id": rel.parent_asset_id,
                    "child_asset_id": rel.child_asset_id,
                })

        if direction in ("incoming", "both"):
            stmt_in = select(AssetRelationship).where(AssetRelationship.child_asset_id == asset_id)
            res_in = await self.session.scalars(stmt_in)
            for rel in res_in.all():
                results.append({
                    "id": rel.id,
                    "direction": "incoming",
                    "relationship_type": rel.relationship_type,
                    "parent_asset_id": rel.parent_asset_id,
                    "child_asset_id": rel.child_asset_id,
                })

        return results

    async def traverse_graph(
        self,
        project_id: str,
        start_canonical_id: str,
        max_depth: int = 2,
        relationship_types: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Depth-bounded breadth-first search from a root node in the attack surface graph.
        Prevents unbounded recursive graph traversal.
        """
        root = await self.session.scalar(
            select(AttackSurfaceNode).where(
                AttackSurfaceNode.project_id == project_id,
                AttackSurfaceNode.canonical_id == start_canonical_id,
            )
        )
        if not root:
            return {"error": f"Node with canonical_id '{start_canonical_id}' not found"}

        visited_node_ids: set[str] = {root.id}
        collected_nodes: dict[str, dict[str, Any]] = {
            root.id: {
                "id": root.id,
                "canonical_id": root.canonical_id,
                "entity_type": root.entity_type,
                "canonical_value": root.canonical_value,
                "scope": root.scope,
                "depth": 0,
            }
        }
        collected_edges: list[dict[str, Any]] = []

        # Queue contains (node_id, current_depth)
        queue: deque[tuple[str, int]] = deque([(root.id, 0)])

        while queue:
            curr_id, depth = queue.popleft()
            if depth >= max_depth:
                continue

            # Fetch outgoing and incoming edges for curr_id
            edge_stmt = select(AttackSurfaceEdge).where(
                AttackSurfaceEdge.project_id == project_id,
                or_(
                    AttackSurfaceEdge.source_id == curr_id,
                    AttackSurfaceEdge.target_id == curr_id,
                ),
            )
            if relationship_types:
                edge_stmt = edge_stmt.where(AttackSurfaceEdge.relationship_type.in_(relationship_types))

            edges_res = await self.session.scalars(edge_stmt)
            for edge in edges_res.all():
                collected_edges.append({
                    "id": edge.id,
                    "source_id": edge.source_id,
                    "target_id": edge.target_id,
                    "relationship_type": edge.relationship_type,
                    "confidence": edge.confidence,
                })

                neighbor_id = edge.target_id if edge.source_id == curr_id else edge.source_id
                if neighbor_id not in visited_node_ids:
                    visited_node_ids.add(neighbor_id)
                    neighbor_node = await self.session.scalar(
                        select(AttackSurfaceNode).where(AttackSurfaceNode.id == neighbor_id)
                    )
                    if neighbor_node:
                        collected_nodes[neighbor_node.id] = {
                            "id": neighbor_node.id,
                            "canonical_id": neighbor_node.canonical_id,
                            "entity_type": neighbor_node.entity_type,
                            "canonical_value": neighbor_node.canonical_value,
                            "scope": neighbor_node.scope,
                            "depth": depth + 1,
                        }
                        queue.append((neighbor_node.id, depth + 1))

        return {
            "project_id": project_id,
            "root_canonical_id": start_canonical_id,
            "max_depth": max_depth,
            "nodes_count": len(collected_nodes),
            "edges_count": len(collected_edges),
            "nodes": list(collected_nodes.values()),
            "edges": collected_edges,
        }

    # =========================================================================
    # 4. PROVENANCE LINEAGE & INTEGRITY VERIFICATION
    # =========================================================================
    async def get_provenance_lineage(
        self,
        project_id: str,
        observation_id: str | None = None,
        asset_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve immutable provenance chain for an observation or asset."""
        conditions = [UnifiedProvenanceRecord.project_id == project_id]
        if observation_id:
            conditions.append(UnifiedProvenanceRecord.observation_id == observation_id)
        if asset_id:
            conditions.append(UnifiedProvenanceRecord.asset_id == asset_id)

        stmt = select(UnifiedProvenanceRecord).where(and_(*conditions)).order_by(desc(UnifiedProvenanceRecord.recorded_at))
        res = await self.session.scalars(stmt)
        records = list(res.all())

        return [
            {
                "id": p.id,
                "project_id": p.project_id,
                "observation_id": p.observation_id,
                "asset_id": p.asset_id,
                "source_tool": p.source_tool,
                "source_tool_version": p.source_tool_version,
                "adapter_version": p.adapter_version,
                "execution_id": p.execution_id,
                "collection_method": p.collection_method,
                "target_scope": p.target_scope,
                "parameter_fingerprint": p.parameter_fingerprint,
                "raw_evidence_path": p.raw_evidence_path,
                "raw_evidence_sha256": p.raw_evidence_sha256,
                "recorded_at": p.recorded_at.isoformat() if p.recorded_at else None,
            }
            for p in records
        ]

    async def verify_provenance_evidence(
        self,
        provenance_id: str,
    ) -> dict[str, Any]:
        """Cryptographically verify raw evidence file against recorded SHA-256 digest."""
        p = await self.session.scalar(
            select(UnifiedProvenanceRecord).where(UnifiedProvenanceRecord.id == provenance_id)
        )
        if not p:
            return {"verified": False, "error": f"Provenance record {provenance_id} not found"}

        if not p.raw_evidence_path or not p.raw_evidence_sha256:
            return {
                "verified": False,
                "provenance_id": p.id,
                "error": "No raw evidence path or checksum registered",
            }

        is_valid = ProvenanceManager.verify_evidence_integrity(p)
        current_sha = ProvenanceManager.compute_file_sha256(p.raw_evidence_path)

        return {
            "verified": is_valid,
            "provenance_id": p.id,
            "raw_evidence_path": p.raw_evidence_path,
            "expected_sha256": p.raw_evidence_sha256,
            "computed_sha256": current_sha,
        }

    # =========================================================================
    # 5. STAGE 43 CANONICAL IDENTITY & ORIGINAL OBSERVATION SEARCH BRIDGE
    # =========================================================================
    async def search_unified_with_stage43(
        self,
        project_id: str,
        *,
        query: str | None = None,
        entity_type: str | None = None,
        source_tool: str | None = None,
        limit: int = 50,
        dedup_service_override: Any = None,
    ) -> dict[str, Any]:
        """Search Stage 7 assets and Stage 43 canonical/original/normalized/alias records together."""
        from reconx.core.deduplication.service import dedup_service as _default_svc

        svc = dedup_service_override or _default_svc
        stage7_res = await self.query_assets(
            project_id=project_id,
            asset_type=entity_type,
            source=source_tool,
            search=query,
            limit=limit,
        )
        dedup_res = svc.search(
            workspace_id=project_id,
            query=query,
            entity_type=entity_type,
            source_tool=source_tool,
            limit=limit,
        )
        return {
            "project_id": project_id,
            "query": query,
            "stage7_assets": stage7_res,
            "stage43_canonical": dedup_res,
        }

    # =========================================================================
    # 6. STAGE 44 CROSS-SOURCE RELATIONSHIP & GRAPH SEARCH BRIDGE
    # =========================================================================
    async def search_unified_with_stage44(
        self,
        project_id: str,
        *,
        query: str | None = None,
        relationship_type: str | None = None,
        epistemic_class: str | None = None,
        min_confidence: float | None = None,
        min_independent_sources: int | None = None,
        has_conflicts: bool | None = None,
        limit: int = 50,
        correlation_service_override: Any = None,
    ) -> dict[str, Any]:
        """Search Stage 7 assets alongside Stage 44 evidence-backed relationships."""
        from reconx.core.correlation.service import correlation_service as _default_corr

        svc = correlation_service_override or _default_corr
        stage7_res = await self.query_assets(project_id=project_id, search=query, limit=limit)
        corr_res = svc.search(
            workspace_id=project_id,
            query=query,
            relationship_type=relationship_type,
            epistemic_class=epistemic_class,
            min_confidence=min_confidence,
            min_independent_sources=min_independent_sources,
            has_conflicts=has_conflicts,
            limit=limit,
        )
        return {
            "project_id": project_id,
            "query": query,
            "stage7_assets": stage7_res,
            "stage44_relationships": {
                "total": corr_res["total"],
                "items": [r.model_dump(mode="json") for r in corr_res["items"]],
            },
        }
