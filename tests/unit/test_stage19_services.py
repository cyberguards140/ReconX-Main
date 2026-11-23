"""
Unit test suite for ReconX Stage 19:
Service Identification, Protocol Recognition & Network Service Classification.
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
from reconx.core.services.catalogue import ProtocolCatalogueRegistry
from reconx.core.services.correlation import ServiceCorrelator
from reconx.core.services.history import ServiceHistoryTracker
from reconx.core.services.models import (
    HostServiceDossier,
    MultiSourceServiceComparison,
    ProtocolEntry,
    RecognitionMethod,
    ServiceConfidence,
    ServiceIdentificationPlan,
    ServiceObservation,
    ServiceState,
    ServiceTransition,
)
from reconx.core.services.nmap_detector import NmapServiceDetector
from reconx.core.services.normalizer import ServiceNormalizer, ServiceScopeValidator
from reconx.core.services.planner import ServiceDiscoveryPlanner
from reconx.core.services.recognizers import (
    DnsServiceRecognizer,
    GenericBannerRecognizer,
    HttpServiceRecognizer,
    HttpsServiceRecognizer,
    MysqlServiceRecognizer,
    NativeServiceProber,
    PostgresqlServiceRecognizer,
    RedisServiceRecognizer,
    SshServiceRecognizer,
)
from reconx.core.services.relationships import ServiceRelationshipBuilder
from reconx.core.services.service import ServiceIdentificationService, service_identification_service
from reconx.core.services.tls import ServiceTLSProber, ServiceTLSResult
from reconx.core.services.zgrab_detector import ZGrabServiceDetector

runner = CliRunner()
client = TestClient(fastapi_app)

MOCK_NMAP_SV_XML = """<?xml version="1.0" encoding="UTF-8"?>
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
<port protocol="tcp" portid="3306">
  <state state="open" reason="syn-ack"/>
  <service name="mysql" product="MySQL" version="8.0.35" extrainfo="MySQL Community Server" method="probed" conf="10"/>
</port>
<port protocol="tcp" portid="9999">
  <state state="open" reason="syn-ack"/>
</port>
</ports>
</host>
</nmaprun>
"""


# ==============================================================================
# 1. MODELS & ENUMS TESTS
# ==============================================================================

def test_service_confidence_scores():
    assert ServiceConfidence.CONFIRMED.score == 1.0
    assert ServiceConfidence.HIGH.score == 0.85
    assert ServiceConfidence.MEDIUM.score == 0.60
    assert ServiceConfidence.LOW.score == 0.35
    assert ServiceConfidence.UNKNOWN.score == 0.10


def test_service_observation_schema():
    obs = ServiceObservation(
        asset_id="service:93.184.216.34:22/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=22,
        transport="tcp",
        protocol="ssh",
        service_name="SSH Server",
        product="OpenSSH",
        version_hint="8.9p1",
        state=ServiceState.IDENTIFIED,
        confidence=ServiceConfidence.CONFIRMED,
        confidence_score=1.0,
        detection_method=RecognitionMethod.BANNER_PARSED,
        execution_id="test-exec-1",
    )
    assert obs.port == 22
    assert obs.protocol == "ssh"
    assert obs.confidence_score == 1.0
    assert obs.state == ServiceState.IDENTIFIED


def test_host_service_dossier_aggregation():
    obs1 = ServiceObservation(
        asset_id="service:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        protocol="http",
        service_name="HTTP Web Server",
        state=ServiceState.IDENTIFIED,
        confidence=ServiceConfidence.CONFIRMED,
        confidence_score=1.0,
        execution_id="test",
    )
    obs2 = ServiceObservation(
        asset_id="service:93.184.216.34:8080/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=8080,
        protocol="http",
        service_name="HTTP Web Server",
        state=ServiceState.PROBABLE,
        confidence=ServiceConfidence.LOW,
        confidence_score=0.35,
        execution_id="test",
    )
    dossier = ServiceNormalizer.build_dossier("example.com", "93.184.216.34", [obs1, obs2], duration_seconds=1.2)
    assert dossier.total_services_checked == 2
    assert dossier.identified_count == 1
    assert dossier.probable_count == 1
    assert dossier.unknown_count == 0


# ==============================================================================
# 2. PROTOCOL CATALOGUE TESTS
# ==============================================================================

def test_catalogue_protocol_count():
    protocols = ProtocolCatalogueRegistry.list_all()
    assert len(protocols) == 32


def test_catalogue_protocol_lookup():
    ssh_entry = ProtocolCatalogueRegistry.get("ssh")
    assert ssh_entry is not None
    assert ssh_entry.name == "Secure Shell (SSH)"
    assert 22 in ssh_entry.default_ports
    assert ssh_entry.category == "remote_access"

    redis_entry = ProtocolCatalogueRegistry.get("redis")
    assert redis_entry is not None
    assert 6379 in redis_entry.default_ports

    mysql_entry = ProtocolCatalogueRegistry.get("mysql")
    assert mysql_entry is not None
    assert 3306 in mysql_entry.default_ports


def test_catalogue_get_by_port():
    protos_80 = ProtocolCatalogueRegistry.get_by_port(80)
    assert any(p.id == "http" for p in protos_80)

    protos_443 = ProtocolCatalogueRegistry.get_by_port(443)
    assert any(p.id == "https" for p in protos_443)

    protos_22 = ProtocolCatalogueRegistry.get_by_port(22)
    assert any(p.id == "ssh" for p in protos_22)


# ==============================================================================
# 3. CORE AXIOM & PORT INFERENCE ENFORCEMENT
# ==============================================================================

@pytest.mark.asyncio
async def test_port_alone_is_never_proof_of_service():
    """
    If a port connection produces no handshake response, it must be classified
    as PROBABLE with LOW confidence (0.35) and PORT_INFERRED method, never CONFIRMED.
    """
    with patch("asyncio.open_connection", side_effect=ConnectionRefusedError("Refused")):
        obs = await NativeServiceProber.probe_service(
            host="example.com",
            canonical_ip="93.184.216.34",
            port=80,
        )
        assert obs.state == ServiceState.PROBABLE
        assert obs.confidence == ServiceConfidence.LOW
        assert obs.confidence_score == 0.35
        assert obs.detection_method == RecognitionMethod.PORT_INFERRED
        assert obs.protocol == "http"


@pytest.mark.asyncio
async def test_unrecognized_port_is_unknown():
    with patch("asyncio.open_connection", side_effect=ConnectionRefusedError("Refused")):
        obs = await NativeServiceProber.probe_service(
            host="example.com",
            canonical_ip="93.184.216.34",
            port=54321,
        )
        assert obs.state == ServiceState.UNKNOWN
        assert obs.confidence == ServiceConfidence.UNKNOWN
        assert obs.confidence_score == 0.10
        assert obs.protocol == "unknown"


# ==============================================================================
# 4. SCOPE VALIDATION TESTS
# ==============================================================================

def test_scope_validation_allows_public_ip():
    norm = ServiceScopeValidator.validate_target("93.184.216.34", TargetScopeSpec())
    assert norm.is_in_scope is True


def test_scope_validation_blocks_private_ip():
    norm = ServiceScopeValidator.validate_target("192.168.1.1", TargetScopeSpec(allow_private=False))
    assert norm.is_in_scope is False
    assert "RFC1918 private IP is disallowed" in (norm.scope_violation_reason or "")


def test_scope_validation_blocks_loopback_by_default():
    norm = ServiceScopeValidator.validate_target("127.0.0.1", TargetScopeSpec(allow_loopback=False))
    assert norm.is_in_scope is False
    assert "Loopback" in (norm.scope_violation_reason or "") and "disallowed" in (norm.scope_violation_reason or "")


# ==============================================================================
# 5. NATIVE PROTOCOL RECOGNIZERS (MOCKED HANDSHAKES)
# ==============================================================================

@pytest.mark.asyncio
async def test_native_http_recognizer():
    mock_reader = AsyncMock()
    mock_reader.read.return_value = b"HTTP/1.1 200 OK\r\nServer: nginx/1.18.0\r\nContent-Type: text/html\r\n\r\n"
    mock_writer = MagicMock()
    mock_writer.drain = AsyncMock()
    mock_writer.wait_closed = AsyncMock()

    with patch("asyncio.open_connection", return_value=(mock_reader, mock_writer)):
        obs = await HttpServiceRecognizer.probe(
            host="example.com",
            canonical_ip="93.184.216.34",
            port=80,
        )
        assert obs is not None
        assert obs.protocol == "http"
        assert obs.state == ServiceState.IDENTIFIED
        assert obs.confidence == ServiceConfidence.CONFIRMED
        assert obs.product == "nginx"
        assert obs.version_hint == "1.18.0"
        assert obs.vendor == "F5 / NGINX"


@pytest.mark.asyncio
async def test_native_ssh_recognizer():
    mock_reader = AsyncMock()
    mock_reader.readline.return_value = b"SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.10\r\n"
    mock_writer = MagicMock()
    mock_writer.wait_closed = AsyncMock()

    with patch("asyncio.open_connection", return_value=(mock_reader, mock_writer)):
        obs = await SshServiceRecognizer.probe(
            host="example.com",
            canonical_ip="93.184.216.34",
            port=22,
        )
        assert obs is not None
        assert obs.protocol == "ssh"
        assert obs.state == ServiceState.IDENTIFIED
        assert obs.confidence == ServiceConfidence.CONFIRMED
        assert obs.product == "OpenSSH"
        assert obs.version_hint == "8.9p1"
        assert obs.vendor == "OpenBSD Project"


@pytest.mark.asyncio
async def test_native_mysql_recognizer():
    # Initial handshake packet: 4 bytes len+seq, 0x0a (proto 10), null terminated version
    packet = b"\x4a\x00\x00\x00\x0a8.0.35\x00\x01\x02\x03\x04"
    mock_reader = AsyncMock()
    mock_reader.read.return_value = packet
    mock_writer = MagicMock()
    mock_writer.wait_closed = AsyncMock()

    with patch("asyncio.open_connection", return_value=(mock_reader, mock_writer)):
        obs = await MysqlServiceRecognizer.probe(
            host="example.com",
            canonical_ip="93.184.216.34",
            port=3306,
        )
        assert obs is not None
        assert obs.protocol == "mysql"
        assert obs.state == ServiceState.IDENTIFIED
        assert obs.confidence == ServiceConfidence.CONFIRMED
        assert obs.product == "MySQL"
        assert obs.version_hint == "8.0.35"


@pytest.mark.asyncio
async def test_native_redis_recognizer_noauth():
    mock_reader = AsyncMock()
    mock_reader.read.return_value = b"-NOAUTH Authentication required.\r\n"
    mock_writer = MagicMock()
    mock_writer.drain = AsyncMock()
    mock_writer.wait_closed = AsyncMock()

    with patch("asyncio.open_connection", return_value=(mock_reader, mock_writer)):
        obs = await RedisServiceRecognizer.probe(
            host="example.com",
            canonical_ip="93.184.216.34",
            port=6379,
        )
        assert obs is not None
        assert obs.protocol == "redis"
        assert obs.state == ServiceState.IDENTIFIED
        assert obs.confidence == ServiceConfidence.CONFIRMED
        assert obs.product == "Redis"


@pytest.mark.asyncio
async def test_native_postgresql_recognizer():
    mock_reader = AsyncMock()
    mock_reader.read.return_value = b"S"  # SSL supported response
    mock_writer = MagicMock()
    mock_writer.drain = AsyncMock()
    mock_writer.wait_closed = AsyncMock()

    with patch("asyncio.open_connection", return_value=(mock_reader, mock_writer)):
        obs = await PostgresqlServiceRecognizer.probe(
            host="example.com",
            canonical_ip="93.184.216.34",
            port=5432,
        )
        assert obs is not None
        assert obs.protocol == "postgresql"
        assert obs.state == ServiceState.IDENTIFIED
        assert obs.confidence == ServiceConfidence.CONFIRMED


# ==============================================================================
# 6. NMAP SERVICE DETECTOR TESTS
# ==============================================================================

def test_nmap_command_builder():
    cmd = NmapServiceDetector.build_command(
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
    observations = NmapServiceDetector.parse_xml_output(
        xml_text=MOCK_NMAP_SV_XML,
        target="example.com",
        canonical_ip="93.184.216.34",
        transport="tcp",
    )
    assert len(observations) == 4

    ssh_obs = next(o for o in observations if o.port == 22)
    assert ssh_obs.protocol == "ssh"
    assert ssh_obs.product == "OpenSSH"
    assert ssh_obs.version_hint == "8.9p1 Ubuntu-3ubuntu0.10"
    assert ssh_obs.state == ServiceState.IDENTIFIED
    assert ssh_obs.confidence == ServiceConfidence.CONFIRMED

    http_obs = next(o for o in observations if o.port == 80)
    assert http_obs.protocol == "http"
    assert http_obs.product == "nginx"
    assert http_obs.version_hint == "1.18.0"

    unmapped = next(o for o in observations if o.port == 9999)
    assert unmapped.protocol == "unknown"
    assert unmapped.state == ServiceState.UNKNOWN


# ==============================================================================
# 7. SERVICE DISCOVERY PLANNER TESTS
# ==============================================================================

def test_service_discovery_planner_generates_plan():
    plan = ServiceDiscoveryPlanner.create_plan(
        target="93.184.216.34",
        ports=[22, 80, 443, 3306],
        preferred_tool="native_prober",
    )
    assert plan.scope_verified is True
    assert len(plan.ports_to_probe) == 4
    assert "ssh" in plan.selected_protocols
    assert "http" in plan.selected_protocols
    assert "mysql" in plan.selected_protocols
    assert plan.estimated_probes == 8


def test_service_discovery_planner_blocks_out_of_scope():
    plan = ServiceDiscoveryPlanner.create_plan(
        target="10.0.0.1",
        ports=[80, 443],
        scope=TargetScopeSpec(allow_private=False),
    )
    assert plan.scope_verified is False
    assert len(plan.ports_to_probe) == 0
    assert len(plan.warnings) > 0


# ==============================================================================
# 8. MULTI-SOURCE CORRELATION & CONSENSUS TESTS
# ==============================================================================

def test_service_correlator_consensus():
    obs_native = ServiceObservation(
        asset_id="service:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        protocol="http",
        service_name="HTTP Web Server",
        state=ServiceState.IDENTIFIED,
        confidence=ServiceConfidence.CONFIRMED,
        confidence_score=1.0,
        tool_id="native_prober",
        execution_id="1",
    )
    obs_nmap = ServiceObservation(
        asset_id="service:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        protocol="http",
        service_name="nginx",
        state=ServiceState.IDENTIFIED,
        confidence=ServiceConfidence.HIGH,
        confidence_score=0.85,
        tool_id="nmap",
        execution_id="2",
    )
    comparison = ServiceCorrelator.correlate_port("example.com", 80, "tcp", [obs_native, obs_nmap])
    assert comparison.has_conflict is False
    assert comparison.consensus_protocol == "http"
    assert comparison.confidence == 1.0


def test_service_correlator_detects_conflict():
    obs_native = ServiceObservation(
        asset_id="service:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        protocol="http",
        service_name="HTTP Web Server",
        state=ServiceState.IDENTIFIED,
        confidence=ServiceConfidence.CONFIRMED,
        confidence_score=1.0,
        tool_id="native_prober",
        execution_id="1",
    )
    obs_nmap = ServiceObservation(
        asset_id="service:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        protocol="ssh",  # Discrepancy!
        service_name="OpenSSH",
        state=ServiceState.IDENTIFIED,
        confidence=ServiceConfidence.HIGH,
        confidence_score=0.85,
        tool_id="nmap",
        execution_id="2",
    )
    comparison = ServiceCorrelator.correlate_port("example.com", 80, "tcp", [obs_native, obs_nmap])
    assert comparison.has_conflict is True
    assert "Discrepancy detected" in (comparison.conflict_details or "")


# ==============================================================================
# 9. HISTORICAL DRIFT & TRANSITION TESTS
# ==============================================================================

def test_service_history_transitions():
    obs_prev = ServiceObservation(
        asset_id="service:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        protocol="http",
        service_name="Apache",
        product="Apache",
        state=ServiceState.IDENTIFIED,
        confidence_score=1.0,
        execution_id="1",
    )
    obs_curr_new = ServiceObservation(
        asset_id="service:93.184.216.34:443/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=443,
        protocol="https",
        service_name="nginx",
        state=ServiceState.IDENTIFIED,
        confidence_score=1.0,
        execution_id="2",
    )
    obs_curr_modified = ServiceObservation(
        asset_id="service:93.184.216.34:80/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=80,
        protocol="http",
        service_name="nginx",
        product="nginx",
        state=ServiceState.IDENTIFIED,
        confidence_score=1.0,
        execution_id="2",
    )

    transitions = ServiceHistoryTracker.detect_transitions([obs_prev], [obs_curr_new, obs_curr_modified])
    types = [t.transition_type for t in transitions]
    assert "NEW_SERVICE" in types
    assert "SERVICE_CHANGED" in types


# ==============================================================================
# 10. GRAPH INTEGRATION TESTS
# ==============================================================================

def test_service_relationship_builder():
    obs = ServiceObservation(
        asset_id="service:93.184.216.34:443/tcp",
        target="example.com",
        canonical_ip="93.184.216.34",
        port=443,
        protocol="https",
        service_name="HTTPS Web Server",
        product="nginx",
        state=ServiceState.IDENTIFIED,
        tls_observed=True,
        tls_version="TLSv1.3",
        cert_fingerprint="abcdef123456",
        execution_id="test",
    )
    dossier = ServiceNormalizer.build_dossier("example.com", "93.184.216.34", [obs])
    graph_elements = ServiceRelationshipBuilder.build_graph_elements(dossier)

    node_types = [n["type"] for n in graph_elements["nodes"]]
    edge_types = [e["type"] for e in graph_elements["edges"]]

    assert "service" in node_types
    assert "protocol" in node_types
    assert "tls_endpoint" in node_types
    assert "PORT_SERVES_SERVICE" in edge_types
    assert "SERVICE_USES_PROTOCOL" in edge_types
    assert "SERVICE_USES_TLS" in edge_types


# ==============================================================================
# 11. CLI COMMAND TESTS
# ==============================================================================

def test_cli_service_catalogue():
    result = runner.invoke(cli_app, ["service", "catalogue"])
    assert result.exit_code == 0
    assert "32 protocols" in result.output
    assert "http" in result.output
    assert "ssh" in result.output
    assert "mysql" in result.output


def test_cli_service_tools():
    result = runner.invoke(cli_app, ["service", "tools"])
    assert result.exit_code == 0
    assert "native_prober" in result.output
    assert "nmap" in result.output


def test_cli_service_blocks_private_ip():
    result = runner.invoke(cli_app, ["service", "identify", "192.168.1.1", "-p", "80"])
    assert result.exit_code == 1
    assert "disallowed" in result.output.lower() or "error" in result.output.lower()


# ==============================================================================
# 12. REST API ROUTE TESTS
# ==============================================================================

def test_api_list_catalogue():
    response = client.get("/api/v1/services/catalogue")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 32
    proto_ids = [d["id"] for d in data]
    assert "http" in proto_ids
    assert "ssh" in proto_ids
    assert "mysql" in proto_ids


def test_api_plan_endpoint():
    payload = {
        "target": "93.184.216.34",
        "ports": [22, 80, 443],
        "preferred_tool": "native_prober",
    }
    response = client.post("/api/v1/services/plan", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["scope_verified"] is True
    assert len(data["ports_to_probe"]) == 3
    assert "ssh" in data["selected_protocols"]


def test_api_identify_blocks_private():
    payload = {
        "target": "10.0.0.1",
        "port": 80,
        "allow_private": False,
    }
    response = client.post("/api/v1/services/identify", json=payload)
    assert response.status_code == 403
    assert "disallowed" in response.json()["detail"].lower()


def test_api_list_tools():
    response = client.get("/api/v1/services/tools")
    assert response.status_code == 200
    tools = response.json()
    tool_ids = [t["tool_id"] for t in tools]
    assert "native_prober" in tool_ids
    assert "nmap" in tool_ids
