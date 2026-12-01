"""
ReconX Stage 36 — Topology Graph Relationships Integration.

Projects Stage 36 parameter relationships into Stage 22 `topology_service`
reusing existing TopologyRelationshipType members to maintain Stage 22 contracts.
"""

from __future__ import annotations

import uuid
from typing import Dict, List

from reconx.core.api_parameters.models import (
    ParameterRecord,
    SharedParameterGroup,
)
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import topology_service


class ParameterGraphAdapter:
    """Projects Stage 36 parameters and shared groups into topology_service."""

    def project(
        self,
        target: str,
        records: List[ParameterRecord],
        shared_groups: List[SharedParameterGroup],
    ) -> Dict[str, int]:
        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []
        seen_nodes: set[str] = set()

        def add_node(node: TopologyNode) -> None:
            if node.id not in seen_nodes:
                seen_nodes.add(node.id)
                nodes.append(node)

        def add_edge(src: str, dst: str, rel: TopologyRelationshipType, meta: dict) -> None:
            edges.append(
                TopologyEdge(
                    id=f"edge_s36_{uuid.uuid4().hex[:12]}",
                    source_id=src,
                    target_id=dst,
                    relationship_type=rel,
                    directionality=RelationshipDirection.DIRECTED,
                    evidence_type=EvidenceProvenanceType.CORRELATED,
                    confidence=1.0,
                    metadata=meta,
                )
            )

        app_id = f"app_target:{target}"
        add_node(TopologyNode(id=app_id, canonical_id=target, entity_type="APPLICATION", label=target))

        for rec in records[:400]:
            ep_id = f"param_ep:{rec.host}:{rec.http_method}:{rec.endpoint_path}"
            add_node(
                TopologyNode(
                    id=ep_id,
                    canonical_id=f"{rec.http_method} {rec.host}{rec.endpoint_path}",
                    entity_type="API_ENDPOINT",
                    label=f"{rec.http_method} {rec.endpoint_path}",
                )
            )
            add_edge(app_id, ep_id, TopologyRelationshipType.HOSTS_SERVICE if hasattr(TopologyRelationshipType, "HOSTS_SERVICE") else TopologyRelationshipType.HOST_RUNS_SERVICE, {"relation": "APP_TO_ENDPOINT"})

            p_id = f"param_node:{rec.param_key_id}"
            add_node(
                TopologyNode(
                    id=p_id,
                    canonical_id=f"{rec.location.value}:{rec.structural_path}",
                    entity_type="API_PARAMETER",
                    label=f"{rec.original_name} [{rec.location.value}]",
                    metadata={
                        "structural_path": rec.structural_path,
                        "structural_type": rec.structural_type.value,
                        "requiredness": rec.requiredness.value,
                        "sensitivity": rec.sensitivity_label.value,
                    },
                )
            )
            add_edge(
                ep_id,
                p_id,
                TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME,
                {"relation": "ENDPOINT_HAS_PARAMETER", "evidence": rec.primary_evidence.value, "confidence": rec.confidence},
            )

            for occ in rec.occurrences[:10]:
                if occ.source_stage in ("stage33", "stage36_js"):
                    js_id = f"frontend_asset:{occ.source_location}"
                    add_node(TopologyNode(id=js_id, canonical_id=occ.source_location, entity_type="FRONTEND_ASSET", label=occ.source_location.split("/")[-1] or occ.source_location))
                    add_edge(js_id, p_id, TopologyRelationshipType.SERVICE_USES_PRODUCT, {"relation": "JS_REFERENCES_PARAMETER", "line": occ.source_line})

        for grp in shared_groups[:100]:
            if grp.endpoint_count < 2:
                continue
            grp_id = f"shared_param:{grp.normalized_name}"
            add_node(
                TopologyNode(
                    id=grp_id,
                    canonical_id=f"shared:{grp.normalized_name}",
                    entity_type="SHARED_PARAMETER_GROUP",
                    label=f"Shared: {grp.normalized_name} ({grp.semantic_category.value})",
                )
            )
            for rec in records[:400]:
                if rec.normalized_name == grp.normalized_name:
                    add_edge(f"param_node:{rec.param_key_id}", grp_id, TopologyRelationshipType.SERVICE_HAS_VERSION, {"relation": "MEMBER_OF_SHARED_GROUP"})

        if nodes:
            topology_service.store_topology(target, nodes, edges)

        return {"nodes_projected": len(nodes), "edges_projected": len(edges)}
