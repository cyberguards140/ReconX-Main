"""ReconX Stage 27 Unit & Integration Test Suite.

Exhaustive verification of historical URL normalization, CDX urlkey parsing,
public archive source adapters (Wayback Machine, Common Crawl, urlscan, OTX),
resource classification, query parameter redaction, temporal aggregation,
current-vs-historical comparisons, topology relationship graph integration,
CLI commands, REST API, anti-SSRF security boundaries, and Dashboard V2 layout invariance.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import httpx
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.archive import app as archive_cli_app
from reconx.core.archive.classifier import HistoricalResourceClassifier
from reconx.core.archive.comparison import HistoricalComparisonEngine
from reconx.core.archive.graph import HistoricalGraphAdapter
from reconx.core.archive.models import (
    ArchiveDiscoveryConfig,
    ArchiveDiscoverySession,
    ArchiveSourceId,
    ArchiveSourceMetadata,
    HistoricalComparisonResult,
    HistoricalObservation,
    HistoricalQueryParameter,
    HistoricalRecord,
    HistoricalResourceCategory,
    HistoricalUrlSummary,
    QueryMatchType,
    SourceHealthStatus,
    TemporalComparisonReport,
    TemporalComparisonStatus,
)
from reconx.core.archive.normalizer import ArchiveUrlNormalizer
from reconx.core.archive.params import QueryParameterAnalyzer
from reconx.core.archive.service import HistoricalIntelligenceService, archive_service
from reconx.core.archive.sources.commoncrawl import CommonCrawlAdapter
from reconx.core.archive.sources.otx import AlienVaultOtxAdapter
from reconx.core.archive.sources.urlscan import UrlscanAdapter
from reconx.core.archive.sources.wayback import WaybackMachineAdapter
from reconx.core.archive.temporal import TemporalProcessor

runner = CliRunner()
client = TestClient(fastapi_app)


# ---------------------------------------------------------------------------
# 1. Models & Enums Tests
# ---------------------------------------------------------------------------

def test_stage27_enums():
    assert ArchiveSourceId.WAYBACK.value == "wayback"
    assert ArchiveSourceId.COMMON_CRAWL.value == "common_crawl"
    assert ArchiveSourceId.URLSCAN.value == "urlscan"
    assert ArchiveSourceId.ALIENVAULT_OTX.value == "alienvault_otx"

    assert HistoricalResourceCategory.HTML_PAGE.value == "html_page"
    assert HistoricalResourceCategory.JAVASCRIPT.value == "javascript"
    assert HistoricalResourceCategory.API_ENDPOINT.value == "api_endpoint"
    assert HistoricalResourceCategory.SOURCE_MAP.value == "source_map"
    assert HistoricalResourceCategory.LOGIN_AUTH.value == "login_auth"
    assert HistoricalResourceCategory.ADMIN_PORTAL.value == "admin_portal"

    assert TemporalComparisonStatus.HISTORICAL_ONLY.value == "historical_only"
    assert TemporalComparisonStatus.CURRENTLY_OBSERVED_ONLY.value == "currently_observed_only"
    assert TemporalComparisonStatus.STATUS_DIFFERS.value == "status_differs"


def test_stage27_models_instantiation():
    rec = HistoricalRecord(
        record_id="rec_1",
        source_id=ArchiveSourceId.WAYBACK,
        raw_url="http://example.com/api/v1/users",
        normalized_url="http://example.com/api/v1/users",
        canonical_hash="hash123",
        hostname="example.com",
        path="/api/v1/users",
        http_status=200,
        mime_type="application/json",
        resource_category=HistoricalResourceCategory.API_ENDPOINT,
    )
    assert rec.record_id == "rec_1"
    assert rec.http_status == 200
    assert rec.resource_category == HistoricalResourceCategory.API_ENDPOINT


# ---------------------------------------------------------------------------
# 2. Archive URL Normalization & CDX Key Parsing Tests
# ---------------------------------------------------------------------------

def test_cdx_urlkey_parsing():
    raw_key = "com,example)/path/to/resource?ref=web"
    url = ArchiveUrlNormalizer.parse_cdx_urlkey(raw_key)
    assert url == "https://example.com/path/to/resource?ref=web"

    raw_sub = "org,sub.target)/api/v2/items"
    url_sub = ArchiveUrlNormalizer.parse_cdx_urlkey(raw_sub)
    assert url_sub == "https://sub.target.org/api/v2/items"


def test_normalize_record_url():
    raw = "http://EXAMPLE.COM:80/path/./to/../to/resource?b=2&a=1#section"
    raw_clean, norm, c_hash, host, path, q = ArchiveUrlNormalizer.normalize_record_url(raw)

    assert host == "example.com"
    assert path == "/path/to/resource"
    assert "a=1" in (q or "")
    assert len(c_hash) == 16


# ---------------------------------------------------------------------------
# 3. Resource Classification Tests
# ---------------------------------------------------------------------------

def test_resource_classification():
    c = HistoricalResourceClassifier.classify

    assert c("https://example.com/app.bundle.js", "/app.bundle.js") == HistoricalResourceCategory.JAVASCRIPT
    assert c("https://example.com/style.css", "/style.css") == HistoricalResourceCategory.CSS
    assert c("https://example.com/bundle.js.map", "/bundle.js.map") == HistoricalResourceCategory.SOURCE_MAP
    assert c("https://example.com/logo.png", "/logo.png") == HistoricalResourceCategory.IMAGE
    assert c("https://example.com/font.woff2", "/font.woff2") == HistoricalResourceCategory.FONT
    assert c("https://example.com/annual_report.pdf", "/annual_report.pdf") == HistoricalResourceCategory.PDF
    assert c("https://example.com/api/v1/customers", "/api/v1/customers") == HistoricalResourceCategory.API_ENDPOINT
    assert c("https://example.com/swagger.json", "/swagger.json") == HistoricalResourceCategory.JSON_XML
    assert c("https://example.com/.env", "/.env") == HistoricalResourceCategory.CONFIGURATION
    assert c("https://example.com/auth/login", "/auth/login") == HistoricalResourceCategory.LOGIN_AUTH
    assert c("https://example.com/admin/dashboard", "/admin/dashboard") == HistoricalResourceCategory.ADMIN_PORTAL
    assert c("https://example.com/docs/api", "/docs/api") == HistoricalResourceCategory.DOCUMENTATION
    assert c("https://example.com/index.html", "/index.html") == HistoricalResourceCategory.HTML_PAGE
    assert c("https://example.com/about/", "/about/") == HistoricalResourceCategory.HTML_PAGE


# ---------------------------------------------------------------------------
# 4. Query Parameter Intelligence & Redaction Tests
# ---------------------------------------------------------------------------

def test_query_parameter_analyzer():
    analyzer = QueryParameterAnalyzer(redact_values=True)
    qs = "username=john&api_key=SECRET_TOKEN_9999&page=2&auth_token=JWT_HEADER.PAYLOAD.SIG"
    params = analyzer.process_query_string(qs, "/api/data")

    assert len(params) == 4
    param_map = {p.param_name: p for p in params}

    # Verify non-sensitive parameter preserved
    assert param_map["page"].is_sensitive is False
    assert param_map["page"].example_value == "2"

    # Verify sensitive parameter redacted
    assert param_map["api_key"].is_sensitive is True
    assert "[REDACTED_SECRET_" in param_map["api_key"].example_value
    assert "SECRET_TOKEN_9999" not in param_map["api_key"].example_value

    assert param_map["auth_token"].is_sensitive is True
    assert "[REDACTED_SECRET_" in param_map["auth_token"].example_value
    assert "JWT_HEADER" not in param_map["auth_token"].example_value


# ---------------------------------------------------------------------------
# 5. Temporal Observation Processor Tests
# ---------------------------------------------------------------------------

def test_temporal_processor_aggregation():
    dt1 = datetime(2021, 5, 1, 10, 0, 0, tzinfo=timezone.utc)
    dt2 = datetime(2023, 8, 15, 14, 30, 0, tzinfo=timezone.utc)

    recs = [
        HistoricalRecord(
            record_id="r1", source_id=ArchiveSourceId.WAYBACK, raw_url="http://example.com/api",
            normalized_url="http://example.com/api", canonical_hash="h1", hostname="example.com",
            path="/api", capture_timestamp=dt1, raw_timestamp_str="20210501100000", http_status=200,
            mime_type="application/json", content_digest="sha1_A",
        ),
        HistoricalRecord(
            record_id="r2", source_id=ArchiveSourceId.COMMON_CRAWL, raw_url="https://example.com/api",
            normalized_url="http://example.com/api", canonical_hash="h1", hostname="example.com",
            path="/api", capture_timestamp=dt2, raw_timestamp_str="20230815143000", http_status=404,
            mime_type="text/html", content_digest="sha1_B",
        ),
    ]

    summaries = TemporalProcessor.aggregate_records(recs)
    assert len(summaries) == 1
    s = summaries[0]

    assert s.canonical_hash == "h1"
    assert s.first_observed == dt1
    assert s.last_observed == dt2
    assert s.total_observations == 2
    assert s.distinct_captures == 2
    assert ArchiveSourceId.WAYBACK in s.sources_observed
    assert ArchiveSourceId.COMMON_CRAWL in s.sources_observed
    assert s.status_sequence == [200, 404]
    assert s.mime_sequence == ["application/json", "text/html"]
    assert s.digest_sequence == ["sha1_A", "sha1_B"]


# ---------------------------------------------------------------------------
# 6. Public Archive Adapters Tests (Mocked)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_wayback_adapter_mocked():
    adapter = WaybackMachineAdapter()
    meta = adapter.get_metadata()
    assert meta.source_id == ArchiveSourceId.WAYBACK
    assert meta.health_status == SourceHealthStatus.OPERATIONAL

    mock_cdx_data = [
        ["original", "timestamp", "mimetype", "statuscode", "digest", "length"],
        ["https://example.com/index.html", "20220101120000", "text/html", "200", "DIGEST1", "1024"],
        ["https://example.com/api/v1/config", "20230601083000", "application/json", "200", "DIGEST2", "512"],
    ]

    class MockResponse:
        status_code = 200
        def json(self):
            return mock_cdx_data

    cfg = ArchiveDiscoveryConfig(target="example.com", limit_per_source=10)
    with patch("httpx.AsyncClient.get", return_value=MockResponse()):
        async with httpx.AsyncClient() as client:
            records = await adapter.query_records(cfg, client)

        assert len(records) == 2
        assert records[0].normalized_url == "https://example.com/index.html"
        assert records[0].http_status == 200
        assert records[1].resource_category == HistoricalResourceCategory.API_ENDPOINT


@pytest.mark.asyncio
async def test_commoncrawl_adapter_mocked():
    adapter = CommonCrawlAdapter()
    meta = adapter.get_metadata()
    assert meta.source_id == ArchiveSourceId.COMMON_CRAWL

    jsonl_text = (
        '{"url": "https://example.com/robots.txt", "timestamp": "20230501100000", "status": "200", "mime": "text/plain", "digest": "SHA1", "filename": "warc.gz", "offset": 100, "length": 200}\n'
        '{"url": "https://example.com/app.js", "timestamp": "20230501100500", "status": "200", "mime": "application/javascript", "digest": "SHA2", "filename": "warc.gz", "offset": 300, "length": 400}\n'
    )

    class MockResponse:
        status_code = 200
        text = jsonl_text
        def json(self):
            return [{"id": "CC-MAIN-2024-51", "cdx-api": "https://index.commoncrawl.org/CC-MAIN-2024-51-index"}]

    cfg = ArchiveDiscoveryConfig(target="example.com", limit_per_source=10)
    with patch("httpx.AsyncClient.get", return_value=MockResponse()):
        async with httpx.AsyncClient() as client:
            records = await adapter.query_records(cfg, client)

        assert len(records) == 2
        assert any("/app.js" in r.normalized_url for r in records)
        assert any(r.resource_category == HistoricalResourceCategory.JAVASCRIPT for r in records)


@pytest.mark.asyncio
async def test_urlscan_adapter_mocked():
    adapter = UrlscanAdapter()
    mock_data = {
        "results": [
            {
                "page": {"url": "https://example.com/login", "status": 200, "mimeType": "text/html"},
                "task": {"time": "2024-01-15T10:00:00.000Z"},
            }
        ]
    }
    class MockResponse:
        status_code = 200
        def json(self):
            return mock_data

    cfg = ArchiveDiscoveryConfig(target="example.com", limit_per_source=5)
    with patch("httpx.AsyncClient.get", return_value=MockResponse()):
        async with httpx.AsyncClient() as client:
            records = await adapter.query_records(cfg, client)

        assert len(records) == 1
        assert records[0].resource_category == HistoricalResourceCategory.LOGIN_AUTH


@pytest.mark.asyncio
async def test_otx_adapter_mocked():
    adapter = AlienVaultOtxAdapter()
    mock_data = {
        "url_list": [
            {"url": "https://example.com/admin/portal", "httpcode": 200, "date": "2023-11-20T12:00:00"}
        ]
    }
    class MockResponse:
        status_code = 200
        def json(self):
            return mock_data

    cfg = ArchiveDiscoveryConfig(target="example.com", limit_per_source=5)
    with patch("httpx.AsyncClient.get", return_value=MockResponse()):
        async with httpx.AsyncClient() as client:
            records = await adapter.query_records(cfg, client)

        assert len(records) == 1
        assert records[0].resource_category == HistoricalResourceCategory.ADMIN_PORTAL


# ---------------------------------------------------------------------------
# 7. Comparison Engine Tests
# ---------------------------------------------------------------------------

def test_historical_comparison_engine():
    dt = datetime(2022, 1, 1, tzinfo=timezone.utc)
    hist_summaries = [
        HistoricalUrlSummary(
            normalized_url="https://example.com/active-page",
            canonical_hash="h1", hostname="example.com", path="/active-page",
            first_observed=dt, last_observed=dt, total_observations=1,
            status_sequence=[200], mime_sequence=["text/html"],
        ),
        HistoricalUrlSummary(
            normalized_url="https://example.com/deprecated-api",
            canonical_hash="h2", hostname="example.com", path="/deprecated-api",
            first_observed=dt, last_observed=dt, total_observations=1,
            status_sequence=[200], mime_sequence=["application/json"],
        ),
        HistoricalUrlSummary(
            normalized_url="https://example.com/modified-status",
            canonical_hash="h3", hostname="example.com", path="/modified-status",
            first_observed=dt, last_observed=dt, total_observations=1,
            status_sequence=[200], mime_sequence=["text/html"],
        ),
    ]

    live_crawl_records = [
        {"normalized_url": "https://example.com/active-page", "status_code": 200, "content_type": "text/html"},
        {"normalized_url": "https://example.com/modified-status", "status_code": 404, "content_type": "text/html"},
        {"normalized_url": "https://example.com/new-feature-2026", "status_code": 200, "content_type": "text/html"},
    ]

    report = HistoricalComparisonEngine.compare_observations(
        session_id="test_comp_sess",
        target="example.com",
        historical_summaries=hist_summaries,
        current_live_urls=live_crawl_records,
    )

    assert report.historical_total == 3
    assert report.current_total == 3
    assert report.historical_only_count == 1  # /deprecated-api
    assert report.currently_observed_only_count == 1  # /new-feature-2026
    assert report.observed_both_count == 1  # /active-page
    assert report.drift_count == 1  # /modified-status (200 -> 404)


# ---------------------------------------------------------------------------
# 8. Topology Graph Integration Tests
# ---------------------------------------------------------------------------

def test_historical_graph_adapter():
    dt = datetime(2023, 1, 1, tzinfo=timezone.utc)
    summaries = [
        HistoricalUrlSummary(
            normalized_url="https://example.com/test",
            canonical_hash="can1", hostname="example.com", path="/test",
            first_observed=dt, last_observed=dt, total_observations=3,
            resource_category=HistoricalResourceCategory.HTML_PAGE,
        )
    ]
    edges_created = HistoricalGraphAdapter.integrate_historical_summaries(summaries, target_domain="example.com")
    assert edges_created >= 1


# ---------------------------------------------------------------------------
# 9. Master Historical Intelligence Service Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_service_profiles():
    service = HistoricalIntelligenceService()
    profiles = service.get_profiles()
    assert "standard_archive_discovery" in profiles
    assert "wayback_deep_recon" in profiles
    assert "commoncrawl_temporal_index" in profiles
    assert "api_endpoint_harvesting" in profiles
    assert "historical_js_css_discovery" in profiles

    cfg = service.create_config_from_profile("example.com", "wayback_deep_recon")
    assert cfg.target == "example.com"
    assert ArchiveSourceId.WAYBACK in cfg.sources


@pytest.mark.asyncio
async def test_service_discover_urls_mocked():
    service = HistoricalIntelligenceService()
    cfg = ArchiveDiscoveryConfig(
        target="example.com",
        sources=[ArchiveSourceId.WAYBACK],
        limit_per_source=5,
    )

    mock_record = HistoricalRecord(
        record_id="r_mock", source_id=ArchiveSourceId.WAYBACK,
        raw_url="https://example.com/api/test", normalized_url="https://example.com/api/test",
        canonical_hash="hash_mock", hostname="example.com", path="/api/test",
        capture_timestamp=datetime.now(timezone.utc), raw_timestamp_str="20230101000000",
        http_status=200, mime_type="application/json",
        resource_category=HistoricalResourceCategory.API_ENDPOINT,
    )

    with patch.object(service._adapters[ArchiveSourceId.WAYBACK], "query_records", new=AsyncMock(return_value=[mock_record])):
        session = await service.discover_urls(cfg)

        assert session.status == "completed"
        assert session.total_records_ingested == 1
        assert session.unique_urls_discovered == 1

        summaries = service.get_summaries(session.session_id)
        assert len(summaries) == 1
        assert summaries[0].normalized_url == "https://example.com/api/test"

        # Export formats test
        json_exp = service.export_session(session.session_id, "json")
        assert "session" in json_exp

        csv_exp = service.export_session(session.session_id, "csv")
        assert "normalized_url" in csv_exp

        md_exp = service.export_session(session.session_id, "markdown")
        assert "# ReconX Historical Web Archive Intelligence Report" in md_exp


# ---------------------------------------------------------------------------
# 10. CLI Command Verification Tests
# ---------------------------------------------------------------------------

def test_cli_profiles():
    result = runner.invoke(archive_cli_app, ["profiles"])
    assert result.exit_code == 0
    assert "standard_arc" in result.output.lower()


def test_cli_sources():
    result = runner.invoke(archive_cli_app, ["sources"])
    assert result.exit_code == 0
    assert "wayback" in result.output.lower()
    assert "common" in result.output.lower()


def test_cli_discover_mocked():
    fake_session = ArchiveDiscoverySession(
        session_id="hist_cli_test",
        target="example.com",
        config=ArchiveDiscoveryConfig(target="example.com"),
        status="completed",
        total_records_ingested=10,
        unique_urls_discovered=5,
    )
    with patch.object(archive_service, "discover_urls", new=AsyncMock(return_value=fake_session)), \
         patch.object(archive_service, "get_summaries", return_value=[]):
        result = runner.invoke(archive_cli_app, ["discover", "example.com"])
        assert result.exit_code == 0
        assert "Historical Web Archive Intelligence Summary" in result.output


def test_cli_params_mocked():
    fake_param = HistoricalQueryParameter(
        param_name="api_key",
        occurrence_count=5,
        example_value="[REDACTED_SECRET]",
        is_sensitive=True,
    )
    with patch.object(archive_service, "get_parameters", return_value=[fake_param]):
        result = runner.invoke(archive_cli_app, ["params", "fake_session_id"])
        assert result.exit_code == 0
        assert "api_key" in result.output
        assert "YES" in result.output


# ---------------------------------------------------------------------------
# 11. REST API Router Tests
# ---------------------------------------------------------------------------

def test_api_archive_profiles():
    resp = client.get("/api/v1/archive/profiles")
    assert resp.status_code == 200
    data = resp.json()
    assert "standard_archive_discovery" in data
    assert "wayback_deep_recon" in data


def test_api_archive_sources():
    resp = client.get("/api/v1/archive/sources")
    assert resp.status_code == 200
    data = resp.json()
    assert any(s["source_id"] == "wayback" for s in data)


def test_api_archive_discover_mocked():
    fake_session = ArchiveDiscoverySession(
        session_id="hist_api_test",
        target="example.com",
        config=ArchiveDiscoveryConfig(target="example.com"),
        status="completed",
        total_records_ingested=8,
        unique_urls_discovered=4,
    )
    with patch.object(archive_service, "discover_urls", new=AsyncMock(return_value=fake_session)):
        resp = client.post("/api/v1/archive/discover", json={"target": "example.com", "limit_per_source": 10})
        assert resp.status_code == 200
        data = resp.json()
        assert data["session_id"] == "hist_api_test"
        assert data["status"] == "completed"


def test_api_archive_session_not_found():
    resp = client.get("/api/v1/archive/session/non_existent_id")
    assert resp.status_code == 404


def test_api_archive_compare_not_found():
    resp = client.post("/api/v1/archive/compare", json={"session_id": "non_existent_id"})
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# 12. Security & Anti-SSRF Protections
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_anti_ssrf_protection():
    service = HistoricalIntelligenceService()
    # RFC 1918 private address
    cfg = ArchiveDiscoveryConfig(target="http://192.168.1.1", allow_private=False)
    session = await service.discover_urls(cfg)
    assert session.status == "failed"
    assert any("rejected by scope" in err.lower() for err in session.errors)


# ---------------------------------------------------------------------------
# 13. Dashboard V2 Layout Invariance Tests
# ---------------------------------------------------------------------------

def test_dashboard_v2_invariance_stage27():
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
    assert "categoryToolsContainer" in html or "renderToolsForCategory" in html
