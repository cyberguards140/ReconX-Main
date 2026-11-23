"""
Unit tests for ReconX Stage 22: Network Relationship Mapping, Infrastructure Topology & Asset Graph Intelligence.
Verifies models, catalog, extraction engine, graph traversal, specialized views, dependency analysis,
history tracking, CLI commands, and REST API endpoints.
"""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
import pytest
from typer.testing import CliRunner

from reconx.api.main import app
from reconx.cli.main import app as cli_app
from reconx.core.topology.extraction import (
    RelationshipExtractionEngine,
    relationship_extraction_engine,
)
from reconx.core.topology.graph import (
    TopologyGraphEngine,
    topology_graph_engine,
)
from reconx.core.topology.history import (
    TopologyHistoryTracker,
    topology_history_tracker,
)
from reconx.core.topology.models import (
    EvidenceProvenanceType,
    InfrastructureDependency,
    RelationshipDirection,
    TopologyComparison,
    TopologyEdge,
    TopologyGraphQuery,
    TopologyNode,
    TopologyRelationshipType,
    TopologyView,
    TopologyViewType,
)
from reconx.core.topology.service import (
    TopologyIntelligenceService,
    topology_service,
)
from reconx.core.topology.topology import (
    InfrastructureTopologyAnalyzer,
    infrastructure_topology_analyzer,
)
from reconx.core.topology.types import (
    RELATIONSHIP_METADATA_CATALOG,
    get_relationship_metadata,
    list_dependency_relationships,
    list_relationships_for_view,
)

runner = CliRunner()
client = TestClient(app)


# =============================================================================
# 1. MODELS & CATALOG TESTS
# =============================================================================

def test_relationship_types_and_catalog():
    """Verify all 37 relationship types are defined with complete metadata."""
    assert len(TopologyRelationshipType) == 37
    assert len(RELATIONSHIP_METADATA_CATALOG) == 37

    # Check sample relationship metadata
    mx_meta = get_relationship_metadata(TopologyRelationshipType.DOMAIN_HAS_MX)
    assert mx_meta is not None
    assert mx_meta.display_name == "Mail Exchanger (MX)"
    assert mx_meta.is_dependency is True
    assert TopologyViewType.EMAIL in mx_meta.views

    # Check view filters
    domain_rels = list_relationships_for_view(TopologyViewType.DOMAIN)
    assert TopologyRelationshipType.ROOT_TO_SUBDOMAIN in domain_rels
    assert TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV4 in domain_rels

    network_rels = list_relationships_for_view(TopologyViewType.NETWORK)
    assert TopologyRelationshipType.IP_IN_CIDR in network_rels
    assert TopologyRelationshipType.IP_IN_ASN in network_rels

    dep_rels = list_dependency_relationships()
    assert TopologyRelationshipType.DOMAIN_HAS_NS in dep_rels
    assert TopologyRelationshipType.DEPENDS_ON_CDN in dep_rels


def test_topology_node_and_edge_deduplication():
    """Verify deterministic edge ID computation and node/edge structure."""
    node = TopologyNode(
        id="domain:example.com",
        canonical_id="domain:example.com",
        entity_type="DOMAIN",
        label="example.com",
    )
    assert node.id == "domain:example.com"
    assert node.scope == "IN_SCOPE"

    edge_id1 = TopologyEdge.compute_edge_id("domain:example.com", "ipv4:93.184.216.34", "HOSTNAME_RESOLVES_TO_IPV4")
    edge_id2 = TopologyEdge.compute_edge_id("DOMAIN:EXAMPLE.COM", "ipv4:93.184.216.34", "HOSTNAME_RESOLVES_TO_IPV4")
    assert edge_id1 == edge_id2
    assert len(edge_id1) == 32

    edge = TopologyEdge(
        id=edge_id1,
        source_id="domain:example.com",
        target_id="ipv4:93.184.216.34",
        relationship_type=TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV4,
        confidence=1.0,
    )
    assert edge.directionality == RelationshipDirection.DIRECTED
    assert edge.evidence_type == EvidenceProvenanceType.DIRECTLY_OBSERVED


def test_topology_view_summaries():
    """Verify TopologyView statistical summary recalculation."""
    node1 = TopologyNode(id="domain:example.com", canonical_id="domain:example.com", entity_type="DOMAIN", label="example.com")
    node2 = TopologyNode(id="ipv4:93.184.216.34", canonical_id="ipv4:93.184.216.34", entity_type="IPV4", label="93.184.216.34")
    edge = TopologyEdge(
        id="edge1",
        source_id="domain:example.com",
        target_id="ipv4:93.184.216.34",
        relationship_type=TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV4,
    )

    view = TopologyView(
        target="example.com",
        view_type=TopologyViewType.FULL,
        nodes=[node1, node2],
        edges=[edge],
    )
    view.recompute_summaries()

    assert view.nodes_count == 2
    assert view.edges_count == 1
    assert view.type_counts["DOMAIN"] == 1
    assert view.type_counts["IPV4"] == 1
    assert view.relationship_counts["HOSTNAME_RESOLVES_TO_IPV4"] == 1


# =============================================================================
# 2. EXTRACTION ENGINE TESTS
# =============================================================================

def test_extract_subdomains():
    """Verify extraction of subdomains and ROOT_TO_SUBDOMAIN edges."""
    engine = RelationshipExtractionEngine()
    nodes, edges = engine.extract_from_subdomains("example.com", ["api.example.com", "dev.example.com"])

    assert len(nodes) == 3
    assert len(edges) == 2
    assert any(e.relationship_type == TopologyRelationshipType.ROOT_TO_SUBDOMAIN for e in edges)


def test_extract_dns_records():
    """Verify extraction from DNS A, AAAA, CNAME, MX, and NS records."""
    engine = RelationshipExtractionEngine()

    class MockDNSRecord:
        def __init__(self, rtype, val):
            self.record_type = rtype
            self.value = val

    records = [
        MockDNSRecord("A", "93.184.216.34"),
        MockDNSRecord("AAAA", "2606:2800:220:1:248:1893:25c8:1946"),
        MockDNSRecord("CNAME", "lb.example.com"),
        MockDNSRecord("MX", "mail.example.com"),
        MockDNSRecord("NS", "ns1.example.com"),
    ]

    nodes, edges = engine.extract_from_dns_records("example.com", records)
    assert len(nodes) >= 6
    rel_types = {e.relationship_type for e in edges}
    assert TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV4 in rel_types
    assert TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV6 in rel_types
    assert TopologyRelationshipType.HOSTNAME_ALIASES_CNAME in rel_types
    assert TopologyRelationshipType.DOMAIN_HAS_MX in rel_types
    assert TopologyRelationshipType.DOMAIN_HAS_NS in rel_types


def test_extract_network_routing():
    """Verify extraction of IP, CIDR, ASN routing, and rDNS."""
    engine = RelationshipExtractionEngine()
    nodes, edges = engine.extract_from_network(
        ip="93.184.216.34",
        asn="15133",
        cidr="93.184.216.0/24",
        org="EdgeCast Networks",
        rdns="edgecast.example.com",
    )

    assert len(nodes) == 5
    rel_types = {e.relationship_type for e in edges}
    assert TopologyRelationshipType.IP_IN_CIDR in rel_types
    assert TopologyRelationshipType.IP_IN_ASN in rel_types
    assert TopologyRelationshipType.ASN_ANNOUNCES_PREFIX in rel_types
    assert TopologyRelationshipType.IP_HOSTED_BY in rel_types
    assert TopologyRelationshipType.IP_HAS_RDNS in rel_types


def test_extract_ports_and_services():
    """Verify extraction of Port, Service, Product, Version, and TLS usage."""
    engine = RelationshipExtractionEngine()
    nodes, edges = engine.extract_from_ports_and_services(
        host_or_ip="example.com",
        port=443,
        protocol="tcp",
        service_name="https",
        product="nginx",
        version="1.24.0",
        has_tls=True,
    )

    assert len(nodes) == 6
    rel_types = {e.relationship_type for e in edges}
    assert TopologyRelationshipType.IP_EXPOSES_PORT in rel_types
    assert TopologyRelationshipType.PORT_IDENTIFIES_SERVICE in rel_types
    assert TopologyRelationshipType.HOST_RUNS_SERVICE in rel_types
    assert TopologyRelationshipType.SERVICE_USES_PRODUCT in rel_types
    assert TopologyRelationshipType.SERVICE_HAS_VERSION in rel_types
    assert TopologyRelationshipType.SERVICE_USES_TLS in rel_types


def test_extract_certificate():
    """Verify extraction of Certificate, SANs, and CA Issuer."""
    engine = RelationshipExtractionEngine()
    nodes, edges = engine.extract_from_certificate(
        endpoint_or_domain="example.com",
        sha256_fingerprint="abcdef1234567890abcdef1234567890abcdef1234567890abcdef1234567890",
        subject_cn="example.com",
        sans=["www.example.com", "mail.example.com"],
        issuer_ca="DigiCert Global Root CA",
    )

    rel_types = {e.relationship_type for e in edges}
    assert TopologyRelationshipType.DOMAIN_USES_CERTIFICATE in rel_types
    assert TopologyRelationshipType.CERT_COVERS_HOSTNAME in rel_types
    assert TopologyRelationshipType.CERT_ISSUED_BY_CA in rel_types


def test_extract_cloud_and_email():
    """Verify extraction of Cloud/CDN assets and Email posture."""
    engine = RelationshipExtractionEngine()

    # Cloud
    nodes_c, edges_c = engine.extract_from_cloud(
        asset="example.com",
        provider_name="Cloudflare",
        is_cdn=True,
        cname_target="cdn.cloudflare.net",
    )
    rel_c = {e.relationship_type for e in edges_c}
    assert TopologyRelationshipType.HOSTNAME_USES_CDN in rel_c
    assert TopologyRelationshipType.DEPENDS_ON_CDN in rel_c
    assert TopologyRelationshipType.CNAME_POINTS_TO_PROVIDER in rel_c

    # Email
    nodes_m, edges_m = engine.extract_from_email(
        domain="example.com",
        mx_hosts=["aspmx.l.google.com"],
        has_spf=True,
        has_dmarc=True,
        has_dkim=True,
        mail_provider="Google Workspace",
    )
    rel_m = {e.relationship_type for e in edges_m}
    assert TopologyRelationshipType.DOMAIN_HAS_MX in rel_m
    assert TopologyRelationshipType.DOMAIN_HAS_SPF in rel_m
    assert TopologyRelationshipType.DOMAIN_HAS_DMARC in rel_m
    assert TopologyRelationshipType.DOMAIN_HAS_DKIM in rel_m
    assert TopologyRelationshipType.DEPENDS_ON_MAIL_PROVIDER in rel_m


# =============================================================================
# 3. GRAPH TRAVERSAL & TOPOLOGY VIEWS TESTS
# =============================================================================

@pytest.fixture
def sample_graph():
    """Fixture providing a connected sample topology graph."""
    engine = RelationshipExtractionEngine()
    nodes = []
    edges = []

    # Subdomains
    n, e = engine.extract_from_subdomains("example.com", ["api.example.com"])
    nodes.extend(n)
    edges.extend(e)

    # DNS
    class DNS:
        def __init__(self, t, v):
            self.record_type = t
            self.value = v

    n, e = engine.extract_from_dns_records("api.example.com", [DNS("A", "93.184.216.34")])
    nodes.extend(n)
    edges.extend(e)

    # Network
    n, e = engine.extract_from_network(ip="93.184.216.34", asn="15133", cidr="93.184.216.0/24")
    nodes.extend(n)
    edges.extend(e)

    # Ports
    n, e = engine.extract_from_ports_and_services("93.184.216.34", 443, service_name="https", product="nginx", version="1.24")
    nodes.extend(n)
    edges.extend(e)

    return engine.merge_and_deduplicate(nodes, edges)


def test_graph_engine_neighborhood(sample_graph):
    """Verify bounded BFS traversal with depth and node bounds."""
    nodes, edges = sample_graph
    graph_engine = TopologyGraphEngine()

    # Depth 1 from example.com
    q1 = TopologyGraphQuery(seed_asset="domain:example.com", max_depth=1)
    view1 = graph_engine.traverse_neighborhood("domain:example.com", nodes, edges, q1)
    assert view1.nodes_count >= 2
    # Only api.example.com is 1 hop away
    labels1 = {n.label for n in view1.nodes}
    assert "example.com" in labels1
    assert "api.example.com" in labels1

    # Depth 2 from example.com reaches IP
    q2 = TopologyGraphQuery(seed_asset="domain:example.com", max_depth=2)
    view2 = graph_engine.traverse_neighborhood("domain:example.com", nodes, edges, q2)
    labels2 = {n.label for n in view2.nodes}
    assert "93.184.216.34" in labels2


def test_graph_engine_centrality(sample_graph):
    """Verify degree centrality and hub detection."""
    nodes, edges = sample_graph
    stats = TopologyGraphEngine.calculate_centrality(nodes, edges)

    # IP and api.example.com should have high degrees
    ip_id = "ipv4:93.184.216.34"
    assert ip_id in stats
    assert stats[ip_id]["total_degree"] >= 3


def test_specialized_views(sample_graph):
    """Verify specialized domain, network, and service view generators."""
    nodes, edges = sample_graph
    analyzer = InfrastructureTopologyAnalyzer()

    # Domain view
    dom_view = analyzer.generate_domain_topology("example.com", nodes, edges)
    assert dom_view.view_type == TopologyViewType.DOMAIN
    for e in dom_view.edges:
        assert e.relationship_type in list_relationships_for_view(TopologyViewType.DOMAIN)

    # Network view
    net_view = analyzer.generate_network_topology("example.com", nodes, edges)
    assert net_view.view_type == TopologyViewType.NETWORK
    for e in net_view.edges:
        assert e.relationship_type in list_relationships_for_view(TopologyViewType.NETWORK)

    # Service view
    svc_view = analyzer.generate_service_topology("example.com", nodes, edges)
    assert svc_view.view_type == TopologyViewType.SERVICE
    for e in svc_view.edges:
        assert e.relationship_type in list_relationships_for_view(TopologyViewType.SERVICE)


def test_dependency_analysis(sample_graph):
    """Verify identification of architectural dependencies and SPOFs."""
    nodes, edges = sample_graph
    analyzer = InfrastructureTopologyAnalyzer()

    # Add single NS delegation (SPOF)
    engine = RelationshipExtractionEngine()
    class NS:
        record_type = "NS"
        value = "ns1.example.com"
    n_ns, e_ns = engine.extract_from_dns_records("example.com", [NS()])

    all_nodes, all_edges = engine.merge_and_deduplicate(nodes + n_ns, edges + e_ns)
    deps = analyzer.analyze_dependencies("example.com", all_nodes, all_edges)

    assert len(deps) >= 1
    dns_deps = [d for d in deps if d.dependency_type == "DNS"]
    assert len(dns_deps) == 1
    assert dns_deps[0].is_critical is True  # Only 1 NS -> Critical SPOF


def test_shared_infrastructure_detection():
    """Verify detection of shared IP and shared certificate concentrations."""
    engine = RelationshipExtractionEngine()
    nodes = []
    edges = []

    class DNS:
        record_type = "A"
        value = "93.184.216.34"

    # Both host1 and host2 resolve to same IP
    n1, e1 = engine.extract_from_dns_records("host1.example.com", [DNS()])
    n2, e2 = engine.extract_from_dns_records("host2.example.com", [DNS()])
    nodes.extend(n1 + n2)
    edges.extend(e1 + e2)

    all_nodes, all_edges = engine.merge_and_deduplicate(nodes, edges)
    analyzer = InfrastructureTopologyAnalyzer()
    concentrations = analyzer.detect_shared_infrastructure(all_nodes, all_edges)

    assert len(concentrations) == 1
    assert concentrations[0]["resource_type"] == "IP_CONCENTRATION"
    assert concentrations[0]["count"] == 2


# =============================================================================
# 4. HISTORY TRACKING TESTS
# =============================================================================

def test_topology_history_comparison():
    """Verify historical comparison and state delta detection."""
    tracker = TopologyHistoryTracker()

    node1 = TopologyNode(id="domain:example.com", canonical_id="domain:example.com", entity_type="DOMAIN", label="example.com")
    view_baseline = TopologyView(target="example.com", nodes=[node1], edges=[])

    node2 = TopologyNode(id="ipv4:93.184.216.34", canonical_id="ipv4:93.184.216.34", entity_type="IPV4", label="93.184.216.34")
    edge = TopologyEdge(
        id="edge1",
        source_id="domain:example.com",
        target_id="ipv4:93.184.216.34",
        relationship_type=TopologyRelationshipType.HOSTNAME_RESOLVES_TO_IPV4,
    )
    view_current = TopologyView(target="example.com", nodes=[node1, node2], edges=[edge])

    delta = tracker.compare_topologies("example.com", view_baseline, view_current)
    assert delta.added_nodes_count == 1
    assert delta.added_edges_count == 1
    assert delta.removed_nodes_count == 0
    assert delta.removed_edges_count == 0
    assert "+1 new assets discovered" in delta.summary


# =============================================================================
# 5. CLI TESTS
# =============================================================================

def test_cli_catalogue():
    """Verify topology catalogue CLI command."""
    res = runner.invoke(cli_app, ["topology", "catalogue"])
    assert res.exit_code == 0
    assert "Authoritative Topology Relationship Catalog" in res.stdout
    assert "Total Supported Relationship Types: 37" in res.stdout

    res_json = runner.invoke(cli_app, ["topology", "catalogue", "--json"])
    assert res_json.exit_code == 0
    data = json.loads(res_json.stdout)
    assert len(data) == 37


def test_cli_view_and_dependencies(sample_graph):
    """Verify topology view and dependencies CLI commands."""
    nodes, edges = sample_graph
    topology_service.store_topology("example.com", nodes, edges)

    # View full
    res_view = runner.invoke(cli_app, ["topology", "view", "example.com"])
    assert res_view.exit_code == 0
    assert "Topology Summary: example.com" in res_view.stdout

    # View domain JSON
    res_view_json = runner.invoke(cli_app, ["topology", "view", "example.com", "--view", "domain", "--json"])
    assert res_view_json.exit_code == 0
    view_dict = json.loads(res_view_json.stdout)
    assert view_dict["view_type"] == "DOMAIN"

    # Dependencies
    res_deps = runner.invoke(cli_app, ["topology", "dependencies", "example.com"])
    assert res_deps.exit_code == 0

    # Compare
    res_cmp = runner.invoke(cli_app, ["topology", "compare", "example.com"])
    assert res_cmp.exit_code == 0

    # Export
    res_exp = runner.invoke(cli_app, ["topology", "export", "example.com"])
    assert res_exp.exit_code == 0
    exp_dict = json.loads(res_exp.stdout)
    assert exp_dict["target"] == "example.com"


# =============================================================================
# 6. REST API ENDPOINTS TESTS
# =============================================================================

def test_api_topology_catalogue():
    """Verify GET /api/v1/topology/catalogue returns all 37 relationships."""
    res = client.get("/api/v1/topology/catalogue")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 37
    assert any(d["relationship_type"] == "HOSTNAME_RESOLVES_TO_IPV4" for d in data)


def test_api_topology_extract_and_view():
    """Verify POST /api/v1/topology/extract and GET /api/v1/topology/view."""
    payload = {
        "target": "apitest.com",
        "subdomains": ["sub1.apitest.com", "sub2.apitest.com"],
        "dns_records": [
            {"record_type": "A", "value": "198.51.100.1"},
            {"record_type": "MX", "value": "mail.apitest.com"},
        ],
        "ports": [
            {"port": 443, "protocol": "tcp", "service": "https", "product": "nginx", "version": "1.25.0"},
        ],
        "cloud_assets": [
            {"provider": "Cloudflare", "is_cdn": True},
        ],
        "email_data": {
            "has_spf": True,
            "has_dmarc": True,
        },
    }

    res_extract = client.post("/api/v1/topology/extract", json=payload)
    assert res_extract.status_code == 200
    ext_data = res_extract.json()
    assert ext_data["status"] == "success"
    assert ext_data["nodes_extracted"] > 0
    assert ext_data["edges_extracted"] > 0

    # Retrieve full view
    res_view = client.get("/api/v1/topology/view/apitest.com")
    assert res_view.status_code == 200
    view_data = res_view.json()
    assert view_data["target"] == "apitest.com"
    assert view_data["nodes_count"] > 0
    assert view_data["edges_count"] > 0

    # Retrieve specialized email view
    res_email_view = client.get("/api/v1/topology/view/apitest.com?view_type=email")
    assert res_email_view.status_code == 200
    email_view_data = res_email_view.json()
    assert email_view_data["view_type"] == "EMAIL"

    # Dependencies
    res_deps = client.get("/api/v1/topology/dependencies/apitest.com")
    assert res_deps.status_code == 200
    deps_data = res_deps.json()
    assert isinstance(deps_data, list)

    # Neighborhood
    res_neigh = client.get("/api/v1/topology/neighborhood/domain:apitest.com?depth=2")
    assert res_neigh.status_code == 200

    # Export
    res_exp = client.get("/api/v1/topology/export/apitest.com")
    assert res_exp.status_code == 200
    exp_data = res_exp.json()
    assert exp_data["target"] == "apitest.com"
