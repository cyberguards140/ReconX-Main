"""
Unit test suite for ReconX Stage 20:
Service Version, Product Fingerprinting & Banner Intelligence.
"""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.ports.models import TargetScopeSpec
from reconx.core.versions.banner_engine import BannerCollectionEngine
from reconx.core.versions.confidence import VersionConfidenceEvaluator
from reconx.core.versions.correlation import VersionCorrelationEngine
from reconx.core.versions.fingerprint_registry import FingerprintRegistry
from reconx.core.versions.history import VersionHistoryTracker
from reconx.core.versions.models import (
    HostVersionDossier,
    NormalizedVersion,
    ProductFingerprintDefinition,
    ServiceVersionObservation,
    VersionComparison,
    VersionConfidence,
    VersionDetectionPlan,
    VersionDisclosureState,
    VersionTransition,
)
from reconx.core.versions.nmap_adapter import NmapVersionAdapter
from reconx.core.versions.normalizer import VersionNormalizer
from reconx.core.versions.planner import VersionDetectionPlanner
from reconx.core.versions.relationships import VersionRelationshipBuilder
from reconx.core.versions.service import VersionIntelligenceService, version_intelligence_service

runner = CliRunner()
client = TestClient(fastapi_app)

MOCK_NMAP_XML = """<?xml version="1.0" encoding="UTF-8"?>
<nmaprun scanner="nmap" args="nmap -sV -Pn -p 22,80,3306 -oX - 93.184.216.34" version="7.94SVN">
<host>
<status state="up"/>
<address addr="93.184.216.34" addrtype="ipv4"/>
<ports>
<port protocol="tcp" portid="22">
  <state state="open" reason="syn-ack"/>
  <service name="ssh" product="OpenSSH" version="8.9p1 Ubuntu-3ubuntu0.10" extrainfo="Ubuntu Linux; protocol 2.0" method="probed" conf="10">
    <cpe>cpe:/a:openbsd:openssh:8.9p1</cpe>
  </service>
</port>
<port protocol="tcp" portid="80">
  <state state="open" reason="syn-ack"/>
  <service name="http" product="nginx" version="1.18.0" extrainfo="Ubuntu" method="probed" conf="10">
    <cpe>cpe:/a:igor_sysoev:nginx:1.18.0</cpe>
  </service>
</port>
<port protocol="tcp" portid="443">
  <state state="open" reason="syn-ack"/>
  <service name="https" product="cloudflare" method="probed" conf="10"/>
</port>
</ports>
</host>
</nmaprun>
"""


# ==============================================================================
# 1. MODELS & ENUMS TESTS
# ==============================================================================

def test_version_confidence_scores():
    assert VersionConfidence.CONFIRMED.score == 1.00
    assert VersionConfidence.HIGH.score == 0.85
    assert VersionConfidence.MEDIUM.score == 0.60
    assert VersionConfidence.LOW.score == 0.35
    assert VersionConfidence.UNKNOWN.score == 0.10


def test_version_disclosure_states():
    assert VersionDisclosureState.EXPLICIT.value == "explicit"
    assert VersionDisclosureState.INFERRED.value == "inferred"
    assert VersionDisclosureState.MASKED.value == "masked"
    assert VersionDisclosureState.UNKNOWN.value == "unknown"


def test_service_version_observation_schema():
    obs = ServiceVersionObservation(
        asset_id="version:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        transport="tcp",
        protocol="http",
        service_name="NGINX",
        product="NGINX",
        vendor="F5 / NGINX",
        original_version="1.18.0",
        disclosure_state=VersionDisclosureState.EXPLICIT,
        confidence=VersionConfidence.CONFIRMED,
        confidence_score=1.00,
        execution_id="test-1",
    )
    assert obs.port == 80
    assert obs.product == "NGINX"
    assert obs.original_version == "1.18.0"
    assert obs.confidence_score == 1.00


def test_host_version_dossier_aggregation():
    obs1 = ServiceVersionObservation(
        asset_id="version:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        product="NGINX",
        original_version="1.18.0",
        disclosure_state=VersionDisclosureState.EXPLICIT,
        confidence=VersionConfidence.CONFIRMED,
        confidence_score=1.00,
        execution_id="1",
    )
    obs2 = ServiceVersionObservation(
        asset_id="version:93.184.216.34:443/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=443,
        product="Cloudflare Edge Proxy",
        original_version=None,
        disclosure_state=VersionDisclosureState.MASKED,
        confidence=VersionConfidence.HIGH,
        confidence_score=0.85,
        execution_id="1",
    )
    dossier = HostVersionDossier(
        target="example.com",
        canonical_ip="93.184.216.34",
        total_endpoints_probed=2,
        confirmed_versions_count=1,
        masked_versions_count=1,
        observations=[obs1, obs2],
        duration_seconds=0.45,
    )
    assert dossier.total_endpoints_probed == 2
    assert dossier.confirmed_versions_count == 1
    assert dossier.masked_versions_count == 1


# ==============================================================================
# 2. VERSION NORMALIZATION TESTS
# ==============================================================================

def test_semantic_version_parsing():
    norm = VersionNormalizer.normalize_version("1.18.0")
    assert norm.major == 1
    assert norm.minor == 18
    assert norm.patch == 0
    assert norm.is_semantic is True
    assert norm.formatted == "1.18.0"


def test_openssh_patch_version_parsing():
    norm = VersionNormalizer.normalize_version("8.9p1 Ubuntu-3ubuntu0.10")
    assert norm.major == 8
    assert norm.minor == 9
    assert norm.release == "p1"
    assert norm.distribution_suffix == "Ubuntu-3ubuntu0.10"
    assert "8.9p1" in norm.formatted


def test_debian_distro_suffix_parsing():
    norm = VersionNormalizer.normalize_version("2.4.52 (Debian)")
    assert norm.major == 2
    assert norm.minor == 4
    assert norm.patch == 52
    assert norm.distribution_suffix == "Debian"


def test_product_vendor_normalization():
    prod, vend = VersionNormalizer.normalize_product("nginx")
    assert prod == "NGINX"
    assert vend == "F5 / NGINX"

    prod2, vend2 = VersionNormalizer.normalize_product("apache")
    assert prod2 == "Apache HTTP Server"
    assert vend2 == "Apache Software Foundation"

    prod3, vend3 = VersionNormalizer.normalize_product("openssh")
    assert prod3 == "OpenSSH"
    assert vend3 == "OpenBSD Project"


def test_os_inference_from_banner():
    os_hint, os_fam = VersionNormalizer.infer_os_from_banner("OpenSSH_8.9p1 Ubuntu-3ubuntu0.10")
    assert os_hint == "Ubuntu Linux"
    assert os_fam == "Linux"

    os_hint2, os_fam2 = VersionNormalizer.infer_os_from_banner("Apache/2.4.52 (Debian)")
    assert os_hint2 == "Debian GNU/Linux"
    assert os_fam2 == "Linux"

    os_hint3, os_fam3 = VersionNormalizer.infer_os_from_banner("Microsoft-IIS/10.0")
    assert os_hint3 == "Windows Server"
    assert os_fam3 == "Windows"


def test_version_family_derivation():
    norm = VersionNormalizer.normalize_version("8.9p1")
    family = VersionNormalizer.determine_version_family("OpenSSH", norm)
    assert family == "OpenSSH 8.9.x"


# ==============================================================================
# 3. FINGERPRINT REGISTRY TESTS
# ==============================================================================

def test_fingerprint_registry_contains_core_rules():
    fps = FingerprintRegistry.list_all()
    assert len(fps) >= 25
    ids = [f.fingerprint_id for f in fps]
    assert "fp-web-nginx" in ids
    assert "fp-web-apache" in ids
    assert "fp-ssh-openssh" in ids
    assert "fp-db-mysql" in ids
    assert "fp-db-redis" in ids


def test_fingerprint_matching_nginx():
    headers = {"server": "nginx/1.18.0 (Ubuntu)"}
    match_res = FingerprintRegistry.match("http", headers=headers)
    assert match_res is not None
    fp, ver, os_h = match_res
    assert fp.product == "NGINX"
    assert ver == "1.18.0"
    assert os_h == "Ubuntu"


def test_fingerprint_matching_openssh():
    banner = "SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.10"
    match_res = FingerprintRegistry.match("ssh", banner=banner)
    assert match_res is not None
    fp, ver, os_h = match_res
    assert fp.product == "OpenSSH"
    assert ver == "8.9p1"


def test_fingerprint_matching_masked_cloudflare():
    headers = {"server": "cloudflare"}
    match_res = FingerprintRegistry.match("http", headers=headers)
    assert match_res is not None
    fp, ver, os_h = match_res
    assert fp.product == "Cloudflare Edge Proxy"
    assert ver is None  # Cloudflare suppresses version


# ==============================================================================
# 4. BANNER COLLECTION ENGINE TESTS
# ==============================================================================

@pytest.mark.asyncio
async def test_banner_engine_redacts_sensitive_headers():
    headers = {
        "server": "nginx/1.18.0",
        "set-cookie": "sessionid=xyz123secret; Secure; HttpOnly",
        "authorization": "Bearer secret-token-456",
        "content-type": "text/html",
    }
    redacted = BannerCollectionEngine.redact_sensitive_headers(headers)
    assert redacted["server"] == "nginx/1.18.0"
    assert redacted["set-cookie"] == "[REDACTED]"
    assert redacted["authorization"] == "[REDACTED]"
    assert redacted["content-type"] == "text/html"


@pytest.mark.asyncio
async def test_banner_engine_collects_http():
    mock_reader = AsyncMock()
    mock_reader.read.return_value = b"HTTP/1.1 200 OK\r\nServer: nginx/1.18.0\r\nContent-Type: text/html\r\n\r\n"
    mock_writer = MagicMock()
    mock_writer.drain = AsyncMock()
    mock_writer.wait_closed = AsyncMock()

    with patch("asyncio.open_connection", return_value=(mock_reader, mock_writer)):
        res = await BannerCollectionEngine.collect_http_banner(
            host="example.com",
            canonical_ip="93.184.216.34",
            port=80,
            use_tls=False,
        )
        assert res["server_header"] == "nginx/1.18.0"
        assert "HTTP/1.1 200 OK" in res["status_line"]


# ==============================================================================
# 5. CONFIDENCE & DISCLOSURE EVALUATION TESTS
# ==============================================================================

def test_confidence_explicit_version():
    norm_ver = VersionNormalizer.normalize_version("1.18.0")
    conf, score, state, rationale = VersionConfidenceEvaluator.evaluate(
        product="NGINX",
        version="1.18.0",
        normalized_version=norm_ver,
        banner="Server: nginx/1.18.0",
        detection_method="native_banner",
    )
    assert conf == VersionConfidence.CONFIRMED
    assert score == 1.00
    assert state == VersionDisclosureState.EXPLICIT
    assert "directly disclosed" in rationale


def test_confidence_masked_version():
    conf, score, state, rationale = VersionConfidenceEvaluator.evaluate(
        product="Cloudflare Edge Proxy",
        version=None,
        normalized_version=None,
        banner="Server: cloudflare",
        detection_method="header_analysis",
        is_masked=True,
    )
    assert conf == VersionConfidence.HIGH
    assert score == 0.85
    assert state == VersionDisclosureState.MASKED
    assert "suppressed or masked" in rationale


def test_confidence_unknown_product():
    conf, score, state, rationale = VersionConfidenceEvaluator.evaluate(
        product=None,
        version=None,
        normalized_version=None,
        banner=None,
    )
    assert conf == VersionConfidence.UNKNOWN
    assert score == 0.10
    assert state == VersionDisclosureState.UNKNOWN


# ==============================================================================
# 6. NMAP VERSION ADAPTER TESTS
# ==============================================================================

def test_nmap_command_builder():
    cmd = NmapVersionAdapter.build_command(
        target="93.184.216.34",
        ports=[22, 80, 443],
        transport="tcp",
        version_intensity=7,
    )
    assert "nmap" in cmd
    assert "-sV" in cmd
    assert "-Pn" in cmd
    assert "--version-intensity" in cmd
    assert "7" in cmd
    assert "-p" in cmd
    assert "22,80,443" in cmd


def test_nmap_xml_parser():
    observations = NmapVersionAdapter.parse_xml_output(
        xml_text=MOCK_NMAP_XML,
        target="example.com",
        canonical_ip="93.184.216.34",
        transport="tcp",
    )
    assert len(observations) == 3

    ssh_obs = next(o for o in observations if o.port == 22)
    assert ssh_obs.product == "OpenSSH"
    assert ssh_obs.original_version == "8.9p1 Ubuntu-3ubuntu0.10"
    assert ssh_obs.os_hint == "Ubuntu Linux"
    assert ssh_obs.confidence == VersionConfidence.CONFIRMED

    http_obs = next(o for o in observations if o.port == 80)
    assert http_obs.product == "NGINX"
    assert http_obs.original_version == "1.18.0"

    cf_obs = next(o for o in observations if o.port == 443)
    assert cf_obs.product == "Cloudflare Edge Proxy"
    assert cf_obs.disclosure_state == VersionDisclosureState.MASKED


# ==============================================================================
# 7. PLANNING & SCOPE TESTS
# ==============================================================================

def test_version_planner_creates_plan():
    plan = VersionDetectionPlanner.create_plan(
        target="93.184.216.34",
        endpoints=[{"port": 80}, {"port": 443}],
        preferred_tool="native",
    )
    assert plan.scope_verified is True
    assert len(plan.endpoints_to_probe) == 2
    assert plan.estimated_exchanges == 4


def test_version_planner_rejects_private_by_default():
    plan = VersionDetectionPlanner.create_plan(
        target="192.168.1.50",
        endpoints=[{"port": 80}],
        scope=TargetScopeSpec(allow_private=False),
    )
    assert plan.scope_verified is False
    assert len(plan.endpoints_to_probe) == 0
    assert len(plan.warnings) > 0


# ==============================================================================
# 8. MULTI-SOURCE CORRELATION TESTS
# ==============================================================================

def test_correlation_resolves_consensus():
    obs_native = ServiceVersionObservation(
        asset_id="version:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        product="NGINX",
        vendor="F5 / NGINX",
        original_version="1.18.0",
        confidence=VersionConfidence.CONFIRMED,
        confidence_score=1.00,
        tool_id="native",
        execution_id="1",
    )
    obs_nmap = ServiceVersionObservation(
        asset_id="version:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        product="NGINX",
        vendor="F5 / NGINX",
        original_version="1.18.0",
        confidence=VersionConfidence.CONFIRMED,
        confidence_score=1.00,
        tool_id="nmap",
        execution_id="2",
    )
    comp = VersionCorrelationEngine.correlate_endpoint("example.com", 80, "tcp", [obs_native, obs_nmap])
    assert comp.has_conflict is False
    assert comp.consensus_product == "NGINX"
    assert comp.consensus_version == "1.18.0"


def test_correlation_flags_conflict():
    obs_native = ServiceVersionObservation(
        asset_id="version:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        product="NGINX",
        original_version="1.18.0",
        confidence_score=1.00,
        tool_id="native",
        execution_id="1",
    )
    obs_nmap = ServiceVersionObservation(
        asset_id="version:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        product="Apache HTTP Server",
        original_version="2.4.52",
        confidence_score=0.85,
        tool_id="nmap",
        execution_id="2",
    )
    comp = VersionCorrelationEngine.correlate_endpoint("example.com", 80, "tcp", [obs_native, obs_nmap])
    assert comp.has_conflict is True
    assert "Product discrepancy" in (comp.conflict_details or "")


# ==============================================================================
# 9. HISTORICAL DRIFT & TRANSITIONS TESTS
# ==============================================================================

def test_history_detects_version_change():
    obs_prev = ServiceVersionObservation(
        asset_id="version:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        product="NGINX",
        original_version="1.18.0",
        execution_id="1",
    )
    obs_curr = ServiceVersionObservation(
        asset_id="version:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        product="NGINX",
        original_version="1.20.1",
        execution_id="2",
    )
    transitions = VersionHistoryTracker.detect_transitions([obs_prev], [obs_curr])
    assert len(transitions) == 1
    assert transitions[0].transition_type == "VERSION_CHANGED"
    assert transitions[0].previous_version == "1.18.0"
    assert transitions[0].current_version == "1.20.1"


def test_history_detects_product_change():
    obs_prev = ServiceVersionObservation(
        asset_id="version:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        product="Apache HTTP Server",
        original_version="2.4.52",
        execution_id="1",
    )
    obs_curr = ServiceVersionObservation(
        asset_id="version:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        product="NGINX",
        original_version="1.18.0",
        execution_id="2",
    )
    transitions = VersionHistoryTracker.detect_transitions([obs_prev], [obs_curr])
    assert len(transitions) == 1
    assert transitions[0].transition_type == "PRODUCT_CHANGED"


# ==============================================================================
# 10. GRAPH INTEGRATION TESTS
# ==============================================================================

def test_version_relationship_builder():
    obs = ServiceVersionObservation(
        asset_id="version:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        product="NGINX",
        vendor="F5 / NGINX",
        original_version="1.18.0",
        os_hint="Ubuntu Linux",
        os_family="Linux",
        tls_observed=True,
        tls_version="TLSv1.3",
        execution_id="test",
    )
    dossier = HostVersionDossier(
        target="example.com",
        canonical_ip="93.184.216.34",
        total_endpoints_probed=1,
        confirmed_versions_count=1,
        observations=[obs],
    )
    graph = VersionRelationshipBuilder.build_graph_elements(dossier)
    node_types = [n["type"] for n in graph["nodes"]]
    edge_types = [e["type"] for e in graph["edges"]]

    assert "software_version" in node_types
    assert "product" in node_types
    assert "operating_system" in node_types
    assert "SERVICE_HAS_VERSION" in edge_types
    assert "VERSION_OF_PRODUCT" in edge_types
    assert "VERSION_RUNS_ON_OS" in edge_types


# ==============================================================================
# 11. CLI COMMAND TESTS
# ==============================================================================

def test_cli_version_catalogue():
    result = runner.invoke(cli_app, ["version", "catalogue"])
    assert result.exit_code == 0
    assert "Fingerprint Registry" in result.output
    assert "NGINX" in result.output
    assert "OpenSSH" in result.output


def test_cli_version_tools():
    result = runner.invoke(cli_app, ["version", "tools"])
    assert result.exit_code == 0
    assert "native" in result.output
    assert "nmap" in result.output


def test_cli_version_blocks_private():
    result = runner.invoke(cli_app, ["version", "detect", "192.168.1.1", "-p", "80"])
    assert result.exit_code == 1
    assert "disallowed" in result.output.lower() or "error" in result.output.lower()


# ==============================================================================
# 12. REST API ROUTE TESTS
# ==============================================================================

def test_api_list_fingerprints():
    response = client.get("/api/v1/versions/fingerprints")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 20
    prods = [d["product"] for d in data]
    assert "NGINX" in prods
    assert "OpenSSH" in prods


def test_api_plan_endpoint():
    payload = {
        "target": "93.184.216.34",
        "endpoints": [{"port": 80, "protocol": "http"}, {"port": 443, "protocol": "https"}],
        "preferred_tool": "native",
    }
    response = client.post("/api/v1/versions/plan", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["scope_verified"] is True
    assert len(data["endpoints_to_probe"]) == 2


def test_api_detect_blocks_private():
    payload = {
        "target": "10.0.0.1",
        "port": 80,
        "allow_private": False,
    }
    response = client.post("/api/v1/versions/detect", json=payload)
    assert response.status_code == 403
    assert "disallowed" in response.json()["detail"].lower()


def test_api_list_tools():
    response = client.get("/api/v1/versions/tools")
    assert response.status_code == 200
    tools = response.json()
    ids = [t["tool_id"] for t in tools]
    assert "native" in ids
    assert "nmap" in ids
