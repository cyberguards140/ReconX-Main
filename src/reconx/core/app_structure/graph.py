"""ReconX Stage 30 — Application Relationship Graph Adapter.

Projects logical application boundaries, web pages, client-side routes,
static resource dependencies, API references, and forms into the Stage 22 Network Topology graph.
"""

from __future__ import annotations

import logging
import uuid
from typing import Dict, List, Tuple

from reconx.core.app_structure.models import (
    ApplicationApiReference,
    ApplicationBoundary,
    ApplicationForm,
    ApplicationPage,
    ApplicationReference,
    ApplicationResource,
    ApplicationRoute,
)
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import topology_service

logger = logging.getLogger("reconx.core.app_structure.graph")


class ApplicationGraphAdapter:
    """Projects web application structure into the unified Stage 22 Network Topology Graph."""

    @classmethod
    def project_to_topology(
        cls,
        target: str,
        boundaries: List[ApplicationBoundary],
        pages: List[ApplicationPage],
        resources: List[ApplicationResource],
        routes: List[ApplicationRoute],
        apis: List[ApplicationApiReference],
        references: List[ApplicationReference],
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Construct TopologyNode and TopologyEdge records from application structure elements."""
        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []
        seen_nodes = set()
        seen_edges = set()

        def add_node(node: TopologyNode):
            if node.id not in seen_nodes:
                seen_nodes.add(node.id)
                nodes.append(node)

        def add_edge(edge: TopologyEdge):
            edge_key = (edge.source_id, edge.target_id, edge.relationship_type)
            if edge_key not in seen_edges:
                seen_edges.add(edge_key)
                edges.append(edge)

        # 1. Root Target / Application Nodes
        for b in boundaries:
            b_node_id = f"app_b_{b.boundary_id}"
            add_node(
                TopologyNode(
                    id=b_node_id,
                    canonical_id=b.root_url or b.name,
                    label=b.name,
                    entity_type="APPLICATION_BOUNDARY",
                    metadata={
                        "boundary_type": b.boundary_type.value,
                        "origins": b.origins,
                        "hostnames": b.hostnames,
                    },
                )
            )

        # 2. Page Nodes
        for p in pages:
            p_node_id = f"page_{p.page_id}"
            add_node(
                TopologyNode(
                    id=p_node_id,
                    canonical_id=p.normalized_url,
                    label=p.title or p.path,
                    entity_type="APPLICATION_PAGE",
                    metadata={
                        "path": p.path,
                        "category": p.component_category.value,
                        "status_code": p.status_code,
                    },
                )
            )

            # Edge Boundary -> Page
            if p.boundary_id:
                b_node_id = f"app_b_{p.boundary_id}"
                add_edge(
                    TopologyEdge(
                        id=f"edge_bp_{uuid.uuid4().hex[:12]}",
                        source_id=b_node_id,
                        target_id=p_node_id,
                        relationship_type=TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME,
                        directionality=RelationshipDirection.DIRECTED,
                        evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED,
                        confidence=1.0,
                    )
                )

        # 3. Resource Nodes
        for r in resources:
            r_node_id = f"res_{r.resource_id}"
            add_node(
                TopologyNode(
                    id=r_node_id,
                    canonical_id=r.normalized_url,
                    label=r.normalized_url.split("/")[-1] or r.normalized_url,
                    entity_type="STATIC_RESOURCE",
                    metadata={
                        "category": r.resource_category,
                        "is_shared": r.is_shared,
                        "size_bytes": r.size_bytes,
                    },
                )
            )

        # 4. Route Nodes
        for rt in routes:
            rt_node_id = f"route_{rt.route_id}"
            add_node(
                TopologyNode(
                    id=rt_node_id,
                    canonical_id=rt.route_pattern,
                    label=f"Route: {rt.route_pattern}",
                    entity_type="CLIENT_ROUTE",
                    metadata={
                        "is_dynamic": rt.is_dynamic,
                        "framework": rt.framework,
                    },
                )
            )

        # 5. API Reference Nodes
        for api in apis:
            api_node_id = f"api_{api.api_id}"
            add_node(
                TopologyNode(
                    id=api_node_id,
                    canonical_id=api.normalized_url,
                    label=f"API: {api.normalized_url.split('/')[-1] or api.normalized_url}",
                    entity_type="API_ENDPOINT",
                    metadata={
                        "method": api.http_method,
                        "base_path": api.base_path,
                    },
                )
            )

        # 6. References as Graph Edges
        for ref in references:
            # Map source and destination to node IDs if matching
            src_node_id = None
            dst_node_id = None

            # Look up source in pages or resources
            for p in pages:
                if p.normalized_url == ref.source_id or p.original_url == ref.source_id:
                    src_node_id = f"page_{p.page_id}"
                    break
            if not src_node_id:
                for r in resources:
                    if r.normalized_url == ref.source_id or r.url == ref.source_id:
                        src_node_id = f"res_{r.resource_id}"
                        break

            # Look up destination
            for r in resources:
                if r.normalized_url == ref.destination_id or r.url == ref.destination_id:
                    dst_node_id = f"res_{r.resource_id}"
                    break
            if not dst_node_id:
                for p in pages:
                    if p.normalized_url == ref.destination_id or p.original_url == ref.destination_id:
                        dst_node_id = f"page_{p.page_id}"
                        break
            if not dst_node_id:
                for api in apis:
                    if api.normalized_url == ref.destination_id or api.raw_url == ref.destination_id:
                        dst_node_id = f"api_{api.api_id}"
                        break

            if src_node_id and dst_node_id:
                add_edge(
                    TopologyEdge(
                        id=f"edge_ref_{uuid.uuid4().hex[:12]}",
                        source_id=src_node_id,
                        target_id=dst_node_id,
                        relationship_type=TopologyRelationshipType.SERVICE_USES_PRODUCT,
                        directionality=RelationshipDirection.DIRECTED,
                        evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED if ref.provenance.value == "directly_observed" else EvidenceProvenanceType.PROTOCOL_DERIVED,
                        confidence=ref.confidence,
                        metadata={"reference_type": ref.relationship_type.value},
                    )
                )

        try:
            for n in nodes:
                topology_service.add_node(n)
            for e in edges:
                topology_service.add_edge(e)
            logger.info(f"Ingested {len(nodes)} topology nodes and {len(edges)} topology edges from Stage 30 app structure")
        except Exception as err:
            logger.warning(f"Could not ingest nodes/edges into topology service: {err}")

        return nodes, edges
