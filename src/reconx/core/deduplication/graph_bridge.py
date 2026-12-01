"""
ReconX Stage 43 — Stage 22 / Stage 7 Relationship Graph Reconciliation Bridge.

Reconciles canonical entity aliases onto graph edges WITHOUT ever merging distinct
relationship semantics (`hosts`, `resolves_to`, `references`, `uses`, `communicates_with`)
or losing multi-source evidence references.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional, Tuple

from reconx.core.deduplication.models import GraphReconcileReference


class DedupGraphBridge:
    """Maintains edge identity integrity when entities are consolidated or rolled back."""

    @staticmethod
    def reconcile_edges(
        *,
        workspace_id: str,
        raw_edges: Iterable[Dict[str, Any]],
        alias_to_survivor: Optional[Dict[str, str]] = None,
    ) -> List[GraphReconcileReference]:
        """
        Deduplicate semantically identical graph edges where `(source_canonical_id,
        target_canonical_id, relationship_type, direction, context_key)` match,
        while accumulating ALL independent evidence references cleanly.
        Distinct relationship types between identical nodes remain separate!
        """
        amap = alias_to_survivor or {}
        grouped: Dict[Tuple[str, str, str, str, str], GraphReconcileReference] = {}

        for edge in raw_edges:
            src_raw = str(edge.get("source_canonical_id") or edge.get("source_id") or "").strip()
            tgt_raw = str(edge.get("target_canonical_id") or edge.get("target_id") or "").strip()
            if not src_raw or not tgt_raw:
                continue
            src = amap.get(src_raw, src_raw)
            tgt = amap.get(tgt_raw, tgt_raw)
            rel_type = str(edge.get("relationship_type") or "RELATED_TO").strip().upper()
            direction = str(edge.get("direction") or edge.get("directionality") or "DIRECTED").strip().upper()
            ctx = str(edge.get("context_key") or edge.get("context") or "default").strip().lower()
            node_id = str(edge.get("graph_node_id") or src)

            ev_list: List[str] = []
            if edge.get("evidence_ref"):
                ev_list.append(str(edge["evidence_ref"]))
            if isinstance(edge.get("evidence_refs"), list):
                ev_list.extend(str(x) for x in edge["evidence_refs"] if x)

            k = (src, tgt, rel_type, direction, ctx)
            if k not in grouped:
                grouped[k] = GraphReconcileReference(
                    workspace_id=workspace_id,
                    canonical_id=src,
                    graph_node_id=node_id,
                    source_canonical_id=src,
                    target_canonical_id=tgt,
                    relationship_type=rel_type,
                    direction=direction,
                    context_key=ctx,
                    evidence_refs=sorted(set(ev_list)),
                    last_reconciled_at=datetime.now(timezone.utc),
                )
            else:
                merged_evs = sorted(set(grouped[k].evidence_refs) | set(ev_list))
                grouped[k].evidence_refs = merged_evs
                grouped[k].last_reconciled_at = datetime.now(timezone.utc)

        return list(grouped.values())
