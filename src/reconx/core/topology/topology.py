"""
ReconX Stage 22 — Infrastructure Topology Analyzer & Dependency Identification.
Generates specialized infrastructure views (Domain, Network, Service, Certificate, Cloud, Email),
computes infrastructure dependency graphs, and discovers single points of failure (SPOF)
and shared infrastructure concentrations.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional, Set

from reconx.core.topology.graph import topology_graph_engine
from reconx.core.topology.models import (
    InfrastructureDependency,
    TopologyEdge,
    TopologyNode,
    TopologyRelationshipType,
    TopologyView,
    TopologyViewType,
)
from reconx.core.topology.types import list_dependency_relationships

logger = logging.getLogger(__name__)


class InfrastructureTopologyAnalyzer:
    """Analyzes infrastructure assets and relationship edges to generate specialized topology views and dependency assessments."""

    def __init__(self) -> None:
        pass

    # --- Specialized View Generators ---

    def generate_domain_topology(
        self,
        target: str,
        nodes: List[TopologyNode],
        edges: List[TopologyEdge],
    ) -> TopologyView:
        """Domain & DNS view: Root apex, subdomains, CNAME chains, nameservers, and resolution mappings."""
        view = topology_graph_engine.filter_by_view(target, nodes, edges, TopologyViewType.DOMAIN)
        view.dependencies = self.analyze_dependencies(target, view.nodes, view.edges, filter_type="DNS")
        return view

    def generate_network_topology(
        self,
        target: str,
        nodes: List[TopologyNode],
        edges: List[TopologyEdge],
    ) -> TopologyView:
        """Network & Routing view: IPv4, IPv6, CIDR prefixes, Autonomous Systems, and PTR records."""
        view = topology_graph_engine.filter_by_view(target, nodes, edges, TopologyViewType.NETWORK)
        view.dependencies = self.analyze_dependencies(target, view.nodes, view.edges, filter_type="NETWORK")
        return view

    def generate_service_topology(
        self,
        target: str,
        nodes: List[TopologyNode],
        edges: List[TopologyEdge],
    ) -> TopologyView:
        """Service & Port view: Open ports, running network services, software products, and versions."""
        view = topology_graph_engine.filter_by_view(target, nodes, edges, TopologyViewType.SERVICE)
        return view

    def generate_certificate_topology(
        self,
        target: str,
        nodes: List[TopologyNode],
        edges: List[TopologyEdge],
    ) -> TopologyView:
        """Certificate & Identity view: Leaf certificates, CA trust chains, SAN coverage, and cert reuse."""
        view = topology_graph_engine.filter_by_view(target, nodes, edges, TopologyViewType.CERTIFICATE)
        view.dependencies = self.analyze_dependencies(target, view.nodes, view.edges, filter_type="CERTIFICATE")
        return view

    def generate_cloud_topology(
        self,
        target: str,
        nodes: List[TopologyNode],
        edges: List[TopologyEdge],
    ) -> TopologyView:
        """Cloud & CDN view: Cloud provider ranges, CDN fronting, SaaS delegations, and external dependencies."""
        view = topology_graph_engine.filter_by_view(target, nodes, edges, TopologyViewType.CLOUD)
        view.dependencies = self.analyze_dependencies(target, view.nodes, view.edges, filter_type="CLOUD")
        return view

    def generate_email_topology(
        self,
        target: str,
        nodes: List[TopologyNode],
        edges: List[TopologyEdge],
    ) -> TopologyView:
        """Email Infrastructure view: Mail exchangers (MX), SPF, DMARC, DKIM policies, and mail hosts."""
        view = topology_graph_engine.filter_by_view(target, nodes, edges, TopologyViewType.EMAIL)
        view.dependencies = self.analyze_dependencies(target, view.nodes, view.edges, filter_type="MAIL")
        return view

    def generate_full_topology(
        self,
        target: str,
        nodes: List[TopologyNode],
        edges: List[TopologyEdge],
    ) -> TopologyView:
        """Full unified infrastructure topology connecting all domains, networks, services, and clouds."""
        view = topology_graph_engine.filter_by_view(target, nodes, edges, TopologyViewType.FULL)
        view.dependencies = self.analyze_dependencies(target, view.nodes, view.edges)
        return view

    # --- Dependency Analysis ---

    def analyze_dependencies(
        self,
        target: str,
        nodes: List[TopologyNode],
        edges: List[TopologyEdge],
        filter_type: Optional[str] = None,
    ) -> List[InfrastructureDependency]:
        """
        Identify external architectural dependencies and single points of failure (SPOFs):
        - DNS Provider dependencies (NS delegation)
        - CDN / Edge security dependencies
        - Mail hosting dependencies (MX delegation)
        - Cloud infrastructure hosting dependencies
        - Certificate Authority dependencies
        """
        node_map = {n.id: n for n in nodes}
        dependencies: List[InfrastructureDependency] = []
        now = datetime.now(timezone.utc)

        # Group edges by source asset and dependency type
        dns_delegations: Dict[str, Set[str]] = defaultdict(set)
        mail_delegations: Dict[str, Set[str]] = defaultdict(set)
        cdn_delegations: Dict[str, Set[str]] = defaultdict(set)
        cloud_delegations: Dict[str, Set[str]] = defaultdict(set)
        ca_delegations: Dict[str, Set[str]] = defaultdict(set)

        for edge in edges:
            rel = edge.relationship_type
            src_node = node_map.get(edge.source_id)
            tgt_node = node_map.get(edge.target_id)
            src_label = src_node.label if src_node else edge.source_id
            tgt_label = tgt_node.label if tgt_node else edge.target_id

            if rel in (TopologyRelationshipType.DOMAIN_HAS_NS, TopologyRelationshipType.DEPENDS_ON_DNS_PROVIDER):
                dns_delegations[src_label].add(tgt_label)

            elif rel in (TopologyRelationshipType.DOMAIN_HAS_MX, TopologyRelationshipType.DEPENDS_ON_MAIL_PROVIDER):
                mail_delegations[src_label].add(tgt_label)

            elif rel in (TopologyRelationshipType.HOSTNAME_USES_CDN, TopologyRelationshipType.DEPENDS_ON_CDN):
                cdn_delegations[src_label].add(tgt_label)

            elif rel in (TopologyRelationshipType.IP_USES_CLOUD_PROVIDER, TopologyRelationshipType.IP_HOSTED_BY):
                cloud_delegations[src_label].add(tgt_label)

            elif rel == TopologyRelationshipType.CERT_ISSUED_BY_CA:
                ca_delegations[src_label].add(tgt_label)

        # 1. DNS Provider Dependencies
        if not filter_type or filter_type.upper() in ("DNS", "DOMAIN"):
            for asset, providers in dns_delegations.items():
                is_spof = len(providers) <= 1
                for prov in providers:
                    dependencies.append(
                        InfrastructureDependency(
                            source_asset=asset,
                            provider_asset=prov,
                            dependency_type="DNS",
                            is_critical=is_spof,
                            evidence=f"Authoritative DNS delegation to {prov} (total DNS providers: {len(providers)})",
                            observed_at=now,
                        )
                    )

        # 2. CDN Dependencies
        if not filter_type or filter_type.upper() in ("CDN", "CLOUD"):
            for asset, cdns in cdn_delegations.items():
                is_spof = len(cdns) <= 1
                for cdn in cdns:
                    dependencies.append(
                        InfrastructureDependency(
                            source_asset=asset,
                            provider_asset=cdn,
                            dependency_type="CDN",
                            is_critical=is_spof,
                            evidence=f"Edge traffic routed through CDN {cdn}",
                            observed_at=now,
                        )
                    )

        # 3. Mail Provider Dependencies
        if not filter_type or filter_type.upper() in ("MAIL", "EMAIL"):
            for asset, servers in mail_delegations.items():
                is_spof = len(servers) <= 1
                for srv in servers:
                    dependencies.append(
                        InfrastructureDependency(
                            source_asset=asset,
                            provider_asset=srv,
                            dependency_type="MAIL",
                            is_critical=is_spof,
                            evidence=f"Mail exchange routed through {srv} (total MX hosts: {len(servers)})",
                            observed_at=now,
                        )
                    )

        # 4. Cloud / Hosting Dependencies
        if not filter_type or filter_type.upper() in ("CLOUD", "NETWORK"):
            for asset, clouds in cloud_delegations.items():
                for c in clouds:
                    dependencies.append(
                        InfrastructureDependency(
                            source_asset=asset,
                            provider_asset=c,
                            dependency_type="HOSTING",
                            is_critical=len(clouds) <= 1,
                            evidence=f"IP endpoint hosted on provider {c}",
                            observed_at=now,
                        )
                    )

        # 5. CA Dependencies
        if not filter_type or filter_type.upper() in ("CERTIFICATE", "CERT"):
            for asset, cas in ca_delegations.items():
                for ca in cas:
                    dependencies.append(
                        InfrastructureDependency(
                            source_asset=asset,
                            provider_asset=ca,
                            dependency_type="CERTIFICATE",
                            is_critical=False,
                            evidence=f"TLS certificate issued by CA {ca}",
                            observed_at=now,
                        )
                    )

        return dependencies

    def detect_shared_infrastructure(
        self,
        nodes: List[TopologyNode],
        edges: List[TopologyEdge],
    ) -> List[Dict[str, Any]]:
        """Identify shared infrastructure concentrations (e.g. multiple domains sharing an IP)."""
        ip_to_domains: Dict[str, Set[str]] = defaultdict(set)
        cert_to_hosts: Dict[str, Set[str]] = defaultdict(set)

        for edge in edges:
            if edge.relationship_type in (
                TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV4,
                TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV6,
            ):
                ip_to_domains[edge.target_id].add(edge.source_id)
            elif edge.relationship_type == TopologyRelationshipType.CERT_COVERS_HOSTNAME:
                cert_to_hosts[edge.source_id].add(edge.target_id)

        shared_concentrations: List[Dict[str, Any]] = []

        for ip_id, dom_set in ip_to_domains.items():
            if len(dom_set) > 1:
                shared_concentrations.append({
                    "resource_type": "IP_CONCENTRATION",
                    "resource_id": ip_id,
                    "count": len(dom_set),
                    "dependent_assets": sorted(list(dom_set)),
                    "description": f"{len(dom_set)} hostnames resolve to the same IP address {ip_id}",
                })

        for cert_id, host_set in cert_to_hosts.items():
            if len(host_set) > 1:
                shared_concentrations.append({
                    "resource_type": "CERTIFICATE_SHARING",
                    "resource_id": cert_id,
                    "count": len(host_set),
                    "dependent_assets": sorted(list(host_set)),
                    "description": f"{len(host_set)} hostnames share certificate {cert_id}",
                })

        return shared_concentrations


# Singleton instance
infrastructure_topology_analyzer = InfrastructureTopologyAnalyzer()
