"""
ReconX Stage 22 — Multi-Source Relationship Extraction Engine.
Extracts structured topology nodes and evidence-backed relationship edges from
domain intelligence, DNS resolutions, IP/ASN/CIDR routing, cloud assets, email posture,
TLS certificates, port discovery, and service fingerprints.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from reconx.core.topology.models import (
    EvidenceProvenanceType,
    RelationshipDirection,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
)
from reconx.core.topology.types import RELATIONSHIP_METADATA_CATALOG

logger = logging.getLogger(__name__)


class RelationshipExtractionEngine:
    """Engine that extracts canonical topology nodes and edges across all ReconX stages."""

    def __init__(self) -> None:
        self._node_cache: Dict[str, TopologyNode] = {}
        self._edge_cache: Dict[str, TopologyEdge] = {}

    def clear(self) -> None:
        """Clear memory extraction cache."""
        self._node_cache.clear()
        self._edge_cache.clear()

    # --- Node ID Helpers ---

    @staticmethod
    def canonical_node_id(entity_type: str, value: str) -> str:
        """Create deterministic canonical ID for an asset node."""
        clean = value.strip().lower()
        t = entity_type.strip().lower()
        if t in ("domain", "hostname", "subdomain"):
            return f"domain:{clean}"
        if t == "ipv4":
            return f"ipv4:{clean}"
        if t == "ipv6":
            return f"ipv6:{clean}"
        if t == "asn":
            val = clean.upper()
            if not val.startswith("AS"):
                val = f"AS{val}"
            return f"asn:{val}"
        if t == "cidr":
            return f"cidr:{clean}"
        if t == "certificate":
            return f"cert:{clean}"
        if t in ("cloud_provider", "cloud"):
            return f"cloud:{clean}"
        if t in ("cdn_provider", "cdn"):
            return f"cdn:{clean}"
        if t in ("mail_provider", "mail"):
            return f"mail:{clean}"
        if t in ("dns_provider", "dns"):
            return f"dns_provider:{clean}"
        return f"{t}:{clean}"

    @staticmethod
    def infer_host_type(target: str) -> str:
        """Infer whether a target string is IPv4, IPv6, or DOMAIN."""
        val = target.strip()
        if ":" in val:
            return "IPV6"
        if re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", val):
            return "IPV4"
        return "DOMAIN"

    # --- Node & Edge Construction ---

    def get_or_create_node(
        self,
        entity_type: str,
        value: str,
        label: Optional[str] = None,
        scope: str = "IN_SCOPE",
        confidence_level: str = "CONFIRMED",
        confidence_score: float = 1.0,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> TopologyNode:
        """Create or return an existing TopologyNode, updating timestamps."""
        node_id = self.canonical_node_id(entity_type, value)
        now = datetime.now(timezone.utc)

        if node_id in self._node_cache:
            existing = self._node_cache[node_id]
            existing.last_seen = now
            if metadata:
                existing.metadata.update(metadata)
            return existing

        node = TopologyNode(
            id=node_id,
            canonical_id=node_id,
            entity_type=entity_type.upper(),
            label=label or value,
            scope=scope,
            confidence_level=confidence_level,
            confidence_score=confidence_score,
            first_seen=now,
            last_seen=now,
            metadata=metadata or {},
        )
        self._node_cache[node_id] = node
        return node

    def create_edge(
        self,
        source_id: str,
        target_id: str,
        relationship_type: TopologyRelationshipType,
        directionality: Optional[RelationshipDirection] = None,
        evidence_type: Optional[EvidenceProvenanceType] = None,
        confidence: float = 1.0,
        confidence_level: str = "CONFIRMED",
        source_tool: str = "reconx_extraction_engine",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> TopologyEdge:
        """Create and register a deduplicated TopologyEdge."""
        meta = RELATIONSHIP_METADATA_CATALOG.get(relationship_type)
        direction = directionality or (meta.default_direction if meta else RelationshipDirection.DIRECTED)
        provenance = evidence_type or (meta.default_provenance if meta else EvidenceProvenanceType.DIRECTLY_OBSERVED)

        edge_id = TopologyEdge.compute_edge_id(source_id, target_id, relationship_type.value)

        if edge_id in self._edge_cache:
            existing = self._edge_cache[edge_id]
            if metadata:
                existing.metadata.update(metadata)
            return existing

        edge = TopologyEdge(
            id=edge_id,
            source_id=source_id,
            target_id=target_id,
            relationship_type=relationship_type,
            directionality=direction,
            evidence_type=provenance,
            confidence=confidence,
            confidence_level=confidence_level,
            source_tool=source_tool,
            observation_timestamp=datetime.now(timezone.utc),
            metadata=metadata or {},
        )
        self._edge_cache[edge_id] = edge
        return edge

    # --- Domain & Subdomain Extraction ---

    def extract_from_subdomains(
        self,
        root_domain: str,
        subdomains: List[Any],
        source_tool: str = "subdomain_discovery",
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Extract root domain, child subdomains, and ROOT_TO_SUBDOMAIN relationships."""
        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []

        root_node = self.get_or_create_node("DOMAIN", root_domain, label=root_domain)
        nodes.append(root_node)

        for sub in subdomains:
            name = sub if isinstance(sub, str) else getattr(sub, "subdomain", getattr(sub, "name", str(sub)))
            name = name.strip().lower()
            if not name or name == root_domain.lower():
                continue

            sub_node = self.get_or_create_node("DOMAIN", name, label=name)
            nodes.append(sub_node)

            edge = self.create_edge(
                source_id=root_node.id,
                target_id=sub_node.id,
                relationship_type=TopologyRelationshipType.ROOT_TO_SUBDOMAIN,
                source_tool=source_tool,
                metadata={"root": root_domain, "subdomain": name},
            )
            edges.append(edge)

        return nodes, edges

    # --- DNS & Resolution Extraction ---

    def extract_from_dns_records(
        self,
        domain: str,
        dns_records: List[Any],
        source_tool: str = "dns_resolution",
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Extract DNS records: A, AAAA, CNAME, MX, NS, TXT relationships."""
        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []

        dom_type = self.infer_host_type(domain)
        dom_node = self.get_or_create_node(dom_type, domain, label=domain)
        nodes.append(dom_node)

        for rec in dns_records:
            rec_type = getattr(rec, "record_type", getattr(rec, "type", ""))
            if hasattr(rec_type, "value"):
                rec_type = rec_type.value
            rec_type = str(rec_type).upper()

            rec_val = getattr(rec, "value", getattr(rec, "record_value", getattr(rec, "rdata", "")))
            if not rec_val:
                continue
            rec_val = str(rec_val).strip().rstrip(".")

            if rec_type == "A":
                ip_node = self.get_or_create_node("IPV4", rec_val, label=rec_val)
                nodes.append(ip_node)
                edge = self.create_edge(
                    dom_node.id,
                    ip_node.id,
                    TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV4,
                    source_tool=source_tool,
                    metadata={"dns_record": "A", "ip": rec_val},
                )
                edges.append(edge)

            elif rec_type == "AAAA":
                ip_node = self.get_or_create_node("IPV6", rec_val, label=rec_val)
                nodes.append(ip_node)
                edge = self.create_edge(
                    dom_node.id,
                    ip_node.id,
                    TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV6,
                    source_tool=source_tool,
                    metadata={"dns_record": "AAAA", "ip": rec_val},
                )
                edges.append(edge)

            elif rec_type == "CNAME":
                cname_node = self.get_or_create_node("DOMAIN", rec_val, label=rec_val)
                nodes.append(cname_node)
                edge = self.create_edge(
                    dom_node.id,
                    cname_node.id,
                    TopologyRelationshipType.HOSTNAME_ALIASES_CNAME,
                    source_tool=source_tool,
                    metadata={"dns_record": "CNAME", "target": rec_val},
                )
                edges.append(edge)

            elif rec_type == "MX":
                mx_node = self.get_or_create_node("DOMAIN", rec_val, label=rec_val)
                nodes.append(mx_node)
                edge = self.create_edge(
                    dom_node.id,
                    mx_node.id,
                    TopologyRelationshipType.DOMAIN_HAS_MX,
                    source_tool=source_tool,
                    metadata={"dns_record": "MX", "mail_exchanger": rec_val},
                )
                edges.append(edge)

            elif rec_type == "NS":
                ns_node = self.get_or_create_node("DOMAIN", rec_val, label=rec_val)
                nodes.append(ns_node)
                edge = self.create_edge(
                    dom_node.id,
                    ns_node.id,
                    TopologyRelationshipType.DOMAIN_HAS_NS,
                    source_tool=source_tool,
                    metadata={"dns_record": "NS", "nameserver": rec_val},
                )
                edges.append(edge)

            elif rec_type == "TXT":
                txt_id = f"txt:{domain.lower()}:{rec_val[:32]}"
                txt_node = self.get_or_create_node("POLICY", txt_id, label=f"TXT: {rec_val[:40]}")
                nodes.append(txt_node)
                edge = self.create_edge(
                    dom_node.id,
                    txt_node.id,
                    TopologyRelationshipType.DOMAIN_HAS_TXT,
                    source_tool=source_tool,
                    metadata={"dns_record": "TXT", "value": rec_val[:120]},
                )
                edges.append(edge)

        return nodes, edges

    # --- Network / IP / ASN / CIDR Extraction ---

    def extract_from_network(
        self,
        ip: str,
        asn: Optional[Any] = None,
        cidr: Optional[str] = None,
        org: Optional[str] = None,
        rdns: Optional[str] = None,
        source_tool: str = "network_recon",
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Extract IP address, CIDR block, ASN routing, organization, and PTR relationships."""
        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []

        ip_type = "IPV6" if ":" in ip else "IPV4"
        ip_node = self.get_or_create_node(ip_type, ip, label=ip)
        nodes.append(ip_node)

        # CIDR prefix
        if cidr:
            cidr_node = self.get_or_create_node("CIDR", cidr, label=cidr)
            nodes.append(cidr_node)
            edge_cidr = self.create_edge(
                ip_node.id,
                cidr_node.id,
                TopologyRelationshipType.IP_IN_CIDR,
                source_tool=source_tool,
                metadata={"ip": ip, "cidr": cidr},
            )
            edges.append(edge_cidr)

        # ASN
        if asn:
            asn_str = str(asn).strip()
            if hasattr(asn, "asn"):
                asn_str = str(asn.asn)
            if hasattr(asn, "asn_number"):
                asn_str = str(asn.asn_number)
            asn_label = f"AS{asn_str}" if not asn_str.upper().startswith("AS") else asn_str.upper()
            asn_node = self.get_or_create_node("ASN", asn_label, label=asn_label)
            nodes.append(asn_node)
            edge_asn = self.create_edge(
                ip_node.id,
                asn_node.id,
                TopologyRelationshipType.IP_IN_ASN,
                source_tool=source_tool,
                metadata={"ip": ip, "asn": asn_label},
            )
            edges.append(edge_asn)

            # If CIDR is present, ASN announces CIDR
            if cidr:
                edge_announce = self.create_edge(
                    asn_node.id,
                    cidr_node.id,
                    TopologyRelationshipType.ASN_ANNOUNCES_PREFIX,
                    source_tool=source_tool,
                    metadata={"asn": asn_label, "prefix": cidr},
                )
                edges.append(edge_announce)

        # Organization / Host
        if org:
            org_node = self.get_or_create_node("ORGANIZATION", org, label=org)
            nodes.append(org_node)
            edge_org = self.create_edge(
                ip_node.id,
                org_node.id,
                TopologyRelationshipType.IP_HOSTED_BY,
                source_tool=source_tool,
                metadata={"ip": ip, "organization": org},
            )
            edges.append(edge_org)

        # Reverse DNS (rDNS / PTR)
        if rdns:
            rdns_clean = rdns.strip().rstrip(".")
            rdns_node = self.get_or_create_node("DOMAIN", rdns_clean, label=rdns_clean)
            nodes.append(rdns_node)
            edge_rdns = self.create_edge(
                ip_node.id,
                rdns_node.id,
                TopologyRelationshipType.IP_HAS_RDNS,
                source_tool=source_tool,
                metadata={"ip": ip, "rdns": rdns_clean},
            )
            edges.append(edge_rdns)

        return nodes, edges

    # --- Ports & Services Extraction ---

    def extract_from_ports_and_services(
        self,
        host_or_ip: str,
        port: int,
        protocol: str = "tcp",
        service_name: Optional[str] = None,
        product: Optional[str] = None,
        version: Optional[str] = None,
        has_tls: bool = False,
        source_tool: str = "port_and_service_recon",
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Extract Port, Service, Product, Version, and TLS usage relationships."""
        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []

        host_type = self.infer_host_type(host_or_ip)
        host_node = self.get_or_create_node(host_type, host_or_ip, label=host_or_ip)
        nodes.append(host_node)

        # Port Node
        port_val = f"{host_or_ip}:{port}/{protocol.lower()}"
        port_node = self.get_or_create_node("PORT", port_val, label=f"{port}/{protocol.upper()}")
        nodes.append(port_node)

        edge_port = self.create_edge(
            host_node.id,
            port_node.id,
            TopologyRelationshipType.IP_EXPOSES_PORT,
            source_tool=source_tool,
            metadata={"port": port, "protocol": protocol},
        )
        edges.append(edge_port)

        # Service Node
        svc_name = service_name or f"svc_{port}"
        svc_val = f"{host_or_ip}:{port}:{svc_name}"
        svc_node = self.get_or_create_node("SERVICE", svc_val, label=f"{svc_name} ({port})")
        nodes.append(svc_node)

        edge_svc = self.create_edge(
            port_node.id,
            svc_node.id,
            TopologyRelationshipType.PORT_IDENTIFIES_SERVICE,
            source_tool=source_tool,
            metadata={"service": svc_name, "port": port},
        )
        edges.append(edge_svc)

        # Host runs service
        edge_host_svc = self.create_edge(
            host_node.id,
            svc_node.id,
            TopologyRelationshipType.HOST_RUNS_SERVICE,
            source_tool=source_tool,
            metadata={"service": svc_name},
        )
        edges.append(edge_host_svc)

        # Product Node
        if product:
            prod_node = self.get_or_create_node("PRODUCT", product, label=product)
            nodes.append(prod_node)
            edge_prod = self.create_edge(
                svc_node.id,
                prod_node.id,
                TopologyRelationshipType.SERVICE_USES_PRODUCT,
                source_tool=source_tool,
                metadata={"product": product},
            )
            edges.append(edge_prod)

            # Version Node
            if version:
                ver_val = f"{product}:{version}"
                ver_node = self.get_or_create_node("VERSION", ver_val, label=f"v{version}")
                nodes.append(ver_node)
                edge_ver = self.create_edge(
                    svc_node.id,
                    ver_node.id,
                    TopologyRelationshipType.SERVICE_HAS_VERSION,
                    source_tool=source_tool,
                    metadata={"product": product, "version": version},
                )
                edges.append(edge_ver)

        # TLS
        if has_tls:
            tls_node = self.get_or_create_node("TLS_PROFILE", f"tls:{port_val}", label=f"TLS ({port})")
            nodes.append(tls_node)
            edge_tls = self.create_edge(
                svc_node.id,
                tls_node.id,
                TopologyRelationshipType.SERVICE_USES_TLS,
                source_tool=source_tool,
                metadata={"tls_enabled": True},
            )
            edges.append(edge_tls)

        return nodes, edges

    # --- TLS & Certificates Extraction ---

    def extract_from_certificate(
        self,
        endpoint_or_domain: str,
        sha256_fingerprint: str,
        subject_cn: Optional[str] = None,
        sans: Optional[List[str]] = None,
        issuer_ca: Optional[str] = None,
        source_tool: str = "certificate_recon",
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Extract Certificate, SAN hostnames, CA issuer, and coverage relationships."""
        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []

        cert_val = sha256_fingerprint.lower()
        cert_node = self.get_or_create_node("CERTIFICATE", cert_val, label=f"Cert {cert_val[:8]}...")
        nodes.append(cert_node)

        # Endpoint presents or uses cert
        host_type = self.infer_host_type(endpoint_or_domain)
        host_node = self.get_or_create_node(host_type, endpoint_or_domain, label=endpoint_or_domain)
        nodes.append(host_node)

        edge_uses = self.create_edge(
            host_node.id,
            cert_node.id,
            TopologyRelationshipType.DOMAIN_USES_CERTIFICATE,
            source_tool=source_tool,
            metadata={"cert_fingerprint": cert_val},
        )
        edges.append(edge_uses)

        # Subject CN and SANs covered by cert
        covered_hosts: Set[str] = set()
        if subject_cn:
            covered_hosts.add(subject_cn.strip().lower())
        if sans:
            for s in sans:
                if s:
                    covered_hosts.add(s.strip().lower())

        for h in covered_hosts:
            h_type = self.infer_host_type(h)
            san_node = self.get_or_create_node(h_type, h, label=h)
            nodes.append(san_node)
            edge_cover = self.create_edge(
                cert_node.id,
                san_node.id,
                TopologyRelationshipType.CERT_COVERS_HOSTNAME,
                source_tool=source_tool,
                metadata={"hostname": h},
            )
            edges.append(edge_cover)

        # Certificate Authority Issuer
        if issuer_ca:
            ca_node = self.get_or_create_node("CA_ISSUER", issuer_ca, label=issuer_ca)
            nodes.append(ca_node)
            edge_ca = self.create_edge(
                cert_node.id,
                ca_node.id,
                TopologyRelationshipType.CERT_ISSUED_BY_CA,
                source_tool=source_tool,
                metadata={"issuer": issuer_ca},
            )
            edges.append(edge_ca)

        return nodes, edges

    # --- Cloud & Hosting Extraction ---

    def extract_from_cloud(
        self,
        asset: str,
        provider_name: str,
        service_category: Optional[str] = None,
        is_cdn: bool = False,
        cname_target: Optional[str] = None,
        source_tool: str = "cloud_recon",
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Extract Cloud/CDN provider, hosting dependencies, and CNAME mappings."""
        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []

        asset_type = self.infer_host_type(asset)
        asset_node = self.get_or_create_node(asset_type, asset, label=asset)
        nodes.append(asset_node)

        prov_clean = provider_name.strip()
        prov_type = "CDN_PROVIDER" if is_cdn else "CLOUD_PROVIDER"
        prov_node = self.get_or_create_node(prov_type, prov_clean, label=prov_clean)
        nodes.append(prov_node)

        # Direct hosting/cloud relationship
        if is_cdn:
            edge_cdn = self.create_edge(
                asset_node.id,
                prov_node.id,
                TopologyRelationshipType.HOSTNAME_USES_CDN,
                source_tool=source_tool,
                metadata={"provider": prov_clean, "category": service_category},
            )
            edges.append(edge_cdn)
            # Architectural dependency
            edge_dep = self.create_edge(
                asset_node.id,
                prov_node.id,
                TopologyRelationshipType.DEPENDS_ON_CDN,
                source_tool=source_tool,
                metadata={"provider": prov_clean},
            )
            edges.append(edge_dep)
        else:
            edge_cloud = self.create_edge(
                asset_node.id,
                prov_node.id,
                TopologyRelationshipType.IP_USES_CLOUD_PROVIDER,
                source_tool=source_tool,
                metadata={"provider": prov_clean, "category": service_category},
            )
            edges.append(edge_cloud)

        # CNAME to provider
        if cname_target:
            cname_node = self.get_or_create_node("DOMAIN", cname_target, label=cname_target)
            nodes.append(cname_node)
            edge_cname = self.create_edge(
                asset_node.id,
                cname_node.id,
                TopologyRelationshipType.CNAME_POINTS_TO_PROVIDER,
                source_tool=source_tool,
                metadata={"cname_target": cname_target, "provider": prov_clean},
            )
            edges.append(edge_cname)

        return nodes, edges

    # --- Email Extraction ---

    def extract_from_email(
        self,
        domain: str,
        mx_hosts: Optional[List[str]] = None,
        has_spf: bool = False,
        has_dmarc: bool = False,
        has_dkim: bool = False,
        mail_provider: Optional[str] = None,
        source_tool: str = "email_recon",
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Extract Email infrastructure: MX, SPF, DMARC, DKIM policies, and mail providers."""
        nodes: List[TopologyNode] = []
        edges: List[TopologyEdge] = []

        dom_node = self.get_or_create_node("DOMAIN", domain, label=domain)
        nodes.append(dom_node)

        # MX Hosts
        if mx_hosts:
            for mx in mx_hosts:
                mx_clean = mx.strip().rstrip(".")
                mx_node = self.get_or_create_node("DOMAIN", mx_clean, label=mx_clean)
                nodes.append(mx_node)
                edge_mx = self.create_edge(
                    dom_node.id,
                    mx_node.id,
                    TopologyRelationshipType.DOMAIN_HAS_MX,
                    source_tool=source_tool,
                    metadata={"mx": mx_clean},
                )
                edges.append(edge_mx)

        # Policies
        if has_spf:
            spf_node = self.get_or_create_node("POLICY", f"spf:{domain.lower()}", label=f"SPF: {domain}")
            nodes.append(spf_node)
            edge_spf = self.create_edge(
                dom_node.id,
                spf_node.id,
                TopologyRelationshipType.DOMAIN_HAS_SPF,
                source_tool=source_tool,
                metadata={"domain": domain},
            )
            edges.append(edge_spf)

        if has_dmarc:
            dmarc_node = self.get_or_create_node("POLICY", f"dmarc:{domain.lower()}", label=f"DMARC: {domain}")
            nodes.append(dmarc_node)
            edge_dmarc = self.create_edge(
                dom_node.id,
                dmarc_node.id,
                TopologyRelationshipType.DOMAIN_HAS_DMARC,
                source_tool=source_tool,
                metadata={"domain": domain},
            )
            edges.append(edge_dmarc)

        if has_dkim:
            dkim_node = self.get_or_create_node("POLICY", f"dkim:{domain.lower()}", label=f"DKIM: {domain}")
            nodes.append(dkim_node)
            edge_dkim = self.create_edge(
                dom_node.id,
                dkim_node.id,
                TopologyRelationshipType.DOMAIN_HAS_DKIM,
                source_tool=source_tool,
                metadata={"domain": domain},
            )
            edges.append(edge_dkim)

        # Mail Provider dependency
        if mail_provider:
            mp_node = self.get_or_create_node("MAIL_PROVIDER", mail_provider, label=mail_provider)
            nodes.append(mp_node)
            edge_mp = self.create_edge(
                dom_node.id,
                mp_node.id,
                TopologyRelationshipType.DEPENDS_ON_MAIL_PROVIDER,
                source_tool=source_tool,
                metadata={"provider": mail_provider},
            )
            edges.append(edge_mp)

        return nodes, edges

    # --- Generic Ingestion from Graph Dicts ---

    def extract_from_graph(
        self,
        nodes: List[Dict[str, Any]],
        edges: List[Dict[str, Any]],
        source_tool: str = "graph_ingest",
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Ingest generic graph nodes and edges into canonical TopologyNodes and TopologyEdges."""
        out_nodes: List[TopologyNode] = []
        out_edges: List[TopologyEdge] = []

        # Mapping from input id to canonical id
        id_map: Dict[str, str] = {}

        for n in nodes:
            raw_id = str(n.get("id", ""))
            entity_type = str(n.get("type", n.get("asset_type", "GENERIC"))).upper()
            val = str(n.get("value", n.get("properties", {}).get("endpoint", raw_id)))
            label = str(n.get("label", n.get("properties", {}).get("label", val)))
            scope = str(n.get("scope", "IN_SCOPE"))
            conf_level = str(n.get("confidence_level", "CONFIRMED"))
            conf_score = float(n.get("confidence_score", n.get("confidence", 1.0)))
            meta = n.get("properties", n.get("attributes", {}))

            top_node = self.get_or_create_node(
                entity_type=entity_type,
                value=val,
                label=label,
                scope=scope,
                confidence_level=conf_level,
                confidence_score=conf_score,
                metadata=meta,
            )
            id_map[raw_id] = top_node.id
            out_nodes.append(top_node)

        for e in edges:
            src_raw = str(e.get("source_id", e.get("source", "")))
            tgt_raw = str(e.get("target_id", e.get("target", "")))
            src_id = id_map.get(src_raw, src_raw)
            tgt_id = id_map.get(tgt_raw, tgt_raw)

            rel_type_str = str(e.get("relationship_type", e.get("type", "UNKNOWN"))).upper()
            rel_type = TopologyRelationshipType.__members__.get(
                rel_type_str,
                TopologyRelationshipType.SHARED_INFRASTRUCTURE,
            )
            conf = float(e.get("confidence", 1.0))
            meta = e.get("attributes", e.get("properties", {}))

            top_edge = self.create_edge(
                source_id=src_id,
                target_id=tgt_id,
                relationship_type=rel_type,
                confidence=conf,
                source_tool=source_tool,
                metadata=meta,
            )
            out_edges.append(top_edge)

        return out_nodes, out_edges

    def merge_and_deduplicate(
        self,
        nodes: List[TopologyNode],
        edges: List[TopologyEdge],
    ) -> Tuple[List[TopologyNode], List[TopologyEdge]]:
        """Return unique nodes and edges preserving latest metadata."""
        node_map: Dict[str, TopologyNode] = {}
        for n in nodes:
            if n.id in node_map:
                existing = node_map[n.id]
                existing.last_seen = max(existing.last_seen, n.last_seen)
                existing.metadata.update(n.metadata)
            else:
                node_map[n.id] = n

        edge_map: Dict[str, TopologyEdge] = {}
        for e in edges:
            if e.id in edge_map:
                existing_edge = edge_map[e.id]
                existing_edge.observation_timestamp = max(
                    existing_edge.observation_timestamp,
                    e.observation_timestamp,
                )
                existing_edge.metadata.update(e.metadata)
            else:
                edge_map[e.id] = e

        return list(node_map.values()), list(edge_map.values())


# Singleton instance
relationship_extraction_engine = RelationshipExtractionEngine()
