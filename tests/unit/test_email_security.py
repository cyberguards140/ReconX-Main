"""Unit tests for ReconX Email Security & Mail Infrastructure Reconnaissance Subsystem."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from reconx.core.recon.email_intel import (
    COMMON_DKIM_SELECTORS,
    EmailIntelligenceEngine,
    EmailSecurityParser,
)


def test_parse_spf_strict_hardfail():
    spf_txt = "v=spf1 ip4:192.0.2.0/24 include:_spf.google.com include:mailgun.org -all"
    parsed = EmailSecurityParser.parse_spf(spf_txt)

    assert parsed["classification"] == "FACTUAL_DNS_OBSERVATION"
    assert parsed["status"] == "OBSERVED"
    assert parsed["error_detail"] is None
    assert parsed["version"] == "v=spf1"
    assert parsed["policy_strength"] == "STRICT_HARDFAIL"
    assert parsed["all_qualifier"] == "-all"
    assert "192.0.2.0/24" in parsed["ip4_blocks"]
    assert "_spf.google.com" in parsed["includes"]
    assert "mailgun.org" in parsed["includes"]
    assert parsed["dns_lookup_count"] == 2
    assert parsed["exceeds_rfc_limit"] is False


def test_parse_spf_softfail_and_rfc_limit():
    # 11 includes to trigger RFC limit (> 10)
    includes = " ".join(f"include:sub{i}.example.com" for i in range(11))
    spf_txt = f"v=spf1 {includes} ~all"
    parsed = EmailSecurityParser.parse_spf(spf_txt)

    assert parsed["classification"] == "FACTUAL_DNS_OBSERVATION"
    assert parsed["status"] == "OBSERVED"
    assert parsed["policy_strength"] == "SOFTFAIL"
    assert parsed["all_qualifier"] == "~all"
    assert parsed["dns_lookup_count"] == 11
    assert parsed["exceeds_rfc_limit"] is True


def test_parse_spf_malformed_syntax():
    # Missing v=spf1
    invalid_ver = EmailSecurityParser.parse_spf("spf2.0 ip4:10.0.0.1 -all")
    assert invalid_ver["status"] == "MALFORMED"
    assert "v=spf1" in invalid_ver["error_detail"]
    assert invalid_ver["policy_strength"] == "INVALID"

    # Conflicting multiple all qualifiers
    conflicting_all = EmailSecurityParser.parse_spf("v=spf1 ip4:1.1.1.1 +all -all")
    assert conflicting_all["status"] == "MALFORMED"
    assert "Multiple conflicting 'all'" in conflicting_all["error_detail"]
    assert conflicting_all["policy_strength"] == "INVALID"


def test_parse_dmarc_reject():
    dmarc_txt = (
        "v=DMARC1; p=reject; sp=quarantine; pct=100; "
        "rua=mailto:dmarc-reports@example.com,mailto:agg@reports.org; "
        "ruf=mailto:forensics@example.com; aspf=s; adkim=s"
    )
    parsed = EmailSecurityParser.parse_dmarc(dmarc_txt)

    assert parsed["classification"] == "FACTUAL_DNS_OBSERVATION"
    assert parsed["status"] == "OBSERVED"
    assert parsed["error_detail"] is None
    assert parsed["version"] == "DMARC1"
    assert parsed["policy"] == "reject"
    assert parsed["subdomain_policy"] == "quarantine"
    assert parsed["percentage"] == 100
    assert parsed["policy_strength"] == "STRICT_REJECT"
    assert len(parsed["rua_reporting_uris"]) == 2
    assert "mailto:dmarc-reports@example.com" in parsed["rua_reporting_uris"]
    assert "mailto:forensics@example.com" in parsed["ruf_forensic_uris"]
    assert parsed["alignment_spf"] == "s"
    assert parsed["alignment_dkim"] == "s"


def test_parse_dmarc_none():
    dmarc_txt = "v=DMARC1; p=none; pct=50; rua=mailto:test@example.com"
    parsed = EmailSecurityParser.parse_dmarc(dmarc_txt)

    assert parsed["classification"] == "FACTUAL_DNS_OBSERVATION"
    assert parsed["status"] == "OBSERVED"
    assert parsed["policy"] == "none"
    assert parsed["percentage"] == 50
    assert parsed["policy_strength"] == "MONITORING_ONLY"


def test_parse_dmarc_malformed():
    # Missing required p= tag
    missing_p = EmailSecurityParser.parse_dmarc("v=DMARC1; rua=mailto:test@example.com")
    assert missing_p["status"] == "MALFORMED"
    assert "Missing required 'p=' policy tag" in missing_p["error_detail"]
    assert missing_p["policy_strength"] == "INVALID"

    # Invalid policy value
    invalid_policy = EmailSecurityParser.parse_dmarc("v=DMARC1; p=invalidpolicy")
    assert invalid_policy["status"] == "MALFORMED"
    assert "Invalid policy value" in invalid_policy["error_detail"]
    assert invalid_policy["policy_strength"] == "INVALID"


def test_parse_dkim():
    # Simulated 2048-bit base64 pubkey (approx 270 bytes -> ~2160 bits)
    fake_b64 = "MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEA" + "A" * 260
    dkim_txt = f"v=DKIM1; k=rsa; p={fake_b64}; n=core-selector"
    parsed = EmailSecurityParser.parse_dkim(dkim_txt, "google")

    assert parsed["classification"] == "FACTUAL_DNS_OBSERVATION"
    assert parsed["status"] == "OBSERVED"
    assert parsed["error_detail"] is None
    assert parsed["selector"] == "google"
    assert parsed["key_type"] == "rsa"
    assert parsed["has_public_key"] is True
    assert parsed["key_bits_approx"] is not None
    assert parsed["key_bits_approx"] >= 1024
    assert parsed["notes"] == "core-selector"


def test_parse_dkim_malformed():
    # Missing p= public key tag
    missing_p = EmailSecurityParser.parse_dkim("v=DKIM1; k=rsa", "google")
    assert missing_p["status"] == "MALFORMED"
    assert "Missing required 'p='" in missing_p["error_detail"]

    # Invalid base64 in pubkey
    corrupt_b64 = EmailSecurityParser.parse_dkim("v=DKIM1; k=rsa; p=###INVALID_BASE64###", "google")
    assert corrupt_b64["status"] == "MALFORMED"
    assert "base64 decoding error" in corrupt_b64["error_detail"]


@pytest.mark.asyncio
async def test_email_intelligence_engine_full():
    engine = EmailIntelligenceEngine()

    mock_mx = MagicMock()
    mock_mx.preference = 10
    mock_mx.exchange = "mail.example.com."

    mock_txt_spf = MagicMock()
    mock_txt_spf.strings = [b"v=spf1 include:_spf.example.com -all"]

    mock_txt_dmarc = MagicMock()
    mock_txt_dmarc.strings = [b"v=DMARC1; p=reject; rua=mailto:dmarc@example.com"]

    mock_txt_dkim = MagicMock()
    mock_txt_dkim.strings = [b"v=DKIM1; k=rsa; p=MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQD..."]

    async def mock_resolve(qname, rtype):
        if rtype == "MX":
            return [mock_mx]
        elif rtype == "TXT":
            if qname == "example.com":
                return [mock_txt_spf]
            elif qname == "_dmarc.example.com":
                return [mock_txt_dmarc]
            elif "google._domainkey.example.com" in qname:
                return [mock_txt_dkim]
        raise Exception("NXDOMAIN")

    with patch.object(engine.resolver, "resolve", side_effect=mock_resolve):
        report = await engine.analyze_domain("example.com", selectors=["google", "nonexistent"])

        assert report["classification"] == "FACTUAL_DNS_OBSERVATION"
        assert report["domain"] == "example.com"
        assert len(report["mx_records"]) == 1
        assert report["mx_records"][0]["exchange"] == "mail.example.com"
        assert report["mx_records"][0]["status"] == "OBSERVED"
        assert report["mx"]["status"] == "OBSERVED"

        assert report["spf"]["found"] is True
        assert report["spf"]["status"] == "OBSERVED"
        assert report["spf"]["data"]["policy_strength"] == "STRICT_HARDFAIL"

        assert report["dmarc"]["found"] is True
        assert report["dmarc"]["status"] == "OBSERVED"
        assert report["dmarc"]["data"]["policy_strength"] == "STRICT_REJECT"

        assert report["dkim"]["selectors_tested"] == 2
        assert report["dkim"]["status"] == "OBSERVED"
        assert len(report["dkim"]["found_records"]) == 1
        assert report["dkim"]["found_records"][0]["selector"] == "google"

        assert report["posture_summary"]["overall_status"] == "COMPREHENSIVE"


@pytest.mark.asyncio
async def test_email_intelligence_engine_missing_all():
    engine = EmailIntelligenceEngine()

    async def mock_resolve_nxdomain(qname, rtype):
        raise Exception("NXDOMAIN")

    with patch.object(engine.resolver, "resolve", side_effect=mock_resolve_nxdomain):
        report = await engine.analyze_domain("missing.example.com", selectors=["google"])

        assert report["classification"] == "FACTUAL_DNS_OBSERVATION"
        assert report["domain"] == "missing.example.com"
        assert report["mx_records"] == []
        assert report["mx"]["status"] == "MISSING"
        assert report["spf"]["found"] is False
        assert report["spf"]["status"] == "MISSING"
        assert report["dmarc"]["found"] is False
        assert report["dmarc"]["status"] == "MISSING"
        assert report["dkim"]["status"] == "MISSING"
        assert report["posture_summary"]["overall_status"] == "UNCONFIGURED"
        assert report["posture_summary"]["has_mx"] is False
        assert report["posture_summary"]["has_spf"] is False
        assert report["posture_summary"]["has_dmarc"] is False
        assert report["posture_summary"]["has_dkim"] is False


@pytest.mark.asyncio
async def test_email_intelligence_engine_exposed_and_multiple_spf():
    engine = EmailIntelligenceEngine()

    mock_mx = MagicMock()
    mock_mx.preference = 10
    mock_mx.exchange = "mail.exposed.com."

    mock_txt_spf1 = MagicMock()
    mock_txt_spf1.strings = [b"v=spf1 include:_spf.a.com ~all"]
    mock_txt_spf2 = MagicMock()
    mock_txt_spf2.strings = [b"v=spf1 include:_spf.b.com ~all"]

    async def mock_resolve(qname, rtype):
        if rtype == "MX":
            return [mock_mx]
        elif rtype == "TXT" and qname == "exposed.com":
            return [mock_txt_spf1, mock_txt_spf2]
        raise Exception("NXDOMAIN")

    with patch.object(engine.resolver, "resolve", side_effect=mock_resolve):
        report = await engine.analyze_domain("exposed.com", selectors=["google"])

        assert report["classification"] == "FACTUAL_DNS_OBSERVATION"
        assert report["spf"]["found"] is True
        assert report["spf"]["status"] == "MALFORMED"
        assert "multiple SPF records" in report["spf"]["data"]["error_detail"]
        assert report["posture_summary"]["overall_status"] == "MALFORMED_CONFIG"
