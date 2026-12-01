"""
ReconX Stage 37 — Stage 22 Topology Graph Integration & Bounded Traversal Adapter.

Projects Stage 37 applications, pages, assets, API clients, call sites, endpoints,
API groups, spec operations, parameters, and third-party services into Stage 22
`topology_service` reusing authoritative TopologyRelationshipType contracts.
"""

from __future__ import annotations

import uuid
from typing import Dict, Set

from reconx.core.app_communication.models import (
    AppCommSession,
    RelationshipState,
)
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import topology_service


class CommunicationGraphAdapter:
    """Projects Stage 37 communication topology safely into Stage 22 without duplication."""

    def project(self, session: AppCommSession) -> Dict[str, int]:
        cfg = session.config
        if cfg.include_graph_relationships is False:
            return {"nodes_projected": 0, "edges_projected": 0}

        max_nodes = max(10, cfg.max_graph_nodes)
        max_edges = max(10, cfg.max_graph_edges)
        nodes: list[TopologyNode] = []
        edges: list[TopologyEdge] = []
        seen_nodes: Set[str] = set()
        seen_edges: Set[tuple] = set()

        def add_node(node: TopologyNode) -> bool:
            if node.id in seen_nodes:
                return True
            if len(nodes) >= max_nodes:
                return False
            seen_nodes.add(node.id)
            nodes.append(node)
            return True

        def add_edge(
            src: str,
            dst: str,
            rel: TopologyRelationshipType,
            prov: EvidenceProvenanceType,
            conf: float,
            meta: dict,
        ) -> bool:
            if src not in seen_nodes or dst not in seen_nodes:
                return False
            ekey = (src, dst, rel.value, meta.get("relation", ""))
            if ekey in seen_edges:
                return True
            if len(edges) >= max_edges:
                return False
            seen_edges.add(ekey)
            edges.append(
                TopologyEdge(
                    id=f"edge_s37_{uuid.uuid4().hex[:12]}",
                    source_id=src,
                    target_id=dst,
                    relationship_type=rel,
                    directionality=RelationshipDirection.DIRECTED,
                    evidence_type=prov,
                    confidence=conf,
                    metadata=meta,
                )
            )
            return True

        # 1. Applications
        for app in session.applications:
            add_node(
                TopologyNode(
                    id=f"comm_app:{app.app_id}",
                    canonical_id=app.origin,
                    entity_type="APPLICATION",
                    label=app.name,
                    metadata={"host": app.host, "base_url": app.base_url},
                )
            )

        # 2. Pages
        for page in session.pages:
            nid = f"comm_page:{page.page_id}"
            if add_node(
                TopologyNode(
                    id=nid,
                    canonical_id=page.normalized_url,
                    entity_type="APPLICATION_PAGE",
                    label=page.page_path or "/",
                    metadata={"classification": page.classification},
                )
            ):
                add_edge(
                    f"comm_app:{page.app_id}",
                    nid,
                    TopologyRelationshipType.ROOT_TO_SUBDOMAIN,
                    EvidenceProvenanceType.DIRECTLY_OBSERVED,
                    0.95,
                    {"relation": "APP_HAS_PAGE"},
                )

        # 3. Assets & Page -> Asset
        for asset in session.assets:
            aid = f"comm_asset:{asset.asset_id}"
            if add_node(
                TopologyNode(
                    id=aid,
                    canonical_id=asset.normalized_url,
                    entity_type="FRONTEND_ASSET",
                    label=asset.normalized_url.split("/")[-1] or asset.normalized_url,
                    scope="OUT_OF_SCOPE" if asset.is_third_party else "IN_SCOPE",
                    metadata={"asset_type": asset.asset_type, "framework": asset.framework},
                )
            ):
                if asset.page_ids:
                    for pid in asset.page_ids[:10]:
                        add_edge(
                            f"comm_page:{pid}",
                            aid,
                            TopologyRelationshipType.SERVICE_USES_PRODUCT,
                            EvidenceProvenanceType.DIRECTLY_OBSERVED,
                            0.95,
                            {"relation": "PAGE_LOADS_ASSET"},
                        )
                else:
                    add_edge(
                        f"comm_app:{asset.app_id}",
                        aid,
                        TopologyRelationshipType.SERVICE_USES_PRODUCT,
                        EvidenceProvenanceType.CORRELATED,
                        0.85,
                        {"relation": "APP_LOADS_ASSET"},
                    )

        # 4. Relationships -> Call Sites, Endpoints, Groups, Spec Ops & Third-Party Services
        for rel in session.relationships:
            if rel.confidence < cfg.graph_min_confidence:
                continue
            if rel.relationship_state == RelationshipState.HISTORICAL_ONLY and cfg.include_historical_edges is False:
                continue
            if rel.relationship_state == RelationshipState.INFERRED and cfg.include_inferred_edges is False:
                continue
            if rel.is_third_party and cfg.include_third_party_relationships is False:
                continue

            prov = (
                EvidenceProvenanceType.DIRECTLY_OBSERVED
                if "observed" in rel.evidence_state.value
                else EvidenceProvenanceType.CORRELATED
            )
            ep_node_id = f"comm_ep:{rel.endpoint_id or (rel.endpoint_host + ':' + rel.http_method + ':' + rel.endpoint_path)}"
            add_node(
                TopologyNode(
                    id=ep_node_id,
                    canonical_id=f"{rel.http_method} {rel.endpoint_host}{rel.endpoint_path}",
                    entity_type="THIRD_PARTY_SERVICE" if rel.is_third_party else "API_ENDPOINT",
                    label=f"{rel.http_method} {rel.endpoint_path}",
                    scope="OUT_OF_SCOPE" if rel.is_third_party else "IN_SCOPE",
                    metadata={
                        "classification": rel.classification.value,
                        "service_category": rel.service_category.value,
                        "protocol": rel.protocol.value,
                        "evidence_state": rel.evidence_state.value,
                    },
                )
            )

            src_id = f"comm_asset:{rel.asset_id}" if rel.asset_id else f"comm_app:{rel.app_id}"
            if rel.call_site_id:
                cs_id = f"comm_cs:{rel.call_site_id}"
                add_node(
                    TopologyNode(
                        id=cs_id,
                        canonical_id=f"callsite:{rel.call_site_id}",
                        entity_type="API_CALL_SITE",
                        label=f"{rel.http_method} {rel.endpoint_path}",
                    )
                )
                add_edge(src_id, cs_id, TopologyRelationshipType.SERVICE_USES_PRODUCT, EvidenceProvenanceType.INFERRED, rel.confidence, {"relation": "ASSET_HAS_CALL_SITE"})
                add_edge(cs_id, ep_node_id, TopologyRelationshipType.SHARED_INFRASTRUCTURE if rel.is_third_party else TopologyRelationshipType.HOST_RUNS_SERVICE, prov, rel.confidence, {"relation": "CALL_SITE_TO_ENDPOINT", "classification": rel.classification.value})
            else:
                add_edge(src_id, ep_node_id, TopologyRelationshipType.SHARED_INFRASTRUCTURE if rel.is_third_party else TopologyRelationshipType.HOST_RUNS_SERVICE, prov, rel.confidence, {"relation": "APP_TO_ENDPOINT"})

            if rel.api_group:
                grp_id = f"comm_grp:{rel.api_group}"
                add_node(TopologyNode(id=grp_id, canonical_id=rel.api_group, entity_type="API_GROUP", label=rel.api_group))
                add_edge(ep_node_id, grp_id, TopologyRelationshipType.SERVICE_HAS_VERSION, EvidenceProvenanceType.CORRELATED, 0.90, {"relation": "ENDPOINT_IN_API_GROUP"})

            if rel.spec_operation_id:
                sop_id = f"comm_spec:{rel.spec_operation_id}"
                add_node(TopologyNode(id=sop_id, canonical_id=rel.spec_operation_id, entity_type="SPEC_OPERATION", label=rel.spec_operation_id))
                add_edge(ep_node_id, sop_id, TopologyRelationshipType.SERVICE_HAS_VERSION, EvidenceProvenanceType.SOURCE_REPORTED, 0.95, {"relation": "ENDPOINT_MATCHES_SPEC_OP"})

        # 5. Parameter flows -> Parameter nodes
        for flow in session.parameter_flows[:250]:
            if len(nodes) >= max_nodes:
                break
            pnode_id = f"comm_param:{flow.param_key_id or (flow.endpoint_path + ':' + flow.structural_path)}"
            add_node(
                TopologyNode(
                    id=pnode_id,
                    canonical_id=f"{flow.location}:{flow.structural_path}",
                    entity_type="API_PARAMETER",
                    label=f"{flow.param_name} [{flow.location}]",
                )
            )
            if flow.call_site_id:
                add_edge(f"comm_cs:{flow.call_site_id}", pnode_id, TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME, EvidenceProvenanceType.CORRELATED, flow.confidence, {"relation": "CALL_SITE_PASSES_PARAM"})

        if nodes:
            topology_service.store_topology(session.target, nodes, edges)

        return {"nodes_projected": len(nodes), "edges_projected": len(edges)}
