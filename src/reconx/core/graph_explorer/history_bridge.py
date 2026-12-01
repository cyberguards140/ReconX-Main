"""
ReconX Stage 46 — Stage 45 Historical Snapshot & Comparison Bridge for Graph Explorer.

Reconstructs point-in-time historical graphs and renders before/after delta overlays
using exact Stage 45 presence/absence/reappearance classifications without inventing timestamps.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.engine import Engine

from reconx.core.graph_explorer.adapters import (
    _dt,
    _jload,
    classify_edge_visuals,
    infer_node_category,
    infer_rel_category,
)
from reconx.core.graph_explorer.models import EdgeEvidenceState, GraphEdge, GraphNode
from reconx.core.graph_explorer.security import sanitize_graph_label, sanitize_workspace_id, validate_graph_id


class GraphHistoryBridge:
    """Integrates Stage 45 snapshots, comparisons & graph deltas cleanly."""

    @staticmethod
    def list_snapshots(engine: Engine, workspace_id: str = "default", limit: int = 100) -> List[Dict[str, Any]]:
        ws = sanitize_workspace_id(workspace_id)
        with engine.begin() as conn:
            tbls = {r[0] for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()}
            if "hist_snapshots" not in tbls:
                return []
            rows = conn.execute(
                text("""
                    SELECT snapshot_id, target_scope, completeness_state, scope_definition_ref,
                           entity_count, relationship_count, is_reconstructed,
                           collection_started_at, collection_ended_at, created_at
                    FROM hist_snapshots WHERE workspace_id = :ws
                    ORDER BY collection_started_at DESC, created_at DESC LIMIT :lim
                """),
                {"ws": ws, "lim": max(1, min(limit, 500))},
            ).fetchall()
        return [dict(r._mapping) for r in rows]

    @staticmethod
    def get_snapshot_graph(
        *,
        engine: Engine,
        snapshot_id: str,
        workspace_id: str = "default",
    ) -> Dict[str, Any]:
        sid = validate_graph_id(snapshot_id, "snapshot_id")
        ws = sanitize_workspace_id(workspace_id)
        with engine.begin() as conn:
            s_row = conn.execute(
                text("SELECT * FROM hist_snapshots WHERE snapshot_id=:sid AND workspace_id=:ws"),
                {"sid": sid, "ws": ws},
            ).fetchone()
            if not s_row:
                raise KeyError(f"Snapshot '{sid}' not found in workspace '{ws}'.")
            sm = dict(s_row._mapping)
            e_rows = conn.execute(text("SELECT * FROM hist_snapshot_entities WHERE snapshot_id=:sid"), {"sid": sid}).fetchall()
            r_rows = conn.execute(text("SELECT * FROM hist_snapshot_relationships WHERE snapshot_id=:sid"), {"sid": sid}).fetchall()

        nodes: List[GraphNode] = []
        for row in e_rows:
            m = dict(row._mapping)
            cid = str(m["canonical_id"])
            et = str(m["entity_type"]).lower()
            lb = sanitize_graph_label(m["canonical_value"])
            nodes.append(GraphNode(
                graph_id=cid,
                canonical_id=cid,
                entity_type=et,
                category=infer_node_category(et),
                display_label=lb,
                normalized_identity=lb,
                target_scope=str(sm["target_scope"]),
                workspace_id=ws,
                source_layer="stage45_snapshot",
                source_references=[sanitize_graph_label(x, 64) for x in _jload(m.get("source_tools_json"), [])],
                evidence_references=[str(x) for x in _jload(m.get("obs_ref_ids_json"), [])],
                first_observed=_dt(m.get("observed_at")),
                last_observed=_dt(m.get("collected_at")),
                confidence_score=float(m.get("confidence") or 0.85),
                historical_presence_state=str(m.get("presence_state") or "present"),
                metadata=_jload(m.get("attributes_json"), {}),
                aria_label=f"{et} {lb} ({m.get('presence_state')})",
            ))

        node_map = {n.graph_id: n for n in nodes}
        edges: List[GraphEdge] = []
        for row in r_rows:
            m = dict(row._mapping)
            scid = str(m["source_canonical_id"])
            tcid = str(m["target_canonical_id"])
            ep_str = str(m.get("epistemic_class") or "directly_observed").lower()
            try:
                ev_st = EdgeEvidenceState(ep_str)
            except ValueError:
                ev_st = EdgeEvidenceState.UNVERIFIED
            conf = float(m.get("confidence_score") or 0.8)
            lstyle, badge = classify_edge_visuals(ev_st, False, conf)
            edges.append(GraphEdge(
                relationship_id=str(m["relationship_id"]),
                source_id=scid,
                target_id=tcid,
                source_label=node_map[scid].display_label if scid in node_map else scid,
                target_label=node_map[tcid].display_label if tcid in node_map else tcid,
                relationship_type=str(m["relationship_type"]).lower(),
                category=infer_rel_category(str(m["relationship_type"])),
                evidence_state=ev_st,
                confidence_score=conf,
                independent_source_count=int(m.get("independent_source_count") or 1),
                evidence_references=[str(x) for x in _jload(m.get("evidence_refs_json"), [])],
                historical_state=str(m.get("state") or "active"),
                source_layer="stage45_snapshot",
                line_style=lstyle,
                visual_badge=badge,
                aria_label=f"{m['relationship_type']} {badge}",
            ))

        return {
            "snapshot_id": sid,
            "workspace_id": ws,
            "target_scope": sm["target_scope"],
            "completeness_state": sm["completeness_state"],
            "collection_interval": {
                "started_at": str(sm["collection_started_at"]),
                "ended_at": str(sm["collection_ended_at"]),
            },
            "nodes_count": len(nodes),
            "edges_count": len(edges),
            "nodes": nodes,
            "edges": edges,
        }

    @staticmethod
    def compare_graphs(
        *,
        engine: Engine,
        workspace_id: str = "default",
        comparison_id: Optional[str] = None,
        baseline_snapshot_id: Optional[str] = None,
        current_snapshot_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        ws = sanitize_workspace_id(workspace_id)
        with engine.begin() as conn:
            tbls = {r[0] for r in conn.execute(text("SELECT name FROM sqlite_master WHERE type='table'")).fetchall()}
            if "hist_comparisons" not in tbls:
                raise KeyError("Stage 45 comparison tables not present.")
            if comparison_id:
                validate_graph_id(comparison_id, "comparison_id")
                c_row = conn.execute(
                    text("SELECT * FROM hist_comparisons WHERE comparison_id=:cid AND workspace_id=:ws"),
                    {"cid": comparison_id, "ws": ws},
                ).fetchone()
            elif baseline_snapshot_id and current_snapshot_id:
                validate_graph_id(baseline_snapshot_id, "baseline_snapshot_id")
                validate_graph_id(current_snapshot_id, "current_snapshot_id")
                c_row = conn.execute(
                    text("SELECT * FROM hist_comparisons WHERE baseline_snapshot_id=:b AND current_snapshot_id=:c AND workspace_id=:ws ORDER BY compared_at DESC LIMIT 1"),
                    {"b": baseline_snapshot_id, "c": current_snapshot_id, "ws": ws},
                ).fetchone()
            else:
                c_row = conn.execute(
                    text("SELECT * FROM hist_comparisons WHERE workspace_id=:ws ORDER BY compared_at DESC LIMIT 1"),
                    {"ws": ws},
                ).fetchone()

            if not c_row and baseline_snapshot_id and current_snapshot_id:
                # Invoke Stage 45 engine safely (respects strict compatibility/target guards!)
                from reconx.core.evolution import EvolutionRepository, HistoricalEvolutionService

                s45 = HistoricalEvolutionService(repository=EvolutionRepository(engine=engine))
                comp_out = s45.compare_snapshots(
                    workspace_id=ws,
                    baseline_snapshot_id=baseline_snapshot_id,
                    current_snapshot_id=current_snapshot_id,
                    dry_run=True,
                )
                return {
                    "workspace_id": ws,
                    "comparison": comp_out["comparison"],
                    "graph_delta": comp_out["graph_delta"],
                    "changes_count": len(comp_out["changes"]),
                    "changes": comp_out["changes"][:200],
                    "note": "No-longer-observed entities are preserved historically and never marked as deleted.",
                }

            if not c_row:
                raise KeyError("No compatible Stage 45 comparison found in workspace.")
            cm = dict(c_row._mapping)
            gd_row = conn.execute(
                text("SELECT * FROM hist_graph_deltas WHERE comparison_id=:cid AND workspace_id=:ws"),
                {"cid": cm["comparison_id"], "ws": ws},
            ).fetchone()
            ch_rows = conn.execute(
                text("SELECT * FROM hist_change_events WHERE comparison_id=:cid AND workspace_id=:ws LIMIT 500"),
                {"cid": cm["comparison_id"], "ws": ws},
            ).fetchall()

        gdelta: Dict[str, Any] = {}
        if gd_row:
            gm = dict(gd_row._mapping)
            gdelta = {
                "gdelta_id": gm["gdelta_id"],
                "added_nodes": _jload(gm.get("added_nodes_json"), []),
                "no_longer_observed_nodes": _jload(gm.get("no_longer_observed_nodes_json"), []),
                "reappeared_nodes": _jload(gm.get("reappeared_nodes_json"), []),
                "added_edges": _jload(gm.get("added_edges_json"), []),
                "changed_edges": _jload(gm.get("changed_edges_json"), []),
                "no_longer_observed_edges": _jload(gm.get("no_longer_observed_edges_json"), []),
                "restored_edges": _jload(gm.get("restored_edges_json"), []),
            }

        return {
            "workspace_id": ws,
            "comparison": {
                "comparison_id": cm["comparison_id"],
                "baseline_snapshot_id": cm["baseline_snapshot_id"],
                "current_snapshot_id": cm["current_snapshot_id"],
                "compatibility_status": cm["compatibility_status"],
                "completeness_warning": cm.get("completeness_warning"),
                "total_changes": int(cm["total_changes"]),
                "new_assets_count": int(cm["new_assets_count"]),
                "no_longer_observed_count": int(cm["no_longer_observed_count"]),
                "reappeared_count": int(cm["reappeared_count"]),
            },
            "graph_delta": gdelta,
            "changes_count": len(ch_rows),
            "changes": [dict(r._mapping) for r in ch_rows],
            "note": "No-longer-observed entities are preserved historically and never marked as deleted.",
        }
