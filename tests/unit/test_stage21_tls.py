"""
ReconX Stage 21 — TLS Intelligence, Advanced Configuration Analysis & Cryptographic Profile Unit Tests.
Verifies protocol version normalization, cipher suite database, ALPN negotiation,
TLS extensions, STARTTLS state machines, OCSP stapling status, session resumption,
cryptographic profile generation, transparent classification rules (TLS-RULE-001 through 012),
multi-source correlation, historical drift tracking, knowledge graph integration, CLI, and REST API.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient
import pytest
from typer.testing import CliRunner

from reconx.api.main import app
from reconx.cli.main import app as cli_app
from reconx.core.certificates.models import CertificateRecord, SANEntry, SANRelationship, SANType
from reconx.core.tls.adapters.nmap_tls_adapter import nmap_tls_adapter
from reconx.core.tls.adapters.openssl_adapter import openssl_adapter
from reconx.core.tls.alpn import alpn_collector
from reconx.core.tls.ciphers import cipher_registry
from reconx.core.tls.classifier import tls_classifier
from reconx.core.tls.collector import native_tls_collector
from reconx.core.tls.correlation import tls_correlation_engine
from reconx.core.tls.extensions import tls_extension_parser
from reconx.core.tls.history import tls_history_tracker
from reconx.core.tls.models import (
    ALPNResult,
    AuthenticationMechanism,
    BulkEncryptionAlgorithm,
    CryptographicProfile,
    HostTLSDossier,
    KeyExchangeMechanism,
    OCSPStaplingStatus,
    ProtocolNegotiationStatus,
    SessionResumptionBehavior,
    STARTTLSResult,
    TLSCipherSuite,
    TLSObservation,
    TLSVersionEnum,
)
from reconx.core.tls.ocsp import ocsp_prober
from reconx.core.tls.planner import tls_planner
from reconx.core.tls.profile import cryptographic_profile_builder
from reconx.core.tls.protocols import protocol_prober
from reconx.core.tls.relationships import tls_relationship_builder
from reconx.core.tls.service import tls_service
from reconx.core.tls.starttls import starttls_coordinator

runner = CliRunner()
client = TestClient(app)


# ---------------------------------------------------------------------------
# 1. Models & Protocol Enum Tests
# ---------------------------------------------------------------------------

def test_tls_version_enum():
    """Verify supported protocol version definitions."""
    assert TLSVersionEnum.TLS_1_3 == "TLSv1.3"
    assert TLSVersionEnum.TLS_1_2 == "TLSv1.2"
    assert TLSVersionEnum.TLS_1_1 == "TLSv1.1"
    assert TLSVersionEnum.TLS_1_0 == "TLSv1.0"
    assert TLSVersionEnum.SSL_3_0 == "SSLv3"
    assert TLSVersionEnum.SSL_2_0 == "SSLv2"


def test_tls_observation_id_computation():
    """Verify deterministic observation ID computation."""
    id1 = TLSObservation.compute_id("example.com", 443, "TLSv1.3", "TLS_AES_256_GCM_SHA384")
    id2 = TLSObservation.compute_id("EXAMPLE.COM", 443, "TLSv1.3", "TLS_AES_256_GCM_SHA384")
    id3 = TLSObservation.compute_id("example.com", 8443, "TLSv1.3", "TLS_AES_256_GCM_SHA384")

    assert id1 == id2
    assert id1 != id3
    assert len(id1) == 32


# ---------------------------------------------------------------------------
# 2. Cipher Suite Registry Tests
# ---------------------------------------------------------------------------

def test_cipher_suite_registry_curated_database():
    """Verify registry contains modern and legacy cipher suites."""
    ciphers = cipher_registry.list_all()
    assert len(ciphers) >= 15

    tls13_aes = cipher_registry.get_by_name("TLS_AES_128_GCM_SHA256")
    assert tls13_aes is not None
    assert tls13_aes.is_aead is True
    assert tls13_aes.has_forward_secrecy is True
    assert tls13_aes.is_insecure is False
    assert tls13_aes.key_bits == 128


def test_cipher_suite_insecure_flagging():
    """Verify weak ciphers like 3DES and RC4 are flagged as insecure."""
    des = cipher_registry.get_by_name("DES-CBC3-SHA")
    assert des is not None
    assert des.is_insecure is True
    assert des.bulk_cipher == BulkEncryptionAlgorithm.TRIPLE_DES_EDE_CBC

    rc4 = cipher_registry.get_by_name("RC4-SHA")
    assert rc4 is not None
    assert rc4.is_insecure is True


def test_cipher_suite_heuristic_parser():
    """Verify dynamic heuristic parsing for novel or uncatalogued cipher suites."""
    suite = cipher_registry.get_by_name("ECDHE-RSA-AES256-GCM-SHA384")
    assert suite is not None
    assert suite.key_exchange == KeyExchangeMechanism.ECDHE
    assert suite.bulk_cipher == BulkEncryptionAlgorithm.AES_256_GCM
    assert suite.key_bits == 256
    assert suite.is_aead is True
    assert suite.has_forward_secrecy is True


# ---------------------------------------------------------------------------
# 3. Protocol & ALPN Probing Tests
# ---------------------------------------------------------------------------

def test_protocol_prober_mapping():
    """Verify internal mapping of TLS version enums."""
    mapping = protocol_prober.VERSION_MAPPING
    assert TLSVersionEnum.TLS_1_2 in mapping
    assert TLSVersionEnum.TLS_1_3 in mapping


def test_alpn_collector_default_vectors():
    """Verify default ALPN preference list."""
    assert "h2" in alpn_collector.DEFAULT_OFFERED
    assert "http/1.1" in alpn_collector.DEFAULT_OFFERED


def test_alpn_result_schema():
    """Verify ALPNResult structure."""
    res = ALPNResult(client_offered=["h2", "http/1.1"], negotiated="h2", server_supported=["h2"])
    assert res.negotiated == "h2"
    assert "h2" in res.server_supported


# ---------------------------------------------------------------------------
# 4. TLS Extensions & OCSP Stapling Tests
# ---------------------------------------------------------------------------

def test_tls_extension_parser_synthesis():
    """Verify synthesis of standard TLS extensions."""
    exts = tls_extension_parser.synthesize_extensions(
        sni_used="example.com",
        alpn_selected="h2",
        ocsp_stapled=True,
        session_ticket_seen=True,
        protocol_version="TLSv1.3",
        cert_scts_count=2,
    )
    ext_names = [e.name for e in exts]
    assert "server_name" in ext_names
    assert "application_layer_protocol_negotiation" in ext_names
    assert "status_request" in ext_names
    assert "session_ticket" in ext_names
    assert "supported_versions" in ext_names
    assert "key_share" in ext_names
    assert "signed_certificate_timestamp" in ext_names


def test_ocsp_stapling_parsing_not_stapled():
    """Verify handling when no stapled OCSP response is present."""
    status = ocsp_prober.parse_stapled_response(None)
    assert status.status == "NOT_STAPLED"
    assert status.is_stapled is False


def test_session_resumption_schema():
    """Verify SessionResumptionBehavior model."""
    res = SessionResumptionBehavior(is_supported=True, method="session_ticket", resumption_successful=True, details="OK")
    assert res.is_supported is True
    assert res.method == "session_ticket"


# ---------------------------------------------------------------------------
# 5. STARTTLS State Machine Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_starttls_unsupported_protocol():
    """Verify rejection of unsupported STARTTLS protocol name."""
    res, cert, ver, ciph = await starttls_coordinator.probe_starttls("127.0.0.1", 25, protocol="telnet")
    assert res.protocol == "telnet"
    assert res.starttls_accepted is False
    assert "Unsupported STARTTLS protocol" in (res.error_message or "")


# ---------------------------------------------------------------------------
# 6. Classification Rules Tests (TLS-RULE-001 through 012)
# ---------------------------------------------------------------------------

def _make_dummy_cert(
    cn="example.com",
    sans=None,
    is_expired=False,
    is_not_yet_valid=False,
    is_self_signed=False,
    key_bits=2048,
    key_algo="RSA",
    sig_algo="sha256WithRSAEncryption",
) -> CertificateRecord:
    now = datetime.now(timezone.utc)
    san_entries = [
        SANEntry(san_type=SANType.DNS, value=s, normalized_value=s, relationship=SANRelationship.EXACT_MATCH)
        for s in (sans or [cn])
    ]
    return CertificateRecord(
        fingerprint_sha256="a" * 64,
        serial_number="123456",
        subject_dn=f"CN={cn}",
        subject_cn=cn,
        issuer_dn="CN=Test CA",
        issuer_cn="Test CA",
        san_entries=san_entries,
        not_before=now - timedelta(days=30) if not is_not_yet_valid else now + timedelta(days=10),
        not_after=now + timedelta(days=30) if not is_expired else now - timedelta(days=5),
        is_currently_valid=not (is_expired or is_not_yet_valid),
        is_expired=is_expired,
        is_not_yet_valid=is_not_yet_valid,
        public_key_algorithm=key_algo,
        public_key_bits=key_bits,
        signature_algorithm=sig_algo,
        is_self_signed=is_self_signed,
    )


def test_classifier_rule_001_modern_tls():
    """Test TLS-RULE-001 triggers for TLS 1.3."""
    cipher = cipher_registry.get_by_name("TLS_AES_128_GCM_SHA256")
    cert = _make_dummy_cert()
    classes = tls_classifier.classify("TLSv1.3", cipher, cert, [cert, cert], None, None)
    rule_ids = [c.rule_id for c in classes]
    assert "TLS-RULE-001" in rule_ids


def test_classifier_rule_002_legacy_protocol():
    """Test TLS-RULE-002 triggers for TLS 1.0."""
    cipher = cipher_registry.get_by_name("AES128-SHA")
    cert = _make_dummy_cert()
    classes = tls_classifier.classify("TLSv1.0", cipher, cert, [cert, cert], None, None)
    rule_ids = [c.rule_id for c in classes]
    assert "TLS-RULE-002" in rule_ids


def test_classifier_rule_003_weak_cipher():
    """Test TLS-RULE-003 triggers for 3DES cipher."""
    cipher = cipher_registry.get_by_name("DES-CBC3-SHA")
    cert = _make_dummy_cert()
    classes = tls_classifier.classify("TLSv1.2", cipher, cert, [cert, cert], None, None)
    rule_ids = [c.rule_id for c in classes]
    assert "TLS-RULE-003" in rule_ids


def test_classifier_rule_004_weak_key():
    """Test TLS-RULE-004 triggers for 1024-bit RSA key."""
    cipher = cipher_registry.get_by_name("TLS_AES_128_GCM_SHA256")
    cert = _make_dummy_cert(key_bits=1024)
    classes = tls_classifier.classify("TLSv1.3", cipher, cert, [cert, cert], None, None)
    rule_ids = [c.rule_id for c in classes]
    assert "TLS-RULE-004" in rule_ids


def test_classifier_rule_005_weak_signature():
    """Test TLS-RULE-005 triggers for SHA-1 certificate signature."""
    cipher = cipher_registry.get_by_name("TLS_AES_128_GCM_SHA256")
    cert = _make_dummy_cert(sig_algo="sha1WithRSAEncryption")
    classes = tls_classifier.classify("TLSv1.3", cipher, cert, [cert, cert], None, None)
    rule_ids = [c.rule_id for c in classes]
    assert "TLS-RULE-005" in rule_ids


def test_classifier_rule_006_incomplete_chain():
    """Test TLS-RULE-006 triggers when only leaf cert is provided."""
    cipher = cipher_registry.get_by_name("TLS_AES_128_GCM_SHA256")
    cert = _make_dummy_cert(is_self_signed=False)
    classes = tls_classifier.classify("TLSv1.3", cipher, cert, [cert], None, None)
    rule_ids = [c.rule_id for c in classes]
    assert "TLS-RULE-006" in rule_ids


def test_classifier_rule_007_cert_expired():
    """Test TLS-RULE-007 triggers for expired certificate."""
    cipher = cipher_registry.get_by_name("TLS_AES_128_GCM_SHA256")
    cert = _make_dummy_cert(is_expired=True)
    classes = tls_classifier.classify("TLSv1.3", cipher, cert, [cert, cert], None, None)
    rule_ids = [c.rule_id for c in classes]
    assert "TLS-RULE-007" in rule_ids


def test_classifier_rule_008_identity_mismatch():
    """Test TLS-RULE-008 triggers when SNI does not match CN or SAN."""
    cipher = cipher_registry.get_by_name("TLS_AES_128_GCM_SHA256")
    cert = _make_dummy_cert(cn="alpha.com", sans=["alpha.com", "beta.com"])
    classes = tls_classifier.classify("TLSv1.3", cipher, cert, [cert, cert], None, None, requested_sni="gamma.com")
    rule_ids = [c.rule_id for c in classes]
    assert "TLS-RULE-008" in rule_ids


def test_classifier_rule_009_self_signed():
    """Test TLS-RULE-009 triggers for self-signed certificate."""
    cipher = cipher_registry.get_by_name("TLS_AES_128_GCM_SHA256")
    cert = _make_dummy_cert(is_self_signed=True)
    classes = tls_classifier.classify("TLSv1.3", cipher, cert, [cert], None, None)
    rule_ids = [c.rule_id for c in classes]
    assert "TLS-RULE-009" in rule_ids


def test_classifier_rule_010_modern_alpn():
    """Test TLS-RULE-010 triggers when h2 ALPN is negotiated."""
    cipher = cipher_registry.get_by_name("TLS_AES_128_GCM_SHA256")
    cert = _make_dummy_cert()
    alpn = ALPNResult(client_offered=["h2", "http/1.1"], negotiated="h2")
    classes = tls_classifier.classify("TLSv1.3", cipher, cert, [cert, cert], alpn, None)
    rule_ids = [c.rule_id for c in classes]
    assert "TLS-RULE-010" in rule_ids


def test_classifier_rule_011_ocsp_stapled():
    """Test TLS-RULE-011 triggers for valid stapled OCSP."""
    cipher = cipher_registry.get_by_name("TLS_AES_128_GCM_SHA256")
    cert = _make_dummy_cert()
    ocsp = OCSPStaplingStatus(status="GOOD", is_stapled=True, raw_response_bytes=256)
    classes = tls_classifier.classify("TLSv1.3", cipher, cert, [cert, cert], None, ocsp)
    rule_ids = [c.rule_id for c in classes]
    assert "TLS-RULE-011" in rule_ids


def test_classifier_rule_012_forward_secrecy():
    """Test TLS-RULE-012 triggers when cipher supports forward secrecy."""
    cipher = cipher_registry.get_by_name("ECDHE-RSA-AES128-GCM-SHA256")
    cert = _make_dummy_cert()
    classes = tls_classifier.classify("TLSv1.2", cipher, cert, [cert, cert], None, None)
    rule_ids = [c.rule_id for c in classes]
    assert "TLS-RULE-012" in rule_ids


# ---------------------------------------------------------------------------
# 7. Cryptographic Profile Builder Tests
# ---------------------------------------------------------------------------

def test_cryptographic_profile_builder():
    """Verify complete profile synthesis and modernity flags."""
    cipher = cipher_registry.get_by_name("TLS_AES_256_GCM_SHA384")
    cert = _make_dummy_cert()
    alpn = ALPNResult(client_offered=["h2"], negotiated="h2")
    profile = cryptographic_profile_builder.build_profile(
        protocol="TLSv1.3",
        cipher=cipher,
        leaf_cert=cert,
        chain=[cert, cert],
        alpn=alpn,
        ocsp=None,
        session=None,
    )
    assert profile.tls_version == "TLSv1.3"
    assert profile.is_modern is True
    assert profile.has_forward_secrecy is True
    assert profile.cert_valid is True
    assert profile.chain_complete is True


# ---------------------------------------------------------------------------
# 8. Adapter & Planner Tests
# ---------------------------------------------------------------------------

def test_nmap_tls_adapter_command_and_xml_parser():
    """Verify Nmap command construction and XML parsing."""
    cmd = nmap_tls_adapter.build_command("192.0.2.1", 443)
    assert "nmap" in cmd[0]
    assert "-p" in cmd
    assert "443" in cmd
    assert "-sT" in cmd

    xml_sample = """
    <nmaprun>
      <host>
        <ports>
          <port protocol="tcp" portid="443">
            <script id="ssl-enum-ciphers" output="sample">
              <table key="TLSv1.2">
                <table key="ciphers">
                  <table>
                    <elem key="name">TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256</elem>
                  </table>
                </table>
              </table>
            </script>
          </port>
        </ports>
      </host>
    </nmaprun>
    """
    res = nmap_tls_adapter.parse_nmap_tls_xml(xml_sample)
    assert "TLSv1.2" in res
    assert len(res["TLSv1.2"]) == 1
    assert res["TLSv1.2"][0].openssl_name == "ECDHE-RSA-AES128-GCM-SHA256"


def test_tls_planner_scope_gate():
    """Verify planner blocks private/loopback IP targets without allow_private."""
    with pytest.raises(ValueError, match="private/loopback"):
        tls_planner.create_plan("127.0.0.1", ports=[443], allow_private=False)

    # Allowed when allow_private=True
    plan = tls_planner.create_plan("127.0.0.1", ports=[443], allow_private=True)
    assert plan.target == "127.0.0.1"
    assert len(plan.endpoints) == 1


# ---------------------------------------------------------------------------
# 9. Correlation & History Tests
# ---------------------------------------------------------------------------

def test_tls_correlation_consensus():
    """Verify multi-source consensus merging."""
    obs = TLSObservation(
        observation_id="test1",
        target_host="example.com",
        target_ip="93.184.216.34",
        port=443,
        negotiated_protocol="TLSv1.3",
        negotiated_cipher="TLS_AES_128_GCM_SHA256",
        source_tool="native_tls_collector",
    )
    consensus = tls_correlation_engine.correlate_endpoint(
        native_obs=obs,
        openssl_result=("TLSv1.3", "TLS_AES_128_GCM_SHA256", []),
    )
    assert consensus.negotiated_protocol == "TLSv1.3"
    assert consensus.source_tool == "native_tls_collector"


def test_tls_history_drift_detection():
    """Verify temporal drift detection across historical scans."""
    cert1 = _make_dummy_cert(cn="example.com")
    cert2 = _make_dummy_cert(cn="example.com")
    cert2.fingerprint_sha256 = "b" * 64

    obs1 = TLSObservation(
        observation_id="id1",
        target_host="example.com",
        target_ip="192.0.2.1",
        port=443,
        negotiated_protocol="TLSv1.2",
        negotiated_cipher="ECDHE-RSA-AES128-GCM-SHA256",
        leaf_certificate=cert1,
    )

    # 1. Certificate renewal
    obs2 = obs1.model_copy(update={"leaf_certificate": cert2})
    cmp_cert = tls_history_tracker.compare_observations(obs1, obs2)
    assert cmp_cert.transition_type == "CERT_RENEWED"

    # 2. Protocol upgrade
    obs3 = obs1.model_copy(update={"negotiated_protocol": "TLSv1.3"})
    cmp_proto = tls_history_tracker.compare_observations(obs1, obs3)
    assert cmp_proto.transition_type == "TLS_VERSION_CHANGED"


# ---------------------------------------------------------------------------
# 10. Knowledge Graph Builder Tests
# ---------------------------------------------------------------------------

def test_tls_knowledge_graph_elements():
    """Verify Stage 7 Knowledge Graph nodes and edges generation."""
    cipher = cipher_registry.get_by_name("TLS_AES_128_GCM_SHA256")
    cert = _make_dummy_cert()
    obs = TLSObservation(
        observation_id="graph_test_id",
        target_host="example.com",
        target_ip="192.0.2.1",
        port=443,
        negotiated_protocol="TLSv1.3",
        negotiated_cipher="TLS_AES_128_GCM_SHA256",
        cipher_suite_details=cipher,
        leaf_certificate=cert,
    )
    graph = tls_relationship_builder.build_graph_elements(obs)
    assert len(graph["nodes"]) >= 2
    assert len(graph["edges"]) >= 2

    edge_types = [e["type"] for e in graph["edges"]]
    assert "TLS_NEGOTIATED_CIPHER" in edge_types
    assert "TLS_PRESENTS_CERTIFICATE" in edge_types
    assert "SERVICE_USES_TLS" in edge_types


# ---------------------------------------------------------------------------
# 11. CLI Integration Tests
# ---------------------------------------------------------------------------

def test_cli_tls_catalogue():
    """Test 'reconx tls catalogue' lists registered cipher suites."""
    result = runner.invoke(cli_app, ["tls", "catalogue"])
    assert result.exit_code == 0
    assert "TLS_AES_128_GCM_SHA256" in result.stdout or "ECDHE-RSA" in result.stdout


def test_cli_tls_tools():
    """Test 'reconx tls tools' lists available discovery adapters."""
    result = runner.invoke(cli_app, ["tls", "tools"])
    assert result.exit_code == 0
    assert "native_tls" in result.stdout
    assert "openssl_s_client" in result.stdout
    assert "openssl_s_client" in result.stdout


def test_cli_tls_scan_blocks_private():
    """Test CLI blocks private targets without explicit flag."""
    result = runner.invoke(cli_app, ["tls", "scan", "127.0.0.1"])
    assert result.exit_code != 0
    assert "private" in result.stdout.lower() or "loopback" in result.stdout.lower()


# ---------------------------------------------------------------------------
# 12. REST API Integration Tests
# ---------------------------------------------------------------------------

def test_api_tls_ciphers_endpoint():
    """Test GET /api/v1/tls/ciphers endpoint."""
    resp = client.get("/api/v1/tls/ciphers")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 10


def test_api_tls_plan_endpoint():
    """Test POST /api/v1/tls/plan generates a budgeted execution plan."""
    payload = {"target": "example.com", "ports": [443, 8443]}
    resp = client.post("/api/v1/tls/plan", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["target"] == "example.com"
    assert len(data["endpoints"]) == 2
    assert data["estimated_probe_count"] > 0


def test_api_tls_scan_blocks_private():
    """Test POST /api/v1/tls/scan rejects private targets by default."""
    payload = {"target": "127.0.0.1", "ports": [443], "allow_private": False}
    resp = client.post("/api/v1/tls/scan", json=payload)
    assert resp.status_code == 400
    assert "private/loopback" in resp.json()["detail"].lower()


def test_api_tls_tools_endpoint():
    """Test GET /api/v1/tls/tools lists tools and installation statuses."""
    resp = client.get("/api/v1/tls/tools")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 3
    tool_ids = [t["tool_id"] for t in data]
    assert "native_tls_collector" in tool_ids
    assert "openssl_s_client" in tool_ids
    assert "nmap_ssl_scripts" in tool_ids
