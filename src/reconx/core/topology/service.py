"""
ReconX Stage 22 — Topology Intelligence Master Service.
Orchestrates relationship extraction, graph traversal, specialized view generation,
dependency mapping, historical tracking, and export facilities.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.database.session import async_session_factory
from reconx.core.intelligence.graph import AttackSurfaceGraph
from reconx.core.topology.extraction import (
    RelationshipExtractionEngine,
    relationship_extraction_engine,
)
from reconx.core.topology.graph import (
    TopologyGraphEngine,
    topology_graph_engine,
)
from reconx.core.topology.history import (
    TopologyHistoryTracker,
    topology_history_tracker,
)
from reconx.core.topology.models import (
    InfrastructureDependency,
    TopologyComparison,
    TopologyEdge,
    TopologyGraphQuery,
    TopologyNode,
    TopologyRelationshipType,
    TopologyView,
    TopologyViewType,
)
from reconx.core.topology.topology import (
    InfrastructureTopologyAnalyzer,
    infrastructure_topology_analyzer,
)
from reconx.core.topology.types import (
    RELATIONSHIP_METADATA_CATALOG,
    get_relationship_metadata,
    list_dependency_relationships,
    list_relationships_for_view,
)

logger = logging.getLogger(__name__)


class TopologyIntelligenceService:
    """Master service providing high-level topology queries, views, extraction, and dependency analysis."""

    def __init__(
        self,
        extractor: Optional[RelationshipExtractionEngine] = None,
        graph_engine: Optional[TopologyGraphEngine] = None,
        analyzer: Optional[InfrastructureTopologyAnalyzer] = None,
        history_tracker: Optional[TopologyHistoryTracker] = None,
    ) -> None:
        self.extractor = extractor or relationship_extraction_engine
        self.graph_engine = graph_engine or topology_graph_engine
        self.analyzer = analyzer or infrastructure_topology_analyzer
        self.history_tracker = history_tracker or topology_history_tracker

        # In-memory target topology storage: target -> (List[TopologyNode], List[TopologyEdge])
        self._target_store: Dict[str, Tuple[List[TopologyNode], List[TopologyEdge]]] = {}

    def store_topology(
        self,
        target: str,
        nodes: List[TopologyNode],
        edges: List[TopologyEdge],
    ) -> None:
        """Store or update in-memory topology for a target."""
        key = target.strip().lower()
        if key in self._target_store:
            existing_nodes, existing_edges = self._target_store[key]
            merged_nodes, merged_edges = self.extractor.merge_and_deduplicate(
                existing_nodes + nodes,
                existing_edges + edges,
            )
            self._target_store[key] = (merged_nodes, merged_edges)
        else:
            merged_nodes, merged_edges = self.extractor.merge_and_deduplicate(nodes, edges)
            self._target_store[key] = (merged_nodes, merged_edges)

    def get_raw_elements(self, target: str) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Retrieve stored nodes and edges for target."""
        key = target.strip().lower()
        return self._target_store.get(key, ([], []))

    async def sync_from_database(
        self,
        target: str,
        project_id: str = "default",
        session: Optional[AsyncSession] = None,
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """
        Pull attack surface nodes and edges from Stage 7 database models for this project.
        """
        try:
            if session:
                asg = AttackSurfaceGraph(session)
                data = await asg.get_attack_surface(project_id=project_id, limit=2000)
            else:
                async with async_session_factory() as sess:
                    asg = AttackSurfaceGraph(sess)
                    data = await asg.get_attack_surface(project_id=project_id, limit=2000)

            nodes, edges = self.extractor.extract_from_graph(
                nodes=data.get("nodes", []),
                edges=data.get("edges", []),
                source_tool="db_sync",
            )
            self.store_topology(target, nodes, edges)
            return nodes, edges
        except Exception as e:
            logger.warning("Could not sync topology from database for %s: %s", target, e)
            return self.get_raw_elements(target)

    async def get_topology_view(
        self,
        target: str,
        view_type: TopologyViewType = TopologyViewType.FULL,
        project_id: str = "default",
        session: Optional[AsyncSession] = None,
    ) -> TopologyView:
        """Generate a specialized topology view (Domain, Network, Service, etc.) for a target."""
        nodes, edges = self.get_raw_elements(target)
        if not nodes:
            nodes, edges = await self.sync_from_database(target, project_id=project_id, session=session)

        # If still no nodes, create seed node
        if not nodes:
            seed_type = self.extractor.infer_host_type(target)
            seed_node = self.extractor.get_or_create_node(seed_type, target, label=target)
            nodes = [seed_node]
            edges = []
            self.store_topology(target, nodes, edges)

        if view_type == TopologyViewType.DOMAIN:
            view = self.analyzer.generate_domain_topology(target, nodes, edges)
        elif view_type == TopologyViewType.NETWORK:
            view = self.analyzer.generate_network_topology(target, nodes, edges)
        elif view_type == TopologyViewType.SERVICE:
            view = self.analyzer.generate_service_topology(target, nodes, edges)
        elif view_type == TopologyViewType.CERTIFICATE:
            view = self.analyzer.generate_certificate_topology(target, nodes, edges)
        elif view_type == TopologyViewType.CLOUD:
            view = self.analyzer.generate_cloud_topology(target, nodes, edges)
        elif view_type == TopologyViewType.EMAIL:
            view = self.analyzer.generate_email_topology(target, nodes, edges)
        else:
            view = self.analyzer.generate_full_topology(target, nodes, edges)

        # Record point-in-time snapshot
        self.history_tracker.record_snapshot(target, view)
        return view

    async def query_neighborhood(
        self,
        seed_id: str,
        query: Optional[TopologyGraphQuery] = None,
        target_hint: Optional[str] = None,
    ) -> TopologyView:
        """Execute bounded BFS traversal around a seed asset."""
        target = target_hint or seed_id
        nodes, edges = self.get_raw_elements(target)
        if not nodes:
            nodes, edges = await self.sync_from_database(target)

        return self.graph_engine.traverse_neighborhood(
            seed_id=seed_id,
            all_nodes=nodes,
            all_edges=edges,
            query=query,
        )

    async def get_dependencies(
        self,
        target: str,
        filter_type: Optional[str] = None,
    ) -> List[InfrastructureDependency]:
        """Discover external dependencies and single points of failure for a target."""
        nodes, edges = self.get_raw_elements(target)
        if not nodes:
            nodes, edges = await self.sync_from_database(target)
        return self.analyzer.analyze_dependencies(target, nodes, edges, filter_type=filter_type)

    def compare_history(
        self,
        target: str,
        current_view: Optional[TopologyView] = None,
    ) -> TopologyComparison:
        """Compare current target topology against previous snapshot."""
        snapshots = self.history_tracker.get_history_snapshots(target)
        if not current_view:
            nodes, edges = self.get_raw_elements(target)
            current_view = self.analyzer.generate_full_topology(target, nodes, edges)

        if not snapshots:
            return self.history_tracker.compare_topologies(target, None, current_view)

        # Baseline is previous snapshot
        baseline_time, baseline_view = snapshots[-1]
        return self.history_tracker.compare_topologies(target, baseline_view, current_view)

    @staticmethod
    def get_relationship_catalogue() -> List[Dict[str, Any]]:
        """Return the authoritative catalog of all supported relationship types and metadata."""
        catalog = []
        for rel_type, meta in RELATIONSHIP_METADATA_CATALOG.items():
            catalog.append({
                "relationship_type": rel_type.value,
                "display_name": meta.display_name,
                "description": meta.description,
                "inverse_name": meta.inverse_name,
                "direction": meta.default_direction.value,
                "provenance": meta.default_provenance.value,
                "source_entity_types": meta.source_entity_types,
                "target_entity_types": meta.target_entity_types,
                "views": [v.value for v in meta.views],
                "is_dependency": meta.is_dependency,
            })
        return catalog

    def export_topology(
        self,
        target: str,
        view_type: TopologyViewType = TopologyViewType.FULL,
        export_format: str = "json",
    ) -> Dict[str, Any]:
        """Export target topology in JSON or graph dictionary format."""
        nodes, edges = self.get_raw_elements(target)
        view = self.analyzer.generate_full_topology(target, nodes, edges)
        if view_type != TopologyViewType.FULL:
            view = self.graph_engine.filter_by_view(target, view.nodes, view.edges, view_type)

        data = {
            "target": target,
            "view_type": view.view_type.value,
            "generated_at": view.generated_at.isoformat(),
            "nodes_count": len(view.nodes),
            "edges_count": len(view.edges),
            "type_counts": view.type_counts,
            "relationship_counts": view.relationship_counts,
            "nodes": [n.model_dump(mode="json") for n in view.nodes],
            "edges": [e.model_dump(mode="json") for e in view.edges],
            "dependencies": [d.model_dump(mode="json") for d in view.dependencies],
        }
        return data

    def reconcile_canonical_topology(
        self,
        target: str,
        *,
        workspace_id: str = "default",
        dedup_service_override: Any = None,
    ) -> Dict[str, Any]:
        """Stage 43 bridge: reconcile stored topology edges cleanly while preserving distinct relationship_types."""
        from reconx.core.deduplication.graph_bridge import DedupGraphBridge
        from reconx.core.deduplication.service import dedup_service as _default_svc

        svc = dedup_service_override or _default_svc
        nodes, edges = self.get_raw_elements(target)
        aliases = svc.repository.list_aliases_map(workspace_id)
        refs = DedupGraphBridge.reconcile_edges(
            workspace_id=workspace_id,
            raw_edges=[
                {
                    "source_canonical_id": e.source_id,
                    "target_canonical_id": e.target_id,
                    "relationship_type": e.relationship_type.value,
                    "direction": e.directionality.value,
                    "evidence_ref": e.source_tool,
                }
                for e in edges
            ],
            alias_to_survivor=aliases,
        )
        return {
            "target": target,
            "workspace_id": workspace_id,
            "input_nodes": len(nodes),
            "input_edges": len(edges),
            "reconciled_references": len(refs),
            "references": [r.model_dump(mode="json") for r in refs],
        }

    def correlate_stage22_topology(
        self,
        target: str,
        *,
        workspace_id: str = "default",
        correlation_service_override: Any = None,
    ) -> Dict[str, Any]:
        """Stage 44 bridge: project Stage 44 evidence-backed relationships into Stage 22 topology."""
        from reconx.core.correlation.graph_bridge import CorrelationGraphEngine
        from reconx.core.correlation.service import correlation_service as _default_corr

        svc = correlation_service_override or _default_corr
        rels = list(svc.repository.list_relationships_map(workspace_id).values())
        projected = CorrelationGraphEngine.project_to_stage22_topology(target, rels)
        self.store_topology(target, projected["nodes"], projected["edges"])
        return {
            "target": target,
            "workspace_id": workspace_id,
            "projected_nodes": len(projected["nodes"]),
            "projected_edges": len(projected["edges"]),
        }


# Global singleton instance
topology_service = TopologyIntelligenceService()
