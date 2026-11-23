"""
ReconX Stage 17 — Unit Tests for Certificate Intelligence & TLS Discovery Subsystem.
Tests cover X.509 normalization, Certificate Transparency (CT) harvesting, SAN relationship
classification, CA identification, validity/expiry monitoring, TLS telemetry, chain analysis,
certificate reuse, temporal drift detection, CLI commands, and REST API endpoints.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from fastapi.testclient import TestClient
import pytest
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.cert import app as cert_cli_app
from reconx.core.certificates.ca import CertificateAuthorityRegistry, ca_registry
from reconx.core.certificates.chain import CertificateChainAnalyzer, chain_analyzer
from reconx.core.certificates.ct import CertificateTransparencyEngine, ct_engine
from reconx.core.certificates.history import CertificateHistoryManager, cert_history_manager
from reconx.core.certificates.models import (
    CertificateChangeRecord,
    CertificateDossier,
    CertificateObservation,
    CertificateQueryConfig,
    CertificateRecord,
    CertificateReuseObservation,
    CTLogEntry,
    FindingSeverity,
    SANEntry,
    SANRelationship,
    SANType,
    TLSHandshakeTelemetry,
)
from reconx.core.certificates.observations import (
    CertificateObservationEngine,
    observation_engine,
)
from reconx.core.certificates.parser import CertificateParser, certificate_parser
from reconx.core.certificates.relationships import (
    CertificateRelationshipBuilder,
    cert_relationship_builder,
)
from reconx.core.certificates.reuse import CertificateReuseAnalyzer, reuse_analyzer
from reconx.core.certificates.san import SANIntelligenceAnalyzer, san_analyzer
from reconx.core.certificates.service import CertificateIntelligenceService, certificate_service
from reconx.core.certificates.tls import TLSHandshakeCollector, tls_handshake_collector
from reconx.core.certificates.validity import CertificateValidityMonitor, validity_monitor

runner = CliRunner()
client = TestClient(fastapi_app)


# ---------------------------------------------------------------------------
# Test Fixtures: Synthetic X.509 Certificate Generation
# ---------------------------------------------------------------------------

def generate_synthetic_cert(
    common_name: str = "example.com",
    issuer_name: str = "Let's Encrypt Authority R3",
    san_dns_names: list[str] | None = None,
    key_size: int = 2048,
    days_valid: int = 90,
    is_self_signed: bool = False,
    signature_hash=hashes.SHA256(),
) -> tuple[x509.Certificate, str]:
    """Helper generating deterministic synthetic X.509 certificates and PEM strings."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=key_size)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])
    issuer = subject if is_self_signed else x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, issuer_name)])

    now = datetime.now(timezone.utc)
    if days_valid < 0:
        nb_date = now + timedelta(days=days_valid - 30)
        na_date = now + timedelta(days=days_valid)
    else:
        nb_date = now - timedelta(days=1)
        na_date = now + timedelta(days=days_valid)

    builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(nb_date)
        .not_valid_after(na_date)
    )

    if san_dns_names:
        general_names = [x509.DNSName(name) for name in san_dns_names]
        builder = builder.add_extension(
            x509.SubjectAlternativeName(general_names),
            critical=False,
        )

    cert = builder.sign(key, signature_hash)
    from cryptography.hazmat.primitives import serialization
    pem_bytes = cert.public_bytes(serialization.Encoding.PEM)
    return cert, pem_bytes.decode("utf-8")


# ---------------------------------------------------------------------------
# 1. Certificate Authority Registry Tests
# ---------------------------------------------------------------------------

def test_ca_registry_identification():
    """Verify Certificate Authority matching for major recognized public issuers."""
    reg = CertificateAuthorityRegistry()

    sig1 = reg.identify_ca("CN=R3,O=Let's Encrypt,C=US")
    assert sig1 is not None
    assert sig1.ca_id == "lets-encrypt"
    assert sig1.is_trusted_public_ca is True

    sig2 = reg.identify_ca("CN=DigiCert Global G2 TLS RSA SHA256 2020 CA1,O=DigiCert Inc")
    assert sig2 is not None
    assert sig2.ca_id == "digicert"

    sig3 = reg.identify_ca("CN=GTS CA 1C3,O=Google Trust Services LLC,C=US")
    assert sig3 is not None
    assert sig3.ca_id == "google-trust-services"

    sig4 = reg.identify_ca("CN=Amazon RSA 2048 M01,O=Amazon,C=US")
    assert sig4 is not None
    assert sig4.ca_id == "amazon-trust-services"

    sig_unknown = reg.identify_ca("CN=Internal Enterprise Sub CA,O=Acme Corp")
    assert sig_unknown is None


# ---------------------------------------------------------------------------
# 2. X.509 Certificate Parser Tests
# ---------------------------------------------------------------------------

def test_certificate_parser_pem_and_fingerprints():
    """Verify parsing of PEM certificate, fingerprint generation, and key sizing."""
    cert_obj, pem_str = generate_synthetic_cert(
        common_name="app.example.com",
        issuer_name="R3",
        san_dns_names=["app.example.com", "api.example.com", "*.cdn.example.com"],
        key_size=2048,
        days_valid=60,
    )

    record = certificate_parser.parse_pem(pem_str, source="TEST")
    assert record.subject_cn == "app.example.com"
    assert record.issuer_cn == "R3"
    assert record.issuer_id == "lets-encrypt"
    assert len(record.fingerprint_sha256) == 64
    assert len(record.fingerprint_sha1) == 40
    assert len(record.fingerprint_md5) == 32
    assert record.public_key_algorithm == "RSA"
    assert record.public_key_bits == 2048
    assert record.is_self_signed is False
    assert record.is_expired is False
    assert record.is_currently_valid is True
    assert record.days_until_expiry >= 58
    assert len(record.san_entries) == 3


def test_certificate_parser_der():
    """Verify parsing of DER-encoded binary certificate."""
    cert_obj, _ = generate_synthetic_cert(common_name="der.test.local")
    from cryptography.hazmat.primitives import serialization
    der_bytes = cert_obj.public_bytes(serialization.Encoding.DER)

    record = certificate_parser.parse_der(der_bytes, source="DER_TEST")
    assert record.subject_cn == "der.test.local"
    assert len(record.fingerprint_sha256) == 64


# ---------------------------------------------------------------------------
# 3. SAN Intelligence & Scope Boundaries Tests
# ---------------------------------------------------------------------------

def test_san_intelligence_classification():
    """Verify SAN relationship classification and scope boundary preservation."""
    analyzer = SANIntelligenceAnalyzer()
    target = "example.com"

    san_exact = analyzer.classify_san("example.com", target)
    assert san_exact.relationship == SANRelationship.EXACT_MATCH
    assert san_exact.is_in_authorized_scope is False  # Must remain False!

    san_sub = analyzer.classify_san("api.example.com", target)
    assert san_sub.relationship == SANRelationship.SUBDOMAIN
    assert san_sub.is_in_authorized_scope is False

    san_wildcard = analyzer.classify_san("*.example.com", target)
    assert san_wildcard.relationship == SANRelationship.WILDCARD_COVERAGE
    assert san_wildcard.is_wildcard is True

    san_external = analyzer.classify_san("cdn.cloudflare.net", target)
    assert san_external.relationship == SANRelationship.UNKNOWN_EXTERNAL
    assert san_external.is_in_authorized_scope is False

    san_ip = analyzer.classify_san("192.0.2.1", target)
    assert san_ip.san_type == SANType.IP
    assert san_ip.relationship == SANRelationship.IP_SAN


# ---------------------------------------------------------------------------
# 4. Certificate Transparency Engine Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_ct_engine_search_and_deduplication():
    """Verify crt.sh response ingestion, deduplication, and parsing."""
    engine = CertificateTransparencyEngine()

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = [
        {
            "id": 1001,
            "entry_timestamp": "2024-01-01T00:00:00",
            "not_before": "2024-01-01T00:00:00",
            "not_after": "2025-01-01T00:00:00",
            "common_name": "example.com",
            "name_value": "example.com\nwww.example.com\n*.example.com",
            "issuer_name": "C=US, O=DigiCert Inc, CN=DigiCert Global Root CA",
            "serial_number": "0123456789ABCDEF",
        },
        {
            "id": 1001,  # Duplicate ID
            "entry_timestamp": "2024-01-01T00:00:00",
            "common_name": "example.com",
            "name_value": "example.com",
        },
    ]

    with patch("httpx.AsyncClient.get", AsyncMock(return_value=mock_resp)):
        entries = await engine.search_domain("example.com", include_wildcards=True)
        assert len(entries) == 1
        entry = entries[0]
        assert entry.cert_id == 1001
        assert "example.com" in entry.name_value
        assert "www.example.com" in entry.name_value
        assert "*.example.com" in entry.name_value


# ---------------------------------------------------------------------------
# 5. Validity & Expiry Monitoring Tests
# ---------------------------------------------------------------------------

def test_validity_monitor_expiry_tiers():
    """Verify audit validity tiers: expired, warning, healthy."""
    monitor = CertificateValidityMonitor()

    # Expired cert
    _, pem_expired = generate_synthetic_cert(common_name="expired.com", days_valid=-10)
    cert_expired = certificate_parser.parse_pem(pem_expired)
    res_expired = monitor.audit_validity(cert_expired)
    assert res_expired["is_expired"] is True
    assert res_expired["expiry_tier"] == "EXPIRED"

    # Expiring soon (10 days left)
    _, pem_soon = generate_synthetic_cert(common_name="soon.com", days_valid=10)
    cert_soon = certificate_parser.parse_pem(pem_soon)
    res_soon = monitor.audit_validity(cert_soon, threshold_days=30)
    assert res_soon["is_expiring_soon"] is True
    assert res_soon["expiry_tier"] == "URGENT_14_DAYS"


def test_validity_monitor_detect_renewal():
    """Verify renewal detection when new cert has later not_after date."""
    monitor = CertificateValidityMonitor()

    _, pem1 = generate_synthetic_cert(common_name="renew.com", days_valid=30)
    _, pem2 = generate_synthetic_cert(common_name="renew.com", days_valid=90)

    cert1 = certificate_parser.parse_pem(pem1)
    cert2 = certificate_parser.parse_pem(pem2)

    assert monitor.detect_renewal(cert1, cert2) is True
    assert monitor.detect_renewal(cert2, cert1) is False


# ---------------------------------------------------------------------------
# 6. Certificate Chain Analysis Tests
# ---------------------------------------------------------------------------

def test_chain_analyzer_complete_and_missing():
    """Verify chain ordering, missing intermediate identification, and self-signed detection."""
    analyzer = CertificateChainAnalyzer()

    # Leaf cert only
    _, pem_leaf = generate_synthetic_cert(common_name="leaf.com", issuer_name="Intermediate CA")
    leaf = certificate_parser.parse_pem(pem_leaf)

    res_missing = analyzer.analyze_chain([leaf])
    assert res_missing["missing_intermediates"] is True
    assert res_missing["chain_length"] == 1

    # Self-signed cert
    _, pem_self = generate_synthetic_cert(common_name="self.com", is_self_signed=True)
    self_cert = certificate_parser.parse_pem(pem_self)
    res_self = analyzer.analyze_chain([self_cert])
    assert res_self["has_self_signed_root"] is True


# ---------------------------------------------------------------------------
# 7. Certificate Reuse Analysis Tests
# ---------------------------------------------------------------------------

def test_certificate_reuse_analyzer():
    """Verify reuse detection grouping identical SHA-256 fingerprints across hostnames and IPs."""
    analyzer = CertificateReuseAnalyzer()

    _, pem = generate_synthetic_cert(common_name="shared.cdn.com")
    shared_cert = certificate_parser.parse_pem(pem)

    t1 = TLSHandshakeTelemetry(
        target_host="site1.com",
        target_ip="192.0.2.1",
        port=443,
        peer_certificate=shared_cert,
    )
    t2 = TLSHandshakeTelemetry(
        target_host="site2.com",
        target_ip="192.0.2.2",
        port=443,
        peer_certificate=shared_cert,
    )

    reuse_obs = analyzer.analyze_telemetry_batch([t1, t2])
    assert len(reuse_obs) == 1
    obs = reuse_obs[0]
    assert obs.fingerprint_sha256 == shared_cert.fingerprint_sha256
    assert obs.is_shared_across_ips is True
    assert obs.is_shared_across_domains is True
    assert "site1.com" in obs.hostnames
    assert "site2.com" in obs.hostnames


# ---------------------------------------------------------------------------
# 8. Historical Drift & Change Detection Tests
# ---------------------------------------------------------------------------

def test_certificate_history_drift():
    """Verify detection of certificate renewal and issuer migration."""
    history = CertificateHistoryManager()

    _, pem1 = generate_synthetic_cert(common_name="drift.com", issuer_name="DigiCert Global CA", days_valid=30)
    _, pem2 = generate_synthetic_cert(common_name="drift.com", issuer_name="Let's Encrypt R3", days_valid=90)

    cert1 = certificate_parser.parse_pem(pem1)
    cert2 = certificate_parser.parse_pem(pem2)

    changes = history.compare_certificates("drift.com", cert1, cert2)
    change_types = {c.change_type for c in changes}

    assert "CERTIFICATE_RENEWED" in change_types
    assert "ISSUER_CHANGED" in change_types


# ---------------------------------------------------------------------------
# 9. Observations & Findings Engine Tests
# ---------------------------------------------------------------------------

def test_observation_engine_findings():
    """Verify generation of findings for expired cert, verification failure, and weak keys."""
    engine = CertificateObservationEngine()

    # 1. Expired cert
    _, pem_exp = generate_synthetic_cert(common_name="bad.com", days_valid=-5)
    cert_exp = certificate_parser.parse_pem(pem_exp)
    obs_exp = engine.evaluate("bad.com", cert_exp, None)
    assert any(o.severity == FindingSeverity.CONFIRMED_DEFECT and "EXPIRED" in o.observation_id for o in obs_exp)

    # 2. Handshake verification failure
    telemetry_fail = TLSHandshakeTelemetry(
        target_host="untrusted.com",
        target_ip="192.0.2.1",
        verification_success=False,
        verification_error="Certificate verification failed: self-signed",
    )
    obs_fail = engine.evaluate("untrusted.com", None, telemetry_fail)
    assert any(o.severity == FindingSeverity.CONFIRMED_DEFECT and "VERIFY-FAILED" in o.observation_id for o in obs_fail)

    # 3. Weak RSA key (1024-bit)
    _, pem_weak = generate_synthetic_cert(common_name="weak.com", key_size=1024)
    cert_weak = certificate_parser.parse_pem(pem_weak)
    obs_weak = engine.evaluate("weak.com", cert_weak, None)
    assert any(o.severity == FindingSeverity.POTENTIAL_WEAKNESS and "WEAK-KEY" in o.observation_id for o in obs_weak)


# ---------------------------------------------------------------------------
# 10. Relationship Builder Tests
# ---------------------------------------------------------------------------

def test_relationship_builder():
    """Verify graph edges linking domain, certificate, issuer, and SAN entries."""
    builder = CertificateRelationshipBuilder()

    _, pem = generate_synthetic_cert(
        common_name="rel.com",
        issuer_name="R3",
        san_dns_names=["rel.com", "api.rel.com"],
    )
    cert = certificate_parser.parse_pem(pem)
    sans = [
        SANEntry(san_type=SANType.DNS, value="api.rel.com", normalized_value="api.rel.com"),
    ]
    ct = [CTLogEntry(cert_id=555, source_name="crt.sh")]

    rels = builder.build_relationships("rel.com", cert, None, ct, sans, [])
    rel_types = {r["relation"] for r in rels}

    assert "SERVED_BY_CERTIFICATE" in rel_types
    assert "ISSUED_BY_CA" in rel_types
    assert "COVERS_SAN" in rel_types
    assert "OBSERVED_IN_CT_LOG" in rel_types


# ---------------------------------------------------------------------------
# 11. CLI Command Tests
# ---------------------------------------------------------------------------

def test_cli_issuers_cmd():
    """Verify `reconx cert issuers` lists registered Certificate Authority signatures."""
    result = runner.invoke(cert_cli_app, ["issuers"])
    assert result.exit_code == 0
    assert "Let's Encrypt" in result.output or "Recognized Certificate Authority" in result.output


def test_cli_inspect_cmd(tmp_path):
    """Verify `reconx cert inspect` parses synthetic PEM certificate from file."""
    _, pem = generate_synthetic_cert(common_name="cli-test.com")
    cert_file = tmp_path / "cert.pem"
    cert_file.write_text(pem, encoding="utf-8")

    result = runner.invoke(cert_cli_app, ["inspect", str(cert_file)])
    assert result.exit_code == 0
    assert "cli-test.com" in result.output
    assert "SHA-256 Fingerprint" in result.output


# ---------------------------------------------------------------------------
# 12. REST API Endpoint Tests
# ---------------------------------------------------------------------------

def test_api_issuers_endpoint():
    """Verify GET /api/v1/certificates/issuers returns CA list."""
    response = client.get("/api/v1/certificates/issuers")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert any(c["ca_id"] == "lets-encrypt" for c in data)


def test_api_overview_endpoint():
    """Verify GET /api/v1/certificates/overview/{target} returns CertificateDossier."""
    with patch.object(certificate_service, "assess_target") as mock_assess:
        mock_assess.return_value = CertificateDossier(
            target="example.com",
            duration_ms=10.0,
            active_certificate=None,
            ct_log_entries=[],
            discovered_sans=[],
        )
        response = client.get("/api/v1/certificates/overview/example.com")
        assert response.status_code == 200
        data = response.json()
        assert data["target"] == "example.com"


def test_api_ct_endpoint():
    """Verify GET /api/v1/certificates/ct/{domain} endpoint."""
    with patch.object(certificate_service.ct, "search_domain") as mock_search:
        mock_search.return_value = [
            CTLogEntry(cert_id=123, source_name="crt.sh", common_name="example.com")
        ]
        response = client.get("/api/v1/certificates/ct/example.com")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["cert_id"] == 123


def test_api_tls_endpoint():
    """Verify GET /api/v1/certificates/tls/{host} endpoint."""
    with patch.object(certificate_service.tls_collector, "probe_endpoint") as mock_probe:
        mock_probe.return_value = TLSHandshakeTelemetry(
            target_host="example.com",
            target_ip="192.0.2.1",
            negotiated_tls_version="TLSv1.3",
            verification_success=True,
        )
        response = client.get("/api/v1/certificates/tls/example.com")
        assert response.status_code == 200
        data = response.json()
        assert data["negotiated_tls_version"] == "TLSv1.3"


def test_api_san_endpoint():
    """Verify GET /api/v1/certificates/san/{domain} endpoint."""
    with patch.object(certificate_service, "assess_target") as mock_assess:
        mock_assess.return_value = CertificateDossier(
            target="example.com",
            duration_ms=12.0,
            discovered_sans=[
                SANEntry(san_type=SANType.DNS, value="api.example.com", normalized_value="api.example.com")
            ],
        )
        response = client.get("/api/v1/certificates/san/example.com")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["normalized_value"] == "api.example.com"


def test_certificate_parser_ecdsa():
    """Verify parsing of Elliptic Curve (ECDSA) X.509 certificate."""
    from cryptography.hazmat.primitives.asymmetric import ec
    key = ec.generate_private_key(ec.SECP256R1())
    subject = issuer = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "ecc.example.com")])
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=30))
        .sign(key, hashes.SHA256())
    )
    record = certificate_parser.parse_x509(cert)
    assert "EC" in record.public_key_algorithm
    assert record.public_key_bits == 256
    assert record.subject_cn == "ecc.example.com"


def test_chain_analyzer_valid_chain():
    """Verify chain analyzer validates ordered multi-level certificate chain."""
    analyzer = CertificateChainAnalyzer()
    # Generate root CA
    root_key = rsa.generate_private_key(65537, 2048)
    root_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Test Root CA")])
    now = datetime.now(timezone.utc)
    root_cert = (
        x509.CertificateBuilder()
        .subject_name(root_name)
        .issuer_name(root_name)
        .public_key(root_key.public_key())
        .serial_number(1)
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=365))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(root_key, hashes.SHA256())
    )

    # Generate leaf signed by root
    leaf_key = rsa.generate_private_key(65537, 2048)
    leaf_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "leaf.example.com")])
    leaf_cert = (
        x509.CertificateBuilder()
        .subject_name(leaf_name)
        .issuer_name(root_name)
        .public_key(leaf_key.public_key())
        .serial_number(2)
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=90))
        .sign(root_key, hashes.SHA256())
    )

    rec_leaf = certificate_parser.parse_x509(leaf_cert)
    rec_root = certificate_parser.parse_x509(root_cert)

    res = analyzer.analyze_chain([rec_leaf, rec_root])
    assert res["chain_length"] == 2
    assert res["chain_order_valid"] is True
    assert res["has_self_signed_root"] is True
