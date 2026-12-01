"""
ReconX Stage 41 — Stage 22 & Stage 37 Lifecycle Relationship Graph Adapter.
"""

from __future__ import annotations

import hashlib
from typing import Dict, List, Set
import uuid

from reconx.core.tech_lifecycle.models import TechLifecycleSession
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import topology_service


class LifecycleGraphAdapter:
    """Projects normalized Stage 41 technology lifecycle nodes & provenance onto Stage 22 topology."""

    @staticmethod
    def _nid(prefix: str, key: str) -> str:
        return f"tl_{prefix}:{hashlib.sha256(key.encode('utf-8')).hexdigest()[:12]}"

    def project(self, session: TechLifecycleSession) -> Dict[str, int]:
        if session.config.enable_graph_integration is False:
            return {"nodes_added": 0, "edges_added": 0}

        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []
        seen_n: Set[str] = set()

        def add_n(n: TopologyNode) -> str:
            if n.id not in seen_n:
                seen_n.add(n.id)
                nodes.append(n)
            return n.id

        def add_e(src: str, dst: str, rel: TopologyRelationshipType, meta: Dict[str, str], conf: float) -> None:
            edges.append(
                TopologyEdge(
                    id=f"edge_tl_{uuid.uuid4().hex[:12]}",
                    source_id=src,
                    target_id=dst,
                    relationship_type=rel,
                    directionality=RelationshipDirection.DIRECTED,
                    evidence_type=EvidenceProvenanceType.CORRELATED,
                    confidence=conf,
                    metadata=meta,
                )
            )

        obs_map = {o.obs_id: o for o in session.observations}
        for ev in session.evaluations[:150]:
            obs = obs_map.get(ev.obs_id)
            app_id = add_n(TopologyNode(id=self._nid("app", ev.application), canonical_id=ev.application, entity_type="APPLICATION", label=ev.application))
            prod_id = add_n(
                TopologyNode(
                    id=self._nid("prod", ev.product_name),
                    canonical_id=ev.product_id or ev.product_name,
                    entity_type="PRODUCT",
                    label=f"{ev.product_name} ({ev.category.value})",
                )
            )
            add_e(app_id, prod_id, TopologyRelationshipType.SERVICE_USES_PRODUCT, {"stage": "41", "relation": "app_to_product"}, ev.tech_detection_confidence)

            if ev.vendor_name and ev.vendor_name != "Unknown":
                vend_id = add_n(TopologyNode(id=self._nid("vend", ev.vendor_name), canonical_id=ev.vendor_name, entity_type="VENDOR", label=ev.vendor_name))
                add_e(prod_id, vend_id, TopologyRelationshipType.SHARED_INFRASTRUCTURE, {"relation": "product_to_vendor"}, 0.90)

            ver_lbl = f"{ev.product_name} {ev.normalized_version or 'unknown'}"
            ver_id = add_n(TopologyNode(id=self._nid("ver", ver_lbl), canonical_id=ver_lbl, entity_type="VERSION", label=ver_lbl))
            add_e(app_id, ver_id, TopologyRelationshipType.SERVICE_HAS_VERSION, {"relation": "app_to_version"}, ev.version_identification_confidence or 0.5)

            st_lbl = f"{ver_lbl} [{ev.lifecycle_status.value}]"
            st_id = add_n(
                TopologyNode(
                    id=self._nid("eol", st_lbl),
                    canonical_id=ev.eval_id,
                    entity_type="LIFECYCLE_STATUS",
                    label=st_lbl,
                    metadata={"lifecycle_status": ev.lifecycle_status.value, "eol_date": ev.eol_date or ""},
                )
            )
            add_e(ver_id, st_id, TopologyRelationshipType.SERVICE_HAS_VERSION, {"relation": "version_to_lifecycle_status"}, ev.lifecycle_data_confidence or 0.5)

            if obs and obs.infra_context:
                inf_id = add_n(TopologyNode(id=self._nid("inf", obs.infra_context), canonical_id=obs.infra_context, entity_type="INFRASTRUCTURE", label=obs.infra_context))
                add_e(prod_id, inf_id, TopologyRelationshipType.HOSTNAME_USES_CDN, {"relation": "tech_to_hosting_infra"}, 0.75)

            if obs and obs.frontend_asset:
                fe_id = add_n(TopologyNode(id=self._nid("fe", obs.frontend_asset), canonical_id=obs.frontend_asset, entity_type="FRONTEND_ASSET", label=obs.frontend_asset))
                add_e(prod_id, fe_id, TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME, {"relation": "tech_to_frontend_asset"}, 0.75)

        if nodes:
            topology_service.store_topology(session.target, nodes, edges)
        return {"nodes_added": len(nodes), "edges_added": len(edges)}
