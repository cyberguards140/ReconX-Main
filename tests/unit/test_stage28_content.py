"""Unit and Integration Tests for ReconX Stage 28: Content and Directory Discovery.

Tests candidate generation, wordlist management, response fingerprinting,
wildcard/soft-404 detection, response classification, directory hierarchy reconstruction,
cross-stage correlation, topology graph projection, CLI, REST API, anti-SSRF defenses,
and Dashboard V2 structural invariance.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch
import httpx
import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.content.adapters import NativeContentDiscoveryAdapter
from reconx.core.content.classifier import ContentResponseClassifier
from reconx.core.content.correlation import ContentCorrelationEngine
from reconx.core.content.fingerprint import ResponseFingerprinter
from reconx.core.content.graph import ContentGraphAdapter
from reconx.core.content.hierarchy import DirectoryHierarchyBuilder
from reconx.core.content.models import (
    ContentCandidate,
    ContentComparisonReport,
    ContentComparisonResult,
    ContentComparisonStatus,
    ContentDiscoveryConfig,
    ContentDiscoveryMode,
    ContentDiscoverySession,
    ContentObservation,
    ContentResource,
    ContentResourceCategory,
    DirectoryHierarchyNode,
    HttpResponseClassification,
    ResponseFingerprint,
    Soft404Evidence,
    WildcardConfidence,
    WildcardEvidence,
    WordlistMetadataRecord,
)
from reconx.core.content.service import (
    ContentDiscoveryService,
    content_discovery_service,
)
from reconx.core.content.wildcard import WildcardDetector
from reconx.core.topology.models import TopologyRelationshipType
from reconx.core.content.wordlist import (
    CandidateGenerator,
    ContentWordlistManager,
)

runner = CliRunner()
client = TestClient(fastapi_app)


# ---------------------------------------------------------------------------
# 1. Enums and Domain Model Instantiation Tests
# ---------------------------------------------------------------------------

def test_stage28_enums():
    assert ContentDiscoveryMode.DIRECTORY == "directory"
    assert ContentDiscoveryMode.FILE == "file"
    assert ContentDiscoveryMode.EXTENSION == "extension"
    assert ContentDiscoveryMode.KNOWN_RESOURCE == "known_resource"
    assert ContentDiscoveryMode.CUSTOM_CANDIDATE == "custom_candidate"

    assert HttpResponseClassification.ACCESSIBLE_PAGE == "accessible_page"
    assert HttpResponseClassification.ACCESSIBLE_DIRECTORY == "accessible_directory"
    assert HttpResponseClassification.ACCESSIBLE_FILE == "accessible_file"
    assert HttpResponseClassification.REDIRECT == "redirect"
    assert HttpResponseClassification.FORBIDDEN == "forbidden"
    assert HttpResponseClassification.AUTH_REQUIRED == "auth_required"
    assert HttpResponseClassification.NOT_FOUND == "not_found"
    assert HttpResponseClassification.RATE_LIMITED == "rate_limited"
    assert HttpResponseClassification.SERVER_ERROR == "server_error"
    assert HttpResponseClassification.SOFT_404 == "soft_404"
    assert HttpResponseClassification.WILDCARD_RESPONSE == "wildcard_response"

    assert ContentResourceCategory.HTML == "html"
    assert ContentResourceCategory.JAVASCRIPT == "javascript"
    assert ContentResourceCategory.CSS == "css"
    assert ContentResourceCategory.JSON == "json"
    assert ContentResourceCategory.XML == "xml"
    assert ContentResourceCategory.CONFIGURATION == "configuration"
    assert ContentResourceCategory.LOGIN_AUTH == "login_auth"
    assert ContentResourceCategory.ADMIN_PORTAL == "admin_portal"
    assert ContentResourceCategory.API_ENDPOINT == "api_endpoint"

    assert WildcardConfidence.CONFIRMED_WILDCARD == "confirmed_wildcard"
    assert WildcardConfidence.NO_WILDCARD == "no_wildcard"

    assert ContentComparisonStatus.NEWLY_OBSERVED == "newly_observed"
    assert ContentComparisonStatus.PREVIOUSLY_OBSERVED == "previously_observed"


def test_stage28_models_instantiation():
    cfg = ContentDiscoveryConfig(target="example.com")
    assert cfg.target == "example.com"
    assert cfg.discovery_mode == ContentDiscoveryMode.DIRECTORY
    assert cfg.max_candidates == 1000

    cand = ContentCandidate(
        candidate_id="c_1",
        path="/admin/",
        normalized_path="/admin/",
        discovery_mode=ContentDiscoveryMode.DIRECTORY,
        depth=1,
    )
    assert cand.candidate_id == "c_1"
    assert cand.depth == 1

    fp = ResponseFingerprint(
        status_code=200,
        content_type="text/html",
        content_length=1024,
        body_hash="abc123hash",
        page_title="Example Domain",
    )
    assert fp.status_code == 200
    assert fp.page_title == "Example Domain"

    obs = ContentObservation(
        observation_id="obs_1",
        session_id="sess_1",
        requested_url="https://example.com/admin/",
        normalized_url="https://example.com/admin/",
        path="/admin/",
        hostname="example.com",
        status_code=200,
        classification=HttpResponseClassification.ACCESSIBLE_DIRECTORY,
        resource_category=ContentResourceCategory.ADMIN_PORTAL,
    )
    assert obs.status_code == 200
    assert obs.classification == HttpResponseClassification.ACCESSIBLE_DIRECTORY


# ---------------------------------------------------------------------------
# 2. Wordlist & Candidate Generation Tests
# ---------------------------------------------------------------------------

def test_wordlist_manager_builtins():
    mgr = ContentWordlistManager()
    wordlists = mgr.list_wordlists()
    assert len(wordlists) >= 3

    dir_wl = mgr.get_wordlist("common_directories")
    assert dir_wl is not None
    assert dir_wl.is_builtin is True
    assert dir_wl.entry_count > 20

    words = mgr.resolve_words("common_directories", limit=10)
    assert len(words) == 10
    assert "admin" in words or "api" in words


def test_candidate_generator_bounded():
    mgr = ContentWordlistManager()
    cfg = ContentDiscoveryConfig(
        target="example.com",
        discovery_mode=ContentDiscoveryMode.DIRECTORY,
        wordlists=["common_directories"],
        max_candidates=50,
        max_depth=2,
    )
    candidates = CandidateGenerator.generate_candidates(cfg, mgr)
    assert len(candidates) <= 50
    assert all(c.normalized_path.startswith("/") for c in candidates)
    # Check that double slashes are avoided
    assert all("//" not in c.normalized_path for c in candidates)


def test_candidate_generator_extensions():
    mgr = ContentWordlistManager()
    cfg = ContentDiscoveryConfig(
        target="example.com",
        discovery_mode=ContentDiscoveryMode.EXTENSION,
        wordlists=["common_directories"],
        custom_extensions=["php", "html"],
        max_candidates=30,
    )
    candidates = CandidateGenerator.generate_candidates(cfg, mgr)
    assert len(candidates) <= 30
    has_ext = any(c.path.endswith(".php") or c.path.endswith(".html") for c in candidates)
    assert has_ext is True


# ---------------------------------------------------------------------------
# 3. Response Fingerprinting & Similarity Tests
# ---------------------------------------------------------------------------

def test_response_fingerprinter():
    body = b"<html><head><title>Admin Console</title></head><body><h1>Welcome</h1></body></html>"
    headers = {
        "Content-Type": "text/html; charset=utf-8",
        "Server": "nginx/1.24",
        "Date": "Sat, 21 Nov 2026 12:00:00 GMT",  # Volatile
        "Set-Cookie": "session=xyz123",            # Volatile
    }

    fp = ResponseFingerprinter.compute_fingerprint(200, headers, body)
    assert fp.status_code == 200
    assert fp.content_type == "text/html"
    assert fp.page_title == "Admin Console"
    assert fp.server_header == "nginx/1.24"
    assert fp.body_hash != ""

    # Test similarity with identical fingerprint
    sim_exact = ResponseFingerprinter.calculate_similarity(fp, fp)
    assert sim_exact >= 0.99

    # Test similarity with different status code
    fp_404 = ResponseFingerprint(status_code=404, content_type="text/html", body_hash="diffhash")
    sim_diff = ResponseFingerprinter.calculate_similarity(fp, fp_404)
    assert sim_diff < 0.5


# ---------------------------------------------------------------------------
# 4. Wildcard and Soft-404 Detection Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_wildcard_detector_no_wildcard_mocked():
    class Mock404Response:
        status_code = 404
        headers = {"content-type": "text/html"}
        content = b"<html><head><title>404 Not Found</title></head><body>Not found</body></html>"
        text = "<html><head><title>404 Not Found</title></head><body>Not found</body></html>"

    with patch("httpx.AsyncClient.get", return_value=Mock404Response()):
        async with httpx.AsyncClient() as client:
            wc_ev, soft_ev, fp = await WildcardDetector.evaluate_target("https://example.com", client)

    assert wc_ev.detected_confidence == WildcardConfidence.NO_WILDCARD
    assert soft_ev is None
    assert fp is None


@pytest.mark.asyncio
async def test_wildcard_detector_confirmed_wildcard_mocked():
    class Mock200WildcardResponse:
        status_code = 200
        headers = {"content-type": "text/html"}
        content = b"<html><head><title>Catch-All Portal</title></head><body>Welcome to Portal</body></html>"
        text = "<html><head><title>Catch-All Portal</title></head><body>Welcome to Portal</body></html>"

    with patch("httpx.AsyncClient.get", return_value=Mock200WildcardResponse()):
        async with httpx.AsyncClient() as client:
            wc_ev, soft_ev, fp = await WildcardDetector.evaluate_target("https://example.com", client)

    assert wc_ev.detected_confidence == WildcardConfidence.CONFIRMED_WILDCARD
    assert soft_ev is not None
    assert fp is not None
    assert fp.status_code == 200


# ---------------------------------------------------------------------------
# 5. Response Classification & Categorization Tests
# ---------------------------------------------------------------------------

def test_response_classifier():
    c = ContentResponseClassifier.classify_response

    assert c(200, "/index.html", 100, "text/html") == HttpResponseClassification.ACCESSIBLE_PAGE
    assert c(200, "/admin/", 500, "text/html") == HttpResponseClassification.ACCESSIBLE_DIRECTORY
    assert c(200, "/favicon.ico", 1024, "image/x-icon") == HttpResponseClassification.ACCESSIBLE_FILE
    assert c(301, "/old", 0, "") == HttpResponseClassification.REDIRECT
    assert c(403, "/secret", 200, "text/html") == HttpResponseClassification.FORBIDDEN
    assert c(401, "/auth", 150, "text/html") == HttpResponseClassification.AUTH_REQUIRED
    assert c(404, "/notfound", 200, "text/html") == HttpResponseClassification.NOT_FOUND
    assert c(429, "/rate", 50, "text/plain") == HttpResponseClassification.RATE_LIMITED
    assert c(500, "/error", 200, "text/html") == HttpResponseClassification.SERVER_ERROR
    assert c(200, "/missing", 200, "text/html", is_soft_404=True) == HttpResponseClassification.SOFT_404
    assert c(200, "/wildcard", 200, "text/html", is_wildcard=True) == HttpResponseClassification.WILDCARD_RESPONSE


def test_resource_categorizer():
    r = ContentResponseClassifier.categorize_resource

    assert r("/bundle.js") == ContentResourceCategory.JAVASCRIPT
    assert r("/style.css") == ContentResourceCategory.CSS
    assert r("/bundle.js.map") == ContentResourceCategory.SOURCE_MAP
    assert r("/logo.png") == ContentResourceCategory.IMAGE
    assert r("/font.woff2") == ContentResourceCategory.FONT
    assert r("/video.mp4") == ContentResourceCategory.MEDIA
    assert r("/backup.zip") == ContentResourceCategory.ARCHIVE
    assert r("/.env") == ContentResourceCategory.CONFIGURATION
    assert r("/api/v1/users") == ContentResourceCategory.API_ENDPOINT
    assert r("/auth/login") == ContentResourceCategory.LOGIN_AUTH
    assert r("/admin/dashboard") == ContentResourceCategory.ADMIN_PORTAL
    assert r("/data.json") == ContentResourceCategory.JSON
    assert r("/sitemap.xml") == ContentResourceCategory.XML
    assert r("/report.pdf") == ContentResourceCategory.DOCUMENT


# ---------------------------------------------------------------------------
# 6. Directory Hierarchy Reconstruction Tests
# ---------------------------------------------------------------------------

def test_directory_hierarchy_builder():
    obs = [
        ContentObservation(
            observation_id="o1", session_id="s1", requested_url="https://example.com/admin/",
            normalized_url="https://example.com/admin/", path="/admin/", hostname="example.com",
            status_code=200, classification=HttpResponseClassification.ACCESSIBLE_DIRECTORY,
            resource_category=ContentResourceCategory.ADMIN_PORTAL,
        ),
        ContentObservation(
            observation_id="o2", session_id="s1", requested_url="https://example.com/admin/users/",
            normalized_url="https://example.com/admin/users/", path="/admin/users/", hostname="example.com",
            status_code=200, classification=HttpResponseClassification.ACCESSIBLE_DIRECTORY,
            resource_category=ContentResourceCategory.ADMIN_PORTAL,
        ),
        ContentObservation(
            observation_id="o3", session_id="s1", requested_url="https://example.com/admin/users/list.php",
            normalized_url="https://example.com/admin/users/list.php", path="/admin/users/list.php", hostname="example.com",
            status_code=200, classification=HttpResponseClassification.ACCESSIBLE_PAGE,
            resource_category=ContentResourceCategory.HTML,
        ),
        ContentObservation(
            observation_id="o4", session_id="s1", requested_url="https://example.com/static/app.css",
            normalized_url="https://example.com/static/app.css", path="/static/app.css", hostname="example.com",
            status_code=200, classification=HttpResponseClassification.ACCESSIBLE_FILE,
            resource_category=ContentResourceCategory.CSS,
        ),
    ]

    tree = DirectoryHierarchyBuilder.build_tree(obs)
    assert tree.path == "/"
    assert tree.direct_children_count >= 2
    assert "admin" in tree.children
    assert "static" in tree.children
    assert "users" in tree.children["admin"].children
    assert "list.php" in tree.children["admin"].children["users"].children
    assert tree.total_descendants_count >= 4


# ---------------------------------------------------------------------------
# 7. Cross-Stage Content Correlation Tests
# ---------------------------------------------------------------------------

def test_content_correlation_engine():
    obs = [
        ContentObservation(
            observation_id="o1", session_id="s1", requested_url="https://example.com/new_unlinked",
            normalized_url="https://example.com/new_unlinked", path="/new_unlinked", hostname="example.com",
            status_code=200, classification=HttpResponseClassification.ACCESSIBLE_PAGE,
            resource_category=ContentResourceCategory.HTML,
        ),
    ]

    report = ContentCorrelationEngine.compare_observations(
        session_id="s1",
        target="example.com",
        observations=obs,
    )

    assert report.total_content_discovered == 1
    assert len(report.comparisons) == 1
    assert report.comparisons[0].comparison_status == ContentComparisonStatus.NEWLY_OBSERVED


# ---------------------------------------------------------------------------
# 8. Topology Graph Projection Tests
# ---------------------------------------------------------------------------

def test_content_graph_adapter():
    fp = ResponseFingerprint(status_code=200, body_hash="1122334455667788")
    obs = [
        ContentObservation(
            observation_id="o1", session_id="s1", requested_url="https://example.com/login",
            normalized_url="https://example.com/login", path="/login", hostname="example.com",
            status_code=200, response_fingerprint=fp,
            classification=HttpResponseClassification.ACCESSIBLE_PAGE,
            resource_category=ContentResourceCategory.LOGIN_AUTH,
            final_url="https://example.com/dashboard",
        )
    ]

    nodes, edges = ContentGraphAdapter.project_to_topology("example.com", obs)
    assert len(nodes) >= 3  # Host, login resource, dashboard resource, fingerprint
    assert any(n.entity_type == "CONTENT_RESOURCE" for n in nodes)
    assert any(e.relationship_type == TopologyRelationshipType.SUBDOMAIN_TO_HOSTNAME for e in edges)


# ---------------------------------------------------------------------------
# 9. Content Discovery Service Tests
# ---------------------------------------------------------------------------

def test_service_profiles():
    profiles = content_discovery_service.get_profiles()
    assert len(profiles) >= 10
    assert "conservative_discovery" in profiles
    assert "standard_discovery" in profiles
    assert "extended_discovery" in profiles
    assert "file_focused_discovery" in profiles
    assert "directory_focused_discovery" in profiles

    cfg = content_discovery_service.create_config_from_profile("example.com", "file_focused_discovery")
    assert cfg.target == "example.com"
    assert cfg.discovery_mode == ContentDiscoveryMode.FILE


@pytest.mark.asyncio
async def test_service_discover_content_mocked():
    cfg = ContentDiscoveryConfig(
        target="example.com",
        discovery_mode=ContentDiscoveryMode.DIRECTORY,
        max_candidates=10,
    )

    class MockResp:
        status_code = 200
        headers = {"content-type": "text/html"}
        content = b"<html><head><title>Admin</title></head><body>OK</body></html>"
        text = "<html><head><title>Admin</title></head><body>OK</body></html>"
        url = "https://example.com/admin/"
        history = []

    with patch("httpx.AsyncClient.request", return_value=MockResp()), \
         patch("reconx.core.content.wildcard.WildcardDetector.evaluate_target", return_value=(WildcardEvidence(target="example.com", detected_confidence=WildcardConfidence.NO_WILDCARD), None, None)):
        session = await content_discovery_service.discover_content(cfg)

    assert session.status == "completed"
    assert session.candidates_generated > 0
    assert session.requests_sent > 0

    resources = content_discovery_service.get_resources(session.session_id)
    assert len(resources) > 0

    hierarchy = content_discovery_service.get_hierarchy(session.session_id)
    assert hierarchy is not None

    export_json = content_discovery_service.export_results(session.session_id, "json")
    assert "session" in export_json
    assert "resources" in export_json

    export_md = content_discovery_service.export_results(session.session_id, "markdown")
    assert "# ReconX Content Discovery Report" in export_md


# ---------------------------------------------------------------------------
# 10. CLI Command Verification Tests
# ---------------------------------------------------------------------------

def test_cli_profiles():
    result = runner.invoke(cli_app, ["content", "profiles"])
    assert result.exit_code == 0
    assert "standard_discovery" in result.output.lower() or "standard" in result.output.lower()


def test_cli_wordlists():
    result = runner.invoke(cli_app, ["content", "wordlists"])
    assert result.exit_code == 0
    assert "common_directories" in result.output.lower() or "curated" in result.output.lower()


def test_cli_discover_mocked():
    with patch("reconx.core.content.service.content_discovery_service.discover_content") as mock_disc:
        mock_session = ContentDiscoverySession(
            session_id="cont_test_1",
            target="example.com",
            config=ContentDiscoveryConfig(target="example.com"),
            status="completed",
            candidates_generated=25,
            requests_sent=25,
            resources_discovered=5,
        )
        mock_disc.return_value = mock_session
        result = runner.invoke(cli_app, ["content", "discover", "example.com", "--max-candidates", "25"])
        assert result.exit_code == 0
        assert "completed" in result.output.lower() or "cont_test_1" in result.output.lower()


# ---------------------------------------------------------------------------
# 11. API Endpoint Verification Tests
# ---------------------------------------------------------------------------

def test_api_content_profiles():
    resp = client.get("/api/v1/content/profiles")
    assert resp.status_code == 200
    data = resp.json()
    assert "standard_discovery" in data


def test_api_content_wordlists():
    resp = client.get("/api/v1/content/wordlists")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 3


def test_api_content_session_not_found():
    resp = client.get("/api/v1/content/sessions/nonexistent_session_123")
    assert resp.status_code == 404


def test_api_content_discover_mocked():
    with patch("reconx.core.content.service.content_discovery_service.discover_content") as mock_disc:
        mock_session = ContentDiscoverySession(
            session_id="cont_api_test",
            target="example.com",
            config=ContentDiscoveryConfig(target="example.com"),
            status="completed",
            candidates_generated=10,
            requests_sent=10,
            resources_discovered=2,
        )
        mock_disc.return_value = mock_session

        resp = client.post(
            "/api/v1/content/discover",
            json={"target": "example.com", "profile": "conservative_discovery"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["session_id"] == "cont_api_test"
        assert data["status"] == "completed"


# ---------------------------------------------------------------------------
# 12. Security & Anti-SSRF Protection Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_anti_ssrf_protection_stage28():
    service = ContentDiscoveryService()
    # Test local loopback target
    cfg_loopback = ContentDiscoveryConfig(target="127.0.0.1", allow_private=False)
    session = await service.discover_content(cfg_loopback)
    assert session.status == "failed"
    assert any("ssrf" in err.lower() or "rejected" in err.lower() for err in session.errors)

    # Test cloud metadata target
    cfg_cloud = ContentDiscoveryConfig(target="169.254.169.254", allow_private=False)
    session_cloud = await service.discover_content(cfg_cloud)
    assert session_cloud.status == "failed"
    assert any("ssrf" in err.lower() or "rejected" in err.lower() for err in session_cloud.errors)


# ---------------------------------------------------------------------------
# 13. Dashboard V2 Structural Invariance Tests
# ---------------------------------------------------------------------------

def test_dashboard_v2_invariance_stage28():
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
    assert 'id="categoryToolsContainer"' in html
