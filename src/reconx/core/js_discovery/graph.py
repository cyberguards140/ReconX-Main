"""ReconX Stage 32 — JavaScript Dependency Graph Adapter.

Projects JavaScript bundles, chunks, inline scripts, workers, source maps,
and libraries into the Stage 22 Network Topology Graph.
"""

from __future__ import annotations

import logging
import uuid
from typing import Dict, List, Tuple

from reconx.core.js_discovery.models import (
    InlineScriptBlock,
    JsAssetInventoryItem,
    JsDependencyEdge,
    ManifestAssetReference,
)
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import topology_service

logger = logging.getLogger("reconx.core.js_discovery.graph")


class JsGraphAdapter:
    """Projects JavaScript asset discovery into the Stage 22 Network Topology graph."""

    @classmethod
    def project_to_topology(
        cls,
        target: str,
        items: List[JsAssetInventoryItem],
        inline_scripts: List[InlineScriptBlock],
        manifests: List[ManifestAssetReference],
        dependencies: List[JsDependencyEdge],
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Construct TopologyNode and TopologyEdge records from JavaScript asset intelligence."""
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
        root_node_id = f"js_target_{abs(hash(target)) % 1000000}"
        add_node(
            TopologyNode(
                id=root_node_id,
                canonical_id=target,
                label=f"Target: {target}",
                entity_type="APPLICATION_ROOT",
                metadata={"target": target},
            )
        )

        # 2. Script Inventory Nodes
        script_node_map: Dict[str, str] = {}
        for s in items:
            s_node_id = f"js_asset_{s.asset_id}"
            script_node_map[s.url] = s_node_id
            script_node_map[s.normalized_url] = s_node_id

            label_name = s.url.split("/")[-1] or s.url
            if len(label_name) > 35:
                label_name = label_name[:32] + "..."

            add_node(
                TopologyNode(
                    id=s_node_id,
                    canonical_id=s.normalized_url,
                    label=label_name,
                    entity_type="JAVASCRIPT_BUNDLE",
                    metadata={
                        "category": s.script_category.value,
                        "hosting": s.hosting_classification.value,
                        "build_tool": s.build_tool.value,
                        "size": s.content_length,
                        "hash": s.hash_sha256,
                    },
                )
            )

            # Link Root -> Script
            add_edge(
                TopologyEdge(
                    id=f"edge_js_root_{uuid.uuid4().hex[:12]}",
                    source_id=root_node_id,
                    target_id=s_node_id,
                    relationship_type=TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME,
                    directionality=RelationshipDirection.DIRECTED,
                    evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED,
                    confidence=s.confidence,
                )
            )

            # Link CDN if present
            if s.cdn_provider:
                cdn_node_id = f"js_cdn_{abs(hash(s.cdn_provider)) % 1000000}"
                add_node(
                    TopologyNode(
                        id=cdn_node_id,
                        canonical_id=s.cdn_provider,
                        label=f"CDN: {s.cdn_provider}",
                        entity_type="CDN_PROVIDER",
                        metadata={"cdn": s.cdn_provider},
                    )
                )
                add_edge(
                    TopologyEdge(
                        id=f"edge_js_cdn_{uuid.uuid4().hex[:12]}",
                        source_id=s_node_id,
                        target_id=cdn_node_id,
                        relationship_type=TopologyRelationshipType.HOSTNAME_USES_CDN,
                        directionality=RelationshipDirection.DIRECTED,
                        evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED,
                        confidence=0.95,
                    )
                )

        # 3. Inline Script Nodes
        for inl in inline_scripts:
            inl_node_id = f"js_inline_{inl.inline_id}"
            add_node(
                TopologyNode(
                    id=inl_node_id,
                    canonical_id=f"{inl.source_page_url}#inline_{inl.position_index}",
                    label=f"Inline #{inl.position_index} ({inl.char_length}c)",
                    entity_type="INLINE_SCRIPT_BLOCK",
                    metadata={
                        "page": inl.source_page_url,
                        "length": inl.char_length,
                        "hash": inl.hash_sha256,
                        "is_module": inl.has_module_syntax,
                    },
                )
            )
            # Edge Root -> Inline
            add_edge(
                TopologyEdge(
                    id=f"edge_js_inl_{uuid.uuid4().hex[:12]}",
                    source_id=root_node_id,
                    target_id=inl_node_id,
                    relationship_type=TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME,
                    directionality=RelationshipDirection.DIRECTED,
                    evidence_type=EvidenceProvenanceType.DIRECTLY_OBSERVED,
                    confidence=1.0,
                )
            )

        # 4. Dependencies
        for dep in dependencies:
            src_node = script_node_map.get(dep.source_id)
            tgt_node = script_node_map.get(dep.target_id)
            if src_node and tgt_node and src_node != tgt_node:
                add_edge(
                    TopologyEdge(
                        id=f"edge_dep_{uuid.uuid4().hex[:12]}",
                        source_id=src_node,
                        target_id=tgt_node,
                        relationship_type=TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME,
                        directionality=RelationshipDirection.DIRECTED,
                        evidence_type=EvidenceProvenanceType.STATICALLY_EXTRACTED,
                        confidence=dep.confidence,
                    )
                )

        return nodes, edges
