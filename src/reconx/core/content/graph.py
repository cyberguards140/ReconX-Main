"""ReconX Stage 28 — Content Discovery Graph Adapter.

Integrates discovered directory hierarchies, web resources, fingerprints,
and redirect paths into the Stage 22 Network Topology graph.
"""

from __future__ import annotations

import logging
import uuid
from typing import List, Tuple
from reconx.core.content.models import ContentObservation
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import topology_service

logger = logging.getLogger("reconx.core.content.graph")


class ContentGraphAdapter:
    """Projects content discovery observations into Network Topology nodes and edges."""

    @classmethod
    def project_to_topology(
        cls,
        target: str,
        observations: List[ContentObservation],
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Generate TopologyNode and TopologyEdge records from content observations."""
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

        # Host root node
        host_node_id = f"host_{target}"
        add_node(
            TopologyNode(
                id=host_node_id,
                canonical_id=target,
                label=target,
                entity_type="HOSTNAME",
                metadata={"target": target, "subsystem": "content_discovery"},
            )
        )

        for obs in observations:
            res_node_id = f"res_{obs.observation_id}"
            add_node(
                TopologyNode(
                    id=res_node_id,
                    canonical_id=obs.normalized_url,
                    label=obs.path,
                    entity_type="CONTENT_RESOURCE",
                    metadata={
                        "path": obs.path,
                        "status_code": obs.status_code,
                        "content_type": obs.content_type,
                        "resource_category": obs.resource_category.value,
                        "classification": obs.classification.value,
                    },
                )
            )

            # Edge Host -> Resource
            add_edge(
                TopologyEdge(
                    id=f"edge_cont_{uuid.uuid4().hex[:12]}",
                    source_id=host_node_id,
                    target_id=res_node_id,
                    relationship_type=TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME,
                    directionality=RelationshipDirection.DIRECTED,
                    evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED,
                    confidence=1.0,
                    metadata={"status_code": obs.status_code},
                )
            )

            # Fingerprint Node & Edge
            if obs.response_fingerprint and obs.response_fingerprint.body_hash:
                fp_id = f"fp_{obs.response_fingerprint.body_hash[:12]}"
                add_node(
                    TopologyNode(
                        id=fp_id,
                        canonical_id=obs.response_fingerprint.body_hash,
                        label=f"FP {obs.status_code} ({obs.content_length}B)",
                        entity_type="RESPONSE_FINGERPRINT",
                        metadata={
                            "body_hash": obs.response_fingerprint.body_hash,
                            "title": obs.response_fingerprint.page_title or "",
                        },
                    )
                )
                add_edge(
                    TopologyEdge(
                        id=f"edge_fp_{uuid.uuid4().hex[:12]}",
                        source_id=res_node_id,
                        target_id=fp_id,
                        relationship_type=TopologyRelationshipType.SERVICE_USES_PRODUCT,
                        directionality=RelationshipDirection.DIRECTED,
                        evidence_type=EvidenceProvenanceType.PROTOCOL_DERIVED,
                        confidence=0.9,
                    )
                )

            # Redirect Edge
            if obs.final_url and obs.final_url != obs.requested_url:
                target_res_id = f"res_redir_{uuid.uuid4().hex[:10]}"
                add_node(
                    TopologyNode(
                        id=target_res_id,
                        canonical_id=obs.final_url,
                        label=obs.final_url,
                        entity_type="CONTENT_RESOURCE",
                    )
                )
                add_edge(
                    TopologyEdge(
                        id=f"edge_redir_{uuid.uuid4().hex[:12]}",
                        source_id=res_node_id,
                        target_id=target_res_id,
                        relationship_type=TopologyRelationshipType.HOSTNAME_ALIASES_CNAME,
                        directionality=RelationshipDirection.DIRECTED,
                        evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED,
                        confidence=1.0,
                    )
                )

        try:
            topology_service.store_topology(target, nodes, edges)
        except Exception as exc:
            logger.debug(f"Topology ingestion notice: {exc}")

        return nodes, edges
