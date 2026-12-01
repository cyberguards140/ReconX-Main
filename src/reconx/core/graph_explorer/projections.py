"""
ReconX Stage 46 — Specialized Graph Projections & Multi-Facet Filter Engine.

Computes domain-specific views (Domain/Infra, Web App, Network, Technology,
Infrastructure, Intelligence Provenance, Full) directly over shared canonical nodes
and verified relationships without creating separate data stores.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from reconx.core.graph_explorer.models import (
    EdgeEvidenceState,
    GraphEdge,
    GraphFilterSpec,
    GraphNode,
    GraphProjectionType,
    NodeCategory,
)

PROJECTION_EDGE_CATEGORIES: Dict[GraphProjectionType, set[str]] = {
    GraphProjectionType.FULL: {"domain_dns", "network", "web", "javascript_api", "technology", "infrastructure", "intelligence", "repository", "visual"},
    GraphProjectionType.DOMAIN_INFRASTRUCTURE: {"domain_dns", "network", "infrastructure"},
    GraphProjectionType.WEB_APPLICATION: {"web", "javascript_api", "domain_dns"},
    GraphProjectionType.NETWORK: {"network"},
    GraphProjectionType.TECHNOLOGY: {"technology", "web"},
    GraphProjectionType.INFRASTRUCTURE: {"infrastructure", "network", "domain_dns"},
    GraphProjectionType.INTELLIGENCE_PROVENANCE: {"intelligence", "domain_dns", "network", "web", "javascript_api", "technology", "infrastructure", "repository", "visual"},
    GraphProjectionType.HISTORICAL_DIFF: {"domain_dns", "network", "web", "javascript_api", "technology", "infrastructure", "intelligence", "repository", "visual"},
    GraphProjectionType.REPOSITORY_INTELLIGENCE: {"repository", "web", "technology", "javascript_api"},
    GraphProjectionType.VISUAL_INTELLIGENCE: {"visual", "web", "technology", "repository"},
}

PROJECTION_NODE_CATEGORIES: Dict[GraphProjectionType, set[NodeCategory]] = {
    GraphProjectionType.FULL: set(NodeCategory),
    GraphProjectionType.DOMAIN_INFRASTRUCTURE: {NodeCategory.DOMAIN_DNS, NodeCategory.NETWORK, NodeCategory.INFRASTRUCTURE},
    GraphProjectionType.WEB_APPLICATION: {NodeCategory.DOMAIN_DNS, NodeCategory.WEB_APPLICATION},
    GraphProjectionType.NETWORK: {NodeCategory.NETWORK, NodeCategory.INFRASTRUCTURE},
    GraphProjectionType.TECHNOLOGY: {NodeCategory.WEB_APPLICATION, NodeCategory.TECHNOLOGY},
    GraphProjectionType.INFRASTRUCTURE: {NodeCategory.DOMAIN_DNS, NodeCategory.INFRASTRUCTURE, NodeCategory.NETWORK},
    GraphProjectionType.INTELLIGENCE_PROVENANCE: set(NodeCategory),
    GraphProjectionType.HISTORICAL_DIFF: set(NodeCategory),
    GraphProjectionType.REPOSITORY_INTELLIGENCE: {NodeCategory.WEB_APPLICATION, NodeCategory.TECHNOLOGY, NodeCategory.DOMAIN_DNS},
    GraphProjectionType.VISUAL_INTELLIGENCE: {NodeCategory.WEB_APPLICATION, NodeCategory.TECHNOLOGY, NodeCategory.DOMAIN_DNS, NodeCategory.INTELLIGENCE_SOURCE},
}


class GraphProjectionEngine:
    """Projects and filters shared graph intelligence cleanly without inventing edges."""

    @staticmethod
    def filter_and_project(
        *,
        nodes: Dict[str, GraphNode],
        edges: Dict[str, GraphEdge],
        flt: GraphFilterSpec,
        aux: Dict[str, Any],
    ) -> Tuple[List[GraphNode], List[GraphEdge], List[str]]:
        warnings: List[str] = []
        allowed_node_types = {t.strip().lower() for t in flt.node_types if t.strip() and t.strip().lower() != "all"}
        allowed_rel_types = {r.strip().lower() for r in flt.relationship_types if r.strip() and r.strip().lower() != "all"}
        allowed_ev_states = {s.strip().lower() for s in flt.evidence_states if s.strip() and s.strip().lower() != "all"}
        src_tools_l = {s.strip().lower() for s in flt.source_tools if s.strip()}
        prov_l = {p.strip().lower() for p in flt.external_providers if p.strip()}
        proj_edge_cats = PROJECTION_EDGE_CATEGORIES.get(flt.projection, PROJECTION_EDGE_CATEGORIES[GraphProjectionType.FULL])
        proj_node_cats = PROJECTION_NODE_CATEGORIES.get(flt.projection, set(NodeCategory))

        working_nodes: Dict[str, GraphNode] = {nid: n.model_copy(deep=True) for nid, n in nodes.items()}
        working_edges: Dict[str, GraphEdge] = {eid: e.model_copy(deep=True) for eid, e in edges.items()}

        # Materialize contextual provenance projection nodes cleanly (read-only projection view)
        if flt.projection == GraphProjectionType.INTELLIGENCE_PROVENANCE:
            for eid, edge in list(working_edges.items()):
                for tool_name in edge.source_provenance[:3]:
                    tnode_id = f"src_prov:{tool_name.lower()}"
                    if tnode_id not in working_nodes:
                        working_nodes[tnode_id] = GraphNode(
                            graph_id=tnode_id,
                            entity_type="recon_tool",
                            category=NodeCategory.INTELLIGENCE_SOURCE,
                            display_label=tool_name,
                            normalized_identity=tool_name.lower(),
                            workspace_id=flt.workspace_id,
                            target_scope=edge.source_layer,
                            source_layer="provenance_projection",
                            aria_label=f"provenance source {tool_name}",
                        )
                    prov_eid = f"pe_{tnode_id}_{edge.source_id}"
                    if prov_eid not in working_edges:
                        working_edges[prov_eid] = GraphEdge(
                            relationship_id=prov_eid,
                            source_id=tnode_id,
                            target_id=edge.source_id,
                            source_label=tool_name,
                            target_label=edge.source_label,
                            relationship_type="tool_reported_observation",
                            category="intelligence",
                            evidence_state=EdgeEvidenceState.SOURCE_REPORTED,
                            confidence_score=edge.confidence_score,
                            source_provenance=[tool_name],
                            explanation=f"Provenance projection: source '{tool_name}' contributed to {edge.relationship_id}.",
                            source_layer="provenance_projection",
                            line_style="dashed",
                            visual_badge="[SOURCE]",
                        )

        if flt.projection == GraphProjectionType.INFRASTRUCTURE:
            warnings.append("Infrastructure projection note: Observed CDN/edge endpoints do not establish origin host IP or corporate ownership.")

        kept_edges: List[GraphEdge] = []
        for e in working_edges.values():
            if not flt.include_tool_ecosystem and flt.projection != GraphProjectionType.INTELLIGENCE_PROVENANCE:
                if e.relationship_type.startswith("tool_has_") or e.category == "intelligence":
                    continue
            if e.category not in proj_edge_cats:
                continue
            if not flt.include_inferred and e.evidence_state in (EdgeEvidenceState.INFERRED, EdgeEvidenceState.PROBABLE, EdgeEvidenceState.HYPOTHETICAL):
                continue
            if not flt.include_unverified and e.evidence_state == EdgeEvidenceState.UNVERIFIED:
                continue
            if not flt.include_historical_unobserved and e.evidence_state == EdgeEvidenceState.NO_LONGER_OBSERVED:
                continue
            if not (flt.min_confidence <= e.confidence_score <= flt.max_confidence):
                continue
            if allowed_rel_types and e.relationship_type.lower() not in allowed_rel_types:
                continue
            if allowed_ev_states and e.evidence_state.value not in allowed_ev_states:
                continue
            if src_tools_l and not any(st in " ".join(e.source_provenance).lower() for st in src_tools_l):
                continue
            if prov_l and not any(pr in " ".join(e.source_provenance).lower() for pr in prov_l):
                continue
            if flt.first_observed_after and e.last_observed and e.last_observed < flt.first_observed_after:
                continue
            if flt.last_observed_before and e.first_observed and e.first_observed > flt.last_observed_before:
                continue
            kept_edges.append(e)

        # Keep nodes matching node filters / search / projection category OR connected via kept edges
        q_l = flt.search_query.strip().lower() if flt.search_query else None
        app_l = flt.application_focus.strip().lower() if flt.application_focus else None

        def _node_matches(n: GraphNode) -> bool:
            if n.category not in proj_node_cats and not allowed_node_types:
                return False
            if flt.target_scope and flt.target_scope not in ("default", "all"):
                if n.target_scope not in (flt.target_scope, "default", ""):
                    return False
            if allowed_node_types and n.entity_type.lower() not in allowed_node_types:
                return False
            if flt.infra_category and flt.infra_category.strip().lower() not in n.entity_type.lower() and flt.infra_category.strip().lower() not in n.display_label.lower():
                return False
            if flt.tech_category and flt.tech_category.strip().lower() not in n.entity_type.lower() and flt.tech_category.strip().lower() not in n.display_label.lower():
                return False
            if app_l and app_l not in n.display_label.lower() and app_l not in str(n.metadata).lower():
                return False
            if q_l:
                hay = f"{n.graph_id} {n.canonical_id or ''} {n.display_label} {n.entity_type} {n.normalized_identity}".lower()
                if q_l not in hay:
                    return False
            return True

        kept_node_map: Dict[str, GraphNode] = {nid: n for nid, n in working_nodes.items() if _node_matches(n)}

        # Ensure edges have both endpoints present inside kept_node_map (never invent orphan edges!)
        # If search_query or projection narrowed nodes cleanly, keep edges whose endpoints remain
        final_edges = [
            e for e in kept_edges
            if e.source_id in kept_node_map and e.target_id in kept_node_map
        ]

        if not kept_node_map:
            warnings.append("No graph nodes matched active projection/filter criteria; original source intelligence remains untouched.")

        return list(kept_node_map.values()), final_edges, warnings
