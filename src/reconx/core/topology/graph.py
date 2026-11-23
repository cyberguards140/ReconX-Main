"""
ReconX Stage 22 — Topology Graph Engine.
Bounded graph traversal, neighborhood queries, path discovery, centrality calculation,
and specialized view filtering across infrastructure assets and relationship edges.
"""

from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional, Set, Tuple

from reconx.core.topology.models import (
    RelationshipDirection,
    TopologyEdge,
    TopologyGraphQuery,
    TopologyNode,
    TopologyRelationshipType,
    TopologyView,
    TopologyViewType,
)
from reconx.core.topology.types import (
    RELATIONSHIP_METADATA_CATALOG,
    list_relationships_for_view,
)

logger = logging.getLogger(__name__)


class TopologyGraphEngine:
    """High-performance graph engine for topology slicing, neighborhood traversal, and path analysis."""

    def __init__(self) -> None:
        pass

    @staticmethod
    def build_adjacency(
        edges: List[TopologyEdge],
    ) -> Tuple[Dict[str, List[TopologyEdge]], Dict[str, List[TopologyEdge]]]:
        """Build forward (out) and reverse (in) adjacency maps."""
        out_adj: Dict[str, List[TopologyEdge]] = {}
        in_adj: Dict[str, List[TopologyEdge]] = {}

        for edge in edges:
            src = edge.source_id
            tgt = edge.target_id

            if src not in out_adj:
                out_adj[src] = []
            out_adj[src].append(edge)

            if tgt not in in_adj:
                in_adj[tgt] = []
            in_adj[tgt].append(edge)

            # If undirected or bidirectional, treat as edge in both directions
            if edge.directionality in (RelationshipDirection.UNDIRECTED, RelationshipDirection.BIDIRECTIONAL):
                if tgt not in out_adj:
                    out_adj[tgt] = []
                out_adj[tgt].append(edge)

                if src not in in_adj:
                    in_adj[src] = []
                in_adj[src].append(edge)

        return out_adj, in_adj

    def traverse_neighborhood(
        self,
        seed_id: str,
        all_nodes: List[TopologyNode],
        all_edges: List[TopologyEdge],
        query: Optional[TopologyGraphQuery] = None,
    ) -> TopologyView:
        """
        Execute bounded BFS neighborhood traversal starting at seed_id.
        Limits depth (1-5), node count, filters by relationship and entity types, and confidence.
        """
        q = query or TopologyGraphQuery(seed_asset=seed_id)
        max_depth = min(max(1, q.max_depth), 5)
        max_nodes = q.max_nodes
        max_edges = q.max_edges
        min_conf = q.min_confidence

        node_map = {n.id: n for n in all_nodes}
        # Also map canonical_id or lowercase label to find seed
        seed_clean = seed_id.strip().lower()
        actual_seed_id = None
        for n_id, node in node_map.items():
            if n_id.lower() == seed_clean or node.canonical_id.lower() == seed_clean or node.label.lower() == seed_clean:
                actual_seed_id = n_id
                break

        if not actual_seed_id:
            logger.warning("Seed asset '%s' not found in nodes list", seed_id)
            return TopologyView(
                target=seed_id,
                view_type=q.view_type,
                nodes=[],
                edges=[],
            )

        out_adj, in_adj = self.build_adjacency(all_edges)

        allowed_rel_types: Optional[Set[str]] = None
        if q.relationship_types:
            allowed_rel_types = {r.upper() for r in q.relationship_types}
        elif q.view_type != TopologyViewType.FULL:
            view_rels = list_relationships_for_view(q.view_type)
            allowed_rel_types = {r.value for r in view_rels}

        allowed_entity_types: Optional[Set[str]] = None
        if q.entity_types:
            allowed_entity_types = {t.upper() for t in q.entity_types}

        visited_node_ids: Set[str] = {actual_seed_id}
        visited_edges: Dict[str, TopologyEdge] = {}
        queue: deque[Tuple[str, int]] = deque([(actual_seed_id, 0)])

        while queue and len(visited_node_ids) < max_nodes:
            curr_id, curr_depth = queue.popleft()
            if curr_depth >= max_depth:
                continue

            candidate_edges: List[Tuple[TopologyEdge, str]] = []

            # Outgoing edges
            if q.direction in ("out", "both"):
                for e in out_adj.get(curr_id, []):
                    other = e.target_id if e.source_id == curr_id else e.source_id
                    candidate_edges.append((e, other))

            # Incoming edges
            if q.direction in ("in", "both"):
                for e in in_adj.get(curr_id, []):
                    other = e.source_id if e.target_id == curr_id else e.target_id
                    candidate_edges.append((e, other))

            for edge, neighbor_id in candidate_edges:
                # Filter by confidence
                if edge.confidence < min_conf:
                    continue

                # Filter by relationship type
                rel_name = edge.relationship_type.value if hasattr(edge.relationship_type, "value") else str(edge.relationship_type)
                if allowed_rel_types and rel_name not in allowed_rel_types:
                    continue

                neighbor_node = node_map.get(neighbor_id)
                if not neighbor_node:
                    continue

                # Filter by entity type
                if allowed_entity_types and neighbor_node.entity_type not in allowed_entity_types:
                    continue

                if len(visited_edges) < max_edges:
                    visited_edges[edge.id] = edge

                if neighbor_id not in visited_node_ids and len(visited_node_ids) < max_nodes:
                    visited_node_ids.add(neighbor_id)
                    queue.append((neighbor_id, curr_depth + 1))

        sub_nodes = [node_map[nid] for nid in visited_node_ids if nid in node_map]
        sub_edges = list(visited_edges.values())

        view = TopologyView(
            target=seed_id,
            view_type=q.view_type,
            nodes=sub_nodes,
            edges=sub_edges,
        )
        view.recompute_summaries()
        return view

    def filter_by_view(
        self,
        target: str,
        nodes: List[TopologyNode],
        edges: List[TopologyEdge],
        view_type: TopologyViewType,
    ) -> TopologyView:
        """Filter global topology into a specialized perspective (Domain, Network, Service, etc.)."""
        if view_type == TopologyViewType.FULL:
            view = TopologyView(
                target=target,
                view_type=TopologyViewType.FULL,
                nodes=list(nodes),
                edges=list(edges),
            )
            view.recompute_summaries()
            return view

        allowed_rels = set(list_relationships_for_view(view_type))
        matching_edges = [
            e for e in edges
            if e.relationship_type in allowed_rels
        ]

        # Keep nodes connected by matching edges, plus target node itself
        connected_node_ids: Set[str] = set()
        for e in matching_edges:
            connected_node_ids.add(e.source_id)
            connected_node_ids.add(e.target_id)

        target_clean = target.strip().lower()
        matching_nodes = [
            n for n in nodes
            if n.id in connected_node_ids or target_clean in (n.id.lower(), n.label.lower())
        ]

        view = TopologyView(
            target=target,
            view_type=view_type,
            nodes=matching_nodes,
            edges=matching_edges,
        )
        view.recompute_summaries()
        return view

    def find_paths(
        self,
        source_id: str,
        target_id: str,
        all_edges: List[TopologyEdge],
        max_depth: int = 4,
    ) -> List[List[TopologyEdge]]:
        """Find simple directed paths between two assets up to max_depth."""
        out_adj, _ = self.build_adjacency(all_edges)
        paths: List[List[TopologyEdge]] = []

        # Queue contains (current_node_id, path_of_edges, visited_nodes)
        queue: deque[Tuple[str, List[TopologyEdge], Set[str]]] = deque([(source_id, [], {source_id})])

        while queue:
            curr, path, visited = queue.popleft()
            if curr == target_id and path:
                paths.append(path)
                if len(paths) >= 10:  # Bound path count
                    break
                continue

            if len(path) >= max_depth:
                continue

            for edge in out_adj.get(curr, []):
                nxt = edge.target_id if edge.source_id == curr else edge.source_id
                if nxt not in visited:
                    queue.append((nxt, path + [edge], visited | {nxt}))

        return paths

    @staticmethod
    def calculate_centrality(
        nodes: List[TopologyNode],
        edges: List[TopologyEdge],
    ) -> Dict[str, Dict[str, Any]]:
        """Calculate in-degree, out-degree, total degree, and flag hub infrastructure."""
        stats: Dict[str, Dict[str, Any]] = {}
        for n in nodes:
            stats[n.id] = {
                "in_degree": 0,
                "out_degree": 0,
                "total_degree": 0,
                "entity_type": n.entity_type,
                "label": n.label,
                "is_hub": False,
            }

        for e in edges:
            if e.source_id in stats:
                stats[e.source_id]["out_degree"] += 1
                stats[e.source_id]["total_degree"] += 1
            if e.target_id in stats:
                stats[e.target_id]["in_degree"] += 1
                stats[e.target_id]["total_degree"] += 1

        # Determine hub status (nodes with high degree relative to average)
        if stats:
            avg_deg = sum(s["total_degree"] for s in stats.values()) / len(stats)
            threshold = max(3, avg_deg * 2.0)
            for s in stats.values():
                if s["total_degree"] >= threshold:
                    s["is_hub"] = True

        return stats


# Singleton instance
topology_graph_engine = TopologyGraphEngine()
