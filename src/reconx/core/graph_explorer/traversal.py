"""
ReconX Stage 46 — Bounded Graph Traversal, Relationship Path Explorer,
Controlled Clustering & Deterministic Visual Layouts.
"""

from __future__ import annotations

from collections import deque
import math
from typing import Any, Dict, List, Optional, Set, Tuple

from reconx.core.graph_explorer.models import (
    ClusterByMode,
    GraphCluster,
    GraphEdge,
    GraphLayoutType,
    GraphNode,
    GraphPathHop,
    GraphPathResult,
    NodeCategory,
)
from reconx.core.graph_explorer.security import clamp_explorer_bounds, stable_graph_digest


class GraphTraversalAndLayoutEngine:
    """Bounded neighborhood BFS, multi-hop path discovery, clustering and non-destructive layouts."""

    @staticmethod
    def expand_neighbors(
        *,
        nodes: List[GraphNode],
        edges: List[GraphEdge],
        seed_id: Optional[str] = None,
        direction: str = "both",
        max_depth: int = 2,
        max_nodes: int = 250,
        max_edges: int = 600,
    ) -> Tuple[List[GraphNode], List[GraphEdge], bool]:
        d_lim, n_lim, e_lim, _, _ = clamp_explorer_bounds(max_depth, max_nodes, max_edges)
        node_map = {n.graph_id: n for n in nodes}
        adj: Dict[str, List[Tuple[GraphEdge, str]]] = {}

        dir_l = (direction or "both").strip().lower()
        for e in edges:
            if e.source_id not in node_map or e.target_id not in node_map:
                continue
            if dir_l in ("both", "out"):
                adj.setdefault(e.source_id, []).append((e, e.target_id))
            if dir_l in ("both", "in") or e.direction in ("undirected", "bidirectional"):
                adj.setdefault(e.target_id, []).append((e, e.source_id))

        resolved_seed: Optional[str] = None
        if seed_id:
            sl = seed_id.strip().lower()
            for nid, nd in node_map.items():
                if nid.lower() == sl or (nd.canonical_id or "").lower() == sl or nd.display_label.lower() == sl:
                    resolved_seed = nid
                    break
            if not resolved_seed:
                return [], [], False

        sel_nodes: Dict[str, GraphNode] = {}
        sel_edges: Dict[str, GraphEdge] = {}
        truncated = False

        if resolved_seed:
            sel_nodes[resolved_seed] = node_map[resolved_seed]
            q: deque[Tuple[str, int]] = deque([(resolved_seed, 0)])
            while q:
                cur, depth = q.popleft()
                if depth >= d_lim:
                    continue
                for edge, nbr in adj.get(cur, []):
                    if len(sel_edges) >= e_lim or len(sel_nodes) >= n_lim:
                        truncated = True
                        break
                    sel_edges[edge.relationship_id] = edge
                    if nbr not in sel_nodes:
                        if len(sel_nodes) >= n_lim:
                            truncated = True
                            continue
                        sel_nodes[nbr] = node_map[nbr]
                        q.append((nbr, depth + 1))
        else:
            # Bounded top-degree / high-confidence subgraph selection
            ranked_edges = sorted(edges, key=lambda x: (-x.confidence_score, x.relationship_id))
            for edge in ranked_edges:
                if edge.source_id not in node_map or edge.target_id not in node_map:
                    continue
                if len(sel_edges) >= e_lim or len(sel_nodes) >= n_lim:
                    truncated = True
                    break
                sel_edges[edge.relationship_id] = edge
                for nid in (edge.source_id, edge.target_id):
                    if nid not in sel_nodes and len(sel_nodes) < n_lim:
                        sel_nodes[nid] = node_map[nid]
            if len(sel_nodes) < min(len(nodes), n_lim):
                for n in nodes:
                    if len(sel_nodes) >= n_lim:
                        truncated = True
                        break
                    sel_nodes.setdefault(n.graph_id, n)

        return list(sel_nodes.values()), list(sel_edges.values()), truncated

    @staticmethod
    def find_paths(
        *,
        nodes: List[GraphNode],
        edges: List[GraphEdge],
        source_id: str,
        target_id: str,
        max_depth: int = 4,
        max_paths: int = 10,
    ) -> Tuple[List[GraphPathResult], bool]:
        _, _, _, p_depth, p_lim = clamp_explorer_bounds(2, 250, 600, max_depth, max_paths)
        node_map = {n.graph_id: n for n in nodes}

        def _resolve(ident: str) -> Optional[str]:
            il = ident.strip().lower()
            for nid, nd in node_map.items():
                if nid.lower() == il or (nd.canonical_id or "").lower() == il or nd.display_label.lower() == il:
                    return nid
            return None

        src_nid = _resolve(source_id)
        tgt_nid = _resolve(target_id)
        if not src_nid or not tgt_nid:
            return [], False

        adj: Dict[str, List[Tuple[GraphEdge, str]]] = {}
        for e in edges:
            if e.source_id in node_map and e.target_id in node_map:
                adj.setdefault(e.source_id, []).append((e, e.target_id))
                if e.direction in ("undirected", "bidirectional"):
                    adj.setdefault(e.target_id, []).append((e, e.source_id))

        results: List[GraphPathResult] = []
        truncated = False
        q: deque[Tuple[str, List[Tuple[GraphEdge, str, str]]]] = deque([(src_nid, [])])
        visited_states: Set[Tuple[str, int]] = set()

        while q and len(results) < p_lim:
            cur, chain = q.popleft()
            if cur == tgt_nid and chain:
                hops: List[GraphPathHop] = []
                min_c = 1.0
                for idx, (ed, u, v) in enumerate(chain, start=1):
                    min_c = min(min_c, ed.confidence_score)
                    hops.append(GraphPathHop(
                        hop_index=idx,
                        relationship_id=ed.relationship_id,
                        from_id=u,
                        from_label=node_map[u].display_label,
                        to_id=v,
                        to_label=node_map[v].display_label,
                        relationship_type=ed.relationship_type,
                        direction=ed.direction,
                        evidence_state=ed.evidence_state.value,
                        confidence_score=ed.confidence_score,
                        sources=ed.source_provenance,
                    ))
                results.append(GraphPathResult(
                    source_id=src_nid,
                    target_id=tgt_nid,
                    is_direct=(len(hops) == 1),
                    path_length=len(hops),
                    min_confidence=round(min_c, 4),
                    hops=hops,
                ))
                continue
            if len(chain) >= p_depth:
                continue
            used_nodes = {src_nid} | {v for _, _, v in chain}
            for ed, nxt in adj.get(cur, []):
                if nxt in used_nodes:
                    continue
                st = (nxt, len(chain) + 1)
                if len(results) >= p_lim:
                    truncated = True
                    break
                if st not in visited_states or nxt == tgt_nid:
                    visited_states.add(st)
                    q.append((nxt, chain + [(ed, cur, nxt)]))

        results.sort(key=lambda r: (r.path_length, -r.min_confidence))
        return results[:p_lim], truncated

    @staticmethod
    def cluster_nodes(
        *,
        nodes: List[GraphNode],
        edges: List[GraphEdge],
        mode: ClusterByMode,
    ) -> List[GraphCluster]:
        if mode == ClusterByMode.NONE:
            return []

        groups: Dict[str, List[GraphNode]] = {}
        for n in nodes:
            if mode == ClusterByMode.ROOT_DOMAIN:
                parts = n.normalized_identity.split(".")
                key = ".".join(parts[-2:]) if len(parts) >= 2 and not n.entity_type.startswith("ip") else n.entity_type
            elif mode == ClusterByMode.CIDR_ASN:
                key = str(n.metadata.get("asn") or n.metadata.get("cidr") or (n.normalized_identity.rsplit(".", 1)[0] + ".0/24" if "." in n.normalized_identity and n.category == NodeCategory.NETWORK else n.category.value))
            elif mode == ClusterByMode.HOST:
                key = str(n.metadata.get("host") or n.display_label.split(":")[0])
            elif mode == ClusterByMode.APPLICATION:
                key = str(n.metadata.get("application") or n.category.value)
            elif mode == ClusterByMode.API_GROUP:
                key = str(n.metadata.get("api_group") or ("/".join(n.display_label.split("/")[:3]) if "/" in n.display_label else n.entity_type))
            elif mode == ClusterByMode.TECHNOLOGY:
                key = n.entity_type if n.category == NodeCategory.TECHNOLOGY else str(n.metadata.get("technology") or n.category.value)
            elif mode == ClusterByMode.SOURCE:
                key = n.source_references[0] if n.source_references else n.source_layer
            else:
                key = n.category.value
            groups.setdefault(key, []).append(n)

        node_to_grp: Dict[str, str] = {}
        for gkey, members in groups.items():
            cid = f"cl_{stable_graph_digest(f'{mode.value}:{gkey}', 12)}"
            for m in members:
                m.cluster_id = cid
                node_to_grp[m.graph_id] = cid

        clusters: List[GraphCluster] = []
        for gkey, members in sorted(groups.items(), key=lambda x: (-len(x[1]), x[0])):
            cid = f"cl_{stable_graph_digest(f'{mode.value}:{gkey}', 12)}"
            mids = {m.graph_id for m in members}
            etypes: Dict[str, int] = {}
            for m in members:
                etypes[m.entity_type] = etypes.get(m.entity_type, 0) + 1
            int_cnt = sum(1 for e in edges if e.source_id in mids and e.target_id in mids)
            ext_cnt = sum(1 for e in edges if (e.source_id in mids) ^ (e.target_id in mids))
            clusters.append(GraphCluster(
                cluster_id=cid,
                cluster_by=mode,
                label=gkey,
                member_count=len(members),
                member_ids=sorted(mids),
                entity_types=etypes,
                internal_edges_count=int_cnt,
                external_edges_count=ext_cnt,
            ))
        return clusters

    @staticmethod
    def compute_layout(
        *,
        nodes: List[GraphNode],
        edges: List[GraphEdge],
        layout: GraphLayoutType,
        width: int = 1000,
        height: int = 620,
    ) -> None:
        """Assign deterministic presentation coordinates cleanly without touching underlying intelligence."""
        n_cnt = len(nodes)
        if n_cnt == 0:
            return
        cx, cy = width / 2.0, height / 2.0
        sorted_nodes = sorted(nodes, key=lambda n: (n.category.value, n.graph_id))

        if layout == GraphLayoutType.CIRCULAR:
            r = min(width, height) * 0.38
            for i, node in enumerate(sorted_nodes):
                if node.pinned and node.x is not None and node.y is not None:
                    continue
                ang = (2.0 * math.pi * i) / max(1, n_cnt)
                node.x = round(cx + math.cos(ang) * r, 2)
                node.y = round(cy + math.sin(ang) * r, 2)
            return

        if layout in (GraphLayoutType.HIERARCHICAL, GraphLayoutType.LAYERED, GraphLayoutType.TREE):
            tier_order = {
                NodeCategory.INTELLIGENCE_SOURCE: 0,
                NodeCategory.DOMAIN_DNS: 1,
                NodeCategory.WEB_APPLICATION: 2,
                NodeCategory.TECHNOLOGY: 3,
                NodeCategory.INFRASTRUCTURE: 4,
                NodeCategory.NETWORK: 5,
            }
            by_tier: Dict[int, List[GraphNode]] = {}
            for node in sorted_nodes:
                by_tier.setdefault(tier_order.get(node.category, 2), []).append(node)
            active_tiers = sorted(by_tier.keys())
            for r_idx, t_key in enumerate(active_tiers):
                row_nodes = by_tier[t_key]
                y = 70.0 + (r_idx * ((height - 140.0) / max(1, len(active_tiers) - 1)))
                for c_idx, node in enumerate(row_nodes):
                    if node.pinned and node.x is not None and node.y is not None:
                        continue
                    x = 80.0 + ((c_idx + 1) * ((width - 160.0) / (len(row_nodes) + 1)))
                    node.x = round(x, 2)
                    node.y = round(y, 2)
            return

        if layout == GraphLayoutType.RADIAL:
            max_deg = max((n.relationship_count for n in sorted_nodes), default=1) or 1
            for i, node in enumerate(sorted_nodes):
                if node.pinned and node.x is not None and node.y is not None:
                    continue
                ring = 1.0 - min(0.85, (node.relationship_count / max_deg) * 0.85)
                r = min(width, height) * 0.42 * ring
                ang = (2.0 * math.pi * i) / max(1, n_cnt)
                node.x = round(cx + math.cos(ang) * r, 2)
                node.y = round(cy + math.sin(ang) * r, 2)
            return

        # Deterministic spring/force-directed (bounded 12 iterations cleanly)
        pos: Dict[str, Tuple[float, float]] = {}
        r0 = min(width, height) * 0.36
        for i, node in enumerate(sorted_nodes):
            ang = (2.0 * math.pi * i) / max(1, n_cnt)
            pos[node.graph_id] = (cx + math.cos(ang) * r0, cy + math.sin(ang) * r0)

        node_ids = [n.graph_id for n in sorted_nodes]
        for _ in range(12):
            disp: Dict[str, List[float]] = {nid: [0.0, 0.0] for nid in node_ids}
            # Edge attraction
            for e in edges:
                if e.source_id in pos and e.target_id in pos:
                    x1, y1 = pos[e.source_id]
                    x2, y2 = pos[e.target_id]
                    dx, dy = x2 - x1, y2 - y1
                    dist = max(1.0, math.hypot(dx, dy))
                    pull = (dist - 120.0) * 0.04
                    fx, fy = (dx / dist) * pull, (dy / dist) * pull
                    disp[e.source_id][0] += fx
                    disp[e.source_id][1] += fy
                    disp[e.target_id][0] -= fx
                    disp[e.target_id][1] -= fy
            # Gentle gravity toward center + clamp
            for nid in node_ids:
                x, y = pos[nid]
                gx, gy = (cx - x) * 0.02, (cy - y) * 0.02
                nx = max(45.0, min(width - 45.0, x + disp[nid][0] + gx))
                ny = max(45.0, min(height - 45.0, y + disp[nid][1] + gy))
                pos[nid] = (nx, ny)

        for node in sorted_nodes:
            if node.pinned and node.x is not None and node.y is not None:
                continue
            node.x = round(pos[node.graph_id][0], 2)
            node.y = round(pos[node.graph_id][1], 2)
