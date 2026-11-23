"""ReconX Stage 31 — Asset Relationship Graph Adapter.

Projects web assets, third-party libraries, CDN relationships, and resource dependencies
into the unified Stage 22 Network Topology graph.
"""

from __future__ import annotations

import logging
import uuid
from typing import Dict, List, Tuple

from reconx.core.assets.models import (
    AssetDependency,
    AssetHostingRelationship,
    AssetLibraryIdentification,
    WebAsset,
)
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import topology_service

logger = logging.getLogger("reconx.core.assets.graph")


class AssetGraphAdapter:
    """Projects web asset intelligence into the Stage 22 Network Topology graph."""

    @classmethod
    def project_to_topology(
        cls,
        target: str,
        assets: List[WebAsset],
        dependencies: List[AssetDependency],
        libraries: List[AssetLibraryIdentification],
        hostings: List[AssetHostingRelationship],
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Construct TopologyNode and TopologyEdge records from web assets and relationships."""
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

        # 1. Target Root Node
        root_node_id = f"target_asset_{abs(hash(target)) % 1000000}"
        add_node(
            TopologyNode(
                id=root_node_id,
                canonical_id=target,
                label=f"Target: {target}",
                entity_type="APPLICATION_ROOT",
                metadata={"target": target},
            )
        )

        # 2. Asset Nodes
        asset_node_map: Dict[str, str] = {}
        for a in assets:
            a_node_id = f"asset_{a.asset_id}"
            asset_node_map[a.url] = a_node_id
            asset_node_map[a.normalized_url] = a_node_id

            add_node(
                TopologyNode(
                    id=a_node_id,
                    canonical_id=a.normalized_url,
                    label=a.path.split("/")[-1] or a.path,
                    entity_type="WEB_ASSET",
                    metadata={
                        "category": a.category.value,
                        "subtype": a.subtype.value,
                        "mime_type": a.mime_type,
                        "size": a.content_length,
                        "hash": a.hash_sha256,
                        "hostname": a.hostname,
                    },
                )
            )

            # Link Root -> Asset
            add_edge(
                TopologyEdge(
                    id=f"edge_rt_{uuid.uuid4().hex[:12]}",
                    source_id=root_node_id,
                    target_id=a_node_id,
                    relationship_type=TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME,
                    directionality=RelationshipDirection.DIRECTED,
                    evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED,
                    confidence=a.confidence,
                )
            )

        # 3. CDN Nodes and Edges
        seen_cdns = set()
        for h in hostings:
            if h.cdn_provider and h.cdn_provider not in seen_cdns:
                seen_cdns.add(h.cdn_provider)
                cdn_node_id = f"cdn_{abs(hash(h.cdn_provider)) % 1000000}"
                add_node(
                    TopologyNode(
                        id=cdn_node_id,
                        canonical_id=h.cdn_provider,
                        label=f"CDN: {h.cdn_provider}",
                        entity_type="CDN_PROVIDER",
                        metadata={"provider": h.cdn_provider},
                    )
                )

            if h.cdn_provider:
                a_node_id = f"asset_{h.asset_id}"
                cdn_node_id = f"cdn_{abs(hash(h.cdn_provider)) % 1000000}"
                add_edge(
                    TopologyEdge(
                        id=f"edge_cdn_{uuid.uuid4().hex[:12]}",
                        source_id=a_node_id,
                        target_id=cdn_node_id,
                        relationship_type=TopologyRelationshipType.HOSTNAME_USES_CDN,
                        directionality=RelationshipDirection.DIRECTED,
                        evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED,
                        confidence=0.90,
                    )
                )

        # 4. Library Nodes and Edges
        seen_libs = set()
        for lib in libraries:
            lib_key = f"{lib.name}:{lib.version or 'any'}"
            lib_node_id = f"lib_{abs(hash(lib_key)) % 1000000}"
            if lib_key not in seen_libs:
                seen_libs.add(lib_key)
                add_node(
                    TopologyNode(
                        id=lib_node_id,
                        canonical_id=lib_key,
                        label=f"Library: {lib.name} {lib.version or ''}".strip(),
                        entity_type="THIRD_PARTY_LIBRARY",
                        metadata={"name": lib.name, "version": lib.version},
                    )
                )

            a_node_id = f"asset_{lib.asset_id}"
            add_edge(
                TopologyEdge(
                    id=f"edge_lib_{uuid.uuid4().hex[:12]}",
                    source_id=a_node_id,
                    target_id=lib_node_id,
                    relationship_type=TopologyRelationshipType.SERVICE_USES_PRODUCT,
                    directionality=RelationshipDirection.DIRECTED,
                    evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED,
                    confidence=lib.confidence,
                )
            )

        # 5. Asset-to-Asset Dependencies (e.g. Script -> Chunk, CSS -> Font)
        for dep in dependencies:
            src_node = asset_node_map.get(dep.source_url)
            tgt_node = asset_node_map.get(dep.target_url)
            if src_node and tgt_node and src_node != tgt_node:
                add_edge(
                    TopologyEdge(
                        id=f"edge_dep_{uuid.uuid4().hex[:12]}",
                        source_id=src_node,
                        target_id=tgt_node,
                        relationship_type=TopologyRelationshipType.DEPENDS_ON_CDN,
                        directionality=RelationshipDirection.DIRECTED,
                        evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED,
                        confidence=dep.confidence,
                    )
                )

        return nodes, edges
