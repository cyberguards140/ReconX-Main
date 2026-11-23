"""ReconX Stage 29 — Virtual Host Topology Graph Adapter.

Projects virtual host relationships, shared-IP infrastructure, TLS certificate bindings,
and CDN fronting observations into the Stage 22 Network Topology Graph.
"""

from __future__ import annotations

import logging
import uuid
from typing import List, Tuple

from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import topology_service
from reconx.core.vhost.models import (
    VirtualHostClassification,
    VirtualHostObservation,
    VirtualHostRelationship,
)

logger = logging.getLogger("reconx.core.vhost.graph")


class VirtualHostGraphAdapter:
    """Projects virtual host observations and relationships into Network Topology nodes and edges."""

    @classmethod
    def project_to_topology(
        cls,
        target_ip: str,
        observations: List[VirtualHostObservation],
        relationships: List[VirtualHostRelationship],
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Generate TopologyNode and TopologyEdge records from virtual host intelligence."""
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

        # 1. Target IP Node
        ip_node_id = f"ip_{target_ip.replace('.', '_').replace(':', '_')}"
        is_ipv6 = ":" in target_ip
        add_node(
            TopologyNode(
                id=ip_node_id,
                canonical_id=target_ip,
                label=target_ip,
                entity_type="IPV6" if is_ipv6 else "IPV4",
                metadata={"target_ip": target_ip, "subsystem": "virtual_host_intelligence"},
            )
        )

        for obs in observations:
            host = obs.candidate_hostname
            host_node_id = f"host_{host.replace('.', '_')}"

            # Hostname / Domain Node
            add_node(
                TopologyNode(
                    id=host_node_id,
                    canonical_id=host,
                    label=host,
                    entity_type="HOSTNAME",
                    metadata={
                        "candidate_hostname": host,
                        "classification": obs.classification.value,
                        "confidence": obs.confidence,
                        "is_distinct_vhost": obs.is_distinct_vhost,
                    },
                )
            )

            # Service Endpoint Node
            service_id = f"svc_{target_ip}_{obs.target_port}_{obs.scheme}"
            add_node(
                TopologyNode(
                    id=service_id,
                    canonical_id=f"{target_ip}:{obs.target_port}",
                    label=f"{obs.scheme.upper()} ({obs.target_port})",
                    entity_type="SERVICE",
                    metadata={"port": obs.target_port, "scheme": obs.scheme},
                )
            )

            # Edge: IP -> Service
            add_edge(
                TopologyEdge(
                    id=f"edge_ip_svc_{uuid.uuid4().hex[:12]}",
                    source_id=ip_node_id,
                    target_id=service_id,
                    relationship_type=TopologyRelationshipType.HOST_RUNS_SERVICE,
                    directionality=RelationshipDirection.DIRECTED,
                    evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED,
                    confidence=1.0,
                )
            )

            # Edge: Hostname -> IP (Shared Infrastructure or DNS)
            rel_type = TopologyRelationshipType.SHARED_INFRASTRUCTURE
            if obs.classification == VirtualHostClassification.DNS_ASSOCIATED:
                rel_type = TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV6 if is_ipv6 else TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV4
            elif obs.classification == VirtualHostClassification.CDN_FRONTED:
                rel_type = TopologyRelationshipType.HOSTNAME_USES_CDN

            add_edge(
                TopologyEdge(
                    id=f"edge_host_ip_{uuid.uuid4().hex[:12]}",
                    source_id=host_node_id,
                    target_id=ip_node_id,
                    relationship_type=rel_type,
                    directionality=RelationshipDirection.DIRECTED,
                    evidence_type=EvidenceProvenanceType.PROTOCOL_DERIVED,
                    confidence=obs.confidence,
                    metadata={"classification": obs.classification.value},
                )
            )

            # Certificate Node & Edge if TLS SNI observed
            if obs.sni_obs and obs.sni_obs.cert_sha256:
                cert_node_id = f"cert_{obs.sni_obs.cert_sha256[:16]}"
                add_node(
                    TopologyNode(
                        id=cert_node_id,
                        canonical_id=obs.sni_obs.cert_sha256,
                        label=f"Cert: {obs.sni_obs.certificate_subject or 'Unknown'}",
                        entity_type="CERTIFICATE",
                        metadata={
                            "issuer": obs.sni_obs.issuer,
                            "san_count": len(obs.sni_obs.san_entries),
                            "cert_sha256": obs.sni_obs.cert_sha256,
                        },
                    )
                )

                # Edge: Cert covers Hostname
                add_edge(
                    TopologyEdge(
                        id=f"edge_cert_host_{uuid.uuid4().hex[:12]}",
                        source_id=cert_node_id,
                        target_id=host_node_id,
                        relationship_type=TopologyRelationshipType.CERT_COVERS_HOSTNAME,
                        directionality=RelationshipDirection.DIRECTED,
                        evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED,
                        confidence=obs.confidence,
                    )
                )

        try:
            for n in nodes:
                topology_service.add_node(n)
            for e in edges:
                topology_service.add_edge(e)
            logger.info(f"Ingested {len(nodes)} topology nodes and {len(edges)} topology edges from Stage 29 vhost")
        except Exception as err:
            logger.warning(f"Could not ingest nodes/edges into topology service: {err}")

        return nodes, edges
