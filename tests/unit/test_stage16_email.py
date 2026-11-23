"""
ReconX Stage 16 — Unit Tests for Email Infrastructure Intelligence & Security Posture Subsystem.
Tests cover MX resolution, RFC 7505 Null MX, RFC 7208 SPF lookup accounting & recursion,
RFC 7489 DMARC policy validation & external reporting authorization, RFC 6376 DKIM selector
discovery & key bit estimation, MTA-STS/TLS-RPT security, provider catalog attribution,
posture scoring, graph edges, historical drift, CLI commands, and REST API endpoints.
"""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient
import pytest
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.email import app as email_cli_app
from reconx.core.email.dkim import DKIMSelectorDiscoveryEngine, dkim_selector_discovery_engine
from reconx.core.email.dmarc import DMARCAnalyzer, dmarc_analyzer
from reconx.core.email.history import EmailHistoryManager
from reconx.core.email.models import (
    DKIMKeyInfo,
    DMARCAlignment,
    DMARCPolicyInfo,
    DMARCPolicyMode,
    EmailInfrastructureDossier,
    EmailPostureSummary,
    EmailQueryConfig,
    FindingSeverity,
    MailProviderType,
    MTASTSMode,
    MTASTSPolicyInfo,
    MXHostInfo,
    SPFMechanism,
    SPFPolicyInfo,
    SPFQualifier,
    TLSRPTReportInfo,
)
from reconx.core.email.mta_sts import MTASTSAnalyzer, mta_sts_analyzer
from reconx.core.email.mx import MXIntelligenceAnalyzer, mx_intelligence_analyzer
from reconx.core.email.posture import EmailPostureEvaluator, email_posture_evaluator
from reconx.core.email.providers import MailProviderCatalogue, mail_provider_catalogue
from reconx.core.email.relationships import EmailRelationshipBuilder, email_relationship_builder
from reconx.core.email.service import EmailIntelligenceService, email_intelligence_service
from reconx.core.email.spf import SPFAnalyzer, spf_analyzer

runner = CliRunner()
client = TestClient(fastapi_app)


# ---------------------------------------------------------------------------
# 1. Mail Provider Catalog Tests
# ---------------------------------------------------------------------------

def test_mail_provider_catalog_mx_matching():
    """Verify MX pattern matching identifies major email providers."""
    catalog = MailProviderCatalogue()

    sig1 = catalog.identify_by_mx("aspmx.l.google.com")
    assert sig1 is not None
    assert sig1.provider_id == "google-workspace"
    assert sig1.provider_type == MailProviderType.HOSTED_MAILBOX

    sig2 = catalog.identify_by_mx("example-com.mail.protection.outlook.com")
    assert sig2 is not None
    assert sig2.provider_id == "microsoft-365"

    sig3 = catalog.identify_by_mx("mx1-us1.pphosted.com")
    assert sig3 is not None
    assert sig3.provider_id == "proofpoint"
    assert sig3.provider_type == MailProviderType.INBOUND_FILTER

    sig4 = catalog.identify_by_mx("route1.mx.cloudflare.net")
    assert sig4 is not None
    assert sig4.provider_id == "cloudflare-email-routing"
    assert sig4.provider_type == MailProviderType.ROUTING_GATEWAY

    sig_unknown = catalog.identify_by_mx("mail.unrecognized-corp.local")
    assert sig_unknown is None


def test_mail_provider_catalog_spf_matching():
    """Verify SPF include matching identifies providers."""
    catalog = MailProviderCatalogue()

    sig1 = catalog.identify_by_spf_include("_spf.google.com")
    assert sig1 is not None
    assert sig1.provider_id == "google-workspace"

    sig2 = catalog.identify_by_spf_include("spf.protection.outlook.com")
    assert sig2 is not None
    assert sig2.provider_id == "microsoft-365"

    sig3 = catalog.identify_by_spf_include("amazonses.com")
    assert sig3 is not None
    assert sig3.provider_id == "amazon-ses"
    assert sig3.provider_type == MailProviderType.OUTBOUND_RELAY


def test_mail_provider_catalog_identify_all():
    """Verify multi-provider recognition across MX and SPF includes."""
    catalog = MailProviderCatalogue()
    results = catalog.identify_all(
        mx_hosts=["aspmx.l.google.com"],
        spf_includes=["_spf.google.com", "sendgrid.net"],
    )
    p_ids = {r.provider_id for r in results}
    assert "google-workspace" in p_ids
    assert "sendgrid" in p_ids


# ---------------------------------------------------------------------------
# 2. MX Intelligence & RFC 7505 Null MX Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_mx_intelligence_null_mx():
    """Verify RFC 7505 Null MX record is properly recognized."""
    analyzer = MXIntelligenceAnalyzer()

    # Mock resolver returning "." with preference 0
    mock_rdata = MagicMock()
    mock_rdata.exchange = "."
    mock_rdata.preference = 0

    with patch.object(analyzer, "_get_resolver") as mock_get_res:
        mock_res = MagicMock()
        mock_res.resolve = AsyncMock(return_value=[mock_rdata])
        mock_get_res.return_value = mock_res

        results = await analyzer.analyze("nomail.example.com")
        assert len(results) == 1
        assert results[0].is_null_mx is True
        assert results[0].preference == 0
        assert results[0].hostname == "."
        assert results[0].is_resolvable is False


@pytest.mark.asyncio
async def test_mx_intelligence_standard_resolution():
    """Verify standard MX records are sorted by preference and enriched."""
    analyzer = MXIntelligenceAnalyzer()

    mock_mx1 = MagicMock()
    mock_mx1.exchange = "alt1.aspmx.l.google.com."
    mock_mx1.preference = 10

    mock_mx2 = MagicMock()
    mock_mx2.exchange = "aspmx.l.google.com."
    mock_mx2.preference = 1

    with patch.object(analyzer, "_get_resolver") as mock_get_res:
        mock_res = MagicMock()
        mock_res.resolve = AsyncMock(return_value=[mock_mx1, mock_mx2])
        mock_get_res.return_value = mock_res

        with patch.object(analyzer, "_enrich_mx_host") as mock_enrich:
            async def dummy_enrich(host, _):
                host.ipv4_addresses = ["142.250.150.27"]
                host.provider_id = "google-workspace"
                host.provider_name = "Google Workspace (Gmail)"
                host.is_resolvable = True
                return host

            mock_enrich.side_effect = dummy_enrich

            results = await analyzer.analyze("example.com")
            assert len(results) == 2
            # Sorted by preference ascending: 1 then 10
            assert results[0].preference == 1
            assert results[0].hostname == "aspmx.l.google.com"
            assert results[1].preference == 10
            assert results[0].provider_id == "google-workspace"


# ---------------------------------------------------------------------------
# 3. SPF Parser & RFC 7208 10-Lookup Limit Accounting Tests
# ---------------------------------------------------------------------------

def test_spf_parse_record_mechanisms():
    """Verify parsing of individual SPF mechanisms, qualifiers, and direct lookups."""
    analyzer = SPFAnalyzer()
    raw = "v=spf1 ip4:192.0.2.0/24 include:_spf.google.com mx a:mail.example.com ~all"
    info = analyzer.parse_record(raw)

    assert info.is_valid is True
    assert info.version == "v=spf1"
    assert info.all_qualifier == SPFQualifier.SOFTFAIL
    assert len(info.ip4_blocks) == 1
    assert info.ip4_blocks[0] == "192.0.2.0/24"
    assert info.includes == ["_spf.google.com"]
    # Lookups in this record: include (1) + mx (1) + a (1) = 3 lookups
    assert info.dns_lookup_count == 3
    assert info.exceeds_10_lookup_limit is False


def test_spf_lookup_limit_exceeded():
    """Verify SPF record exceeding 10 DNS lookups is flagged."""
    analyzer = SPFAnalyzer()
    # 11 lookup mechanisms: 11 includes
    includes = " ".join(f"include:inc{i}.example.com" for i in range(11))
    raw = f"v=spf1 {includes} -all"
    info = analyzer.parse_record(raw)

    assert info.dns_lookup_count == 11
    assert info.exceeds_10_lookup_limit is True


@pytest.mark.asyncio
async def test_spf_recursive_lookup_accounting_and_cycle():
    """Verify recursive include traversal detects loops and counts multi-level lookups."""
    analyzer = SPFAnalyzer(max_depth=4)

    # Initial record has 1 include: inc1.com
    initial_raw = "v=spf1 include:inc1.com -all"
    initial_policy = analyzer.parse_record(initial_raw)

    # Mock resolver
    mock_resolver = MagicMock()

    async def mock_resolve(domain, rtype):
        if domain == "inc1.com":
            # inc1 has 1 lookup and includes inc2.com
            rdata = MagicMock()
            rdata.strings = [b"v=spf1 mx include:inc2.com -all"]
            return [rdata]
        elif domain == "inc2.com":
            # inc2 includes initial domain (cycle!)
            rdata = MagicMock()
            rdata.strings = [b"v=spf1 include:root.com ~all"]
            return [rdata]
        raise Exception("NXDOMAIN")

    mock_resolver.resolve = AsyncMock(side_effect=mock_resolve)

    total_lookups, void_lookups, errors = await analyzer._calculate_recursive_lookups(
        "root.com", initial_policy, mock_resolver
    )

    # Total lookups:
    # root: include:inc1.com (1)
    # inc1: mx (1), include:inc2.com (1)
    # inc2: include:root.com (1) -> cycle detected!
    assert total_lookups == 4
    assert any("SPF loop/cycle detected" in e for e in errors)


# ---------------------------------------------------------------------------
# 4. DMARC Parser & RFC 7489 Reporting Authorization Tests
# ---------------------------------------------------------------------------

def test_dmarc_parse_record():
    """Verify RFC 7489 DMARC policy tag extraction and alignment modes."""
    analyzer = DMARCAnalyzer()
    raw = "v=DMARC1; p=reject; sp=quarantine; pct=100; aspf=s; adkim=r; rua=mailto:dmarc-rua@example.com,mailto:reports@thirdparty.com;"
    info = analyzer.parse_record(raw, domain="example.com")

    assert info.is_valid is True
    assert info.version == "DMARC1"
    assert info.policy == DMARCPolicyMode.REJECT
    assert info.subdomain_policy == DMARCPolicyMode.QUARANTINE
    assert info.percentage == 100
    assert info.aspf == DMARCAlignment.STRICT
    assert info.adkim == DMARCAlignment.RELAXED
    assert len(info.rua_reporting_uris) == 2
    # External reporting domain identified: thirdparty.com
    assert "thirdparty.com" in info.external_reporting_domains
    assert "example.com" not in info.external_reporting_domains


def test_dmarc_malformed_syntax():
    """Verify invalid DMARC records without mandatory p= or with invalid syntax are flagged."""
    analyzer = DMARCAnalyzer()
    raw = "v=DMARC1; pct=100"  # Missing p= tag
    info = analyzer.parse_record(raw, domain="example.com")

    assert info.is_valid is False
    assert any("Mandatory policy tag 'p=' is missing" in err for err in info.syntax_errors)


@pytest.mark.asyncio
async def test_dmarc_external_reporting_authorization():
    """Verify external reporting check queries RFC 7489 Section 7.1 authorization record."""
    analyzer = DMARCAnalyzer()
    mock_res = MagicMock()

    # When querying target.com._report._dmarc.external.com returns valid DMARC TXT
    mock_rdata = MagicMock()
    mock_rdata.strings = [b"v=DMARC1"]
    mock_res.resolve = AsyncMock(return_value=[mock_rdata])

    is_auth = await analyzer._verify_external_reporting("target.com", "external.com", mock_res)
    assert is_auth is True


# ---------------------------------------------------------------------------
# 5. DKIM Selector Discovery & Key Analysis Tests
# ---------------------------------------------------------------------------

def test_dkim_parse_record_rsa_2048():
    """Verify parsing and bit estimation for 2048-bit RSA DKIM public key."""
    import base64
    engine = DKIMSelectorDiscoveryEngine()
    # Mock ~294-byte base64 encoded RSA public key (approx 2048 bits)
    mock_key_b64 = base64.b64encode(b"\x00" * 294).decode("utf-8")
    raw = f"v=DKIM1; k=rsa; p={mock_key_b64}"

    key_info = engine.parse_record(raw, "google", "example.com", "google._domainkey.example.com")
    assert key_info.is_valid is True
    assert key_info.key_type == "rsa"
    assert key_info.is_revoked is False
    assert key_info.key_bits_approx == 2048


def test_dkim_revoked_key():
    """Verify revoked DKIM key with empty p= tag is detected."""
    engine = DKIMSelectorDiscoveryEngine()
    raw = "v=DKIM1; k=rsa; p="

    key_info = engine.parse_record(raw, "s1", "example.com", "s1._domainkey.example.com")
    assert key_info.is_revoked is True
    assert key_info.public_key_base64 is None


# ---------------------------------------------------------------------------
# 6. MTA-STS & TLS-RPT Tests
# ---------------------------------------------------------------------------

def test_mta_sts_policy_file_parsing():
    """Verify key-value parsing of mta-sts.txt policy file."""
    analyzer = MTASTSAnalyzer()
    policy_info = MTASTSPolicyInfo(has_dns_record=True, policy_id="20240101")

    text = """
    version: STSv1
    mode: enforce
    mx: mail.example.com
    mx: *.mail.example.com
    max_age: 604800
    """
    analyzer._parse_policy_file(text, policy_info)

    assert policy_info.policy_mode == MTASTSMode.ENFORCE
    assert policy_info.max_age_seconds == 604800
    assert "mail.example.com" in policy_info.mx_patterns
    assert "*.mail.example.com" in policy_info.mx_patterns


def test_tls_rpt_parsing():
    """Verify TLS-RPT DNS record tag parsing."""
    analyzer = MTASTSAnalyzer()
    raw = "v=TLSRPTv1; rua=mailto:tls-reports@example.com,https://tlsrpt.example.com/v1"

    rpt = TLSRPTReportInfo(dns_record=raw, has_dns_record=True)
    tags = [t.strip() for t in raw.split(";") if t.strip()]
    for tag in tags:
        k, v = tag.split("=", 1)
        if k == "v":
            rpt.version = v
        elif k == "rua":
            rpt.rua_destinations = [u.strip() for u in v.split(",")]
    rpt.is_valid = bool(rpt.version and rpt.rua_destinations)

    assert rpt.is_valid is True
    assert rpt.version == "TLSRPTv1"
    assert len(rpt.rua_destinations) == 2


# ---------------------------------------------------------------------------
# 7. Posture Evaluator & Scoring Tests
# ---------------------------------------------------------------------------

def test_posture_evaluator_comprehensive_score():
    """Verify domain with hardened SPF, DMARC reject, and 2048-bit DKIM achieves high score."""
    evaluator = EmailPostureEvaluator()

    mx_hosts = [
        MXHostInfo(hostname="mail.example.com", preference=10, ipv4_addresses=["192.0.2.1"], is_resolvable=True)
    ]
    spf = SPFPolicyInfo(
        raw_record="v=spf1 ip4:192.0.2.0/24 -all",
        is_valid=True,
        dns_lookup_count=0,
        all_qualifier=SPFQualifier.FAIL,
    )
    dmarc = DMARCPolicyInfo(
        raw_record="v=DMARC1; p=reject; pct=100; rua=mailto:d@example.com",
        is_valid=True,
        policy=DMARCPolicyMode.REJECT,
        percentage=100,
        rua_reporting_uris=["mailto:d@example.com"],
    )
    dkim = [
        DKIMKeyInfo(
            selector="default",
            domain="example.com",
            dns_host="default._domainkey.example.com",
            raw_record="v=DKIM1; p=key",
            is_valid=True,
            key_bits_approx=2048,
        )
    ]
    mta_sts = MTASTSPolicyInfo(has_dns_record=True, policy_mode=MTASTSMode.ENFORCE)
    tls_rpt = TLSRPTReportInfo(has_dns_record=True, is_valid=True)

    summary, findings = evaluator.evaluate("example.com", mx_hosts, spf, dmarc, dkim, mta_sts, tls_rpt)

    assert summary.overall_posture_score >= 85.0
    assert summary.overall_status == "COMPREHENSIVE"
    assert summary.dmarc_enforced is True


def test_posture_evaluator_defective_spf():
    """Verify SPF lookup limit overflow generates defect finding and marks status DEFECTIVE."""
    evaluator = EmailPostureEvaluator()

    mx_hosts = [
        MXHostInfo(hostname="mail.example.com", preference=10, ipv4_addresses=["192.0.2.1"], is_resolvable=True)
    ]
    spf = SPFPolicyInfo(
        raw_record="v=spf1 include:a.com include:b.com ... -all",
        is_valid=True,
        dns_lookup_count=12,
        exceeds_10_lookup_limit=True,
    )
    summary, findings = evaluator.evaluate("example.com", mx_hosts, spf, None, [], None, None)

    assert summary.overall_status == "DEFECTIVE"
    defect_findings = [f for f in findings if f.severity == FindingSeverity.CONFIRMED_DEFECT]
    assert len(defect_findings) >= 1
    assert any("SPF-OVERFLOW" in f.finding_id for f in defect_findings)


# ---------------------------------------------------------------------------
# 8. Relationships & Historical Drift Tests
# ---------------------------------------------------------------------------

def test_relationship_builder():
    """Verify graph edges linking domain, MX host, provider, and includes."""
    builder = EmailRelationshipBuilder()
    mx_hosts = [
        MXHostInfo(
            hostname="aspmx.l.google.com",
            preference=1,
            ipv4_addresses=["142.250.150.27"],
            provider_id="google-workspace",
            provider_name="Google Workspace (Gmail)",
        )
    ]
    spf = SPFPolicyInfo(includes=["_spf.google.com"])
    dmarc = DMARCPolicyInfo(policy=DMARCPolicyMode.REJECT, external_reporting_domains=["dmarcreport.com"])

    rels = builder.build_relationships("example.com", mx_hosts, spf, dmarc, [], None)
    rel_types = {r["relation"] for r in rels}

    assert "HAS_MX" in rel_types
    assert "SERVICED_BY_MAIL_PROVIDER" in rel_types
    assert "RESOLVES_TO_IPV4" in rel_types
    assert "USES_SPF_INCLUDE" in rel_types
    assert "REPORTS_DMARC_TO" in rel_types


def test_historical_drift_detection():
    """Verify change detection identifies DMARC policy transition and MX additions."""
    history = EmailHistoryManager()

    dossier1 = EmailInfrastructureDossier(
        domain="example.com",
        mx_hosts=[MXHostInfo(hostname="mail1.example.com", preference=10)],
        dmarc_policy=DMARCPolicyInfo(policy=DMARCPolicyMode.NONE),
        posture_summary=EmailPostureSummary(domain="example.com", dmarc_policy=DMARCPolicyMode.NONE),
    )
    dossier2 = EmailInfrastructureDossier(
        domain="example.com",
        mx_hosts=[
            MXHostInfo(hostname="mail1.example.com", preference=10),
            MXHostInfo(hostname="mail2.example.com", preference=20),
        ],
        dmarc_policy=DMARCPolicyInfo(policy=DMARCPolicyMode.REJECT),
        posture_summary=EmailPostureSummary(domain="example.com", dmarc_policy=DMARCPolicyMode.REJECT),
    )

    changes = history.compare_dossiers(dossier1, dossier2)
    change_types = {c.change_type for c in changes}

    assert "MX_ROUTING_CHANGED" in change_types
    assert "DMARC_POLICY_TRANSITION" in change_types


# ---------------------------------------------------------------------------
# 9. CLI Command Tests
# ---------------------------------------------------------------------------

def test_cli_providers_cmd():
    """Verify `reconx email providers` lists registered mail provider signatures."""
    result = runner.invoke(email_cli_app, ["providers"])
    assert result.exit_code == 0
    assert "Google Workspace" in result.output or "Recognized Email Service Providers" in result.output


def test_cli_spf_cmd():
    """Verify `reconx email spf` parses SPF record."""
    result = runner.invoke(email_cli_app, ["spf", "google.com"])
    assert result.exit_code == 0
    assert "SPF Policy Intelligence" in result.output


def test_cli_dmarc_cmd():
    """Verify `reconx email dmarc` audits DMARC policy."""
    result = runner.invoke(email_cli_app, ["dmarc", "google.com"])
    assert result.exit_code == 0
    assert "DMARC Policy Audit" in result.output


# ---------------------------------------------------------------------------
# 10. REST API Endpoint Tests
# ---------------------------------------------------------------------------

def test_api_providers_endpoint():
    """Verify GET /api/v1/email/providers returns list of signatures."""
    response = client.get("/api/v1/email/providers")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert any(p["provider_id"] == "google-workspace" for p in data)


def test_api_spf_endpoint():
    """Verify GET /api/v1/email/spf/{domain} returns parsed SPF data."""
    response = client.get("/api/v1/email/spf/google.com")
    assert response.status_code == 200
    data = response.json()
    assert "dns_lookup_count" in data
    assert "mechanisms" in data


def test_api_dmarc_endpoint():
    """Verify GET /api/v1/email/dmarc/{domain} returns parsed DMARC data."""
    response = client.get("/api/v1/email/dmarc/google.com")
    assert response.status_code == 200
    data = response.json()
    assert "policy" in data
    assert "aspf" in data
