"""
Unit test suite for ReconX Stage 18:
Port Discovery Integration & Advanced Network Service Enumeration.
"""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.ports.correlation import PortCorrelationEngine
from reconx.core.ports.history import PortHistoryTracker
from reconx.core.ports.models import (
    HostPortInventory,
    HostState,
    MultiToolComparison,
    PortObservation,
    PortPreset,
    PortProtocol,
    PortState,
    ScanTechnique,
    TargetScopeSpec,
)
from reconx.core.ports.naabu_prober import NaabuPortProber
from reconx.core.ports.nmap_prober import NmapPortProber
from reconx.core.ports.normalizer import PortNormalizer, PortScopeValidator
from reconx.core.ports.planner import PortDiscoveryPlanner
from reconx.core.ports.presets import PortPresetRegistry, port_preset_registry
from reconx.core.ports.prober import NativeSocketProber
from reconx.core.ports.relationships import PortRelationshipBuilder
from reconx.core.ports.service import PortDiscoveryService, port_discovery_service

runner = CliRunner()
client = TestClient(fastapi_app)

MOCK_NMAP_XML = """<?xml version="1.0" encoding="UTF-8"?>
<nmaprun scanner="nmap" args="nmap -sT -Pn -p 80,443,8080 -oX - 93.184.216.34" version="7.94SVN">
<host>
<status state="up" reason="user-set"/>
<address addr="93.184.216.34" addrtype="ipv4"/>
<hostnames><hostname name="example.com" type="user"/></hostnames>
<ports>
<port protocol="tcp" portid="80"><state state="open" reason="syn-ack"/><service name="http"/></port>
<port protocol="tcp" portid="443"><state state="open" reason="syn-ack"/><service name="https"/></port>
<port protocol="tcp" portid="8080"><state state="closed" reason="conn-refused"/></port>
<port protocol="tcp" portid="8443"><state state="filtered" reason="no-response"/></port>
</ports>
</host>
</nmaprun>
"""

MOCK_NAABU_JSON = """{"host":"example.com","ip":"93.184.216.34","port":80}
{"host":"example.com","ip":"93.184.216.34","port":443}
"""


# ==============================================================================
# 1. TARGET NORMALIZATION & SCOPE VALIDATION TESTS
# ==============================================================================

def test_scope_validation_public_target():
    scope = TargetScopeSpec()
    norm = PortScopeValidator.normalize_and_validate_target("93.184.216.34", scope)
    assert norm.is_in_scope is True
    assert norm.canonical_host == "93.184.216.34"
    assert norm.is_private is False
    assert norm.is_loopback is False


def test_scope_validation_disallows_private_ip_by_default():
    scope = TargetScopeSpec(allow_private=False)
    norm = PortScopeValidator.normalize_and_validate_target("192.168.1.50", scope)
    assert norm.is_in_scope is False
    assert norm.is_private is True
    assert "RFC1918 private IP is disallowed" in (norm.scope_violation_reason or "")


def test_scope_validation_allows_private_ip_when_authorized():
    scope = TargetScopeSpec(allow_private=True)
    norm = PortScopeValidator.normalize_and_validate_target("10.0.0.1", scope)
    assert norm.is_in_scope is True
    assert norm.is_private is True


def test_scope_validation_disallows_loopback_by_default():
    scope = TargetScopeSpec(allow_loopback=False)
    norm = PortScopeValidator.normalize_and_validate_target("127.0.0.1", scope)
    assert norm.is_in_scope is False
    assert norm.is_loopback is True
    assert "Loopback address" in (norm.scope_violation_reason or "")


def test_scope_validation_allows_loopback_when_authorized():
    scope = TargetScopeSpec(allow_loopback=True)
    norm = PortScopeValidator.normalize_and_validate_target("127.0.0.1", scope)
    assert norm.is_in_scope is True
    assert norm.is_loopback is True


def test_scope_validation_blocks_cloud_metadata_ip():
    scope = TargetScopeSpec(allow_private=True, allow_loopback=True)
    norm = PortScopeValidator.normalize_and_validate_target("169.254.169.254", scope)
    assert norm.is_in_scope is False
    assert "cloud metadata" in (norm.scope_violation_reason or "")


def test_scope_validation_respects_exclusions():
    scope = TargetScopeSpec(excluded_targets=["forbidden.example.com"])
    norm = PortScopeValidator.normalize_and_validate_target("forbidden.example.com", scope)
    assert norm.is_in_scope is False
    assert "exclusions" in (norm.scope_violation_reason or "")


def test_scope_validation_authorized_targets_whitelist():
    scope = TargetScopeSpec(authorized_targets=["example.com", "sub.target.org"])
    norm_ok = PortScopeValidator.normalize_and_validate_target("api.example.com", scope)
    assert norm_ok.is_in_scope is True

    norm_blocked = PortScopeValidator.normalize_and_validate_target("93.184.216.34", scope)
    assert norm_blocked.is_in_scope is False
    assert "outside explicitly configured authorized targets" in (norm_blocked.scope_violation_reason or "")


# ==============================================================================
# 2. PORT SELECTION ENGINE & PRESET TESTS
# ==============================================================================

def test_parse_ports_valid_ranges_and_lists():
    spec = "80, 443, 8000-8003, 8080"
    ports = PortNormalizer.parse_ports(spec)
    assert ports == [80, 443, 8000, 8001, 8002, 8003, 8080]


def test_parse_ports_rejects_empty():
    with pytest.raises(ValueError, match="empty"):
        PortNormalizer.parse_ports("   ")


def test_parse_ports_rejects_out_of_bounds():
    with pytest.raises(ValueError, match="bounds"):
        PortNormalizer.parse_ports("80,0,443")

    with pytest.raises(ValueError, match="bounds"):
        PortNormalizer.parse_ports("80,70000")


def test_parse_ports_rejects_inverted_range():
    with pytest.raises(ValueError, match="Inverted"):
        PortNormalizer.parse_ports("100-50")


def test_preset_registry_curated_presets():
    web = port_preset_registry.get("web")
    assert web is not None
    assert 80 in web.ports and 443 in web.ports

    mail = port_preset_registry.get("mail")
    assert mail is not None
    assert 25 in mail.ports and 993 in mail.ports

    dns = port_preset_registry.get("dns")
    assert dns is not None
    assert 53 in dns.ports

    top10 = port_preset_registry.get("top_10")
    assert top10 is not None
    assert len(top10.ports) == 10

    full = port_preset_registry.get("full_tcp")
    assert full is not None
    assert len(full.ports) == 65535


def test_preset_registry_resolves_presets_or_custom():
    resolved_web = port_preset_registry.resolve_ports("web")
    assert 80 in resolved_web and 443 in resolved_web

    resolved_custom = port_preset_registry.resolve_ports("22,80,443")
    assert resolved_custom == [22, 80, 443]


# ==============================================================================
# 3. NATIVE SOCKET PROBER TESTS (TCP & UDP)
# ==============================================================================

@pytest.mark.asyncio
async def test_native_tcp_prober_open():
    mock_reader = AsyncMock()
    mock_reader.read.return_value = b"SSH-2.0-OpenSSH_8.9\r\n"
    mock_writer = MagicMock()
    mock_writer.drain = AsyncMock()
    mock_writer.wait_closed = AsyncMock()

    with patch("asyncio.open_connection", return_value=(mock_reader, mock_writer)):
        obs = await NativeSocketProber.probe_tcp_port(
            target="127.0.0.1",
            port=22,
            canonical_ip="127.0.0.1",
            timeout=1.0,
            grab_banner=True,
        )
        assert obs.state == PortState.OPEN
        assert obs.protocol == PortProtocol.TCP
        assert obs.port == 22
        assert obs.service_hint == "ssh"
        assert obs.banner == "SSH-2.0-OpenSSH_8.9"
        assert obs.confidence == 1.0


@pytest.mark.asyncio
async def test_native_tcp_prober_closed():
    with patch("asyncio.open_connection", side_effect=ConnectionRefusedError):
        obs = await NativeSocketProber.probe_tcp_port(
            target="127.0.0.1",
            port=9999,
            canonical_ip="127.0.0.1",
            timeout=1.0,
        )
        assert obs.state == PortState.CLOSED
        assert obs.reason == "conn-refused"
        assert obs.confidence == 1.0


@pytest.mark.asyncio
async def test_native_tcp_prober_filtered():
    with patch("asyncio.open_connection", side_effect=asyncio.TimeoutError):
        obs = await NativeSocketProber.probe_tcp_port(
            target="127.0.0.1",
            port=8888,
            canonical_ip="127.0.0.1",
            timeout=0.5,
        )
        assert obs.state == PortState.FILTERED
        assert obs.reason == "timeout-no-response"


@pytest.mark.asyncio
async def test_native_udp_prober_timeout_open_filtered():
    # In UDP, a timeout must be normalized to OPEN_FILTERED, never CLOSED!
    with patch("socket.socket") as mock_sock_cls:
        mock_sock = MagicMock()
        mock_sock.recvfrom.side_effect = TimeoutError()
        mock_sock_cls.return_value = mock_sock

        obs = await NativeSocketProber.probe_udp_port(
            target="127.0.0.1",
            port=53,
            canonical_ip="127.0.0.1",
            timeout=0.5,
        )
        assert obs.state == PortState.OPEN_FILTERED
        assert obs.protocol == PortProtocol.UDP


# ==============================================================================
# 4. NMAP PROBER & XML PARSING TESTS
# ==============================================================================

def test_nmap_command_construction_unprivileged_fallback():
    with patch("os.geteuid", return_value=1000):  # non-root user
        cmd, tech, fallback = NmapPortProber.build_command(
            target="example.com",
            ports=[80, 443],
            protocol=PortProtocol.TCP,
            scan_technique=ScanTechnique.TCP_SYN,
        )
        assert "-sT" in cmd
        assert "-sS" not in cmd
        assert tech == ScanTechnique.TCP_CONNECT
        assert fallback is not None
        assert "Non-root execution environment" in fallback


def test_nmap_command_construction_privileged_syn():
    with patch("os.geteuid", return_value=0):  # root user
        cmd, tech, fallback = NmapPortProber.build_command(
            target="example.com",
            ports=[80, 443],
            protocol=PortProtocol.TCP,
            scan_technique=ScanTechnique.TCP_SYN,
        )
        assert "-sS" in cmd
        assert tech == ScanTechnique.TCP_SYN
        assert fallback is None


def test_nmap_parse_xml_structure():
    inv = NmapPortProber.parse_nmap_xml(
        xml_content=MOCK_NMAP_XML,
        target="example.com",
        execution_id="exec-123",
        effective_tech=ScanTechnique.TCP_CONNECT,
        duration=1.25,
    )
    assert inv.canonical_ip == "93.184.216.34"
    assert inv.host_state == HostState.UP
    assert inv.open_ports_count == 2
    assert inv.closed_ports_count == 1
    assert inv.filtered_ports_count == 1
    assert len(inv.ports) == 4

    p80 = next(p for p in inv.ports if p.port == 80)
    assert p80.state == PortState.OPEN
    assert p80.service_hint == "http"

    p8080 = next(p for p in inv.ports if p.port == 8080)
    assert p8080.state == PortState.CLOSED
    assert p8080.reason == "conn-refused"


def test_nmap_parse_text_fallback():
    sample_text = """80/tcp open http
443/tcp open https
22/tcp closed ssh
"""
    inv = NmapPortProber.parse_nmap_text(
        text_content=sample_text,
        target="192.0.2.1",
        execution_id="exec-456",
        effective_tech=ScanTechnique.TCP_CONNECT,
        duration=0.5,
    )
    assert len(inv.ports) == 3
    assert inv.open_ports_count == 2
    assert inv.closed_ports_count == 1


# ==============================================================================
# 5. NAABU PROBER & FALLBACK TESTS
# ==============================================================================

def test_naabu_parse_json():
    inv = NaabuPortProber.parse_naabu_json(
        json_lines=MOCK_NAABU_JSON,
        target="example.com",
        execution_id="naabu-1",
        duration=0.8,
    )
    assert inv.open_ports_count == 2
    assert len(inv.ports) == 2
    assert inv.ports[0].port == 80
    assert inv.ports[1].port == 443


@pytest.mark.asyncio
async def test_naabu_fallback_when_binary_missing():
    with patch.object(NaabuPortProber, "is_available", return_value=False):
        with patch.object(NmapPortProber, "is_available", return_value=True):
            with patch.object(NmapPortProber, "scan_target") as mock_nmap:
                mock_nmap.return_value = HostPortInventory(
                    target="example.com",
                    total_ports_probed=2,
                    open_ports_count=2,
                    tool_id="nmap",
                )
                inv = await NaabuPortProber.scan_target(
                    target="example.com",
                    ports=[80, 443],
                )
                assert inv.tool_id == "naabu_fallback_nmap"


# ==============================================================================
# 6. EXPLAINABLE DISCOVERY PLANNER TESTS
# ==============================================================================

def test_planner_creates_plan():
    scope = TargetScopeSpec()
    plan = PortDiscoveryPlanner.create_plan(
        targets=["example.com"],
        port_spec="web",
        protocol=PortProtocol.TCP,
        preferred_tool="auto",
        scope=scope,
    )
    assert plan.effective_ports == port_preset_registry.get("web").ports
    assert plan.estimated_probes == len(plan.effective_ports)
    assert plan.scope_verified is True


def test_planner_detects_out_of_scope_target():
    scope = TargetScopeSpec(allow_private=False)
    plan = PortDiscoveryPlanner.create_plan(
        targets=["192.168.1.100"],
        port_spec="top_10",
        scope=scope,
    )
    assert plan.scope_verified is False
    assert any("OUT OF SCOPE" in w for w in plan.warnings)


# ==============================================================================
# 7. MULTI-TOOL CORRELATION & CONFLICT TESTS
# ==============================================================================

def test_correlation_full_consensus():
    obs1 = PortObservation(
        target="example.com", canonical_ip="93.184.216.34", protocol=PortProtocol.TCP,
        port=80, state=PortState.OPEN, original_state="open", tool_id="nmap", execution_id="e1"
    )
    obs2 = PortObservation(
        target="example.com", canonical_ip="93.184.216.34", protocol=PortProtocol.TCP,
        port=80, state=PortState.OPEN, original_state="open", tool_id="native_socket", execution_id="e2"
    )
    comps = PortCorrelationEngine.correlate_observations([obs1, obs2])
    assert len(comps) == 1
    assert comps[0].has_conflict is False
    assert comps[0].consensus_state == PortState.OPEN


def test_correlation_conflict_detection():
    obs_nmap = PortObservation(
        target="example.com", canonical_ip="93.184.216.34", protocol=PortProtocol.TCP,
        port=443, state=PortState.OPEN, original_state="open", tool_id="nmap", execution_id="e1"
    )
    obs_native = PortObservation(
        target="example.com", canonical_ip="93.184.216.34", protocol=PortProtocol.TCP,
        port=443, state=PortState.CLOSED, original_state="conn-refused", tool_id="native_socket", execution_id="e2"
    )
    comps = PortCorrelationEngine.correlate_observations([obs_nmap, obs_native])
    assert len(comps) == 1
    assert comps[0].has_conflict is True
    assert "Disagreement among 2 tools" in (comps[0].conflict_details or "")


# ==============================================================================
# 8. HISTORICAL PORT TRACKING TESTS
# ==============================================================================

def test_history_tracker_detects_transitions():
    baseline_obs = [
        PortObservation(target="example.com", canonical_ip="93.184.216.34", port=80, protocol=PortProtocol.TCP, state=PortState.OPEN, original_state="open", tool_id="nmap", execution_id="b1"),
        PortObservation(target="example.com", canonical_ip="93.184.216.34", port=443, protocol=PortProtocol.TCP, state=PortState.CLOSED, original_state="closed", tool_id="nmap", execution_id="b1"),
    ]
    baseline_inv = HostPortInventory(
        target="example.com", canonical_ip="93.184.216.34", ports=baseline_obs
    )

    current_obs = [
        PortObservation(target="example.com", canonical_ip="93.184.216.34", port=80, protocol=PortProtocol.TCP, state=PortState.OPEN, original_state="open", tool_id="nmap", execution_id="c1"),
        PortObservation(target="example.com", canonical_ip="93.184.216.34", port=443, protocol=PortProtocol.TCP, state=PortState.OPEN, original_state="open", tool_id="nmap", execution_id="c1"),
        PortObservation(target="example.com", canonical_ip="93.184.216.34", port=8080, protocol=PortProtocol.TCP, state=PortState.OPEN, original_state="open", tool_id="nmap", execution_id="c1"),
    ]
    current_inv = HostPortInventory(
        target="example.com", canonical_ip="93.184.216.34", ports=current_obs
    )

    transitions = PortHistoryTracker.compute_transitions(current_inv, baseline_inv)
    assert len(transitions) == 3

    t80 = next(t for t in transitions if t.port == 80)
    assert t80.transition_type == "UNCHANGED"

    t443 = next(t for t in transitions if t.port == 443)
    assert t443.transition_type == "NEW_OPEN"
    assert t443.previous_state == PortState.CLOSED

    t8080 = next(t for t in transitions if t.port == 8080)
    assert t8080.transition_type == "NEW_OPEN"
    assert t8080.previous_state is None


# ==============================================================================
# 9. RELATIONSHIP & GRAPH BUILDER TESTS
# ==============================================================================

def test_relationship_builder_generates_graph_nodes_and_edges():
    obs = [
        PortObservation(target="example.com", canonical_ip="93.184.216.34", port=80, protocol=PortProtocol.TCP, state=PortState.OPEN, original_state="open", tool_id="nmap", execution_id="g1"),
    ]
    inv = HostPortInventory(
        target="example.com", canonical_ip="93.184.216.34", ports=obs
    )
    graph = PortRelationshipBuilder.build_graph_elements(inv)
    assert graph["target"] == "example.com"
    assert any(n["id"] == "domain:example.com" for n in graph["nodes"])
    assert any(n["id"] == "port:93.184.216.34:80/tcp" for n in graph["nodes"])
    assert any(e["relationship_type"] == "EXPOSES" for e in graph["edges"])
    assert len(graph["observations"]) == 1
    assert graph["observations"][0]["observation_type"] == "service.port_open"


# ==============================================================================
# 10. CLI COMMAND TESTS
# ==============================================================================

def test_cli_presets_cmd():
    result = runner.invoke(cli_app, ["port", "presets"])
    assert result.exit_code == 0
    assert "Common Web Ports" in result.output
    assert "Top 10 TCP Ports" in result.output


def test_cli_tools_cmd():
    result = runner.invoke(cli_app, ["port", "tools"])
    assert result.exit_code == 0
    assert "Nmap" in result.output
    assert "Prober" in result.output


def test_cli_all_requires_confirm():
    result = runner.invoke(cli_app, ["port", "all", "127.0.0.1"])
    assert result.exit_code == 1
    assert "--confirm" in result.output


def test_cli_scan_scope_blocks_private():
    result = runner.invoke(cli_app, ["port", "scan", "10.0.0.1", "-p", "80"])
    assert result.exit_code == 1
    assert "RFC1918 private IP is" in result.output
    assert "disallowed" in result.output


# ==============================================================================
# 11. REST API ENDPOINTS TESTS
# ==============================================================================

def test_api_get_presets():
    resp = client.get("/api/v1/ports/presets")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert any(p["id"] == "web" for p in data)


def test_api_get_tools():
    resp = client.get("/api/v1/ports/tools")
    assert resp.status_code == 200
    data = resp.json()
    assert any(t["tool_id"] == "nmap" for t in data)


def test_api_post_plan():
    payload = {
        "targets": ["example.com"],
        "ports": "web",
        "protocol": "tcp",
        "tool": "auto",
        "budget_max_probes": 5000,
        "allow_private": False,
        "allow_loopback": False,
    }
    resp = client.post("/api/v1/ports/plan", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["port_spec"] == "web"
    assert data["estimated_probes"] > 0
    assert data["scope_verified"] is True


def test_api_post_scan_scope_rejection():
    payload = {
        "target": "192.168.1.1",
        "ports": "80,443",
        "protocol": "tcp",
        "allow_private": False,
    }
    resp = client.post("/api/v1/ports/scan", json=payload)
    assert resp.status_code == 400
    assert "Cannot scan out-of-scope target" in resp.json()["detail"]
