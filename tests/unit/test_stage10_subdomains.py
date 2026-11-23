"""
Unit & Integration Test Suite for ReconX Stage 10
Advanced Subdomain Enumeration & Multi-Source Discovery.
Validates source registry, CT collector, passive DNS collectors, tool execution,
active wordlist probing, deduplication, DNS validation, wildcard tagging,
confidence assessment, telemetry, CLI commands, and REST API endpoints.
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
from reconx.core.domain.models import ValidationStatus, WildcardDetectionResult, WildcardStatus
from reconx.core.subdomains import (
    ActiveWordlistCollector,
    CertificateTransparencyCollector,
    ConfidenceScorer,
    DiscoveredSubdomainRecord,
    EnumerationPlan,
    EnumerationStatistics,
    HistoricalAssetCollector,
    PassiveDNSCollector,
    RawSubdomainFinding,
    SubdomainAggregator,
    SubdomainDNSValidator,
    SubdomainEnumerationCoordinator,
    SubdomainSourceProfile,
    SubdomainSourceStatus,
    SubdomainSourceType,
    UniversalToolSubdomainCollector,
    confidence_scorer,
    subdomain_aggregator,
    subdomain_coordinator,
    subdomain_dns_validator,
    subdomain_source_registry,
)


# =============================================================================
# 1. Source Registry & Health Management Tests
# =============================================================================

def test_source_registry_registration_and_profiles():
    reg = subdomain_source_registry
    sources = reg.list_sources()
    assert len(sources) >= 8

    source_ids = {s.source_id for s in sources}
    assert "crtsh" in source_ids
    assert "otx" in source_ids
    assert "hackertarget" in source_ids
    assert "threatminer" in source_ids
    assert "historical_db" in source_ids
    assert "active_wordlist" in source_ids
    assert "subfinder" in source_ids

    # Query specific source
    crt = reg.get_source("crtsh")
    assert crt is not None
    assert crt.source_type == SubdomainSourceType.CERTIFICATE_TRANSPARENCY
    assert crt.is_passive is True
    assert crt.reliability_weight == 0.90

    # Passive vs Active partitioning
    passives = reg.get_passive_sources()
    actives = reg.get_active_sources()
    assert any(s.source_id == "active_wordlist" for s in actives)
    assert all(s.is_passive for s in passives)


# =============================================================================
# 2. Certificate Transparency Collector Tests
# =============================================================================

@pytest.mark.asyncio
async def test_certificate_transparency_collector():
    collector = CertificateTransparencyCollector()

    sample_crt_response = [
        {
            "id": 1001,
            "name_value": "api.example.com\nadmin.example.com",
            "issuer_name": "Let's Encrypt Authority X3",
            "not_before": "2024-01-01",
            "not_after": "2024-04-01",
        },
        {
            "id": 1002,
            "name_value": "*.corp.example.com\nunrelated.other.org",
            "issuer_name": "DigiCert Global Root CA",
            "not_before": "2023-01-01",
            "not_after": "2025-01-01",
        },
    ]

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = sample_crt_response

    with patch("httpx.AsyncClient.get", return_value=mock_resp):
        findings = await collector.collect("example.com", "example.com")
        domains_found = {f.raw_domain for f in findings}

        assert "api.example.com" in domains_found
        assert "admin.example.com" in domains_found
        assert "corp.example.com" in domains_found  # Wildcard prefix stripped
        assert "unrelated.other.org" not in domains_found  # Out of zone filtered out

        f_api = next(f for f in findings if f.raw_domain == "api.example.com")
        assert f_api.source_id == "crtsh"
        assert f_api.confidence_weight == 0.90
        assert f_api.raw_evidence.get("ct_entry_id") == 1001


# =============================================================================
# 3. Passive DNS Collector Tests
# =============================================================================

@pytest.mark.asyncio
async def test_passive_dns_collector_otx():
    collector = PassiveDNSCollector("otx")

    sample_otx = {
        "passive_dns": [
            {"hostname": "dev.example.com", "record_type": "A", "address": "93.184.216.34"},
            {"hostname": "staging.example.com", "record_type": "CNAME", "address": "stage.aws.com"},
        ]
    }
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = sample_otx

    with patch("httpx.AsyncClient.get", return_value=mock_resp):
        findings = await collector.collect("example.com", "example.com")
        domains = {f.raw_domain for f in findings}
        assert "dev.example.com" in domains
        assert "staging.example.com" in domains


@pytest.mark.asyncio
async def test_passive_dns_collector_hackertarget():
    collector = PassiveDNSCollector("hackertarget")

    sample_ht_text = "mail.example.com,93.184.216.35\nvpn.example.com,93.184.216.36\n"
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.text = sample_ht_text

    with patch("httpx.AsyncClient.get", return_value=mock_resp):
        findings = await collector.collect("example.com", "example.com")
        domains = {f.raw_domain for f in findings}
        assert "mail.example.com" in domains
        assert "vpn.example.com" in domains


# =============================================================================
# 4. Universal Tool Subdomain Collector Tests
# =============================================================================

@pytest.mark.asyncio
async def test_universal_tool_collector_subfinder():
    collector = UniversalToolSubdomainCollector("subfinder")

    mock_process_res = MagicMock()
    mock_process_res.stdout = "app.example.com\ngateway.example.com\n[!] Skipping message\n"
    mock_process_res.duration_seconds = 1.2
    mock_process_res.execution_mode = "standard"

    mock_adapter = MagicMock()
    mock_adapter.run = AsyncMock(return_value=mock_process_res)
    mock_adapter.metadata = MagicMock(binary="subfinder")

    with patch("reconx.core.tools.registry.tool_registry.get_adapter", return_value=mock_adapter):
        findings = await collector.collect("example.com", "example.com")
        domains = {f.raw_domain for f in findings}
        assert "app.example.com" in domains
        assert "gateway.example.com" in domains


# =============================================================================
# 5. Historical Local Database Collector Tests
# =============================================================================

@pytest.mark.asyncio
async def test_historical_collector():
    collector = HistoricalAssetCollector()

    mock_asset = MagicMock()
    mock_asset.id = "asset_123"
    mock_asset.value = "historical.example.com"
    mock_asset.project_id = "test_project"
    mock_asset.created_at = datetime.now(timezone.utc)

    mock_scalars = MagicMock()
    mock_scalars.all.return_value = [mock_asset]
    mock_res = MagicMock()
    mock_res.scalars.return_value = mock_scalars

    mock_session = AsyncMock()
    mock_session.execute.return_value = mock_res

    mock_factory = MagicMock()
    mock_factory.return_value.__aenter__.return_value = mock_session

    with patch("reconx.core.subdomains.collectors.historical_collector.async_session_factory", mock_factory):
        findings = await collector.collect("example.com", "example.com", project_id="test_project")
        assert len(findings) == 1
        assert findings[0].raw_domain == "historical.example.com"
        assert findings[0].source_id == "historical_db"


# =============================================================================
# 6. Active Wordlist Collector Tests
# =============================================================================

@pytest.mark.asyncio
async def test_active_wordlist_collector():
    collector = ActiveWordlistCollector()

    # Mock WordlistManager to return candidates
    with patch("reconx.core.domain.wordlists.wordlist_manager.load_wordlist", return_value=["api", "dev"]):
        from reconx.core.domain.models import DomainValidationResult
        async def _mock_val(name, **kwargs):
            if "api" in name:
                return DomainValidationResult(
                    domain=name,
                    is_valid=True,
                    status=ValidationStatus.RESOLVABLE,
                    resolvable=True,
                    in_scope=True,
                    ips=["93.184.216.34"],
                )
            return DomainValidationResult(
                domain=name,
                is_valid=True,
                status=ValidationStatus.NON_RESOLVABLE,
                resolvable=False,
                in_scope=True,
            )

        with patch("reconx.core.domain.validator.domain_validator.validate", side_effect=_mock_val):
            findings = await collector.collect("example.com", "example.com", max_candidates=10)
            assert len(findings) == 1
            assert findings[0].raw_domain == "api.example.com"
            assert findings[0].source_id == "active_wordlist"


# =============================================================================
# 7. Aggregation, Deduplication & Scope Filtering Tests
# =============================================================================

def test_subdomain_aggregator_deduplication_and_scope():
    aggregator = SubdomainAggregator()
    now = datetime.now(timezone.utc)

    findings = [
        RawSubdomainFinding(
            raw_domain="api.example.com",
            source_id="crtsh",
            source_name="Certificate Transparency (crt.sh)",
            source_type=SubdomainSourceType.CERTIFICATE_TRANSPARENCY,
            confidence_weight=0.90,
            discovered_at=now,
        ),
        RawSubdomainFinding(
            raw_domain="API.EXAMPLE.COM.",  # Case and trailing dot variant
            source_id="otx",
            source_name="AlienVault OTX Passive DNS",
            source_type=SubdomainSourceType.PASSIVE_DNS,
            confidence_weight=0.85,
            discovered_at=now,
        ),
        RawSubdomainFinding(
            raw_domain="localhost",  # Restricted scope
            source_id="crtsh",
            source_name="crt.sh",
            source_type=SubdomainSourceType.CERTIFICATE_TRANSPARENCY,
            confidence_weight=0.90,
            discovered_at=now,
        ),
        RawSubdomainFinding(
            raw_domain="bad..domain.example.com",  # Invalid syntax
            source_id="otx",
            source_name="otx",
            source_type=SubdomainSourceType.PASSIVE_DNS,
            confidence_weight=0.85,
            discovered_at=now,
        ),
        RawSubdomainFinding(
            raw_domain="external.otherdomain.org",  # Out of zone
            source_id="otx",
            source_name="otx",
            source_type=SubdomainSourceType.PASSIVE_DNS,
            confidence_weight=0.85,
            discovered_at=now,
        ),
    ]

    records, invalid_cnt, scope_cnt = aggregator.aggregate(findings, root_domain="example.com")

    assert len(records) == 1
    assert "api.example.com" in records
    rec = records["api.example.com"]
    assert rec.canonical_domain == "api.example.com"
    assert len(rec.sources) == 2
    assert "Certificate Transparency (crt.sh)" in rec.sources
    assert "AlienVault OTX Passive DNS" in rec.sources
    assert rec.subdomain_label == "api"
    assert rec.root_domain == "example.com"
    assert invalid_cnt >= 1
    assert scope_cnt >= 2


# =============================================================================
# 8. DNS Validation & Wildcard Association Tests
# =============================================================================

@pytest.mark.asyncio
async def test_subdomain_dns_validator_and_wildcard_tagging():
    validator = SubdomainDNSValidator()

    rec_legit = DiscoveredSubdomainRecord(
        canonical_domain="portal.example.com",
        root_domain="example.com",
        subdomain_label="portal",
    )
    rec_wild = DiscoveredSubdomainRecord(
        canonical_domain="fake.example.com",
        root_domain="example.com",
        subdomain_label="fake",
    )

    wc_result = WildcardDetectionResult(
        domain="example.com",
        has_wildcard=True,
        status=WildcardStatus.CONFIRMED_WILDCARD,
        confidence=0.98,
        probe_count=3,
        resolved_ips=["203.0.113.99"],
    )

    from reconx.core.domain.models import DomainValidationResult
    async def _mock_val(name, **kwargs):
        if "portal" in name:
            return DomainValidationResult(
                domain=name,
                is_valid=True,
                status=ValidationStatus.RESOLVABLE,
                resolvable=True,
                in_scope=True,
                ips=["198.51.100.10"],
            )
        else:
            return DomainValidationResult(
                domain=name,
                is_valid=True,
                status=ValidationStatus.RESOLVABLE,
                resolvable=True,
                in_scope=True,
                ips=["203.0.113.99"],  # Matches wildcard IP
            )

    with patch("reconx.core.domain.validator.domain_validator.validate", side_effect=_mock_val):
        await validator.validate_records([rec_legit, rec_wild], wildcard_result=wc_result)

        assert rec_legit.dns_validation_status == "RESOLVABLE"
        assert rec_legit.is_wildcard_associated is False

        assert rec_wild.dns_validation_status == "RESOLVABLE"
        assert rec_wild.is_wildcard_associated is True
        assert "match confirmed wildcard" in rec_wild.wildcard_detail


# =============================================================================
# 9. Confidence Assessment Tests
# =============================================================================

def test_confidence_scorer_rationales_and_penalties():
    scorer = ConfidenceScorer()

    # Confirmed record: multiple sources + live DNS
    rec_strong = DiscoveredSubdomainRecord(
        canonical_domain="api.example.com",
        root_domain="example.com",
        subdomain_label="api",
        sources=["crtsh", "otx", "subfinder"],
        source_details=[
            {"source_id": "subfinder", "confidence_weight": 0.95},
            {"source_id": "crtsh", "confidence_weight": 0.90},
            {"source_id": "otx", "confidence_weight": 0.85},
        ],
        dns_validation_status="RESOLVABLE",
        resolved_ips=["93.184.216.34"],
        is_wildcard_associated=False,
    )
    scorer.score_single(rec_strong)
    assert rec_strong.confidence_score == 1.0
    assert rec_strong.confidence_level == "CONFIRMED"
    assert len(rec_strong.confidence_rationale) >= 2

    # Weak record: unresolvable wildcard
    rec_weak = DiscoveredSubdomainRecord(
        canonical_domain="bad.example.com",
        root_domain="example.com",
        subdomain_label="bad",
        sources=["otx"],
        source_details=[{"source_id": "otx", "confidence_weight": 0.80}],
        dns_validation_status="NON_RESOLVABLE",
        is_wildcard_associated=True,
    )
    scorer.score_single(rec_weak)
    assert rec_weak.confidence_score <= 0.35
    assert rec_weak.confidence_level in ("LOW", "INFERRED")


# =============================================================================
# 10. Central Subdomain Coordinator End-to-End Tests
# =============================================================================

@pytest.mark.asyncio
async def test_subdomain_coordinator_end_to_end():
    plan = EnumerationPlan(
        target="example.com",
        enabled_sources=["crtsh", "otx"],
        run_passive=True,
        run_active=False,
        validate_dns=True,
        filter_wildcards=True,
        persist_results=False,
    )

    mock_findings = [
        RawSubdomainFinding(
            raw_domain="web.example.com",
            source_id="crtsh",
            source_name="Certificate Transparency (crt.sh)",
            source_type=SubdomainSourceType.CERTIFICATE_TRANSPARENCY,
            confidence_weight=0.90,
        ),
        RawSubdomainFinding(
            raw_domain="api.example.com",
            source_id="otx",
            source_name="AlienVault OTX Passive DNS",
            source_type=SubdomainSourceType.PASSIVE_DNS,
            confidence_weight=0.85,
        ),
    ]

    mock_collector = MagicMock()
    mock_collector.collect = AsyncMock(return_value=mock_findings)

    with patch.dict(subdomain_coordinator._collector_instances, {"crtsh": mock_collector, "otx": mock_collector}):
        with patch.object(subdomain_coordinator.dns_validator, "validate_records", AsyncMock()):
            result = await subdomain_coordinator.enumerate(plan)

            assert result.target == "example.com"
            assert result.root_domain == "example.com"
            assert result.stats.unique_subdomains_count == 2
            assert result.stats.sources_successful == 2
            assert len(result.subdomains) == 2


# =============================================================================
# 11. CLI Subdomain Commands Tests
# =============================================================================

def test_cli_subdomain_commands():
    runner = CliRunner()

    # sources command
    r_src = runner.invoke(cli_app, ["subdomain", "sources", "--json"])
    assert r_src.exit_code == 0
    data_src = json.loads(r_src.output)
    assert isinstance(data_src, list)
    assert any(s["source_id"] == "crtsh" for s in data_src)

    # stats command
    with patch.object(subdomain_coordinator, "enumerate", AsyncMock()) as mock_enum:
        from reconx.core.subdomains.models import SubdomainEnumerationResult
        mock_enum.return_value = SubdomainEnumerationResult(
            target="example.com",
            root_domain="example.com",
            stats=EnumerationStatistics(target="example.com", root_domain="example.com", unique_subdomains_count=5),
            subdomains=[],
        )
        r_stats = runner.invoke(cli_app, ["subdomain", "stats", "example.com", "--json"])
        assert r_stats.exit_code == 0
        data_stats = json.loads(r_stats.output)
        assert data_stats["unique_subdomains_count"] == 5


# =============================================================================
# 12. REST API Subdomain Routes Tests
# =============================================================================

def test_api_subdomain_routes():
    client = TestClient(app)

    # GET /api/v1/subdomains/sources
    res_src = client.get("/api/v1/subdomains/sources")
    assert res_src.status_code == 200
    sources_body = res_src.json()
    assert isinstance(sources_body, list)
    assert any(s["source_id"] == "crtsh" for s in sources_body)

    # POST /api/v1/subdomains/enumerate
    with patch.object(subdomain_coordinator, "enumerate", AsyncMock()) as mock_enum:
        from reconx.core.subdomains.models import SubdomainEnumerationResult
        mock_enum.return_value = SubdomainEnumerationResult(
            target="example.com",
            root_domain="example.com",
            stats=EnumerationStatistics(target="example.com", root_domain="example.com", unique_subdomains_count=1),
            subdomains=[
                DiscoveredSubdomainRecord(
                    canonical_domain="api.example.com",
                    root_domain="example.com",
                    subdomain_label="api",
                    sources=["crt.sh"],
                )
            ],
        )

        res_enum = client.post("/api/v1/subdomains/enumerate", json={"target": "example.com"})
        assert res_enum.status_code == 200
        enum_body = res_enum.json()
        assert enum_body["target"] == "example.com"
        assert len(enum_body["subdomains"]) == 1
        assert enum_body["subdomains"][0]["canonical_domain"] == "api.example.com"
