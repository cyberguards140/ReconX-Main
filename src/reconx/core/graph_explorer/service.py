"""
ReconX Stage 46 — Master Attack Surface Relationship Visualization & Graph Explorer Service.
"""

from __future__ import annotations

import threading
import time
from typing import Any, Dict, List, Optional

from reconx.core.graph_explorer.adapters import UnifiedGraphDataSource
from reconx.core.graph_explorer.catalogue import (
    GRAPH_EXPLORER_PROFILES,
    MANDATORY_GRAPH_GUARDS,
    get_stage46_parameter_schema,
    resolve_graph_config,
)
from reconx.core.graph_explorer.exporter import GraphExporter
from reconx.core.graph_explorer.history_bridge import GraphHistoryBridge
from reconx.core.graph_explorer.models import (
    ClusterByMode,
    EdgeEvidenceState,
    EvidenceTrailDetail,
    GraphAnnotation,
    GraphEdge,
    GraphFilterSpec,
    GraphLayoutType,
    GraphNode,
    GraphProjectionType,
    SavedGraphView,
)
from reconx.core.graph_explorer.persistence import GraphVisualizationRepository
from reconx.core.graph_explorer.projections import GraphProjectionEngine
from reconx.core.graph_explorer.security import (
    sanitize_scope,
    sanitize_workspace_id,
    validate_graph_id,
    verify_scope_isolation,
)
from reconx.core.graph_explorer.traversal import GraphTraversalAndLayoutEngine


class GraphExplorerService:
    """Orchestrates unified graph projections, evidence inspection, bounded traversal, paths, history, views & exports."""

    def __init__(self, repository: Optional[GraphVisualizationRepository] = None) -> None:
        self._repository = repository
        self._repo_lock = threading.Lock()

    @property
    def repository(self) -> GraphVisualizationRepository:
        with self._repo_lock:
            if self._repository is None:
                self._repository = GraphVisualizationRepository()
            return self._repository

    @repository.setter
    def repository(self, value: GraphVisualizationRepository) -> None:
        self._repository = value

    def _load(
        self,
        *,
        workspace_id: str,
        target_scope: Optional[str] = None,
        snapshot_id: Optional[str] = None,
        enable_stage44: bool = True,
        enable_stage7_fallback: bool = True,
        enable_stage22_merge: bool = True,
    ) -> tuple[Dict[str, GraphNode], Dict[str, GraphEdge], Dict[str, Any]]:
        if snapshot_id:
            snap_bundle = GraphHistoryBridge.get_snapshot_graph(
                engine=self.repository._engine,
                snapshot_id=snapshot_id,
                workspace_id=workspace_id,
            )
            nodes = {n.graph_id: n for n in snap_bundle["nodes"]}
            edges = {e.relationship_id: e for e in snap_bundle["edges"]}
            aux: Dict[str, Any] = {
                "evidence_by_rel": {},
                "conflicts_by_rel": {},
                "source_layers": ["stage45_snapshot"],
                "snapshot_meta": {
                    "snapshot_id": snap_bundle["snapshot_id"],
                    "completeness_state": snap_bundle["completeness_state"],
                    "collection_interval": snap_bundle["collection_interval"],
                },
            }
            return nodes, edges, aux

        return UnifiedGraphDataSource.load_unified_graph(
            engine=self.repository._engine,
            workspace_id=workspace_id,
            target_scope=target_scope,
            enable_stage44=enable_stage44,
            enable_stage7_fallback=enable_stage7_fallback,
            enable_stage22_merge=enable_stage22_merge,
        )

    def get_overview(self, workspace_id: str = "default", target_scope: Optional[str] = None) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        nodes, edges, aux = self._load(workspace_id=ws, target_scope=target_scope)
        snaps = GraphHistoryBridge.list_snapshots(self.repository._engine, workspace_id=ws, limit=50)
        rel_cats: Dict[str, int] = {}
        ev_backed = 0
        inferred = 0
        conflicting = 0
        last_ts = None

        for e in edges.values():
            rel_cats[e.category] = rel_cats.get(e.category, 0) + 1
            if e.evidence_references or e.source_provenance:
                ev_backed += 1
            if e.evidence_state in (EdgeEvidenceState.INFERRED, EdgeEvidenceState.PROBABLE, EdgeEvidenceState.HYPOTHETICAL):
                inferred += 1
            if e.has_conflicts or e.evidence_state == EdgeEvidenceState.CONFLICTING:
                conflicting += 1
            if e.last_observed and (not last_ts or e.last_observed > last_ts):
                last_ts = e.last_observed

        canon_cnt = sum(1 for n in nodes.values() if n.canonical_id)
        hist_nodes = sum(int(s.get("entity_count") or 0) for s in snaps)
        hist_edges = sum(int(s.get("relationship_count") or 0) for s in snaps)
        views = self.repository.list_views(workspace_id=ws, limit=200)
        anns = self.repository.list_annotations(workspace_id=ws, limit=200)

        return {
            "workspace_id": ws,
            "target_scope": target_scope or "default",
            "canonical_entities": canon_cnt,
            "graph_nodes": len(nodes),
            "relationships": len(edges),
            "relationship_categories": rel_cats,
            "evidence_backed_relationships": ev_backed,
            "inferred_relationships": inferred,
            "conflicting_relationships": conflicting,
            "historical_snapshots": len(snaps),
            "historical_nodes": hist_nodes,
            "historical_edges": hist_edges,
            "saved_views_count": len(views),
            "annotations_count": len(anns),
            "last_graph_update": last_ts.isoformat() if last_ts else None,
            "available_projections": [p.value for p in GraphProjectionType],
            "available_layouts": [l.value for l in GraphLayoutType],
            "source_layers": aux.get("source_layers", []),
        }

    def query_graph(
        self,
        *,
        workspace_id: str = "default",
        profile: Optional[str] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        filter_spec: Optional[GraphFilterSpec] = None,
        actor: str = "operator",
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        ws = sanitize_workspace_id(workspace_id)
        ov = dict(explicit_overrides or {})
        ov["workspace_id"] = ws
        persisted = self.repository.load_preferences(ws, "explorer_defaults")
        cfg, resolved_flags, cfg_warnings = resolve_graph_config(
            profile=profile,
            explicit_overrides=ov,
            persisted_config=persisted if cfg_use_persisted(ov) else None,
        )

        # Build effective FilterSpec inheriting explicit/config toggles cleanly
        flt = filter_spec.model_copy(deep=True) if filter_spec else GraphFilterSpec(
            workspace_id=ws,
            target_scope=cfg.target_scope if cfg.target_scope != "default" else None,
            projection=GraphProjectionType(cfg.projection),
            layout=GraphLayoutType(cfg.layout),
            cluster_by=ClusterByMode(cfg.cluster_by),
            max_depth=cfg.max_depth,
            max_nodes=cfg.max_nodes,
            max_edges=cfg.max_edges,
            min_confidence=cfg.min_confidence,
            max_confidence=cfg.max_confidence,
            search_query=cfg.search_query or None,
            node_types=[x.strip() for x in cfg.node_types.split(",") if x.strip() and x.strip() != "all"],
            relationship_types=[x.strip() for x in cfg.relationship_types.split(",") if x.strip() and x.strip() != "all"],
            source_tools=[x.strip() for x in cfg.source_filter.split(",") if x.strip()],
            snapshot_id=cfg.snapshot_id or None,
            include_tool_ecosystem=cfg.include_tool_ecosystem,
            include_inferred=cfg.include_inferred,
            include_unverified=cfg.include_unverified,
            include_historical_unobserved=cfg.include_no_longer_observed,
        )
        flt.workspace_id = ws

        if flt.seed_id:
            validate_graph_id(flt.seed_id, "seed_id")
        if flt.snapshot_id:
            validate_graph_id(flt.snapshot_id, "snapshot_id")

        all_nodes, all_edges, aux = self._load(
            workspace_id=ws,
            target_scope=flt.target_scope,
            snapshot_id=flt.snapshot_id,
            enable_stage44=cfg.enable_stage44_correlation,
            enable_stage7_fallback=cfg.enable_stage7_fallback,
            enable_stage22_merge=cfg.enable_stage22_merge,
        )

        proj_nodes, proj_edges, proj_warnings = GraphProjectionEngine.filter_and_project(
            nodes=all_nodes,
            edges=all_edges,
            flt=flt,
            aux=aux,
        )

        vis_nodes, vis_edges, truncated = GraphTraversalAndLayoutEngine.expand_neighbors(
            nodes=proj_nodes,
            edges=proj_edges,
            seed_id=flt.seed_id,
            direction=flt.direction,
            max_depth=flt.max_depth,
            max_nodes=flt.max_nodes,
            max_edges=flt.max_edges,
        )

        clusters = []
        if cfg.enable_clustering or flt.cluster_by != ClusterByMode.NONE:
            cmode = flt.cluster_by if flt.cluster_by != ClusterByMode.NONE else ClusterByMode.ROOT_DOMAIN
            clusters = GraphTraversalAndLayoutEngine.cluster_nodes(nodes=vis_nodes, edges=vis_edges, mode=cmode)

        GraphTraversalAndLayoutEngine.compute_layout(
            nodes=vis_nodes,
            edges=vis_edges,
            layout=flt.layout,
        )

        # Strip non-color cues if explicitly disabled (strict parity with parameter toggle)
        if not cfg.show_non_color_indicators:
            for e in vis_edges:
                e.visual_badge = ""
        if not cfg.show_node_labels:
            for n in vis_nodes:
                n.display_label = ""

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if cfg.audit_graph_queries:
            self.repository.record_query_audit(
                workspace_id=ws,
                target_scope=flt.target_scope or "default",
                action="query_graph",
                actor=actor,
                projection=flt.projection.value,
                seed_id=flt.seed_id,
                depth=flt.max_depth,
                node_count=len(vis_nodes),
                edge_count=len(vis_edges),
                truncated=truncated,
                elapsed_ms=elapsed_ms,
            )

        warnings = list(cfg_warnings) + list(proj_warnings)
        if truncated:
            warnings.append(f"Graph bounded to <= {flt.max_nodes} nodes / <= {flt.max_edges} edges; narrow filter or use seed expansion.")

        return {
            "workspace_id": ws,
            "target_scope": flt.target_scope or "default",
            "projection": flt.projection.value,
            "layout": flt.layout.value,
            "profile": cfg.profile,
            "depth_limit": flt.max_depth,
            "truncated": truncated,
            "warnings": warnings,
            "source_layers": aux.get("source_layers", []),
            "snapshot_meta": aux.get("snapshot_meta"),
            "nodes_count": len(vis_nodes),
            "edges_count": len(vis_edges),
            "clusters_count": len(clusters),
            "nodes": [n.model_dump(mode="json") for n in vis_nodes],
            "edges": [e.model_dump(mode="json") for e in vis_edges],
            "clusters": [c.model_dump(mode="json") for c in clusters],
            "elapsed_ms": round(elapsed_ms, 2),
        }

    def search_nodes(
        self,
        *,
        query: str,
        workspace_id: str = "default",
        target_scope: Optional[str] = None,
        limit: int = 50,
    ) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        q = (query or "").strip().lower()
        nodes, edges, _ = self._load(workspace_id=ws, target_scope=target_scope)
        matches: List[GraphNode] = []
        for n in nodes.values():
            if target_scope and target_scope not in ("default", "all") and n.target_scope not in (target_scope, "default", ""):
                continue
            hay = f"{n.graph_id} {n.canonical_id or ''} {n.display_label} {n.entity_type} {n.normalized_identity} {n.metadata}".lower()
            if not q or q in hay:
                matches.append(n)
        matches.sort(key=lambda x: (-x.relationship_count, -x.confidence_score, x.display_label))
        trimmed = matches[:max(1, min(limit, 500))]
        matched_ids = {m.graph_id for m in trimmed}
        neighbor_edges = [e.model_dump(mode="json") for e in edges.values() if e.source_id in matched_ids or e.target_id in matched_ids]
        return {
            "workspace_id": ws,
            "query": query,
            "total": len(matches),
            "items": [m.model_dump(mode="json") for m in trimmed],
            "context_edges": neighbor_edges[:500],
        }

    def inspect_node(self, node_id: str, *, workspace_id: str = "default", target_scope: Optional[str] = None) -> Dict[str, Any]:
        nid = validate_graph_id(node_id, "node_id")
        ws = sanitize_workspace_id(workspace_id)
        nodes, edges, _ = self._load(workspace_id=ws, target_scope=None)
        node = nodes.get(nid)
        if not node:
            for item in nodes.values():
                if (item.canonical_id or "").lower() == nid.lower() or item.display_label.lower() == nid.lower():
                    node = item
                    break
        if not node:
            raise KeyError(f"Graph node '{nid}' not found in workspace '{ws}'.")
        verify_scope_isolation(requested_workspace=ws, record_workspace=node.workspace_id, requested_scope=target_scope, record_scope=node.target_scope)
        inc_edges = [e.model_dump(mode="json") for e in edges.values() if e.source_id == node.graph_id or e.target_id == node.graph_id]
        anns = self.repository.list_annotations(workspace_id=ws, target_kind="node", target_ref_id=node.graph_id)
        return {
            "node": node.model_dump(mode="json"),
            "incident_edges_count": len(inc_edges),
            "incident_edges": inc_edges[:200],
            "annotations": [a.model_dump(mode="json") for a in anns],
        }

    def inspect_edge(self, relationship_id: str, *, workspace_id: str = "default", target_scope: Optional[str] = None) -> Dict[str, Any]:
        rid = validate_graph_id(relationship_id, "relationship_id")
        ws = sanitize_workspace_id(workspace_id)
        nodes, edges, aux = self._load(workspace_id=ws, target_scope=None)
        edge = edges.get(rid)
        if not edge:
            raise KeyError(f"Graph edge '{rid}' not found in workspace '{ws}'.")
        src_node = nodes.get(edge.source_id)
        if src_node:
            verify_scope_isolation(requested_workspace=ws, record_workspace=src_node.workspace_id, requested_scope=target_scope, record_scope=src_node.target_scope)

        ev_list = aux.get("evidence_by_rel", {}).get(rid, [])
        cf_list = aux.get("conflicts_by_rel", {}).get(rid, [])
        detail = EvidenceTrailDetail(
            relationship_id=rid,
            relationship_type=edge.relationship_type,
            source_entity=edge.source_label or edge.source_id,
            target_entity=edge.target_label or edge.target_id,
            evidence_state=edge.evidence_state,
            confidence_score=edge.confidence_score,
            source_tools_providers=edge.source_provenance,
            supporting_observations=ev_list,
            contradictory_observations=cf_list,
            first_observed=edge.first_observed,
            last_observed=edge.last_observed,
            rule_id=edge.rule_id,
            rule_version=edge.rule_version,
            explanation=edge.explanation,
        )
        anns = self.repository.list_annotations(workspace_id=ws, target_kind="edge", target_ref_id=rid)
        return {
            "edge": edge.model_dump(mode="json"),
            "evidence_trail": detail.model_dump(mode="json"),
            "annotations": [a.model_dump(mode="json") for a in anns],
        }

    def find_paths(
        self,
        *,
        source_id: str,
        target_id: str,
        workspace_id: str = "default",
        target_scope: Optional[str] = None,
        projection: GraphProjectionType = GraphProjectionType.FULL,
        max_depth: int = 4,
        max_paths: int = 10,
        actor: str = "operator",
    ) -> Dict[str, Any]:
        s_id = validate_graph_id(source_id, "source_id")
        t_id = validate_graph_id(target_id, "target_id")
        ws = sanitize_workspace_id(workspace_id)
        nodes, edges, aux = self._load(workspace_id=ws, target_scope=target_scope)
        flt = GraphFilterSpec(workspace_id=ws, target_scope=target_scope, projection=projection)
        p_nodes, p_edges, _ = GraphProjectionEngine.filter_and_project(nodes=nodes, edges=edges, flt=flt, aux=aux)
        paths, truncated = GraphTraversalAndLayoutEngine.find_paths(
            nodes=p_nodes,
            edges=p_edges,
            source_id=s_id,
            target_id=t_id,
            max_depth=max_depth,
            max_paths=max_paths,
        )
        self.repository.record_query_audit(
            workspace_id=ws,
            target_scope=target_scope or "default",
            action="find_paths",
            actor=actor,
            projection=projection.value,
            seed_id=f"{s_id}->{t_id}",
            depth=max_depth,
            node_count=len(p_nodes),
            edge_count=len(paths),
            truncated=truncated,
            elapsed_ms=0.0,
        )
        return {
            "workspace_id": ws,
            "source_id": s_id,
            "target_id": t_id,
            "paths_found": len(paths),
            "truncated": truncated,
            "paths": [p.model_dump(mode="json") for p in paths],
        }

    def validate_graph_consistency(self, workspace_id: str = "default", target_scope: Optional[str] = None) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        nodes, edges, aux = self._load(workspace_id=ws, target_scope=target_scope)
        orphan_edges = [e.relationship_id for e in edges.values() if e.source_id not in nodes or e.target_id not in nodes]
        untraced_edges = [e.relationship_id for e in edges.values() if not e.source_provenance and not e.evidence_references and not e.explanation]
        cross_scope = []
        if target_scope and target_scope not in ("default", "all"):
            sc = sanitize_scope(target_scope)
            cross_scope = [n.graph_id for n in nodes.values() if n.target_scope not in (sc, "default", "")]
        return {
            "workspace_id": ws,
            "target_scope": target_scope or "default",
            "nodes_checked": len(nodes),
            "edges_checked": len(edges),
            "orphan_edges_count": len(orphan_edges),
            "untraced_edges_count": len(untraced_edges),
            "cross_scope_nodes_count": len(cross_scope),
            "valid": (len(orphan_edges) == 0 and len(cross_scope) == 0),
            "source_layers": aux.get("source_layers", []),
        }

    # Historical Graph Integration (Stage 45)
    def list_historical_snapshots(self, workspace_id: str = "default", limit: int = 100) -> List[Dict[str, Any]]:
        return GraphHistoryBridge.list_snapshots(self.repository._engine, workspace_id=workspace_id, limit=limit)

    def get_historical_graph(self, snapshot_id: str, workspace_id: str = "default", layout: GraphLayoutType = GraphLayoutType.HIERARCHICAL) -> Dict[str, Any]:
        bundle = GraphHistoryBridge.get_snapshot_graph(engine=self.repository._engine, snapshot_id=snapshot_id, workspace_id=workspace_id)
        GraphTraversalAndLayoutEngine.compute_layout(nodes=bundle["nodes"], edges=bundle["edges"], layout=layout)
        bundle["nodes"] = [n.model_dump(mode="json") for n in bundle["nodes"]]
        bundle["edges"] = [e.model_dump(mode="json") for e in bundle["edges"]]
        return bundle

    def compare_historical_graphs(
        self,
        *,
        workspace_id: str = "default",
        comparison_id: Optional[str] = None,
        baseline_snapshot_id: Optional[str] = None,
        current_snapshot_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        return GraphHistoryBridge.compare_graphs(
            engine=self.repository._engine,
            workspace_id=workspace_id,
            comparison_id=comparison_id,
            baseline_snapshot_id=baseline_snapshot_id,
            current_snapshot_id=current_snapshot_id,
        )

    # Saved Views, Annotations, Preferences & Exports
    def save_view(self, view: SavedGraphView) -> SavedGraphView:
        return self.repository.save_view(view)

    def list_views(self, workspace_id: str = "default", target_scope: Optional[str] = None) -> List[SavedGraphView]:
        return self.repository.list_views(workspace_id=workspace_id, target_scope=target_scope)

    def get_view(self, view_id: str, workspace_id: str = "default") -> Optional[SavedGraphView]:
        return self.repository.get_view(view_id, workspace_id=workspace_id)

    def delete_view(self, view_id: str, workspace_id: str = "default") -> bool:
        return self.repository.delete_view(view_id, workspace_id=workspace_id)

    def add_annotation(self, ann: GraphAnnotation) -> GraphAnnotation:
        return self.repository.add_annotation(ann)

    def list_annotations(self, workspace_id: str = "default", target_kind: Optional[str] = None, target_ref_id: Optional[str] = None) -> List[GraphAnnotation]:
        return self.repository.list_annotations(workspace_id=workspace_id, target_kind=target_kind, target_ref_id=target_ref_id)

    def delete_annotation(self, ann_id: str, workspace_id: str = "default") -> bool:
        return self.repository.delete_annotation(ann_id, workspace_id=workspace_id)

    def export_graph(
        self,
        *,
        workspace_id: str = "default",
        target_scope: Optional[str] = None,
        projection: GraphProjectionType = GraphProjectionType.FULL,
        fmt: str = "json",
        max_records: int = 2500,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        actor: str = "operator",
    ) -> str:
        ov = dict(explicit_overrides or {})
        ov["workspace_id"] = workspace_id
        cfg, _, _ = resolve_graph_config(explicit_overrides=ov)
        fmt_l = fmt.strip().lower()
        fmt_checks = {
            "json": cfg.output_json,
            "csv_nodes": cfg.output_csv,
            "csv_edges": cfg.output_csv,
            "csv": cfg.output_csv,
            "graphml": cfg.output_graphml,
            "markdown": cfg.output_markdown,
            "md": cfg.output_markdown,
            "html": cfg.output_html,
        }
        if not fmt_checks.get(fmt_l, True):
            raise ValueError(f"Export format '{fmt}' is explicitly disabled by configuration.")

        qres = self.query_graph(
            workspace_id=workspace_id,
            explicit_overrides={**ov, "projection": projection.value, "max_nodes": 500, "max_edges": 1500},
            actor=actor,
        )
        nodes = [GraphNode(**n) for n in qres["nodes"]]
        edges = [GraphEdge(**e) for e in qres["edges"]]
        out = GraphExporter.export(
            nodes=nodes,
            edges=edges,
            projection=projection.value,
            workspace_id=sanitize_workspace_id(workspace_id),
            target_scope=target_scope or "default",
            filters=ov,
            fmt=fmt,
            max_records=max_records,
        )
        self.repository.record_export(
            workspace_id=workspace_id,
            target_scope=target_scope or "default",
            projection=projection.value,
            fmt=fmt_l,
            node_count=len(nodes),
            edge_count=len(edges),
            created_by=actor,
        )
        return out


def cfg_use_persisted(ov: Dict[str, Any]) -> bool:
    return ov.get("persist_layout_prefs", True) is not False


graph_explorer_service = GraphExplorerService()
