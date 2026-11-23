"""Unit and Integration Tests for ReconX Stage 30: Web Application Structure Mapping.

Tests application boundary identification, page inventories, URL path hierarchies,
resource relationship extraction, JavaScript/route integration, API reference mapping,
form metadata capture, component & architecture classification, topology graph projection,
snapshot differential comparisons, CLI commands, REST API endpoints, anti-SSRF defenses,
and Dashboard V2 structural invariance.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
import httpx
import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.app_structure.boundary import ApplicationBoundaryResolver
from reconx.core.app_structure.catalogue import get_stage30_app_structure_catalogue
from reconx.core.app_structure.classifier import (
    ArchitectureClassifier,
    ComponentClassifier,
)
from reconx.core.app_structure.comparison import ApplicationStructureComparator
from reconx.core.app_structure.graph import ApplicationGraphAdapter
from reconx.core.app_structure.hierarchy import HierarchyNode, UrlHierarchyBuilder
from reconx.core.app_structure.inventory import PageInventoryManager
from reconx.core.app_structure.models import (
    ApplicationApiReference,
    ApplicationArchitectureType,
    ApplicationBoundary,
    ApplicationBoundaryType,
    ApplicationForm,
    ApplicationPage,
    ApplicationReference,
    ApplicationResource,
    ApplicationRoute,
    ApplicationStructureComparison,
    ApplicationStructureConfig,
    ApplicationStructureSnapshot,
    ComponentCategory,
    RelationshipProvenance,
    ResourceRelationshipType,
    StructuralChangeType,
)
from reconx.core.app_structure.relationships import ResourceRelationshipExtractor
from reconx.core.app_structure.service import (
    ApplicationStructureService,
    application_structure_service,
)


# ---------------------------------------------------------------------------
# 1. Enums & Data Models Tests
# ---------------------------------------------------------------------------

def test_stage30_enums_and_models():
    assert ApplicationBoundaryType.ORIGIN_BOUNDARY.value == "origin_boundary"
    assert ApplicationBoundaryType.PATH_PREFIX_BOUNDARY.value == "path_prefix_boundary"
    assert ApplicationBoundaryType.SHARED_CDN_BOUNDARY.value == "shared_cdn_boundary"

    assert ApplicationArchitectureType.SPA.value == "spa"
    assert ApplicationArchitectureType.HYBRID_SSR.value == "hybrid_ssr"
    assert ApplicationArchitectureType.CMS_DRIVEN.value == "cms_driven"

    assert ComponentCategory.LANDING_PAGE.value == "landing_page"
    assert ComponentCategory.AUTH_PAGE.value == "auth_page"
    assert ComponentCategory.DOCUMENTATION.value == "documentation"

    assert ResourceRelationshipType.PAGE_REFERENCES_SCRIPT.value == "page_references_script"
    assert ResourceRelationshipType.PAGE_REFERENCES_API.value == "page_references_api"

    assert RelationshipProvenance.DIRECTLY_OBSERVED.value == "directly_observed"
    assert RelationshipProvenance.STATICALLY_EXTRACTED.value == "statically_extracted"

    page = ApplicationPage(
        original_url="https://example.com/app/dashboard",
        normalized_url="https://example.com/app/dashboard",
        origin="https://example.com",
        hostname="example.com",
        path="/app/dashboard",
        component_category=ComponentCategory.ACCOUNT_PAGE,
        observed_at=datetime.now(timezone.utc),
    )
    assert page.hostname == "example.com"
    assert page.component_category == ComponentCategory.ACCOUNT_PAGE


# ---------------------------------------------------------------------------
# 2. Application Boundary Resolution Tests
# ---------------------------------------------------------------------------

def test_boundary_resolution():
    urls = [
        "https://example.com/",
        "https://example.com/about",
        "https://example.com/docs/intro",
        "https://example.com/docs/guide",
        "https://example.com/docs/api",
        "https://cdn.example.com/bundle.js",
        "https://cdn.example.com/style.css",
    ]
    boundaries = ApplicationBoundaryResolver.resolve_boundaries(urls, seed_target="https://example.com")
    b_types = {b.boundary_type for b in boundaries}
    assert ApplicationBoundaryType.ORIGIN_BOUNDARY in b_types
    assert ApplicationBoundaryType.PATH_PREFIX_BOUNDARY in b_types
    assert ApplicationBoundaryType.SHARED_CDN_BOUNDARY in b_types

    # Test URL boundary matching
    docs_boundary = ApplicationBoundaryResolver.find_matching_boundary("https://example.com/docs/tutorial", boundaries)
    assert docs_boundary is not None
    assert docs_boundary.boundary_type == ApplicationBoundaryType.PATH_PREFIX_BOUNDARY
    assert "/docs" in docs_boundary.path_prefixes

    cdn_boundary = ApplicationBoundaryResolver.find_matching_boundary("https://cdn.example.com/logo.png", boundaries)
    assert cdn_boundary is not None
    assert cdn_boundary.boundary_type == ApplicationBoundaryType.SHARED_CDN_BOUNDARY


# ---------------------------------------------------------------------------
# 3. Page & Resource Inventory Manager Tests
# ---------------------------------------------------------------------------

def test_page_inventory_manager():
    mgr = PageInventoryManager()

    # Normalization tests
    assert mgr.normalize_url("https://example.com:443/test//path?b=2&a=1") == "https://example.com/test/path?a=1&b=2"
    assert mgr.is_static_resource("https://example.com/assets/app.js") is True
    assert mgr.is_static_resource("https://example.com/about.html") is False

    # Page addition and back-referencing
    p1 = mgr.add_page("https://example.com/", title="Home Page")
    p2 = mgr.add_page("https://example.com/login", referencing_page="https://example.com/", component_category=ComponentCategory.AUTH_PAGE)
    assert len(mgr.get_pages()) == 2
    assert "https://example.com/" in p2.referencing_pages

    # Resource addition and shared flag
    r1 = mgr.add_resource("https://example.com/app.js", referencing_page="https://example.com/")
    assert r1.is_shared is False
    r2 = mgr.add_resource("https://example.com/app.js", referencing_page="https://example.com/login")
    assert r2.is_shared is True


# ---------------------------------------------------------------------------
# 4. URL Hierarchy Builder Tests
# ---------------------------------------------------------------------------

def test_url_hierarchy_builder():
    mgr = PageInventoryManager()
    mgr.add_page("https://example.com/")
    mgr.add_page("https://example.com/docs/getting-started")
    mgr.add_page("https://example.com/docs/api/v1")
    mgr.add_resource("https://example.com/static/style.css")

    tree = UrlHierarchyBuilder.build_hierarchy(mgr.get_pages(), mgr.get_resources())
    assert tree.pages_count == 3
    assert tree.resources_count == 1
    assert "docs" in tree.children
    assert "api" in tree.children["docs"].children

    summary = UrlHierarchyBuilder.to_summary_dict(tree, max_depth=3)
    assert summary["pages_count"] == 3
    assert len(summary["children"]) > 0


# ---------------------------------------------------------------------------
# 5. HTML Relationship Extractor & Form Metadata Tests
# ---------------------------------------------------------------------------

def test_resource_relationship_extractor_html():
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Login Portal</title>
        <link rel="canonical" href="https://example.com/login">
        <link rel="stylesheet" href="/assets/theme.css">
        <script src="/js/auth.bundle.js"></script>
    </head>
    <body>
        <img src="/images/logo.png" alt="Logo">
        <a href="/forgot-password">Reset Password</a>
        <iframe src="/embedded/widget.html"></iframe>
        <form action="/api/v1/auth" method="POST">
            <input type="text" name="username">
            <input type="password" name="password">
            <button type="submit">Log In</button>
        </form>
    </body>
    </html>
    """
    refs, forms = ResourceRelationshipExtractor.extract_from_html("https://example.com/login", html, boundary_id="b1")
    ref_types = {r.relationship_type for r in refs}

    assert ResourceRelationshipType.PAGE_REFERENCES_SCRIPT in ref_types
    assert ResourceRelationshipType.PAGE_REFERENCES_STYLESHEET in ref_types
    assert ResourceRelationshipType.PAGE_REFERENCES_IMAGE in ref_types
    assert ResourceRelationshipType.PAGE_REFERENCES_PAGE in ref_types
    assert ResourceRelationshipType.PAGE_REFERENCES_IFRAME in ref_types
    assert ResourceRelationshipType.PAGE_REFERENCES_CANONICAL in ref_types

    assert len(forms) == 1
    assert forms[0].action_url == "https://example.com/api/v1/auth"
    assert forms[0].method == "POST"
    assert forms[0].field_count == 2
    assert forms[0].is_auth_related is True


# ---------------------------------------------------------------------------
# 6. JavaScript Intelligence Ingestion Tests
# ---------------------------------------------------------------------------

def test_js_intelligence_ingestion():
    mock_routes = [
        MagicMock(route_pattern="/dashboard/:userId", framework="react", source_script_url="https://example.com/app.js", is_dynamic=True, parameters=["userId"]),
        "/settings",
    ]
    mock_endpoints = [
        MagicMock(raw_reference="/api/v1/users", normalized_url="https://example.com/api/v1/users", http_method="GET", source_script_url="https://example.com/app.js"),
    ]

    refs, routes, apis = ResourceRelationshipExtractor.ingest_js_intelligence(
        js_endpoints=mock_endpoints,
        client_routes=mock_routes,
        boundary_id="b1",
    )
    assert len(routes) == 2
    assert routes[0].route_pattern == "/dashboard/:userId"
    assert routes[0].is_dynamic is True

    assert len(apis) == 1
    assert apis[0].normalized_url == "https://example.com/api/v1/users"
    assert apis[0].http_method == "GET"


# ---------------------------------------------------------------------------
# 7. Component & Architecture Classifier Tests
# ---------------------------------------------------------------------------

def test_component_and_architecture_classifiers():
    # Component classifier
    p_landing = ApplicationPage(original_url="https://example.com/", normalized_url="https://example.com/", origin="https://example.com", hostname="example.com", path="/", observed_at=datetime.now(timezone.utc))
    p_auth = ApplicationPage(original_url="https://example.com/auth/login", normalized_url="https://example.com/auth/login", origin="https://example.com", hostname="example.com", path="/auth/login", observed_at=datetime.now(timezone.utc))
    p_docs = ApplicationPage(original_url="https://example.com/docs/api", normalized_url="https://example.com/docs/api", origin="https://example.com", hostname="example.com", path="/docs/api", observed_at=datetime.now(timezone.utc))
    p_err = ApplicationPage(original_url="https://example.com/missing", normalized_url="https://example.com/missing", origin="https://example.com", hostname="example.com", path="/missing", status_code=404, observed_at=datetime.now(timezone.utc))

    assert ComponentClassifier.classify_page(p_landing) == ComponentCategory.LANDING_PAGE
    assert ComponentClassifier.classify_page(p_auth) == ComponentCategory.AUTH_PAGE
    assert ComponentClassifier.classify_page(p_docs) == ComponentCategory.DOCUMENTATION
    assert ComponentClassifier.classify_page(p_err) == ComponentCategory.ERROR_PAGE

    # Architecture classifier
    arch1, fw1, conf1 = ArchitectureClassifier.classify_architecture(
        pages=[p_landing],
        routes=[ApplicationRoute(route_pattern="/app", source_resource_url="")],
        detected_frameworks=["react", "nextjs"],
    )
    assert arch1 == ApplicationArchitectureType.HYBRID_SSR
    assert "nextjs" in fw1

    arch2, fw2, conf2 = ArchitectureClassifier.classify_architecture(
        pages=[p_landing],
        routes=[],
        generator_meta="WordPress 6.4",
    )
    assert arch2 == ApplicationArchitectureType.CMS_DRIVEN


# ---------------------------------------------------------------------------
# 8. Topology Graph Adapter Tests
# ---------------------------------------------------------------------------

def test_topology_graph_adapter():
    boundary = ApplicationBoundary(boundary_id="b1", name="App Root", origins=["https://example.com"], hostnames=["example.com"], root_url="https://example.com/")
    page = ApplicationPage(page_id="p1", boundary_id="b1", original_url="https://example.com/", normalized_url="https://example.com/", origin="https://example.com", hostname="example.com", path="/", observed_at=datetime.now(timezone.utc))
    res = ApplicationResource(resource_id="r1", boundary_id="b1", url="https://example.com/bundle.js", normalized_url="https://example.com/bundle.js", observed_at=datetime.now(timezone.utc))
    route = ApplicationRoute(route_id="rt1", boundary_id="b1", route_pattern="/dashboard", source_resource_url="https://example.com/bundle.js", discovered_at=datetime.now(timezone.utc))
    api = ApplicationApiReference(api_id="a1", boundary_id="b1", raw_url="https://example.com/api/data", normalized_url="https://example.com/api/data", discovered_at=datetime.now(timezone.utc))
    ref = ApplicationReference(boundary_id="b1", source_id="https://example.com/", destination_id="https://example.com/bundle.js", relationship_type=ResourceRelationshipType.PAGE_REFERENCES_SCRIPT, observed_at=datetime.now(timezone.utc))

    nodes, edges = ApplicationGraphAdapter.project_to_topology(
        target="https://example.com",
        boundaries=[boundary],
        pages=[page],
        resources=[res],
        routes=[route],
        apis=[api],
        references=[ref],
    )
    node_types = {n.entity_type for n in nodes}
    assert "APPLICATION_BOUNDARY" in node_types
    assert "APPLICATION_PAGE" in node_types
    assert "STATIC_RESOURCE" in node_types
    assert "CLIENT_ROUTE" in node_types
    assert "API_ENDPOINT" in node_types
    assert len(edges) >= 2


# ---------------------------------------------------------------------------
# 9. Application Structure Comparison Tests
# ---------------------------------------------------------------------------

def test_application_structure_comparison():
    s1 = ApplicationStructureSnapshot(snapshot_id="snap1", target="https://example.com", architecture=ApplicationArchitectureType.STATIC_WEBSITE, captured_at=datetime.now(timezone.utc))
    s2 = ApplicationStructureSnapshot(snapshot_id="snap2", target="https://example.com", architecture=ApplicationArchitectureType.SPA, framework="react", captured_at=datetime.now(timezone.utc))

    p1 = ApplicationPage(original_url="https://example.com/", normalized_url="https://example.com/", origin="https://example.com", hostname="example.com", path="/", observed_at=datetime.now(timezone.utc))
    p2 = ApplicationPage(original_url="https://example.com/about", normalized_url="https://example.com/about", origin="https://example.com", hostname="example.com", path="/about", observed_at=datetime.now(timezone.utc))
    p3 = ApplicationPage(original_url="https://example.com/new-feature", normalized_url="https://example.com/new-feature", origin="https://example.com", hostname="example.com", path="/new-feature", observed_at=datetime.now(timezone.utc))

    comp = ApplicationStructureComparator.compare_snapshots(
        base_snapshot=s1,
        target_snapshot=s2,
        base_pages=[p1, p2],
        target_pages=[p1, p3],
        base_resources=[],
        target_resources=[],
        base_routes=[],
        target_routes=[ApplicationRoute(route_pattern="/new-route", source_resource_url="", discovered_at=datetime.now(timezone.utc))],
    )

    assert "https://example.com/new-feature" in comp.new_pages
    assert "https://example.com/about" in comp.removed_pages
    assert "/new-route" in comp.new_routes
    assert comp.changes_summary["framework_changed"] is True

    # Historical comparison
    hist_comp = ApplicationStructureComparator.compare_with_historical_urls(
        current_pages=[p1, p3],
        historical_urls=["https://example.com/", "https://example.com/legacy-doc"],
    )
    assert hist_comp["persistent_pages_count"] == 1
    assert hist_comp["not_observed_current_count"] == 1


# ---------------------------------------------------------------------------
# 10. Universal Parameter Catalogue Tests
# ---------------------------------------------------------------------------

def test_stage30_catalogue():
    cat = get_stage30_app_structure_catalogue()
    assert "reconx_native_app_mapper" in cat
    assert "katana_app_mode" in cat

    native = cat["reconx_native_app_mapper"]
    assert "max_depth" in native.parameters
    assert "include_js_analysis" in native.parameters
    assert native.boolean_count > 0
    assert native.total_parameters > 0


# ---------------------------------------------------------------------------
# 11. Application Structure Service & Export Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_application_structure_service_mocked():
    service = ApplicationStructureService()
    cfg = ApplicationStructureConfig(target="https://example.com", max_pages=10)

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.text = """
    <html><head><title>App Portal</title><script src="/bundle.js"></script></head>
    <body><a href="/dashboard">Dashboard</a></body></html>
    """

    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_resp
        snapshot = await service.map_application_structure(cfg)

        assert snapshot.target == "https://example.com"
        assert snapshot.pages_count >= 1
        assert len(snapshot.boundaries) >= 1

        # Test exports
        json_out = service.export_json(snapshot.snapshot_id)
        assert snapshot.snapshot_id in json_out
        csv_out = service.export_csv(snapshot.snapshot_id)
        assert "normalized_url" in csv_out
        md_out = service.export_markdown(snapshot.snapshot_id)
        assert "# ReconX Web Application Structure Report" in md_out
        html_out = service.export_html(snapshot.snapshot_id)
        assert "<html>" in html_out


# ---------------------------------------------------------------------------
# 12. CLI Tests
# ---------------------------------------------------------------------------

def test_app_cli():
    runner = CliRunner()

    # 1. profiles
    res_prof = runner.invoke(cli_app, ["app", "profiles"])
    assert res_prof.exit_code == 0
    assert "basic_app_mapping" in res_prof.stdout
    assert "comprehensive_app_mapping" in res_prof.stdout

    # 2. map mocked
    mock_snap = ApplicationStructureSnapshot(
        snapshot_id="cli_snap_1",
        target="https://example.com",
        boundaries=[ApplicationBoundary(boundary_id="b1", name="App Root", origins=["https://example.com"], hostnames=["example.com"], root_url="https://example.com/")],
        pages_count=1,
        captured_at=datetime.now(timezone.utc),
    )
    with patch.object(application_structure_service, "map_application_structure", new_callable=AsyncMock) as mock_map:
        mock_map.return_value = mock_snap
        application_structure_service._pages_by_snapshot["cli_snap_1"] = [
            ApplicationPage(
                page_id="p1",
                original_url="https://example.com/",
                normalized_url="https://example.com/",
                origin="https://example.com",
                hostname="example.com",
                path="/",
                title="Home Portal",
                observed_at=datetime.now(timezone.utc),
            )
        ]
        res_map = runner.invoke(cli_app, ["app", "map", "https://example.com"])
        assert res_map.exit_code == 0
        assert "Application Structure Map" in res_map.stdout


# ---------------------------------------------------------------------------
# 13. REST API Tests
# ---------------------------------------------------------------------------

def test_app_api():
    client = TestClient(fastapi_app)

    # 1. GET /profiles
    resp_prof = client.get("/api/v1/app/profiles")
    assert resp_prof.status_code == 200
    assert "comprehensive_app_mapping" in resp_prof.json()

    # 2. POST /map (mocked)
    mock_snap = ApplicationStructureSnapshot(
        snapshot_id="api_snap_1",
        target="https://example.com",
        captured_at=datetime.now(timezone.utc),
    )
    with patch.object(application_structure_service, "map_application_structure", new_callable=AsyncMock) as mock_map:
        mock_map.return_value = mock_snap
        application_structure_service._snapshots["api_snap_1"] = mock_snap
        resp_post = client.post("/api/v1/app/map", json={"target": "https://example.com"})
        assert resp_post.status_code == 200
        assert resp_post.json()["snapshot_id"] == "api_snap_1"

    # 3. GET /snapshots/{id}
    resp_get = client.get("/api/v1/app/snapshots/api_snap_1")
    assert resp_get.status_code == 200
    assert resp_get.json()["target"] == "https://example.com"


# ---------------------------------------------------------------------------
# 14. Anti-SSRF Security Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_anti_ssrf_rejection():
    service = ApplicationStructureService()

    # Loopback target
    cfg_loopback = ApplicationStructureConfig(target="http://127.0.0.1", allow_private_ips=False)
    with pytest.raises(ValueError, match="anti-SSRF policy rejected"):
        await service.map_application_structure(cfg_loopback)

    # Cloud metadata target
    cfg_cloud = ApplicationStructureConfig(target="http://169.254.169.254", allow_private_ips=False)
    with pytest.raises(ValueError, match="anti-SSRF policy rejected"):
        await service.map_application_structure(cfg_cloud)


# ---------------------------------------------------------------------------
# 15. Dashboard V2 Structural Invariance Tests
# ---------------------------------------------------------------------------

def test_dashboard_v2_invariance_stage30():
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
