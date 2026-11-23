"""
ReconX Stage 22 — Topology History Tracker & Graph Comparison.
Captures topology snapshots, detects state deltas over time, and computes
added/removed infrastructure nodes and relationship edges.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.topology.models import (
    TopologyComparison,
    TopologyEdge,
    TopologyNode,
    TopologyView,
)

logger = logging.getLogger(__name__)


class TopologyHistoryTracker:
    """Tracks historical topology snapshots and calculates asset/relationship evolution deltas."""

    def __init__(self) -> None:
        # In-memory snapshot cache keyed by target: List[Tuple[datetime, TopologyView]]
        self._history: Dict[str, List[Tuple[datetime, TopologyView]]] = {}

    def record_snapshot(self, target: str, view: TopologyView) -> None:
        """Store a point-in-time snapshot of a target's topology."""
        key = target.strip().lower()
        if key not in self._history:
            self._history[key] = []
        now = datetime.now(timezone.utc)
        self._history[key].append((now, view))
        # Keep at most 20 historical snapshots per target
        if len(self._history[key]) > 20:
            self._history[key].pop(0)

    def get_history_snapshots(self, target: str) -> List[Tuple[datetime, TopologyView]]:
        """Retrieve all recorded historical snapshots for a target."""
        return self._history.get(target.strip().lower(), [])

    def compare_topologies(
        self,
        target: str,
        baseline_view: Optional[TopologyView],
        current_view: TopologyView,
    ) -> TopologyComparison:
        """
        Compare current topology against a baseline to detect added/removed nodes and edges.
        """
        now = datetime.now(timezone.utc)
        if not baseline_view:
            return TopologyComparison(
                target=target,
                baseline_timestamp=None,
                current_timestamp=now,
                added_nodes_count=len(current_view.nodes),
                removed_nodes_count=0,
                added_edges_count=len(current_view.edges),
                removed_edges_count=0,
                added_nodes=list(current_view.nodes),
                removed_nodes=[],
                added_edges=list(current_view.edges),
                removed_edges=[],
                summary=f"Initial topology baseline established with {len(current_view.nodes)} nodes and {len(current_view.edges)} edges.",
            )

        base_nodes_map = {n.id: n for n in baseline_view.nodes}
        curr_nodes_map = {n.id: n for n in current_view.nodes}

        base_edges_map = {e.id: e for e in baseline_view.edges}
        curr_edges_map = {e.id: e for e in current_view.edges}

        # Node deltas
        added_node_ids = set(curr_nodes_map.keys()) - set(base_nodes_map.keys())
        removed_node_ids = set(base_nodes_map.keys()) - set(curr_nodes_map.keys())

        added_nodes = [curr_nodes_map[nid] for nid in added_node_ids]
        removed_nodes = [base_nodes_map[nid] for nid in removed_node_ids]

        # Edge deltas
        added_edge_ids = set(curr_edges_map.keys()) - set(base_edges_map.keys())
        removed_edge_ids = set(base_edges_map.keys()) - set(curr_edges_map.keys())

        added_edges = [curr_edges_map[eid] for eid in added_edge_ids]
        removed_edges = [base_edges_map[eid] for eid in removed_edge_ids]

        # Summary text
        summary_parts = []
        if added_nodes:
            summary_parts.append(f"+{len(added_nodes)} new assets discovered")
        if removed_nodes:
            summary_parts.append(f"-{len(removed_nodes)} assets no longer observed")
        if added_edges:
            summary_parts.append(f"+{len(added_edges)} new relationships observed")
        if removed_edges:
            summary_parts.append(f"-{len(removed_edges)} relationships removed")

        summary = "; ".join(summary_parts) if summary_parts else "No topological changes detected."

        return TopologyComparison(
            target=target,
            baseline_timestamp=baseline_view.generated_at,
            current_timestamp=now,
            added_nodes_count=len(added_nodes),
            removed_nodes_count=len(removed_nodes),
            added_edges_count=len(added_edges),
            removed_edges_count=len(removed_edges),
            added_nodes=added_nodes,
            removed_nodes=removed_nodes,
            added_edges=added_edges,
            removed_edges=removed_edges,
            summary=summary,
        )


# Singleton instance
topology_history_tracker = TopologyHistoryTracker()
