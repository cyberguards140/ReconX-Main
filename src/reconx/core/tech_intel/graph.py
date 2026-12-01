"""
ReconX Stage 38 — Stage 22 Topology Graph Adapter (`TechnologyGraphAdapter`).

Projects applications, pages, assets, API endpoints, vendors, versions, evidence,
CDNs, and third-party integrations into Stage 22 `topology_service` without adding
a second graph engine or modifying the 37 fixed `TopologyRelationshipType` values.
"""

from __future__ import annotations

import hashlib
import uuid
from typing import Dict, Set

from reconx.core.tech_intel.models import TechCategory, TechIntelSession, TechScopeLevel
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import topology_service


class TechnologyGraphAdapter:
    """Projects Stage 38 technology intelligence into Stage 22 `topology_service`."""

    def project(self, session: TechIntelSession) -> Dict[str, int]:
        cfg = session.config
        if cfg.enable_graph_integration is False:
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
                    id=f"edge_s38_{uuid.uuid4().hex[:12]}",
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

        for d in session.detections:
            if d.is_false_positive:
                continue
            app_nid = f"tech_app:{hashlib.sha256(d.application.encode('utf-8')).hexdigest()[:12]}"
            add_node(
                TopologyNode(
                    id=app_nid,
                    canonical_id=d.application,
                    entity_type="APPLICATION",
                    label=d.application,
                )
            )

            tech_nid = f"tech_node:{d.tech_id}"
            add_node(
                TopologyNode(
                    id=tech_nid,
                    canonical_id=d.tech_id,
                    entity_type="TECHNOLOGY",
                    label=f"{d.canonical_name}" + (f" ({d.version_summary})" if d.version_summary else ""),
                    scope="OUT_OF_SCOPE" if d.is_third_party else "IN_SCOPE",
                    metadata={
                        "category": d.category.value,
                        "vendor": d.vendor,
                        "state": d.detection_state.value,
                        "confidence": d.confidence,
                    },
                )
            )

            prov = (
                EvidenceProvenanceType.DIRECTLY_OBSERVED
                if d.detection_state.value in ("confirmed_explicit", "strongly_supported")
                else EvidenceProvenanceType.CORRELATED
            )

            if d.category == TechCategory.CDN_HOSTING_EDGE:
                add_edge(app_nid, tech_nid, TopologyRelationshipType.HOSTNAME_USES_CDN, prov, d.confidence, {"relation": "APP_TO_HOSTING_CDN"})
            else:
                rel_tag = "APP_TO_THIRD_PARTY_INTEGRATION" if d.is_third_party else "APP_TO_TECHNOLOGY"
                add_edge(app_nid, tech_nid, TopologyRelationshipType.SERVICE_USES_PRODUCT, prov, d.confidence, {"relation": rel_tag})

            if d.vendor and d.vendor != "Independent":
                v_nid = f"tech_vendor:{hashlib.sha256(d.vendor.lower().encode('utf-8')).hexdigest()[:12]}"
                if add_node(TopologyNode(id=v_nid, canonical_id=d.vendor, entity_type="VENDOR", label=d.vendor)):
                    add_edge(tech_nid, v_nid, TopologyRelationshipType.HOST_RUNS_SERVICE, EvidenceProvenanceType.SOURCE_REPORTED, 0.95, {"relation": "TECH_TO_VENDOR"})

            for vc in d.version_candidates[:5]:
                if vc.normalized_version:
                    ver_nid = f"tech_ver:{d.tech_id}:{vc.normalized_version}"
                    if add_node(TopologyNode(id=ver_nid, canonical_id=f"{d.tech_id}@{vc.normalized_version}", entity_type="TECH_VERSION", label=f"{d.canonical_name} {vc.normalized_version}", metadata={"precision": vc.version_precision.value})):
                        add_edge(tech_nid, ver_nid, TopologyRelationshipType.SERVICE_HAS_VERSION, prov, vc.confidence, {"relation": "TECH_TO_VERSION"})

            for purl in d.page_associations[:10]:
                p_nid = f"tech_page:{hashlib.sha256(purl.encode('utf-8')).hexdigest()[:12]}"
                if add_node(TopologyNode(id=p_nid, canonical_id=purl, entity_type="PAGE", label=purl)):
                    add_edge(p_nid, tech_nid, TopologyRelationshipType.SERVICE_USES_PRODUCT, prov, d.confidence, {"relation": "PAGE_TO_TECH"})

            for aurl in d.asset_associations[:10]:
                a_nid = f"tech_asset:{hashlib.sha256(aurl.encode('utf-8')).hexdigest()[:12]}"
                if add_node(TopologyNode(id=a_nid, canonical_id=aurl, entity_type="ASSET", label=aurl.split("/")[-1] or aurl)):
                    add_edge(a_nid, tech_nid, TopologyRelationshipType.SERVICE_USES_PRODUCT, prov, d.confidence, {"relation": "ASSET_TO_TECH"})

            for ev in d.evidence_records[:5]:
                ev_nid = f"tech_ev:{ev.evidence_id}"
                if add_node(TopologyNode(id=ev_nid, canonical_id=ev.rule_id, entity_type="TECH_EVIDENCE", label=f"{ev.source_stage}:{ev.evidence_source.value}")):
                    add_edge(tech_nid, ev_nid, TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME, EvidenceProvenanceType.CORRELATED, ev.confidence_contribution, {"relation": "TECH_TO_EVIDENCE"})

        if nodes:
            topology_service.store_topology(session.target, nodes, edges)

        return {"nodes_projected": len(nodes), "edges_projected": len(edges)}
