"""
ReconX Stage 39 — Stage 22 Relationship Graph Adapter (`InfraGraphAdapter`).

Projects Domain -> CDN/WAF/Hosting/Proxy/LB/DNS/ASN/IP/CNAME/Cert/Tech/Evidence nodes & edges
onto existing Stage 22 `topology_service` without altering the 37 fixed `TopologyRelationshipType` values.
"""

from __future__ import annotations

import hashlib
import uuid
from typing import Dict, Set

from reconx.core.infra_intel.models import InfraCategory, InfraIntelSession
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.service import topology_service


class InfraGraphAdapter:
    """Projects Stage 39 infrastructure classifications, DNS chains, ASN/IPs & TLS into Stage 22 topology_service."""

    def project(self, session: InfraIntelSession) -> Dict[str, int]:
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

        def add_edge(src: str, dst: str, rel: TopologyRelationshipType, prov: EvidenceProvenanceType, conf: float, meta: dict) -> bool:
            if src not in seen_nodes or dst not in seen_nodes:
                return False
            ekey = (src, dst, rel.value, meta.get("stage39_relation", ""))
            if ekey in seen_edges:
                return True
            if len(edges) >= max_edges:
                return False
            seen_edges.add(ekey)
            edges.append(
                TopologyEdge(
                    id=f"edge_s39_{uuid.uuid4().hex[:12]}",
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

        def _dom_nid(dom: str) -> str:
            return f"infra_dom:{hashlib.sha256(dom.encode('utf-8')).hexdigest()[:12]}"

        for rec in session.classifications:
            if rec.is_false_positive:
                continue
            dnid = _dom_nid(rec.domain)
            add_node(TopologyNode(id=dnid, canonical_id=rec.domain, entity_type="DOMAIN", label=rec.domain))

            prov = (
                EvidenceProvenanceType.DIRECTLY_OBSERVED
                if rec.confidence_band.value in ("confirmed_multi_source", "strongly_supported")
                else EvidenceProvenanceType.CORRELATED
            )

            pnid = f"infra_prov:{rec.infra_role.value}:{rec.provider_id}"
            add_node(
                TopologyNode(
                    id=pnid,
                    canonical_id=rec.provider_id,
                    entity_type=rec.infra_role.value.upper(),
                    label=f"{rec.provider_name} [{rec.infra_role.value}]",
                    scope="OUT_OF_SCOPE" if rec.is_shared_infra else "IN_SCOPE",
                    metadata={
                        "confidence": rec.confidence,
                        "waf_state": rec.waf_state.value,
                        "origin_edge_state": rec.origin_edge_state.value,
                    },
                )
            )

            if rec.infra_role == InfraCategory.CDN:
                add_edge(dnid, pnid, TopologyRelationshipType.HOSTNAME_USES_CDN, prov, rec.confidence, {"stage39_relation": "DOMAIN_TO_CDN"})
            elif rec.infra_role == InfraCategory.DNS_PROVIDER:
                add_edge(dnid, pnid, TopologyRelationshipType.DEPENDS_ON_DNS_PROVIDER, prov, rec.confidence, {"stage39_relation": "DOMAIN_TO_DNS_PROVIDER"})
            elif rec.infra_role in (InfraCategory.HOSTING_PROVIDER, InfraCategory.CLOUD_PROVIDER, InfraCategory.MANAGED_PLATFORM):
                add_edge(dnid, pnid, TopologyRelationshipType.IP_USES_CLOUD_PROVIDER, prov, rec.confidence, {"stage39_relation": "DOMAIN_TO_HOSTING"})
            else:
                add_edge(dnid, pnid, TopologyRelationshipType.HOST_RUNS_SERVICE, prov, rec.confidence, {"stage39_relation": f"DOMAIN_TO_{rec.infra_role.value.upper()}"})

            if rec.application:
                anid = f"infra_app:{hashlib.sha256(rec.application.encode('utf-8')).hexdigest()[:12]}"
                if add_node(TopologyNode(id=anid, canonical_id=rec.application, entity_type="APPLICATION", label=rec.application)):
                    rel_t = TopologyRelationshipType.DEPENDS_ON_CDN if rec.infra_role == InfraCategory.CDN else TopologyRelationshipType.SERVICE_USES_PRODUCT
                    add_edge(anid, pnid, rel_t, prov, rec.confidence, {"stage39_relation": "APP_TO_INFRA"})

            for tid in rec.related_tech_ids[:5]:
                tnid = f"tech_node:{tid}"
                if add_node(TopologyNode(id=tnid, canonical_id=tid, entity_type="TECHNOLOGY", label=tid)):
                    add_edge(pnid, tnid, TopologyRelationshipType.SERVICE_USES_PRODUCT, EvidenceProvenanceType.CORRELATED, rec.confidence, {"stage39_relation": "INFRA_TO_TECHNOLOGY"})

            for ev in rec.evidence_records[:5]:
                enid = f"infra_ev:{ev.evidence_id}"
                if add_node(TopologyNode(id=enid, canonical_id=ev.rule_id, entity_type="INFRA_EVIDENCE", label=f"{ev.source_stage}:{ev.evidence_source.value}")):
                    add_edge(pnid, enid, TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME, EvidenceProvenanceType.CORRELATED, ev.confidence_contribution, {"stage39_relation": "INFRA_TO_EVIDENCE"})

        for chain in session.dns_chains:
            dnid = _dom_nid(chain.domain)
            add_node(TopologyNode(id=dnid, canonical_id=chain.domain, entity_type="DOMAIN", label=chain.domain))
            for hop in chain.chain_hops:
                cnid = f"infra_cname:{hashlib.sha256(str(hop['target']).encode('utf-8')).hexdigest()[:12]}"
                if add_node(TopologyNode(id=cnid, canonical_id=str(hop["target"]), entity_type="CNAME", label=str(hop["target"]))):
                    add_edge(dnid, cnid, TopologyRelationshipType.HOSTNAME_ALIASES_CNAME, EvidenceProvenanceType.DIRECTLY_OBSERVED, 0.95, {"stage39_relation": "DOMAIN_TO_CNAME"})

        for aip in session.asn_ip_records:
            dnid = _dom_nid(aip.domain)
            add_node(TopologyNode(id=dnid, canonical_id=aip.domain, entity_type="DOMAIN", label=aip.domain))
            ip_nid = f"infra_ip:{aip.ip_address}"
            if add_node(TopologyNode(id=ip_nid, canonical_id=aip.ip_address, entity_type="IP", label=aip.ip_address)):
                ip_rel = TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV6 if aip.ip_version == 6 else TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV4
                add_edge(dnid, ip_nid, ip_rel, EvidenceProvenanceType.DIRECTLY_OBSERVED, 0.95, {"stage39_relation": "DOMAIN_TO_IP"})
                if aip.asn:
                    asn_nid = f"infra_asn:{aip.asn}"
                    if add_node(TopologyNode(id=asn_nid, canonical_id=f"AS{aip.asn}", entity_type="ASN", label=f"AS{aip.asn} {aip.as_org or ''}".strip())):
                        add_edge(ip_nid, asn_nid, TopologyRelationshipType.IP_IN_ASN, EvidenceProvenanceType.DIRECTLY_OBSERVED, 0.95, {"stage39_relation": "IP_TO_ASN"})

        for tcorr in session.tls_correlations:
            dnid = _dom_nid(tcorr.domain)
            if tcorr.cert_sha256:
                cnid = f"infra_cert:{tcorr.cert_sha256[:16]}"
                if add_node(TopologyNode(id=cnid, canonical_id=tcorr.cert_sha256, entity_type="CERTIFICATE", label=tcorr.issuer_org or tcorr.subject_cn or "TLS Cert")):
                    add_edge(dnid, cnid, TopologyRelationshipType.SERVICE_PRESENTS_CERT, EvidenceProvenanceType.DIRECTLY_OBSERVED, 0.90, {"stage39_relation": "DOMAIN_TO_CERTIFICATE"})

        if nodes:
            topology_service.store_topology(session.target, nodes, edges)

        return {"nodes_projected": len(nodes), "edges_projected": len(edges)}
