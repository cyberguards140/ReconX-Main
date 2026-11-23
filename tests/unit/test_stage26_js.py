"""ReconX Stage 26 Unit & Integration Test Suite.

Exhaustive verification of JavaScript asset inventory, static AST/token parsing,
API route and endpoint extraction, client-side SPA routing tables, framework
fingerprinting, SPA architecture classification, source map analysis,
web worker tracking, historical session diffing, CLI commands, REST API,
and Dashboard V2 layout invariance.
"""

from __future__ import annotations

import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.js import app as js_cli_app
from reconx.core.crawler.models import CrawlConfig
from reconx.core.crawler.scope import ScopeValidator
from reconx.core.js.framework import FrameworkFingerprintEngine
from reconx.core.js.history import JsHistoryEngine
from reconx.core.js.models import (
    ApplicationArchitecture,
    ClientSideRoute,
    DiscoveryMethod,
    EndpointCategory,
    ExtractedEndpoint,
    FrameworkObservation,
    FrontendFramework,
    JavaScriptAsset,
    JavaScriptRelationship,
    JsAnalysisSession,
    JsCrawlConfig,
    JsHistoricalDiff,
    ReferenceConfidence,
    ScopeDecision,
    ScriptType,
    SourceMapObservation,
    SpaArchitectureObservation,
    WorkerObservation,
)
from reconx.core.js.parser import StaticJavaScriptParser
from reconx.core.js.routes import FrontendRouteExtractor
from reconx.core.js.runtime import RuntimeObservationEngine
from reconx.core.js.service import JavaScriptIntelligenceService, js_intelligence_service
from reconx.core.js.sourcemap import SourceMapIntelligenceEngine

runner = CliRunner()
client = TestClient(fastapi_app)


# ---------------------------------------------------------------------------
# 1. Models & Enums Tests
# ---------------------------------------------------------------------------

def test_stage26_enums():
    assert ScriptType.EXTERNAL.value == "external"
    assert ScriptType.EXTERNAL_BUNDLE.value == "external_bundle"
    assert ScriptType.INLINE.value == "inline"
    assert ScriptType.SERVICE_WORKER.value == "service_worker"
    assert EndpointCategory.REST_API.value == "rest_api"
    assert EndpointCategory.GRAPHQL.value == "graphql"
    assert EndpointCategory.WEBSOCKET.value == "websocket"
    assert FrontendFramework.REACT.value == "react"
    assert FrontendFramework.NEXTJS.value == "nextjs"
    assert FrontendFramework.VUE.value == "vue"
    assert ApplicationArchitecture.CLIENT_RENDERED_SPA.value == "client_rendered_spa"
    assert ApplicationArchitecture.HYBRID_SSR.value == "hybrid_ssr"


def test_stage26_models_instantiation():
    asset = JavaScriptAsset(
        asset_id="asset_1",
        url="https://example.com/static/app.js",
        normalized_url="https://example.com/static/app.js",
        parent_page_url="https://example.com",
        script_type=ScriptType.EXTERNAL,
        size_bytes=1024,
    )
    assert asset.asset_id == "asset_1"
    assert asset.script_type == ScriptType.EXTERNAL

    ep = ExtractedEndpoint(
        endpoint_id="ep_1",
        raw_reference="/api/v1/users",
        normalized_url="https://example.com/api/v1/users",
        category=EndpointCategory.REST_API,
        confidence=ReferenceConfidence.HIGH,
        scope_decision=ScopeDecision.IN_SCOPE,
        source_script_url="https://example.com/static/app.js",
        line_number=42,
    )
    assert ep.category == EndpointCategory.REST_API
    assert ep.line_number == 42


# ---------------------------------------------------------------------------
# 2. Static AST / Lexer Parser Tests
# ---------------------------------------------------------------------------

SAMPLE_JS_CODE = """
// Production bundle sample
import { useState } from 'react';
import axios from 'axios';

const API_BASE = "/api/v2";
const USERS_PATH = "/api/v1/users";
const GRAPHQL_PATH = "/graphql";

function fetchUserData(id) {
    return fetch('/api/v1/profiles/' + id, {
        method: 'GET',
        headers: { 'Accept': 'application/json' }
    });
}

function postUpdate(data) {
    return axios.post('/api/v1/settings', data);
}

const socket = new WebSocket("wss://realtime.example.com/stream");

// Dynamic import
const lazyModule = import('./chunks/admin-panel.js');

// Web Worker
const worker = new Worker('/workers/crypto-worker.js');

// Service worker registration
if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js', { scope: '/app/' });
}

//# sourceMappingURL=app.bundle.js.map
"""


def test_static_parser_endpoint_extraction():
    cfg = CrawlConfig(target="https://example.com", allow_private=False)
    validator = ScopeValidator(cfg)
    parser = StaticJavaScriptParser(validator)

    results = parser.parse_script(
        code=SAMPLE_JS_CODE,
        script_url="https://example.com/static/bundle.js",
        parent_page_url="https://example.com",
    )

    endpoints = results["endpoints"]
    assert len(endpoints) > 0

    norm_urls = [e.normalized_url for e in endpoints]
    assert any("/api/v1/users" in u for u in norm_urls)
    assert any("/graphql" in u for u in norm_urls)
    assert any("/api/v1/settings" in u for u in norm_urls)
    assert any("wss://realtime.example.com/stream" in u for u in norm_urls)

    # Check WebSocket category
    ws_eps = [e for e in endpoints if e.category == EndpointCategory.WEBSOCKET]
    assert len(ws_eps) >= 1
    assert ws_eps[0].raw_reference == "wss://realtime.example.com/stream"


def test_static_parser_dynamic_imports():
    cfg = CrawlConfig(target="https://example.com", allow_private=False)
    validator = ScopeValidator(cfg)
    parser = StaticJavaScriptParser(validator)

    results = parser.parse_script(
        code=SAMPLE_JS_CODE,
        script_url="https://example.com/static/bundle.js",
        parent_page_url="https://example.com",
    )

    imports = results["dynamic_imports"]
    assert len(imports) >= 1
    assert any("admin-panel.js" in imp.imported_specifier for imp in imports)


def test_static_parser_workers():
    cfg = CrawlConfig(target="https://example.com", allow_private=False)
    validator = ScopeValidator(cfg)
    parser = StaticJavaScriptParser(validator)

    results = parser.parse_script(
        code=SAMPLE_JS_CODE,
        script_url="https://example.com/static/bundle.js",
        parent_page_url="https://example.com",
    )

    workers = results["workers"]
    assert len(workers) >= 2
    types = [w.worker_type for w in workers]
    assert "web_worker" in types or "Worker" in types
    assert "service_worker" in types or "ServiceWorker" in types


def test_static_parser_sourcemap_directive():
    cfg = CrawlConfig(target="https://example.com", allow_private=False)
    validator = ScopeValidator(cfg)
    parser = StaticJavaScriptParser(validator)

    results = parser.parse_script(
        code=SAMPLE_JS_CODE,
        script_url="https://example.com/static/bundle.js",
        parent_page_url="https://example.com",
    )

    sourcemaps = results["sourcemaps"]
    assert len(sourcemaps) == 1
    assert sourcemaps[0].source_map_url == "https://example.com/static/app.bundle.js.map"


def test_static_parser_oversized_file_protection():
    cfg = CrawlConfig(target="https://example.com", allow_private=False)
    validator = ScopeValidator(cfg)
    parser = StaticJavaScriptParser(validator)

    # 6MB dummy string
    large_code = "var x = 1;\n" * 600000
    results = parser.parse_script(
        code=large_code,
        script_url="https://example.com/static/huge.js",
        parent_page_url="https://example.com",
    )
    # Parser should return empty without crashing
    assert len(results["endpoints"]) == 0


# ---------------------------------------------------------------------------
# 3. Frontend Route Extractor Tests
# ---------------------------------------------------------------------------

SAMPLE_REACT_ROUTER_CODE = """
import { BrowserRouter, Routes, Route } from 'react-router-dom';

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/dashboard" element={<Dashboard />} />
      <Route path="/users/:userId/posts/:postId" element={<PostDetail />} />
      <Route path="/settings/*" element={<Settings />} />
    </Routes>
  );
}
"""

SAMPLE_VUE_ROUTER_CODE = """
const routes = [
  { path: '/login', component: Login },
  { path: '/items/:itemId', component: ItemDetail },
  { path: '/catalog/category-[catId]', component: Catalog }
];
"""


def test_route_extractor_react():
    routes = FrontendRouteExtractor.extract_routes(
        code=SAMPLE_REACT_ROUTER_CODE,
        script_url="https://example.com/static/routes.js",
    )
    assert len(routes) >= 3
    patterns = [r.path_pattern for r in routes]
    assert "/dashboard" in patterns
    assert "/users/:userId/posts/:postId" in patterns

    # Verify dynamic segments extraction
    dyn_route = next(r for r in routes if r.path_pattern == "/users/:userId/posts/:postId")
    assert "userId" in dyn_route.dynamic_segments
    assert "postId" in dyn_route.dynamic_segments
    assert dyn_route.framework == FrontendFramework.REACT


def test_route_extractor_vue():
    routes = FrontendRouteExtractor.extract_routes(
        code=SAMPLE_VUE_ROUTER_CODE,
        script_url="https://example.com/static/vue-routes.js",
    )
    assert len(routes) >= 2
    patterns = [r.path_pattern for r in routes]
    assert "/login" in patterns
    assert "/items/:itemId" in patterns


# ---------------------------------------------------------------------------
# 4. Framework Fingerprinting & SPA Architecture Tests
# ---------------------------------------------------------------------------

def test_framework_fingerprinting_react():
    code = "window.__REACT_DEVTOOLS_GLOBAL_HOOK__ = true; var r = React.createElement('div');"
    fws = FrameworkFingerprintEngine.fingerprint(code, "https://example.com/static/react-app.js")
    fw_names = [f.framework for f in fws]
    assert FrontendFramework.REACT in fw_names


def test_framework_fingerprinting_nextjs():
    html = '<div id="__next"><script id="__NEXT_DATA__" type="application/json">{"buildId":"123"}</script></div>'
    fws = FrameworkFingerprintEngine.fingerprint(html, "https://example.com/")
    fw_names = [f.framework for f in fws]
    assert FrontendFramework.NEXTJS in fw_names


def test_framework_fingerprinting_vue():
    code = "var app = Vue.createApp({}); app.__VUE__ = true;"
    fws = FrameworkFingerprintEngine.fingerprint(code, "https://example.com/static/vue-app.js")
    fw_names = [f.framework for f in fws]
    assert FrontendFramework.VUE in fw_names


def test_spa_architecture_classification():
    # Client rendered SPA (root div, heavy bundle, React)
    html_csr = '<html><head><script src="/static/app.js"></script></head><body><div id="root"></div></body></html>'
    fws_csr = [FrameworkObservation(
        framework=FrontendFramework.REACT,
        confidence=ReferenceConfidence.HIGH,
        evidence=["React footprint"],
        detected_from_asset="https://example.com/static/app.js",
    )]
    routes_csr = [ClientSideRoute(
        route_id="r1",
        path_pattern="/dashboard",
        framework=FrontendFramework.REACT,
        source_script_url="https://example.com/static/app.js",
    )]
    arch = FrameworkFingerprintEngine.classify_architecture(
        target="https://example.com",
        frameworks=fws_csr,
        routes_count=len(routes_csr),
        endpoints_count=0,
        raw_html=html_csr,
    )
    assert arch.architecture_type == ApplicationArchitecture.CLIENT_RENDERED_SPA

    # Hybrid SSR (Next.js __NEXT_DATA__)
    html_ssr = '<html><body><div id="__next">Content</div><script id="__NEXT_DATA__">{}</script></body></html>'
    fws_ssr = [FrameworkObservation(
        framework=FrontendFramework.NEXTJS,
        confidence=ReferenceConfidence.HIGH,
        evidence=["NextJS root"],
        detected_from_asset="https://example.com/",
    )]
    arch_ssr = FrameworkFingerprintEngine.classify_architecture(
        target="https://example.com",
        frameworks=fws_ssr,
        routes_count=0,
        endpoints_count=0,
        raw_html=html_ssr,
    )
    assert arch_ssr.architecture_type == ApplicationArchitecture.HYBRID_SSR


# ---------------------------------------------------------------------------
# 5. Source Map Intelligence Tests
# ---------------------------------------------------------------------------

SAMPLE_SOURCEMAP_JSON = json.dumps({
    "version": 3,
    "file": "bundle.min.js",
    "sources": [
        "src/index.tsx",
        "src/components/Header.tsx",
        "src/api/authClient.ts",
        "src/utils/crypto.ts"
    ],
    "sourcesContent": [
        "export const secretKey = 'SHOULD_NOT_LEAK';",
        "console.log('header');",
        "export function login() {}",
        "export function hash() {}"
    ],
    "names": ["index", "Header", "authClient", "crypto"],
    "mappings": "AAAA,SAASA"
})


def test_sourcemap_safe_parsing():
    obs = SourceMapIntelligenceEngine.parse_source_map_content(
        content=SAMPLE_SOURCEMAP_JSON,
        source_map_url="https://example.com/static/bundle.min.js.map",
        source_script_url="https://example.com/static/bundle.min.js",
    )
    assert obs is not None
    assert obs.is_collected is True
    assert obs.source_files_count == 4
    assert "src/api/authClient.ts" in obs.source_paths
    assert "src/utils/crypto.ts" in obs.source_paths
    # Verify no source code content is exposed in model
    dump = obs.model_dump()
    assert "sourcesContent" not in dump


def test_sourcemap_corrupted_json():
    corrupted = "<html><head><title>404 Not Found</title></head></html>"
    obs = SourceMapIntelligenceEngine.parse_source_map_content(
        content=corrupted,
        source_map_url="https://example.com/static/corrupted.map",
        source_script_url="https://example.com/static/bundle.js",
    )
    assert obs.is_collected is False
    assert obs.source_files_count == 0


# ---------------------------------------------------------------------------
# 6. Runtime Observation Engine Tests
# ---------------------------------------------------------------------------

def test_runtime_observation_boundaries():
    engine = RuntimeObservationEngine(target_url="https://example.com", allow_private=False)
    assert engine.is_runtime_available() in (True, False)

    engine.record_passive_request("https://example.com/api/test", "GET", "xhr")
    reqs = engine.get_observed_requests()
    assert len(reqs) == 1
    assert reqs[0].url == "https://example.com/api/test"


# ---------------------------------------------------------------------------
# 7. Historical Differential Engine Tests
# ---------------------------------------------------------------------------

def test_history_differential_engine():
    sess_a = JsAnalysisSession(
        session_id="session_alpha",
        target="https://example.com",
        config=JsCrawlConfig(target="https://example.com"),
        endpoints_discovered=2,
        routes_discovered=1,
    )
    sess_b = JsAnalysisSession(
        session_id="session_beta",
        target="https://example.com",
        config=JsCrawlConfig(target="https://example.com"),
        endpoints_discovered=3,
        routes_discovered=2,
    )

    eps_a = [
        ExtractedEndpoint(
            endpoint_id="e1", raw_reference="/api/v1/auth", normalized_url="https://example.com/api/v1/auth",
            category=EndpointCategory.REST_API, confidence=ReferenceConfidence.HIGH,
            scope_decision=ScopeDecision.IN_SCOPE, source_script_url="s.js",
        ),
        ExtractedEndpoint(
            endpoint_id="e2", raw_reference="/api/v1/old-endpoint", normalized_url="https://example.com/api/v1/old-endpoint",
            category=EndpointCategory.REST_API, confidence=ReferenceConfidence.HIGH,
            scope_decision=ScopeDecision.IN_SCOPE, source_script_url="s.js",
        ),
    ]

    eps_b = [
        ExtractedEndpoint(
            endpoint_id="e1", raw_reference="/api/v1/auth", normalized_url="https://example.com/api/v1/auth",
            category=EndpointCategory.REST_API, confidence=ReferenceConfidence.HIGH,
            scope_decision=ScopeDecision.IN_SCOPE, source_script_url="s.js",
        ),
        ExtractedEndpoint(
            endpoint_id="e3", raw_reference="/api/v1/new-feature", normalized_url="https://example.com/api/v1/new-feature",
            category=EndpointCategory.REST_API, confidence=ReferenceConfidence.HIGH,
            scope_decision=ScopeDecision.IN_SCOPE, source_script_url="s.js",
        ),
    ]

    rts_a = [ClientSideRoute(route_id="r1", path_pattern="/home", framework=FrontendFramework.REACT, source_script_url="s.js")]
    rts_b = [
        ClientSideRoute(route_id="r1", path_pattern="/home", framework=FrontendFramework.REACT, source_script_url="s.js"),
        ClientSideRoute(route_id="r2", path_pattern="/v2/portal", framework=FrontendFramework.REACT, source_script_url="s.js"),
    ]

    diff = JsHistoryEngine.compare_sessions(
        session_a_id=sess_a.session_id,
        session_b_id=sess_b.session_id,
        target="https://example.com",
        scripts_a=[],
        scripts_b=[],
        endpoints_a=eps_a,
        endpoints_b=eps_b,
        routes_a=rts_a,
        routes_b=rts_b,
        frameworks_a=[],
        frameworks_b=[],
    )

    assert "https://example.com/api/v1/new-feature" in diff.new_endpoints
    assert "https://example.com/api/v1/old-endpoint" in diff.removed_endpoints
    assert "/v2/portal" in diff.new_routes
    assert len(diff.removed_routes) == 0


# ---------------------------------------------------------------------------
# 8. Master JavaScript Intelligence Service Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_service_profiles():
    service = JavaScriptIntelligenceService()
    profiles = service.get_profiles()
    assert "static_js_discovery" in profiles
    assert "frontend_route_discovery" in profiles
    assert "framework_fingerprinting" in profiles
    assert "worker_discovery" in profiles
    assert "controlled_sourcemap_collection" in profiles

    cfg = service.create_config_from_profile("https://example.com", "frontend_route_discovery")
    assert cfg.target == "https://example.com"
    assert cfg.extract_routes is True


@pytest.mark.asyncio
async def test_service_analyze_target_mocked():
    service = JavaScriptIntelligenceService()
    config = JsCrawlConfig(target="https://example.com", max_scripts=5)

    mock_html = """
    <html>
      <head>
        <script src="https://example.com/static/bundle.js"></script>
        <script>
          const INLINE_CONFIG = { apiServer: "/api/inline/v1" };
        </script>
      </head>
      <body>
        <div id="root"></div>
      </body>
    </html>
    """

    mock_js = """
    fetch("/api/v1/data");
    const r = new Worker("/workers/bg.js");
    //# sourceMappingURL=bundle.js.map
    """

    class MockResponse:
        def __init__(self, text, status_code=200):
            self.text = text
            self.status_code = status_code
            self.content = text.encode("utf-8")

    async def mock_get(url, *args, **kwargs):
        if "bundle.js" in str(url):
            return MockResponse(mock_js)
        return MockResponse(mock_html)

    with patch("httpx.AsyncClient.get", side_effect=mock_get):
        session = await service.analyze_target(config)

        assert session.status == "completed"
        assert session.scripts_analyzed >= 1
        assert session.endpoints_discovered >= 1

        eps = service.get_endpoints(session.session_id)
        assert any("/api/v1/data" in e.normalized_url for e in eps)

        # Test export formats
        json_exp = service.export_session(session.session_id, "json")
        assert "session" in json_exp

        csv_exp = service.export_session(session.session_id, "csv")
        assert "endpoint" in csv_exp

        md_exp = service.export_session(session.session_id, "markdown")
        assert "# ReconX JavaScript Intelligence Report" in md_exp


# ---------------------------------------------------------------------------
# 9. CLI Command Verification Tests
# ---------------------------------------------------------------------------

def test_cli_profiles():
    result = runner.invoke(js_cli_app, ["profiles"])
    assert result.exit_code == 0
    assert "static_js" in result.output


def test_cli_analyze_mocked():
    fake_session = JsAnalysisSession(
        session_id="js_cli_test",
        target="https://example.com",
        config=JsCrawlConfig(target="https://example.com"),
        status="completed",
        scripts_analyzed=3,
        endpoints_discovered=5,
        routes_discovered=2,
    )
    with patch.object(js_intelligence_service, "analyze_target", new=AsyncMock(return_value=fake_session)):
        result = runner.invoke(js_cli_app, ["analyze", "https://example.com", "--format", "json"])
        assert result.exit_code == 0


def test_cli_endpoints_mocked():
    fake_session = JsAnalysisSession(
        session_id="js_ep_test",
        target="https://example.com",
        config=JsCrawlConfig(target="https://example.com"),
        status="completed",
    )
    with patch.object(js_intelligence_service, "analyze_target", new=AsyncMock(return_value=fake_session)), \
         patch.object(js_intelligence_service, "get_endpoints", return_value=[]):
        result = runner.invoke(js_cli_app, ["endpoints", "https://example.com"])
        assert result.exit_code == 0
        assert "Extracted Endpoints" in result.output


def test_cli_frameworks_mocked():
    fake_session = JsAnalysisSession(
        session_id="js_fw_test",
        target="https://example.com",
        config=JsCrawlConfig(target="https://example.com"),
        status="completed",
    )
    with patch.object(js_intelligence_service, "analyze_target", new=AsyncMock(return_value=fake_session)), \
         patch.object(js_intelligence_service, "get_frameworks", return_value=[]):
        result = runner.invoke(js_cli_app, ["frameworks", "https://example.com"])
        assert result.exit_code == 0


# ---------------------------------------------------------------------------
# 10. REST API Router Tests
# ---------------------------------------------------------------------------

def test_api_js_profiles():
    resp = client.get("/api/v1/js/profiles")
    assert resp.status_code == 200
    data = resp.json()
    assert "static_js_discovery" in data
    assert "frontend_route_discovery" in data


def test_api_js_analyze_mocked():
    fake_session = JsAnalysisSession(
        session_id="js_api_test",
        target="https://example.com",
        config=JsCrawlConfig(target="https://example.com"),
        status="completed",
        scripts_analyzed=2,
        endpoints_discovered=4,
    )
    with patch.object(js_intelligence_service, "analyze_target", new=AsyncMock(return_value=fake_session)):
        resp = client.post("/api/v1/js/analyze", json={"target": "https://example.com", "max_scripts": 10})
        assert resp.status_code == 200
        data = resp.json()
        assert data["session_id"] == "js_api_test"
        assert data["status"] == "completed"


def test_api_js_session_not_found():
    resp = client.get("/api/v1/js/session/non_existent_session_id")
    assert resp.status_code == 404


def test_api_js_compare_not_found():
    resp = client.post("/api/v1/js/compare", json={"session_a": "s1", "session_b": "s2"})
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# 11. Dashboard V2 Layout Invariance Tests
# ---------------------------------------------------------------------------

def test_dashboard_v2_invariance_stage26():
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
