"""
ReconX Stage 35 — Topology & Attack Surface Graph Projection.

Projects discovered API specifications, servers, operations, security schemes,
component models, and frontend asset links into ReconX's Stage 22 topology graph
(using existing TopologyRelationshipType entries to preserve Stage 22 enum contracts).
"""

from __future__ import annotations

import uuid
from typing import Dict, List

from reconx.core.api_schema.models import (
    CorrelationRecord,
    NormalizedSpecDocument,
)
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import topology_service


class SchemaGraphAdapter:
    """Projects Stage 35 schema intelligence into the ReconX topology graph."""

    def project(
        self,
        target: str,
        specs: List[NormalizedSpecDocument],
        correlations: List[CorrelationRecord],
        *,
        frontend_links_by_path: Dict[str, List[str]] | None = None,
    ) -> Dict[str, int]:
        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []
        seen_nodes: set[str] = set()
        asset_links = frontend_links_by_path or {}

        def add_node(node: TopologyNode) -> None:
            if node.id not in seen_nodes:
                seen_nodes.add(node.id)
                nodes.append(node)

        def add_edge(src: str, dst: str, rel: TopologyRelationshipType, meta: dict | None = None) -> None:
            edges.append(
                TopologyEdge(
                    id=f"edge_s35_{uuid.uuid4().hex[:12]}",
                    source_id=src,
                    target_id=dst,
                    relationship_type=rel,
                    directionality=RelationshipDirection.DIRECTED,
                    evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED,
                    confidence=1.0,
                    metadata=meta or {},
                )
            )

        target_node_id = f"app_target:{target}"
        add_node(
            TopologyNode(
                id=target_node_id,
                canonical_id=target,
                entity_type="APPLICATION",
                label=target,
                metadata={"stage": 35},
            )
        )

        for spec in specs:
            spec_node_id = f"api_spec:{spec.spec_id}"
            add_node(
                TopologyNode(
                    id=spec_node_id,
                    canonical_id=spec.canonical_url or spec.source_location,
                    entity_type="API_SPECIFICATION",
                    label=spec.title or f"{spec.detected_format.value} ({spec.spec_id})",
                    metadata={
                        "format": spec.detected_format.value,
                        "declared_version": spec.declared_version,
                        "validation_status": spec.validation_status.value,
                        "content_sha256": spec.content_sha256,
                        "operation_count": len(spec.operations),
                    },
                )
            )
            add_edge(
                target_node_id,
                spec_node_id,
                TopologyRelationshipType.SERVICE_USES_PRODUCT,
                {"relation": "EXPOSES_API_SPEC"},
            )

            # Security Schemes
            for scheme in spec.security_schemes:
                sec_id = f"api_sec:{spec.spec_id}:{scheme.scheme_name}"
                add_node(
                    TopologyNode(
                        id=sec_id,
                        canonical_id=f"{spec.spec_id}#securitySchemes/{scheme.scheme_name}",
                        entity_type="API_SECURITY_SCHEME",
                        label=f"{scheme.scheme_name} ({scheme.scheme_type})",
                        metadata={"scheme_type": scheme.scheme_type, "is_global": scheme.is_global},
                    )
                )
                add_edge(
                    spec_node_id,
                    sec_id,
                    TopologyRelationshipType.SERVICE_HAS_VERSION,
                    {"relation": "USES_SECURITY_SCHEME"},
                )

            # Operations (capped reasonably for interactive graph view)
            for op in spec.operations[:500]:
                op_id = f"api_op:{op.op_id}"
                add_node(
                    TopologyNode(
                        id=op_id,
                        canonical_id=f"{op.http_method} {op.normalized_path}",
                        entity_type="API_OPERATION",
                        label=f"{op.http_method} {op.normalized_path}",
                        metadata={
                            "operation_id": op.operation_id,
                            "deprecated": op.deprecated,
                            "correlation_status": op.correlation_status,
                        },
                    )
                )
                add_edge(
                    spec_node_id,
                    op_id,
                    TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME,
                    {"relation": "DOCUMENTS_OPERATION"},
                )

                for asset in asset_links.get(op.normalized_path, [])[:10]:
                    js_node_id = f"frontend_asset:{asset}"
                    add_node(
                        TopologyNode(
                            id=js_node_id,
                            canonical_id=asset,
                            entity_type="FRONTEND_ASSET",
                            label=asset.split("/")[-1] or asset,
                            metadata={"url": asset},
                        )
                    )
                    add_edge(
                        js_node_id,
                        op_id,
                        TopologyRelationshipType.SERVICE_USES_PRODUCT,
                        {"relation": "REFERENCES_API_OPERATION"},
                    )

        for corr in correlations:
            if corr.op_id and corr.endpoint_id:
                op_id = f"api_op:{corr.op_id}"
                ep_node_id = f"api_ep:{corr.endpoint_id}"
                add_node(
                    TopologyNode(
                        id=ep_node_id,
                        canonical_id=f"{corr.endpoint_method or 'GET'} {corr.endpoint_path or ''}",
                        entity_type="OBSERVED_API_ENDPOINT",
                        label=f"{corr.endpoint_method or 'GET'} {corr.endpoint_path or ''}",
                        metadata={"endpoint_id": corr.endpoint_id},
                    )
                )
                add_edge(
                    op_id,
                    ep_node_id,
                    TopologyRelationshipType.HOST_RUNS_SERVICE,
                    {"relation": "CORRELATES_TO_ENDPOINT", "classification": corr.classification.value, "confidence": corr.confidence},
                )

        if nodes:
            topology_service.store_topology(target, nodes, edges)

        return {"nodes_projected": len(nodes), "edges_projected": len(edges)}
