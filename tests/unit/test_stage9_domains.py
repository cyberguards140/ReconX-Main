"""
Unit & Integration Test Suite for ReconX Stage 9
Advanced Domain Discovery & Domain Intelligence Expansion.
Validates PSL normalization, RFC validation, multi-probe wildcard DNS detection,
classification, registration intelligence, wordlist safety, passive/active enumeration,
relationship modeling, CLI commands, and REST API endpoints.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app
from reconx.cli.main import app as cli_app
from reconx.core.domain import (
    ActiveDomainDiscovery,
    DomainCategory,
    DomainClassifier,
    DomainInfo,
    DomainIntelligenceService,
    DomainNormalizer,
    DomainValidationEngine,
    RegistrationInfo,
    RegistrationIntelligence,
    ValidationStatus,
    WildcardDetectionResult,
    WildcardDetector,
    WildcardStatus,
    WordlistManager,
    active_discovery,
    domain_classifier,
    domain_intel_service,
    domain_normalizer,
    domain_validator,
    passive_discovery,
    registration_intelligence,
    wildcard_detector,
    wordlist_manager,
)


# =============================================================================
# 1. Domain Normalizer & Public Suffix List (PSL) Tests
# =============================================================================

def test_domain_normalizer_psl_root_and_subdomain():
    norm = DomainNormalizer()

    # UK multi-part TLD
    r1 = norm.normalize("example.co.uk")
    assert r1.normalized_domain == "example.co.uk"
    assert r1.root_domain == "example.co.uk"
    assert r1.subdomain == ""
    assert r1.is_root is True
    assert r1.is_valid_syntax is True

    r2 = norm.normalize("api.dev.example.co.uk")
    assert r2.normalized_domain == "api.dev.example.co.uk"
    assert r2.root_domain == "example.co.uk"
    assert r2.subdomain == "api.dev"
    assert r2.is_root is False
    assert r2.is_valid_syntax is True

    # Standard TLD
    r3 = norm.normalize("sub.example.com")
    assert r3.root_domain == "example.com"
    assert r3.subdomain == "sub"
    assert r3.is_root is False


def test_domain_normalizer_trailing_dot_and_case():
    norm = DomainNormalizer()
    res = norm.normalize("  API.SUB.EXAMPLE.ORG.  ")
    assert res.normalized_domain == "api.sub.example.org"
    assert res.root_domain == "example.org"
    assert res.subdomain == "api.sub"
    assert res.is_valid_syntax is True


def test_domain_normalizer_punycode_and_idn():
    norm = DomainNormalizer()

    # Unicode IDN
    res_unicode = norm.normalize("münchen.de")
    assert res_unicode.normalized_domain == "xn--mnchen-3ya.de"
    assert res_unicode.punycode == "xn--mnchen-3ya.de"
    assert res_unicode.unicode == "münchen.de"
    assert res_unicode.is_valid_syntax is True

    # ASCII Punycode input
    res_puny = norm.normalize("xn--mnchen-3ya.de")
    assert res_puny.normalized_domain == "xn--mnchen-3ya.de"
    assert res_puny.unicode == "münchen.de"


def test_domain_normalizer_url_and_port_handling():
    norm = DomainNormalizer()

    res1 = norm.normalize("https://admin.portal.example.net:8443/auth/login?q=1")
    assert res1.normalized_domain == "admin.portal.example.net"
    assert res1.root_domain == "example.net"
    assert res1.subdomain == "admin.portal"

    res2 = norm.normalize("http://user:password@gateway.example.io/v1")
    assert res2.normalized_domain == "gateway.example.io"
    assert res2.root_domain == "example.io"


def test_domain_normalizer_wildcard_prefix():
    norm = DomainNormalizer()
    res = norm.normalize("*.corp.example.com")
    assert res.normalized_domain == "corp.example.com"
    assert res.root_domain == "example.com"
    assert res.subdomain == "*.corp"


def test_domain_normalizer_syntax_rejection():
    norm = DomainNormalizer()

    # Invalid consecutive dots
    assert norm.normalize("bad..domain.com").is_valid_syntax is False
    # Hyphen at start of label
    assert norm.normalize("-bad.example.com").is_valid_syntax is False
    # Hyphen at end of label
    assert norm.normalize("bad-.example.com").is_valid_syntax is False
    # Label > 63 chars
    assert norm.normalize(f"{'a'*64}.example.com").is_valid_syntax is False
    # Total > 253 chars
    long_domain = ".".join(["sub" for _ in range(80)]) + ".com"
    assert norm.normalize(long_domain).is_valid_syntax is False
    # Numeric TLD
    assert norm.normalize("192.168.1.1").is_valid_syntax is False
    # Empty string
    assert norm.normalize("").is_valid_syntax is False


# =============================================================================
# 2. Domain Validation & Scope Enforcement Tests
# =============================================================================

@pytest.mark.asyncio
async def test_domain_validation_syntax_and_scope():
    validator = DomainValidationEngine()

    # Invalid syntax
    res_invalid = await validator.validate("bad..domain.com", check_dns=False)
    assert res_invalid.is_valid is False
    assert res_invalid.status == ValidationStatus.INVALID_SYNTAX

    # Restricted loopback / metadata scope
    res_loopback = await validator.validate("localhost", check_dns=False)
    assert res_loopback.is_valid is False
    assert res_loopback.status == ValidationStatus.RESTRICTED_SCOPE

    res_meta = await validator.validate("169.254.169.254", check_dns=False)
    assert res_meta.is_valid is False
    assert res_meta.status == ValidationStatus.RESTRICTED_SCOPE


@pytest.mark.asyncio
async def test_domain_validation_mock_resolvable():
    validator = DomainValidationEngine()

    mock_answers_a = [MagicMock(to_text=lambda: "93.184.216.34")]
    mock_resolver = MagicMock()
    mock_resolver.resolve = AsyncMock()

    async def _mock_resolve(domain, rtype):
        if rtype == "A":
            return mock_answers_a
        import dns.resolver
        raise dns.resolver.NXDOMAIN()

    mock_resolver.resolve.side_effect = _mock_resolve

    with patch("dns.asyncresolver.Resolver", return_value=mock_resolver):
        res = await validator.validate("example.com", check_dns=True)
        assert res.is_valid is True
        assert res.resolvable is True
        assert res.status == ValidationStatus.RESOLVABLE
        assert "93.184.216.34" in res.ips


@pytest.mark.asyncio
async def test_domain_validation_mock_nxdomain_and_timeout():
    validator = DomainValidationEngine()
    import dns.resolver

    # Case 1: NXDOMAIN
    mock_resolver_nx = MagicMock()
    mock_resolver_nx.resolve = AsyncMock(side_effect=dns.resolver.NXDOMAIN())

    with patch("dns.asyncresolver.Resolver", return_value=mock_resolver_nx):
        res_nx = await validator.validate("nonexistent.example.org", check_dns=True)
        assert res_nx.is_valid is True
        assert res_nx.resolvable is False
        assert res_nx.status == ValidationStatus.NON_RESOLVABLE

    # Case 2: Timeout
    mock_resolver_to = MagicMock()
    mock_resolver_to.resolve = AsyncMock(side_effect=dns.resolver.Timeout())

    with patch("dns.asyncresolver.Resolver", return_value=mock_resolver_to):
        res_to = await validator.validate("timeout.example.org", check_dns=True)
        assert res_to.is_valid is True
        assert res_to.resolvable is False
        assert res_to.status == ValidationStatus.TEMPORARY_DNS_ERROR


# =============================================================================
# 3. Wildcard DNS Detection Tests
# =============================================================================

@pytest.mark.asyncio
async def test_wildcard_detection_confirmed_and_filtering():
    detector = WildcardDetector(num_probes=3)

    # Mock all probes resolving to the same wildcard IP
    mock_answers = [MagicMock(to_text=lambda: "203.0.113.99")]
    mock_resolver = MagicMock()
    mock_resolver.resolve = AsyncMock(return_value=mock_answers)

    with patch("dns.asyncresolver.Resolver", return_value=mock_resolver):
        res = await detector.detect("wildcard-test.com")
        assert res.has_wildcard is True
        assert res.status == WildcardStatus.CONFIRMED_WILDCARD
        assert res.confidence >= 0.95
        assert "203.0.113.99" in res.resolved_ips

        # Helper method check
        assert detector.is_wildcard_ip("203.0.113.99", res) is True
        assert detector.is_wildcard_ip("198.51.100.1", res) is False


@pytest.mark.asyncio
async def test_wildcard_detection_clean_no_wildcard():
    detector = WildcardDetector(num_probes=3)
    import dns.resolver

    mock_resolver = MagicMock()
    mock_resolver.resolve = AsyncMock(side_effect=dns.resolver.NXDOMAIN())

    with patch("dns.asyncresolver.Resolver", return_value=mock_resolver):
        res = await detector.detect("clean-domain.org")
        assert res.has_wildcard is False
        assert res.status == WildcardStatus.NO_WILDCARD
        assert res.confidence == 1.0
        assert len(res.resolved_ips) == 0


# =============================================================================
# 4. Domain Classification Tests
# =============================================================================

def test_domain_classifier_roles_and_environments():
    classifier = DomainClassifier()

    # Auth Portal
    r_auth = classifier.classify("auth.sso.example.com")
    assert r_auth.primary_category == DomainCategory.AUTH_PORTAL
    assert "auth_portal" in r_auth.tags

    # Dev API Gateway
    r_api = classifier.classify("dev-api.service.example.org")
    assert r_api.primary_category == DomainCategory.API_ENDPOINT
    assert r_api.is_internal_dev_staging is True
    assert "development_environment" in r_api.tags

    # Staging Web
    r_stage = classifier.classify("staging-web.example.net")
    assert r_stage.is_internal_dev_staging is True
    assert DomainCategory.STAGING_ENV in r_stage.all_categories

    # Mail Host
    r_mail = classifier.classify("smtp.mail.example.com")
    assert r_mail.primary_category == DomainCategory.MAIL_INFRASTRUCTURE
    assert r_mail.is_infrastructure is True

    # Nameserver
    r_ns = classifier.classify("ns1.dns.example.com")
    assert r_ns.primary_category == DomainCategory.NAMESERVER_INFRASTRUCTURE
    assert r_ns.is_infrastructure is True

    # Cloud / CDN via CNAME
    r_cdn = classifier.classify(
        "assets.example.com",
        cnames=["d11111.cloudfront.net"],
    )
    assert DomainCategory.CDN in r_cdn.all_categories
    assert "cdn_routed" in r_cdn.tags


# =============================================================================
# 5. Registration Intelligence (RDAP & WHOIS) Tests
# =============================================================================

@pytest.mark.asyncio
async def test_registration_intelligence_rdap_parsing_and_cache():
    reg = RegistrationIntelligence(cache_ttl_seconds=300)

    sample_rdap_payload = {
        "ldhName": "example.com",
        "status": ["clientTransferProhibited", "active"],
        "entities": [
            {
                "roles": ["registrar"],
                "vcardArray": ["vcard", [["fn", {}, "text", "MarkMonitor Inc."]]],
            },
            {
                "roles": ["registrant"],
                "vcardArray": ["vcard", [["org", {}, "text", "REDACTED FOR PRIVACY"]]],
            },
        ],
        "events": [
            {"eventAction": "registration", "eventDate": "1995-08-14T04:00:00Z"},
            {"eventAction": "expiration", "eventDate": "2028-08-13T04:00:00Z"},
        ],
        "nameservers": [{"ldhName": "a.iana-servers.net"}, {"ldhName": "b.iana-servers.net"}],
    }

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = sample_rdap_payload

    with patch("httpx.AsyncClient.get", return_value=mock_resp):
        info = await reg.lookup("example.com")
        assert info.protocol == "RDAP"
        assert info.registrar == "MarkMonitor Inc."
        assert info.creation_date == "1995-08-14T04:00:00Z"
        assert info.expiration_date == "2028-08-13T04:00:00Z"
        assert "a.iana-servers.net" in info.nameservers
        assert info.is_redacted is True

        # Second call should hit in-memory TTL cache without making HTTP request
        with patch("httpx.AsyncClient.get", side_effect=Exception("Should not be called")):
            cached = await reg.lookup("example.com")
            assert cached.registrar == "MarkMonitor Inc."


@pytest.mark.asyncio
async def test_registration_intelligence_whois_fallback():
    reg = RegistrationIntelligence()

    # Mock RDAP failing (404)
    mock_rdap_resp = MagicMock()
    mock_rdap_resp.status_code = 404

    # Mock WHOIS returning data
    mock_whois_data = {
        "domain": "fallback-domain.org",
        "registrar": "Fallback Registrar LLC",
        "creation_date": "2010-01-01",
        "expiry_date": "2030-01-01",
        "nameservers": ["ns1.fallback.org"],
        "raw_text": "Registrar: Fallback Registrar LLC\nCreation Date: 2010-01-01",
    }

    with patch("httpx.AsyncClient.get", return_value=mock_rdap_resp):
        with patch(
            "reconx.core.recon.dns_intel.DNSIntelligenceEngine.whois_lookup",
            return_value=mock_whois_data,
        ):
            info = await reg.lookup("fallback-domain.org")
            assert info.protocol == "WHOIS"
            assert info.registrar == "Fallback Registrar LLC"
            assert "ns1.fallback.org" in info.nameservers


# =============================================================================
# 6. Wordlist Management Tests
# =============================================================================

def test_wordlist_manager_builtin_and_sanitization(tmp_path):
    mgr = WordlistManager()

    # Builtin list
    top_words = mgr.load_wordlist(max_entries=20)
    assert len(top_words) == 20
    assert "www" in top_words
    assert "api" in top_words

    # Custom wordlist file
    wl_file = tmp_path / "custom_subs.txt"
    wl_file.write_text(
        "# Comment line\n"
        "  api  \n"
        "ADMIN\n"
        "valid-label\n"
        "bad..label\n"
        "-invalid-\n"
        "api\n"  # duplicate
        f"{'x'*70}\n"  # too long
    )

    loaded = mgr.load_wordlist(wl_file)
    assert loaded == ["api", "admin", "valid-label"]

    # Streamer
    streamed = list(mgr.stream_wordlist(wl_file))
    assert streamed == ["api", "admin", "valid-label"]


# =============================================================================
# 7. Passive & Active Enumeration Tests
# =============================================================================

@pytest.mark.asyncio
async def test_passive_discovery_crtsh_mock():
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = [
        {"id": 1, "name_value": "api.example.com\nadmin.example.com", "issuer_name": "Let's Encrypt"},
        {"id": 2, "name_value": "*.corp.example.com", "issuer_name": "DigiCert"},
    ]

    with patch("httpx.AsyncClient.get", return_value=mock_resp):
        res = await passive_discovery.discover("example.com", sources=["crtsh"])
        assert "api.example.com" in res
        assert "admin.example.com" in res
        assert "corp.example.com" in res
        assert res["api.example.com"][0].source_name == "crt.sh"


@pytest.mark.asyncio
async def test_active_discovery_with_wildcard_filter():
    mock_wc_res = WildcardDetectionResult(
        domain="target.com",
        has_wildcard=True,
        status=WildcardStatus.CONFIRMED_WILDCARD,
        confidence=0.98,
        probe_count=3,
        resolved_ips=["192.0.2.1"],
    )

    mock_validator = MagicMock()

    async def _mock_val(fqdn, **kwargs):
        if "legit" in fqdn:
            # Genuine host resolving to distinct IP
            from reconx.core.domain.models import DomainValidationResult
            return DomainValidationResult(
                domain=fqdn,
                is_valid=True,
                status=ValidationStatus.RESOLVABLE,
                resolvable=True,
                in_scope=True,
                ips=["192.0.2.200"],
            )
        else:
            # Fake host resolving only to wildcard IP
            from reconx.core.domain.models import DomainValidationResult
            return DomainValidationResult(
                domain=fqdn,
                is_valid=True,
                status=ValidationStatus.RESOLVABLE,
                resolvable=True,
                in_scope=True,
                ips=["192.0.2.1"],
            )

    mock_validator.validate = AsyncMock(side_effect=_mock_val)

    with patch.object(wildcard_detector, "detect", AsyncMock(return_value=mock_wc_res)):
        with patch("reconx.core.domain.active.domain_validator", mock_validator):
            results, src_records = await active_discovery.discover_candidates(
                "target.com",
                candidates=["legit", "fake1", "fake2"],
                filter_wildcard=True,
            )
            # Only legit should pass wildcard filtering
            assert len(results) == 1
            assert results[0].domain == "legit.target.com"
            assert results[0].ips == ["192.0.2.200"]


# =============================================================================
# 8. Centralized Domain Intelligence Service Tests
# =============================================================================

@pytest.mark.asyncio
async def test_domain_intelligence_service_end_to_end():
    mock_dns = {
        "records": {"A": ["93.184.216.34"], "NS": ["a.iana-servers.net"], "MX": ["mail.example.com"]},
        "ips": ["93.184.216.34"],
        "cnames": [],
        "nameservers": ["a.iana-servers.net"],
        "mail_exchangers": ["mail.example.com"],
    }
    mock_wc = WildcardDetectionResult(
        domain="example.com",
        has_wildcard=False,
        status=WildcardStatus.NO_WILDCARD,
        confidence=1.0,
    )
    mock_reg = RegistrationInfo(domain="example.com", protocol="RDAP", registrar="Test Registrar")

    with patch("reconx.core.recon.dns_intel.DNSIntelligenceEngine.resolve_all_records", AsyncMock(return_value=mock_dns)):
        with patch.object(domain_intel_service, "detect_wildcard", AsyncMock(return_value=mock_wc)):
            with patch.object(domain_intel_service, "get_registration", AsyncMock(return_value=mock_reg)):
                with patch.object(passive_discovery, "discover", AsyncMock(return_value={"sub.example.com": []})):
                    snapshot = await domain_intel_service.gather_intelligence(
                        "example.com", run_passive=True, run_active=False
                    )

                    assert snapshot.domain == "example.com"
                    assert snapshot.normalized_info.is_root is True
                    assert snapshot.validation.resolvable is True
                    assert "sub.example.com" in snapshot.subdomains_discovered
                    assert snapshot.registration.registrar == "Test Registrar"

                    # Verify relationships
                    rel_types = [r.relationship_type for r in snapshot.relationships]
                    assert "RESOLVES_TO" in rel_types
                    assert "USES_NAMESERVER" in rel_types
                    assert "USES_MX" in rel_types
                    assert "PARENT_DOMAIN_OF" in rel_types


# =============================================================================
# 9. CLI Parity & Command Execution Tests
# =============================================================================

def test_cli_domain_commands():
    runner = CliRunner()

    # normalize
    r_norm = runner.invoke(cli_app, ["domain", "normalize", "sub.example.co.uk", "--json"])
    assert r_norm.exit_code == 0
    data_norm = json.loads(r_norm.output)
    assert data_norm["root_domain"] == "example.co.uk"
    assert data_norm["subdomain"] == "sub"

    # classify
    r_class = runner.invoke(cli_app, ["domain", "classify", "dev-auth.example.com", "--json"])
    assert r_class.exit_code == 0
    data_class = json.loads(r_class.output)
    assert "auth_portal" in data_class["tags"]
    assert data_class["is_internal_dev_staging"] is True

    # sources
    r_sources = runner.invoke(cli_app, ["domain", "sources", "--json"])
    assert r_sources.exit_code == 0
    data_src = json.loads(r_sources.output)
    assert "crtsh" in data_src

    # wordlist
    r_wl = runner.invoke(cli_app, ["domain", "wordlist", "--sample", "5", "--json"])
    assert r_wl.exit_code == 0
    data_wl = json.loads(r_wl.output)
    assert len(data_wl["sample"]) == 5


# =============================================================================
# 10. REST API Route Parity Tests
# =============================================================================

def test_api_domain_routes():
    client = TestClient(app)

    # POST /api/v1/domains/normalize
    res_norm = client.post("/api/v1/domains/normalize", json={"target": "api.corp.example.co.uk"})
    assert res_norm.status_code == 200
    norm_body = res_norm.json()
    assert norm_body["root_domain"] == "example.co.uk"
    assert norm_body["subdomain"] == "api.corp"

    # POST /api/v1/domains/classify
    res_class = client.post("/api/v1/domains/classify", json={"target": "staging-api.example.org"})
    assert res_class.status_code == 200
    class_body = res_class.json()
    assert class_body["is_internal_dev_staging"] is True

    # GET /api/v1/domains/sources
    res_src = client.get("/api/v1/domains/sources")
    assert res_src.status_code == 200
    src_body = res_src.json()
    assert "crtsh" in src_body
    assert "otx" in src_body

    # POST /api/v1/domains/validate (no DNS check for deterministic test)
    res_val = client.post("/api/v1/domains/validate", json={"target": "example.com", "check_dns": False})
    assert res_val.status_code == 200
    val_body = res_val.json()
    assert val_body["is_valid"] is True
    assert val_body["in_scope"] is True


def test_domain_normalizer_offline_fallback_without_tldextract(monkeypatch):
    """Verify DomainNormalizer works cleanly even when optional tldextract is unavailable."""
    from reconx.core.domain import normalizer as norm_mod

    monkeypatch.setattr(norm_mod, "tldextract", None)
    dn = norm_mod.DomainNormalizer()
    assert dn._extractor is None

    info = dn.normalize("*.api.corp.example.co.uk")
    assert info.root_domain == "example.co.uk"
    assert info.domain == "example"
    assert info.suffix == "co.uk"
    assert info.subdomain == "*.api.corp"
    assert info.is_root is False

    root_info = dn.normalize("example.com")
    assert root_info.root_domain == "example.com"
    assert root_info.is_root is True
