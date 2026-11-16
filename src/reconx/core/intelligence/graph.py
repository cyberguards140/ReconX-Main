import json
import logging
from collections import deque
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.intelligence.models import (
    AttackSurfaceEdge,
    AttackSurfaceEvidenceLink,
    AttackSurfaceNode,
    AttackSurfaceSnapshot,
)

logger = logging.getLogger("reconx.core.intelligence.graph")


class AttackSurfaceGraph:
    """Persistent, evidence-backed attack-surface graph manager backed by SQLite."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert_node(
        self,
        project_id: str,
        canonical_id: str,
        entity_type: str,
        canonical_value: str,
        scope: str = "IN_SCOPE",
        confidence_level: str = "CONFIRMED",
        confidence_score: float = 1.0,
        metadata: dict[str, Any] | None = None,
        tenant_id: str = "default-tenant",
    ) -> AttackSurfaceNode:
        """Create or update a node identified by (project_id, canonical_id)."""
        now = datetime.now(timezone.utc)
        meta = metadata or {}

        # Look up existing node
        stmt = select(AttackSurfaceNode).where(
            AttackSurfaceNode.project_id == project_id,
            AttackSurfaceNode.canonical_id == canonical_id,
        )
        res = await self.session.execute(stmt)
        node = res.scalars().first()

        if node:
            node.last_seen = now
            node.confidence_score = max(node.confidence_score, confidence_score)
            if confidence_level == "CONFIRMED":
                node.confidence_level = "CONFIRMED"
            # Merge metadata
            try:
                curr_meta = json.loads(node.metadata_json) if node.metadata_json else {}
            except Exception:
                curr_meta = {}
            curr_meta.update(meta)
            node.metadata_json = json.dumps(curr_meta)
            node.updated_at = now
        else:
            node = AttackSurfaceNode(
                project_id=project_id,
                tenant_id=tenant_id,
                canonical_id=canonical_id,
                entity_type=entity_type.upper(),
                canonical_value=canonical_value,
                scope=scope,
                confidence_level=confidence_level,
                confidence_score=confidence_score,
                first_seen=now,
                last_seen=now,
                metadata_json=json.dumps(meta),
                created_at=now,
                updated_at=now,
            )
            self.session.add(node)
            await self.session.flush()

        return node

    async def upsert_edge(
        self,
        project_id: str,
        source_id: str,
        target_id: str,
        relationship_type: str,
        confidence: float = 1.0,
        source_system: str = "CORRELATOR",
        metadata: dict[str, Any] | None = None,
        tenant_id: str = "default-tenant",
    ) -> AttackSurfaceEdge | None:
        """Create or update a directed relationship edge between two nodes."""
        if not source_id or not target_id or source_id == target_id:
            return None

        now = datetime.now(timezone.utc)
        meta = metadata or {}

        stmt = select(AttackSurfaceEdge).where(
            AttackSurfaceEdge.project_id == project_id,
            AttackSurfaceEdge.source_id == source_id,
            AttackSurfaceEdge.target_id == target_id,
            AttackSurfaceEdge.relationship_type == relationship_type,
        )
        res = await self.session.execute(stmt)
        edge = res.scalars().first()

        if edge:
            edge.confidence = max(edge.confidence, confidence)
            try:
                curr_meta = json.loads(edge.metadata_json) if edge.metadata_json else {}
            except Exception:
                curr_meta = {}
            curr_meta.update(meta)
            edge.metadata_json = json.dumps(curr_meta)
            edge.updated_at = now
        else:
            edge = AttackSurfaceEdge(
                project_id=project_id,
                tenant_id=tenant_id,
                source_id=source_id,
                target_id=target_id,
                relationship_type=relationship_type,
                confidence=confidence,
                source_system=source_system,
                metadata_json=json.dumps(meta),
                created_at=now,
                updated_at=now,
            )
            self.session.add(edge)
            await self.session.flush()

        return edge

    async def link_evidence(
        self,
        project_id: str,
        evidence_id: str,
        source_system: str,
        node_id: str | None = None,
        edge_id: str | None = None,
        strength: str = "OBSERVED",
        metadata: dict[str, Any] | None = None,
    ) -> AttackSurfaceEvidenceLink:
        """Link an evidence artifact to an attack surface node or edge."""
        now = datetime.now(timezone.utc)
        meta = metadata or {}
        link = AttackSurfaceEvidenceLink(
            project_id=project_id,
            node_id=node_id,
            edge_id=edge_id,
            evidence_id=evidence_id,
            source_system=source_system,
            strength=strength,
            metadata_json=json.dumps(meta),
            created_at=now,
        )
        self.session.add(link)
        await self.session.flush()
        return link

    async def get_attack_surface(
        self,
        project_id: str,
        entity_type: str | None = None,
        limit: int = 500,
    ) -> dict[str, Any]:
        """Fetch project nodes and edges with bounded limit."""
        query = select(AttackSurfaceNode).where(AttackSurfaceNode.project_id == project_id)
        if entity_type:
            query = query.where(AttackSurfaceNode.entity_type == entity_type.upper())
        query = query.order_by(AttackSurfaceNode.last_seen.desc()).limit(limit)

        nodes_res = await self.session.execute(query)
        nodes = nodes_res.scalars().all()
        node_map = {n.id: n for n in nodes}
        node_ids = set(node_map.keys())

        edges = []
        if node_ids:
            edges_stmt = select(AttackSurfaceEdge).where(
                AttackSurfaceEdge.project_id == project_id,
                or_(
                    AttackSurfaceEdge.source_id.in_(node_ids),
                    AttackSurfaceEdge.target_id.in_(node_ids),
                ),
            ).limit(limit * 2)
            edges_res = await self.session.execute(edges_stmt)
            edges = edges_res.scalars().all()

        formatted_nodes = [
            {
                "id": n.id,
                "canonical_id": n.canonical_id,
                "entity_type": n.entity_type,
                "value": n.canonical_value,
                "scope": n.scope,
                "confidence_level": n.confidence_level,
                "confidence_score": n.confidence_score,
                "first_seen": n.first_seen.isoformat() if n.first_seen else None,
                "last_seen": n.last_seen.isoformat() if n.last_seen else None,
                "metadata": json.loads(n.metadata_json) if n.metadata_json else {},
            }
            for n in nodes
        ]

        formatted_edges = [
            {
                "id": e.id,
                "source": e.source_id,
                "target": e.target_id,
                "relationship": e.relationship_type,
                "confidence": e.confidence,
                "source_system": e.source_system,
                "metadata": json.loads(e.metadata_json) if e.metadata_json else {},
            }
            for e in edges
            if e.source_id in node_map and e.target_id in node_map
        ]

        # Calculate entity type counts
        type_counts = {}
        for n in nodes:
            t = n.entity_type
            type_counts[t] = type_counts.get(t, 0) + 1

        return {
            "project_id": project_id,
            "nodes_count": len(formatted_nodes),
            "edges_count": len(formatted_edges),
            "type_counts": type_counts,
            "nodes": formatted_nodes,
            "edges": formatted_edges,
        }

    async def get_neighborhood(
        self,
        project_id: str,
        seed_node_id: str,
        max_depth: int = 2,
        direction: str = "both",
        max_nodes: int = 100,
    ) -> dict[str, Any]:
        """Bounded BFS neighborhood traversal around a seed node."""
        depth_limit = min(max(1, max_depth), 5)
        visited_nodes: dict[str, AttackSurfaceNode] = {}
        visited_edges: dict[str, AttackSurfaceEdge] = {}

        seed = await self.session.scalar(
            select(AttackSurfaceNode).where(
                AttackSurfaceNode.project_id == project_id,
                or_(
                    AttackSurfaceNode.id == seed_node_id,
                    AttackSurfaceNode.canonical_id == seed_node_id,
                ),
            )
        )
        if not seed:
            return {"seed": None, "nodes": [], "edges": [], "nodes_count": 0, "edges_count": 0}

        visited_nodes[seed.id] = seed
        queue = deque([(seed.id, 0)])

        while queue and len(visited_nodes) < max_nodes:
            curr_id, curr_depth = queue.popleft()
            if curr_depth >= depth_limit:
                continue

            # Fetch edges connected to curr_id
            conds = []
            if direction in ("out", "both"):
                conds.append(AttackSurfaceEdge.source_id == curr_id)
            if direction in ("in", "both"):
                conds.append(AttackSurfaceEdge.target_id == curr_id)

            edge_stmt = select(AttackSurfaceEdge).where(
                AttackSurfaceEdge.project_id == project_id,
                or_(*conds),
            )
            res = await self.session.execute(edge_stmt)
            adjacent_edges = res.scalars().all()

            for edge in adjacent_edges:
                visited_edges[edge.id] = edge
                neighbor_id = edge.target_id if edge.source_id == curr_id else edge.source_id
                if neighbor_id not in visited_nodes and len(visited_nodes) < max_nodes:
                    neighbor_node = await self.session.scalar(
                        select(AttackSurfaceNode).where(
                            AttackSurfaceNode.project_id == project_id,
                            AttackSurfaceNode.id == neighbor_id,
                        )
                    )
                    if neighbor_node:
                        visited_nodes[neighbor_node.id] = neighbor_node
                        queue.append((neighbor_node.id, curr_depth + 1))

        return {
            "seed_node_id": seed.id,
            "nodes_count": len(visited_nodes),
            "edges_count": len(visited_edges),
            "nodes": [
                {
                    "id": n.id,
                    "canonical_id": n.canonical_id,
                    "entity_type": n.entity_type,
                    "value": n.canonical_value,
                    "confidence_level": n.confidence_level,
                    "confidence_score": n.confidence_score,
                    "metadata": json.loads(n.metadata_json) if n.metadata_json else {},
                }
                for n in visited_nodes.values()
            ],
            "edges": [
                {
                    "id": e.id,
                    "source": e.source_id,
                    "target": e.target_id,
                    "relationship": e.relationship_type,
                    "confidence": e.confidence,
                    "source_system": e.source_system,
                }
                for e in visited_edges.values()
            ],
        }
