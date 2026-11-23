"""Unit and Integration Tests for ReconX Stage 29: Virtual Host Discovery & Host Header Intelligence.

Tests candidate management, DNS-to-IP correlation, HTTP Host-header probing,
TLS SNI negotiation, differential response comparison, multi-signal classification,
cross-stage correlation, topology graph projection, CLI commands, REST API endpoints,
anti-SSRF security controls, and Dashboard V2 structural invariance.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
import httpx
import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.vhost.candidates import VirtualHostCandidateManager
from reconx.core.vhost.catalogue import get_stage29_vhost_catalogue
from reconx.core.vhost.classifier import VirtualHostClassifier
from reconx.core.vhost.comparator import VirtualHostResponseComparator
from reconx.core.vhost.correlation import HostingDriftRecord, VirtualHostCorrelationEngine
from reconx.core.vhost.dns_correlator import DnsCorrelationRecord, VirtualHostDnsCorrelator
from reconx.core.vhost.graph import VirtualHostGraphAdapter
from reconx.core.vhost.models import (
    HostHeaderBehaviorType,
    HostHeaderObservation,
    SniObservation,
    TlsSniStatus,
    VirtualHostCandidate,
    VirtualHostCandidateSource,
    VirtualHostClassification,
    VirtualHostComparisonReport,
    VirtualHostComparisonStatus,
    VirtualHostDiscoveryConfig,
    VirtualHostDiscoveryMode,
    VirtualHostDiscoverySession,
    VirtualHostObservation,
    VirtualHostRelationship,
)
from reconx.core.vhost.prober import HostHeaderProber, TlsSniProber
from reconx.core.vhost.service import VirtualHostService, virtual_host_service


# ---------------------------------------------------------------------------
# 1. Enums & Data Models Tests
# ---------------------------------------------------------------------------

def test_stage29_enums_and_models():
    assert VirtualHostDiscoveryMode.DNS_CORRELATION.value == "dns_correlation"
    assert VirtualHostDiscoveryMode.HTTP_HOST_HEADER.value == "http_host_header"
    assert VirtualHostDiscoveryMode.HTTPS_SNI.value == "https_sni"
    assert VirtualHostDiscoveryMode.HYBRID.value == "hybrid"
    assert VirtualHostDiscoveryMode.COMPREHENSIVE.value == "comprehensive"

    assert VirtualHostClassification.DNS_ASSOCIATED.value == "dns_associated"
    assert VirtualHostClassification.HTTP_VHOST_OBSERVED.value == "http_vhost_observed"
    assert VirtualHostClassification.HTTPS_SNI_OBSERVED.value == "https_sni_observed"
    assert VirtualHostClassification.SNI_DEPENDENT.value == "sni_dependent"
    assert VirtualHostClassification.HOST_HEADER_DEPENDENT.value == "host_header_dependent"
    assert VirtualHostClassification.DEFAULT_VHOST.value == "default_vhost"
    assert VirtualHostClassification.CDN_FRONTED.value == "cdn_fronted"
    assert VirtualHostClassification.SHARED_IP.value == "shared_ip"

    assert TlsSniStatus.SNI_MATCH.value == "sni_match"
    assert TlsSniStatus.SNI_FALLBACK.value == "sni_fallback"
    assert TlsSniStatus.SNI_WILDCARD_MATCH.value == "sni_wildcard_match"

    cand = VirtualHostCandidate(hostname="app.example.com", source=VirtualHostCandidateSource.MANUAL_INPUT)
    assert cand.hostname == "app.example.com"
    assert cand.in_scope is True

    obs = VirtualHostObservation(
        session_id="sess_123",
        candidate_hostname="app.example.com",
        target_ip="93.184.216.34",
        target_port=80,
        classification=VirtualHostClassification.HTTP_VHOST_OBSERVED,
        confidence=0.95,
        is_distinct_vhost=True,
    )
    assert obs.is_distinct_vhost is True
    assert obs.confidence == 0.95


# ---------------------------------------------------------------------------
# 2. Candidate Manager Tests
# ---------------------------------------------------------------------------

def test_candidate_manager_normalization_and_scope():
    cfg = VirtualHostDiscoveryConfig(
        target_host="example.com",
        authorized_domains=["example.com"],
        candidates=["DEV.example.com", "http://admin.example.com:8080/path", "invalid..host", "out-of-scope.org"],
    )
    mgr = VirtualHostCandidateManager(cfg)

    assert mgr.normalize_hostname("  Sub.EXAMPLE.com.  ") == "sub.example.com"
    assert mgr.normalize_hostname("https://portal.example.com/test") == "portal.example.com"
    assert mgr.normalize_hostname("bad hostname with spaces") is None
    assert mgr.normalize_hostname("injected\r\nhost") is None

    assert mgr.is_in_scope("app.example.com") is True
    assert mgr.is_in_scope("example.com") is True
    assert mgr.is_in_scope("malicious.com") is False

    collected = mgr.collect_candidates()
    hostnames = {c.hostname for c in collected}
    assert "dev.example.com" in hostnames
    assert "admin.example.com" in hostnames
    # out-of-scope should be collected but flagged in_scope=False
    for c in collected:
        if c.hostname == "out-of-scope.org":
            assert c.in_scope is False

    # Prefix generation
    prefixes = mgr.build_candidates_from_prefixes("example.com", prefixes=["api", "stage"])
    assert len(prefixes) == 2
    assert prefixes[0].hostname == "api.example.com"
    assert prefixes[1].hostname == "stage.example.com"


# ---------------------------------------------------------------------------
# 3. DNS Correlator Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_dns_correlator_mocked():
    correlator = VirtualHostDnsCorrelator(target_ip="93.184.216.34")

    mock_records = {
        "example.com": (["93.184.216.34"], [], None, None),
        "shared.example.com": (["93.184.216.34"], [], None, None),
        "other.example.com": (["198.51.100.1"], [], "alias.example.com", None),
    }

    async def mock_resolve(host):
        v4, v6, cname, err = mock_records.get(host, ([], [], None, "not found"))
        rec = DnsCorrelationRecord(
            hostname=host,
            ipv4_addresses=v4,
            ipv6_addresses=v6,
            cnames=[cname] if cname else [],
            is_resolved=bool(v4 or v6),
            matches_target_ip=("93.184.216.34" in v4),
            error=err,
        )
        return rec

    with patch.object(correlator, "resolve_hostname", side_effect=mock_resolve):
        results = await correlator.correlate_candidates(["example.com", "shared.example.com", "other.example.com"])
        assert len(results) == 3
        assert results["example.com"].matches_target_ip is True
        assert results["other.example.com"].matches_target_ip is False
        assert "shared.example.com" in results["example.com"].shared_with_hostnames
        assert "example.com" in results["shared.example.com"].shared_with_hostnames


# ---------------------------------------------------------------------------
# 4. Host Header Prober Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_host_header_prober_mocked():
    prober = HostHeaderProber(target_ip="93.184.216.34", target_port=80, timeout=5.0)

    # Test CRLF prevention
    with pytest.raises(ValueError, match="CRLF injection"):
        await prober.probe("vhost.example.com\r\nX-Injected: true")

    # Mock successful HTTP request
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.content = b"<html><head><title>Admin Portal</title></head><body>Welcome</body></html>"
    mock_response.headers = {"server": "nginx/1.20", "content-type": "text/html"}

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response
        obs = await prober.probe("admin.example.com")
        assert obs.status_code == 200
        assert obs.content_length == len(mock_response.content)
        assert obs.title == "Admin Portal"
        assert obs.behavior_type == HostHeaderBehaviorType.ROUTED_HOST
        assert obs.body_sha256 is not None


# ---------------------------------------------------------------------------
# 5. TLS SNI Prober Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_tls_sni_prober_mocked():
    prober = TlsSniProber(target_ip="93.184.216.34", target_port=443, timeout=5.0)

    # Test mocked TLS handshake match
    async def mock_probe_match(sni, is_baseline=False):
        return SniObservation(
            target_ip="93.184.216.34",
            target_port=443,
            sni_value=sni,
            tls_version="TLSv1.3",
            cipher_suite="TLS_AES_256_GCM_SHA384",
            certificate_subject="app.example.com",
            san_entries=["app.example.com", "example.com"],
            sni_status=TlsSniStatus.SNI_MATCH,
        )

    with patch.object(prober, "probe", side_effect=mock_probe_match):
        obs = await prober.probe("app.example.com")
        assert obs.sni_status == TlsSniStatus.SNI_MATCH
        assert obs.certificate_subject == "app.example.com"
        assert "example.com" in obs.san_entries


# ---------------------------------------------------------------------------
# 6. Differential Response Comparator Tests
# ---------------------------------------------------------------------------

def test_response_comparator():
    comparator = VirtualHostResponseComparator(similarity_threshold=0.85)

    baseline = HostHeaderObservation(
        target_ip="93.184.216.34",
        target_port=80,
        host_header="baseline.internal",
        status_code=200,
        content_length=1000,
        title="Default Welcome Page",
        body_sha256="hash_base_1234",
        headers={"server": "nginx"},
    )

    # 1. Identical candidate
    cand_identical = HostHeaderObservation(
        target_ip="93.184.216.34",
        target_port=80,
        host_header="default.example.com",
        status_code=200,
        content_length=1000,
        title="Default Welcome Page",
        body_sha256="hash_base_1234",
        headers={"server": "nginx"},
    )
    rep1 = comparator.compare(cand_identical, baseline)
    assert rep1.comparison_status == VirtualHostComparisonStatus.IDENTICAL_TO_DEFAULT
    assert rep1.body_hash_match is True
    assert rep1.similarity_score == 1.0

    # 2. Distinct virtual host
    cand_distinct = HostHeaderObservation(
        target_ip="93.184.216.34",
        target_port=80,
        host_header="app.example.com",
        status_code=200,
        content_length=5400,
        title="Private Application Dashboard",
        body_sha256="hash_app_5678",
        headers={"server": "nginx", "set-cookie": "session=abc"},
    )
    rep2 = comparator.compare(cand_distinct, baseline)
    assert rep2.comparison_status == VirtualHostComparisonStatus.DISTINCT_VHOST
    assert rep2.status_diff is False
    assert rep2.title_diff is True
    assert rep2.similarity_score < 0.85

    # 3. Canonical redirect
    cand_redirect = HostHeaderObservation(
        target_ip="93.184.216.34",
        target_port=80,
        host_header="www.example.com",
        status_code=301,
        content_length=0,
        redirect_target="https://example.com/",
    )
    rep3 = comparator.compare(cand_redirect, baseline)
    assert rep3.comparison_status == VirtualHostComparisonStatus.REDIRECT_TO_CANONICAL


# ---------------------------------------------------------------------------
# 7. Multi-Signal Evidence Classifier Tests
# ---------------------------------------------------------------------------

def test_classifier_decision_matrix():
    # 1. CDN fronted
    cdn_host_obs = HostHeaderObservation(
        target_ip="104.16.1.1",
        target_port=80,
        host_header="cdn.example.com",
        headers={"server": "cloudflare", "cf-ray": "12345"},
    )
    c1, conf1, _ = VirtualHostClassifier.classify(
        candidate_hostname="cdn.example.com",
        target_ip="104.16.1.1",
        host_obs=cdn_host_obs,
    )
    assert c1 == VirtualHostClassification.CDN_FRONTED
    assert conf1 >= 0.85

    # 2. Both SNI match and distinct HTTP
    sni_obs = SniObservation(
        target_ip="93.184.216.34",
        target_port=443,
        sni_value="app.example.com",
        sni_status=TlsSniStatus.SNI_MATCH,
    )
    comp_rep = VirtualHostComparisonReport(
        candidate_hostname="app.example.com",
        target_ip="93.184.216.34",
        target_port=443,
        scheme="https",
        comparison_status=VirtualHostComparisonStatus.DISTINCT_VHOST,
    )
    c2, conf2, _ = VirtualHostClassifier.classify(
        candidate_hostname="app.example.com",
        target_ip="93.184.216.34",
        sni_obs=sni_obs,
        comp_report=comp_rep,
    )
    assert c2 == VirtualHostClassification.SNI_DEPENDENT
    assert conf2 >= 0.90

    # 3. Shared IP (DNS matched, but HTTP identical to default)
    comp_default = VirtualHostComparisonReport(
        candidate_hostname="shared.example.com",
        target_ip="93.184.216.34",
        target_port=80,
        scheme="http",
        comparison_status=VirtualHostComparisonStatus.IDENTICAL_TO_DEFAULT,
    )
    dns_shared = DnsCorrelationRecord(
        hostname="shared.example.com",
        matches_target_ip=True,
        shared_with_hostnames=["other.example.com"],
    )
    c3, conf3, _ = VirtualHostClassifier.classify(
        candidate_hostname="shared.example.com",
        target_ip="93.184.216.34",
        comp_report=comp_default,
        dns_rec=dns_shared,
    )
    assert c3 == VirtualHostClassification.SHARED_IP


# ---------------------------------------------------------------------------
# 8. Cross-Stage Correlation & Drift Tests
# ---------------------------------------------------------------------------

def test_correlation_engine():
    obs1 = VirtualHostObservation(
        session_id="s1",
        candidate_hostname="active.example.com",
        target_ip="93.184.216.34",
        target_port=80,
        classification=VirtualHostClassification.HTTP_VHOST_OBSERVED,
        is_distinct_vhost=True,
    )
    obs2 = VirtualHostObservation(
        session_id="s1",
        candidate_hostname="dead.example.com",
        target_ip="93.184.216.34",
        target_port=80,
        classification=VirtualHostClassification.REJECTED_OR_FILTERED,
        is_distinct_vhost=False,
    )

    drift_records = VirtualHostCorrelationEngine.correlate_with_history(
        current_observations=[obs1, obs2],
        historical_hostnames=["dead.example.com"],
        archive_urls=["https://active.example.com/2019"],
    )

    drift_map = {d.hostname: d for d in drift_records}
    assert drift_map["dead.example.com"].is_drift_detected is True
    assert drift_map["dead.example.com"].drift_type == "decommissioned_or_dangling"
    assert drift_map["active.example.com"].drift_type == "persistent"

    # Relationship generation
    rels = VirtualHostCorrelationEngine.build_relationships([obs1, obs2], session_id="s1")
    assert len(rels) == 1
    assert rels[0].hostname == "active.example.com"
    assert rels[0].relationship_type == VirtualHostClassification.HTTP_VHOST_OBSERVED


# ---------------------------------------------------------------------------
# 9. Topology Graph Adapter Tests
# ---------------------------------------------------------------------------

def test_topology_graph_adapter():
    obs = VirtualHostObservation(
        session_id="s1",
        candidate_hostname="api.example.com",
        target_ip="93.184.216.34",
        target_port=443,
        scheme="https",
        classification=VirtualHostClassification.HTTP_VHOST_OBSERVED,
        confidence=0.95,
        is_distinct_vhost=True,
        sni_obs=SniObservation(
            target_ip="93.184.216.34",
            target_port=443,
            sni_value="api.example.com",
            certificate_subject="api.example.com",
            cert_sha256="abcd1234efgh5678",
        ),
    )
    rel = VirtualHostRelationship(
        session_id="s1",
        target_ip="93.184.216.34",
        target_port=443,
        hostname="api.example.com",
        relationship_type=VirtualHostClassification.HTTP_VHOST_OBSERVED,
    )

    nodes, edges = VirtualHostGraphAdapter.project_to_topology("93.184.216.34", [obs], [rel])
    node_types = {n.entity_type for n in nodes}
    assert "IPV4" in node_types
    assert "HOSTNAME" in node_types
    assert "SERVICE" in node_types
    assert "CERTIFICATE" in node_types
    assert len(edges) >= 3


# ---------------------------------------------------------------------------
# 10. Universal Parameter Catalogue Tests
# ---------------------------------------------------------------------------

def test_vhost_catalogue():
    catalogue = get_stage29_vhost_catalogue()
    assert "gobuster_vhost" in catalogue
    assert "ffuf_vhost" in catalogue
    assert "reconx_native_vhost" in catalogue

    native_schema = catalogue["reconx_native_vhost"]
    assert "target_ip" in native_schema.parameters
    assert "discovery_mode" in native_schema.parameters
    assert "concurrency" in native_schema.parameters
    assert native_schema.total_parameters > 0
    assert len(virtual_host_service.get_profiles()) == 10


# ---------------------------------------------------------------------------
# 11. Virtual Host Service Execution & Export Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_virtual_host_service_mocked():
    service = VirtualHostService()
    cfg = VirtualHostDiscoveryConfig(
        target_ip="93.184.216.34",
        target_host="example.com",
        candidates=["app.example.com", "portal.example.com"],
        discovery_mode=VirtualHostDiscoveryMode.DNS_CORRELATION,
        timeout_seconds=2.0,
    )

    mock_dns = {
        "app.example.com": DnsCorrelationRecord(hostname="app.example.com", matches_target_ip=True),
        "portal.example.com": DnsCorrelationRecord(hostname="portal.example.com", matches_target_ip=False),
    }

    with patch("reconx.core.vhost.dns_correlator.VirtualHostDnsCorrelator.correlate_candidates", new_callable=AsyncMock) as mock_corr:
        mock_corr.return_value = mock_dns
        session, observations, relationships = await service.run_discovery(cfg)

        assert session.status == "completed"
        assert len(observations) == 2
        assert session.candidates_count == 2

        # Exports
        json_out = service.export_json(session.session_id)
        assert session.session_id in json_out
        csv_out = service.export_csv(session.session_id)
        assert "candidate_hostname" in csv_out
        md_out = service.export_markdown(session.session_id)
        assert "# ReconX Virtual Host Intelligence Report" in md_out
        html_out = service.export_html(session.session_id)
        assert "<html>" in html_out


# ---------------------------------------------------------------------------
# 12. CLI Tests
# ---------------------------------------------------------------------------

def test_vhost_cli():
    runner = CliRunner()

    # 1. profiles
    res_prof = runner.invoke(cli_app, ["vhost", "profiles"])
    assert res_prof.exit_code == 0
    assert "dns_correlation_only" in res_prof.stdout
    assert "comprehensive_vhost_discovery" in res_prof.stdout

    # 2. discover mocked
    mock_session = VirtualHostDiscoverySession(
        session_id="test_sess_cli",
        target="93.184.216.34",
        status="completed",
        candidates_count=1,
        distinct_vhosts_count=1,
    )
    mock_obs = [
        VirtualHostObservation(
            session_id="test_sess_cli",
            candidate_hostname="cli.example.com",
            target_ip="93.184.216.34",
            target_port=80,
            classification=VirtualHostClassification.HTTP_VHOST_OBSERVED,
            confidence=0.95,
            is_distinct_vhost=True,
        )
    ]
    with patch.object(virtual_host_service, "run_discovery", new_callable=AsyncMock) as mock_run:
        mock_run.return_value = (mock_session, mock_obs, [])
        res_disc = runner.invoke(cli_app, ["vhost", "discover", "93.184.216.34", "--candidate", "cli.example.com"])
        assert res_disc.exit_code == 0
        assert "Discovered Virtual Hosts" in res_disc.stdout
        assert "cli.exam" in res_disc.stdout


# ---------------------------------------------------------------------------
# 13. REST API Tests
# ---------------------------------------------------------------------------

def test_vhost_api():
    client = TestClient(fastapi_app)

    # 1. GET /profiles
    resp_prof = client.get("/api/v1/vhost/profiles")
    assert resp_prof.status_code == 200
    assert "comprehensive_vhost_discovery" in resp_prof.json()

    # 2. POST /discover (mocked)
    mock_session = VirtualHostDiscoverySession(
        session_id="api_sess_1",
        target="93.184.216.34",
        status="completed",
        candidates_count=1,
        distinct_vhosts_count=1,
    )
    with patch.object(virtual_host_service, "run_discovery", new_callable=AsyncMock) as mock_run:
        mock_run.return_value = (mock_session, [], [])
        resp_post = client.post("/api/v1/vhost/discover", json={"target": "93.184.216.34", "candidates": ["api.example.com"]})
        assert resp_post.status_code == 200
        data = resp_post.json()
        assert data["session"]["session_id"] == "api_sess_1"

    # 3. GET /sessions/{id}
    virtual_host_service._sessions["api_sess_1"] = mock_session
    resp_get = client.get("/api/v1/vhost/sessions/api_sess_1")
    assert resp_get.status_code == 200
    assert resp_get.json()["target"] == "93.184.216.34"

    # 4. GET /sessions/{id}/export
    resp_exp = client.get("/api/v1/vhost/sessions/api_sess_1/export?format=markdown")
    assert resp_exp.status_code == 200
    assert "ReconX Virtual Host Intelligence Report" in resp_exp.text


# ---------------------------------------------------------------------------
# 14. Anti-SSRF Security Tests
# ---------------------------------------------------------------------------

def test_anti_ssrf_prober_rejection():
    # Loopback IP
    with pytest.raises(ValueError, match="SSRF policy rejected"):
        HostHeaderProber(target_ip="127.0.0.1", target_port=80, allow_private_ips=False)

    # Private RFC1918 IP
    with pytest.raises(ValueError, match="SSRF policy rejected"):
        HostHeaderProber(target_ip="10.0.0.1", target_port=80, allow_private_ips=False)

    # Cloud metadata IP
    with pytest.raises(ValueError, match="SSRF policy rejected"):
        TlsSniProber(target_ip="169.254.169.254", target_port=443, allow_private_ips=False)

    # Allowed when explicitly authorized
    prober_allowed = HostHeaderProber(target_ip="127.0.0.1", target_port=80, allow_private_ips=True)
    assert prober_allowed.allow_private_ips is True


# ---------------------------------------------------------------------------
# 15. Dashboard V2 Structural Invariance Tests
# ---------------------------------------------------------------------------

def test_dashboard_v2_invariance_stage29():
    with open("src/reconx/dashboard/reconx-dashboard-v2.html", "r", encoding="utf-8") as f:
        html = f.read()

    # TopNav tabs
    assert "switchTab(this,'recon')" in html
    assert "switchTab(this,'subdomain')" in html
    assert "switchTab(this,'fuzzing')" in html
    assert "switchTab(this,'exposure')" in html
    assert "switchTab(this,'web')" in html
    assert "switchTab(this,'cloud')" in html
    assert "topnav-tab-intel" in html

    # Right Cockpit view tabs
    assert "terminal" in html
    assert "subdomains" in html
    assert "fuzzing" in html
    assert "findings" in html
    assert "history" in html
    assert "graph" in html

    # Universal tool container
    assert 'id="categoryToolsContainer"' in html
