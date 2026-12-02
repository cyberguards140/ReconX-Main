"""ReconX Stage 34 — API Endpoint Intelligence Unit & Integration Test Suite.

Exhaustively verifies:
1. Data models, enumerations, fidelity, and parameter definitions
2. Canonical endpoint normalization (ports, punycode, path cleaning, placeholders)
3. Parameter extraction and sensitive token redaction
4. API style and functional category inference
5. Version prefix and resource noun extraction
6. Method inference heuristics and safe read-only boundaries
7. Logical service grouping and aggregated metrics
8. Safe read-only validator and Anti-SSRF scope gates
9. Temporal diffing and change tracking
10. Stage 34 parameter catalogue and explicit boolean toggle audit
11. Central singleton service orchestrator
12. Multi-format exports (JSON, JSONL, CSV, Markdown, HTML, OpenAPI 3.0.3)
13. CLI subcommands parity (discover, list-sessions, show, groups, diff, export, profiles)
14. FastAPI REST API routes parity
15. Dashboard V2 structural invariance
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.api_intelligence.catalogue import (
    STAGE34_PARAMETER_DEFINITIONS,
    STAGE34_PROFILES,
    get_stage34_api_intelligence_catalogue,
)
from reconx.core.api_intelligence.grouping import EndpointGroupManager
from reconx.core.api_intelligence.history import ApiTemporalDiffTracker
from reconx.core.api_intelligence.methods import MethodInferenceEngine
from reconx.core.api_intelligence.models import (
    ApiEndpoint,
    ApiEndpointCategory,
    ApiEndpointDiff,
    ApiEndpointGroup,
    ApiIntelligenceConfig,
    ApiIntelligenceSession,
    ApiParameter,
    ApiStyle,
    MethodDeclaration,
    ParameterLocation,
    ResolutionFidelity,
    ScopeBoundary,
    ValidationStatus,
)
from reconx.core.api_intelligence.normalizer import (
    CanonicalEndpointNormalizer,
)
from reconx.core.api_intelligence.service import (
    ApiIntelligenceService,
    api_intel_service,
)
from reconx.core.api_intelligence.validator import SafeEndpointValidator, is_ip_blocked
from reconx.core.parameters.definitions import ParameterControl, ParameterType

runner = CliRunner()
client = TestClient(fastapi_app)


# ---------------------------------------------------------------------------
# 1. Enums and Models
# ---------------------------------------------------------------------------

def test_stage34_enums_and_models():
    assert ApiEndpointCategory.REST_API == "rest_api"
    assert ApiEndpointCategory.GRAPHQL == "graphql"
    assert ApiEndpointCategory.RPC_API == "rpc_api"
    assert ApiEndpointCategory.WEBSOCKET == "websocket"
    assert ApiEndpointCategory.AUTH_ROUTE == "auth_route"
    assert ApiEndpointCategory.HEALTH_METRICS == "health_metrics"
    assert ApiEndpointCategory.DOCS_SPEC == "docs_spec"

    assert ApiStyle.RESTFUL == "restful"
    assert ApiStyle.GRAPHQL == "graphql"
    assert ApiStyle.RPC_JSON == "rpc_json"
    assert ApiStyle.WEBSOCKET == "websocket"
    assert ApiStyle.OPENAPI_SPEC == "openapi_spec"

    assert MethodDeclaration.DECLARED == "declared"
    assert MethodDeclaration.OBSERVED == "observed"
    assert MethodDeclaration.INFERRED == "inferred"

    assert ResolutionFidelity.FULLY_RESOLVED == "fully_resolved"
    assert ResolutionFidelity.PARAMETERIZED == "parameterized"
    assert ResolutionFidelity.PARTIALLY_RESOLVED == "partially_resolved"

    assert ScopeBoundary.IN_SCOPE == "in_scope"
    assert ScopeBoundary.INTERNAL == "internal"
    assert ScopeBoundary.THIRD_PARTY == "third_party"

    assert ValidationStatus.UNVALIDATED == "unvalidated"
    assert ValidationStatus.REACHABLE == "reachable"
    assert ValidationStatus.PROTECTED_AUTH == "protected_auth"
    assert ValidationStatus.SCOPE_BLOCKED == "scope_blocked"

    config = ApiIntelligenceConfig(target="https://api.target.com")
    assert config.enable_method_inference is True
    assert config.enable_grouping is True
    assert config.enable_validation is False  # Safe default


# ---------------------------------------------------------------------------
# 2. Canonical URL & Path Normalization
# ---------------------------------------------------------------------------

def test_canonical_normalization():
    # Default port stripping & multiple slashes
    url1 = "HTTP://Api.Target.Com:80///v1//users///"
    c_url, c_path, base = CanonicalEndpointNormalizer.normalize_url(url1)
    assert c_path == "/v1/users"
    assert base == "http://api.target.com"
    assert "80" not in base

    # HTTPS default port stripping
    url2 = "https://example.com:443/api/v2/items"
    c_url2, c_path2, base2 = CanonicalEndpointNormalizer.normalize_url(url2)
    assert c_path2 == "/api/v2/items"
    assert base2 == "https://example.com"

    # Placeholder standardization (:id -> {id}, <id> -> {id})
    path_colon = "/api/v1/users/:user_id/posts/<post_id>"
    norm_path = CanonicalEndpointNormalizer.normalize_path(path_colon)
    assert norm_path == "/api/v1/users/{user_id}/posts/{post_id}"

    # Dot resolution
    path_dots = "/api/v1/users/../orders/./list"
    norm_dots = CanonicalEndpointNormalizer.normalize_path(path_dots)
    assert norm_dots == "/api/v1/orders/list"


# ---------------------------------------------------------------------------
# 3. Parameter Extraction & Sensitive Redaction
# ---------------------------------------------------------------------------

def test_parameter_extraction_and_redaction():
    path = "/api/v1/users/{user_id}/items/{item_id}"
    query = "api_key=secret123&page=2&token=jwt.token.val&sort=asc"

    params = CanonicalEndpointNormalizer.extract_parameters_from_path_and_query(path, query)
    param_names = [p.name for p in params]
    param_locs = {p.name: p.location for p in params}

    assert "user_id" in param_names
    assert "item_id" in param_names
    assert param_locs["user_id"] == ParameterLocation.PATH
    assert param_locs["item_id"] == ParameterLocation.PATH

    assert "api_key" in param_names
    assert "token" in param_names
    assert "page" in param_names
    assert param_locs["page"] == ParameterLocation.QUERY

    # Redaction test
    norm_q = CanonicalEndpointNormalizer.normalize_query_string(query)
    assert "api_key=[REDACTED]" in norm_q
    assert "token=[REDACTED]" in norm_q
    assert "page=2" in norm_q


# ---------------------------------------------------------------------------
# 4. API Style & Category Detection
# ---------------------------------------------------------------------------

def test_style_and_category_detection():
    # GraphQL
    s, c = CanonicalEndpointNormalizer.detect_style_and_category("/api/graphql", "https://api.com/api/graphql")
    assert s == ApiStyle.GRAPHQL
    assert c == ApiEndpointCategory.GRAPHQL

    # WebSocket
    s, c = CanonicalEndpointNormalizer.detect_style_and_category("/ws/notifications", "wss://api.com/ws/notifications")
    assert s == ApiStyle.WEBSOCKET
    assert c == ApiEndpointCategory.WEBSOCKET

    # Auth
    s, c = CanonicalEndpointNormalizer.detect_style_and_category("/api/v1/oauth/token", "https://api.com/oauth/token")
    assert c == ApiEndpointCategory.AUTH_ROUTE

    # Health
    s, c = CanonicalEndpointNormalizer.detect_style_and_category("/healthz", "https://api.com/healthz")
    assert c == ApiEndpointCategory.HEALTH_METRICS

    # OpenAPI Spec
    s, c = CanonicalEndpointNormalizer.detect_style_and_category("/swagger.json", "https://api.com/swagger.json")
    assert s == ApiStyle.OPENAPI_SPEC
    assert c == ApiEndpointCategory.DOCS_SPEC


# ---------------------------------------------------------------------------
# 5. Version Prefix & Resource Noun Extraction
# ---------------------------------------------------------------------------

def test_version_and_resource_extraction():
    path1 = "/api/v1/users/{id}/profile"
    assert CanonicalEndpointNormalizer.extract_version_prefix(path1) == "v1"
    assert CanonicalEndpointNormalizer.extract_resource_noun(path1) == "users"

    path2 = "/v2.1/products/search"
    assert CanonicalEndpointNormalizer.extract_version_prefix(path2) == "v2.1"
    assert CanonicalEndpointNormalizer.extract_resource_noun(path2) == "products"

    path3 = "/2024-01-01/billing/invoices"
    assert CanonicalEndpointNormalizer.extract_version_prefix(path3) == "2024-01-01"
    assert CanonicalEndpointNormalizer.extract_resource_noun(path3) == "billing"

    path4 = "/healthz"
    assert CanonicalEndpointNormalizer.extract_version_prefix(path4) is None
    assert CanonicalEndpointNormalizer.extract_resource_noun(path4) == "healthz"


# ---------------------------------------------------------------------------
# 6. Method Inference Engine
# ---------------------------------------------------------------------------

def test_method_inference():
    # Declared method precedence
    pm, dec, obs, inf = MethodInferenceEngine.infer_methods("/api/users", declared_method="POST")
    assert pm == "POST"
    assert "POST" in dec

    # Delete heuristic
    pm, dec, obs, inf = MethodInferenceEngine.infer_methods("/api/orders/{id}/cancel")
    assert "DELETE" in inf
    assert "POST" in inf

    # Read heuristic
    pm, dec, obs, inf = MethodInferenceEngine.infer_methods("/api/products/search")
    assert pm == "GET"
    assert "GET" in inf

    # Member resource heuristics
    pm, dec, obs, inf = MethodInferenceEngine.infer_methods("/api/users/{id}")
    assert "PUT" in inf
    assert "DELETE" in inf

    # Safe validation method enforcement
    assert MethodInferenceEngine.is_safe_for_validation("GET") is True
    assert MethodInferenceEngine.is_safe_for_validation("HEAD") is True
    assert MethodInferenceEngine.is_safe_for_validation("POST") is False
    assert MethodInferenceEngine.is_safe_for_validation("DELETE") is False


# ---------------------------------------------------------------------------
# 7. Endpoint Grouping
# ---------------------------------------------------------------------------

def test_endpoint_grouping():
    ep1 = ApiEndpoint(
        endpoint_id="ep_1",
        session_id="sess_1",
        raw_reference="/v1/users",
        canonical_url="https://api.example.com/v1/users",
        canonical_path="/v1/users",
        base_url="https://api.example.com",
        http_method="GET",
        api_version="v1",
        resource_noun="users",
        auth_required=True,
    )
    ep2 = ApiEndpoint(
        endpoint_id="ep_2",
        session_id="sess_1",
        raw_reference="/v1/users/{id}",
        canonical_url="https://api.example.com/v1/users/{id}",
        canonical_path="/v1/users/{id}",
        base_url="https://api.example.com",
        http_method="POST",
        api_version="v1",
        resource_noun="users",
        auth_required=False,
    )
    ep3 = ApiEndpoint(
        endpoint_id="ep_3",
        session_id="sess_1",
        raw_reference="/v2/orders",
        canonical_url="https://api.example.com/v2/orders",
        canonical_path="/v2/orders",
        base_url="https://api.example.com",
        http_method="GET",
        api_version="v2",
        resource_noun="orders",
        auth_required=True,
    )

    groups = EndpointGroupManager.group_endpoints("sess_1", [ep1, ep2, ep3])
    assert len(groups) == 2

    users_grp = next(g for g in groups if g.resource_noun == "users")
    assert users_grp.total_endpoints == 2
    assert users_grp.version_prefix == "v1"
    assert "GET" in users_grp.methods_present
    assert "POST" in users_grp.methods_present
    assert users_grp.auth_percentage == 50.0


# ---------------------------------------------------------------------------
# 8. Safe Validator & Anti-SSRF Enforcement
# ---------------------------------------------------------------------------

def test_anti_ssrf_and_safe_validator():
    # IP blocks
    assert is_ip_blocked("127.0.0.1") is True
    assert is_ip_blocked("10.0.0.5") is True
    assert is_ip_blocked("192.168.1.1") is True
    assert is_ip_blocked("172.16.0.1") is True
    assert is_ip_blocked("169.254.169.254") is True
    assert is_ip_blocked("8.8.8.8") is False

    validator = SafeEndpointValidator(allow_private_ips=False)
    allowed, ip = validator.check_anti_ssrf("http://127.0.0.1/admin")
    assert allowed is False

    allowed_meta, _ = validator.check_anti_ssrf("http://metadata.google.internal/computeMetadata/v1/")
    assert allowed_meta is False

    # Parameterized URL safety skip
    param_ep = ApiEndpoint(
        endpoint_id="ep_p",
        session_id="sess_p",
        raw_reference="/users/{id}",
        canonical_url="https://api.example.com/users/{id}",
        canonical_path="/users/{id}",
        base_url="https://api.example.com",
    )
    validated_p = asyncio.run(validator.validate_endpoint(param_ep))
    assert validated_p.validation_status == ValidationStatus.UNVALIDATED


# ---------------------------------------------------------------------------
# 9. Temporal Diff Tracker
# ---------------------------------------------------------------------------

def test_temporal_diff_tracker():
    ep_base = ApiEndpoint(
        endpoint_id="ep_b1",
        session_id="sess_base",
        raw_reference="/v1/users",
        canonical_url="https://api.com/v1/users",
        canonical_path="/v1/users",
        base_url="https://api.com",
        http_method="GET",
        api_version="v1",
    )
    ep_del = ApiEndpoint(
        endpoint_id="ep_b2",
        session_id="sess_base",
        raw_reference="/v1/legacy",
        canonical_url="https://api.com/v1/legacy",
        canonical_path="/v1/legacy",
        base_url="https://api.com",
        http_method="GET",
    )

    s1 = ApiIntelligenceSession(
        session_id="sess_1",
        target="https://api.com",
        profile="comprehensive_api_intelligence",
        endpoints=[ep_base, ep_del],
    )

    ep_new = ApiEndpoint(
        endpoint_id="ep_n1",
        session_id="sess_curr",
        raw_reference="/v1/reports",
        canonical_url="https://api.com/v1/reports",
        canonical_path="/v1/reports",
        base_url="https://api.com",
        http_method="GET",
    )
    ep_base_mod = ApiEndpoint(
        endpoint_id="ep_b1_mod",
        session_id="sess_curr",
        raw_reference="/v1/users",
        canonical_url="https://api.com/v1/users",
        canonical_path="/v1/users",
        base_url="https://api.com",
        http_method="POST",  # Method changed
        api_version="v1",
    )

    s2 = ApiIntelligenceSession(
        session_id="sess_2",
        target="https://api.com",
        profile="comprehensive_api_intelligence",
        endpoints=[ep_base_mod, ep_new],
    )

    delta = ApiTemporalDiffTracker.compute_diff(s1, s2)
    assert "/v1/reports" in delta.new_endpoints
    assert "/v1/legacy" in delta.removed_endpoints
    assert "/v1/users" in delta.modified_methods


# ---------------------------------------------------------------------------
# 10. Parameter Catalogue & Boolean Toggle Audit
# ---------------------------------------------------------------------------

def test_stage34_parameter_catalogue_audit():
    cat = get_stage34_api_intelligence_catalogue()
    assert cat["stage"] == 34
    assert cat["total_profiles"] == 5
    assert cat["total_parameters"] == len(STAGE34_PARAMETER_DEFINITIONS)

    # Verify EVERY boolean parameter has an explicit TOGGLE control
    for p in STAGE34_PARAMETER_DEFINITIONS:
        if p["param_type"] == ParameterType.BOOLEAN:
            assert p["control"] == ParameterControl.TOGGLE, f"Parameter {p['name']} must have TOGGLE control"
            assert "/" in p["cli_flag"], f"Boolean CLI flag {p['cli_flag']} must have ON/OFF duality"


# ---------------------------------------------------------------------------
# 11. Central Singleton Service & Pipeline
# ---------------------------------------------------------------------------

def test_api_intelligence_service_pipeline():
    config = ApiIntelligenceConfig(
        target="https://api.testservice.local",
        enable_method_inference=True,
        enable_grouping=True,
        enable_validation=False,
    )
    raw_urls = [
        "/api/v1/users/{id}",
        "/api/v1/users/create",
        "/api/v2/orders/list",
        "/api/v2/orders/{id}/cancel",
        "/graphql",
        "/healthz",
    ]

    session = asyncio.run(api_intel_service.discover_endpoints(config, raw_urls=raw_urls))
    assert session.session_id.startswith("api_sess_")
    assert session.total_endpoints >= 6
    assert session.total_groups >= 3
    assert session.unique_paths >= 6

    # Verify session is retrievable
    retrieved = api_intel_service.get_session(session.session_id)
    assert retrieved is not None
    assert retrieved.session_id == session.session_id

    # Filter query
    graphql_eps = api_intel_service.get_endpoints(session.session_id, category="graphql")
    assert len(graphql_eps) >= 1
    assert graphql_eps[0].category == ApiEndpointCategory.GRAPHQL


# ---------------------------------------------------------------------------
# 12. Multi-Format Exports & OpenAPI 3.0.3 Spec
# ---------------------------------------------------------------------------

def test_exports_and_openapi_generation():
    config = ApiIntelligenceConfig(target="https://api.spec.local")
    raw_urls = ["/api/v1/products/{product_id}?category=electronics&limit=10"]
    session = asyncio.run(api_intel_service.discover_endpoints(config, raw_urls=raw_urls))

    # JSON export
    json_out = api_intel_service.export_session(session.session_id, fmt="json")
    assert '"session_id"' in json_out

    # CSV export
    csv_out = api_intel_service.export_session(session.session_id, fmt="csv")
    assert "endpoint_id,canonical_path,method" in csv_out
    assert "/api/v1/products/{product_id}" in csv_out

    # Markdown export
    md_out = api_intel_service.export_session(session.session_id, fmt="markdown")
    assert "# ReconX Stage 34 — API Endpoint Intelligence Dossier" in md_out

    # HTML export
    html_out = api_intel_service.export_session(session.session_id, fmt="html")
    assert "<!DOCTYPE html>" in html_out

    # OpenAPI 3.0.3 draft specification
    openapi_out = api_intel_service.export_session(session.session_id, fmt="openapi")
    assert '"openapi": "3.0.3"' in openapi_out
    assert '"/api/v1/products/{product_id}"' in openapi_out
    assert '"parameters"' in openapi_out


# ---------------------------------------------------------------------------
# 13. CLI Subcommand Parity
# ---------------------------------------------------------------------------

def test_api_intel_cli():
    # 1. profiles
    res_prof = runner.invoke(cli_app, ["api-intel", "profiles"])
    assert res_prof.exit_code == 0
    assert "comprehensive_api_intelligence" in res_prof.stdout

    # 2. discover
    res_disc = runner.invoke(
        cli_app,
        ["api-intel", "discover", "https://api.cli-test.local/v1/status", "--no-validate"],
    )
    assert res_disc.exit_code == 0
    assert "API Intelligence Completed!" in res_disc.stdout

    # 3. list-sessions
    res_list = runner.invoke(cli_app, ["api-intel", "list-sessions"])
    assert res_list.exit_code == 0

    # 4. show with created session
    sessions = api_intel_service.list_sessions()
    assert len(sessions) > 0
    sess_id = sessions[0]["session_id"]

    res_show = runner.invoke(cli_app, ["api-intel", "show", sess_id])
    assert res_show.exit_code == 0
    assert "API Intelligence Dossier" in res_show.stdout

    # 5. groups
    res_grp = runner.invoke(cli_app, ["api-intel", "groups", sess_id])
    assert res_grp.exit_code == 0

    # 6. export
    res_exp = runner.invoke(cli_app, ["api-intel", "export", sess_id, "--format", "json"])
    assert res_exp.exit_code == 0
    assert sess_id in res_exp.stdout


# ---------------------------------------------------------------------------
# 14. FastAPI REST API Routes Parity
# ---------------------------------------------------------------------------

def test_api_intel_fastapi_routes():
    # GET /api/v1/api-intel/profiles
    res_prof = client.get("/api/v1/api-intel/profiles")
    assert res_prof.status_code == 200
    assert "comprehensive_api_intelligence" in res_prof.json()

    # POST /api/v1/api-intel/discover
    payload = {
        "target": "https://api.fastapi-test.local",
        "profile": "minimal_api_audit",
        "raw_urls": ["/api/v1/items", "/api/v1/items/{id}"],
        "enable_validation": False,
    }
    res_disc = client.post("/api/v1/api-intel/discover", json=payload)
    assert res_disc.status_code == 200
    data = res_disc.json()
    sess_id = data["session_id"]
    assert data["total_endpoints"] >= 2

    # GET /api/v1/api-intel/sessions
    res_sess = client.get("/api/v1/api-intel/sessions")
    assert res_sess.status_code == 200
    assert any(s["session_id"] == sess_id for s in res_sess.json())

    # GET /api/v1/api-intel/sessions/{id}
    res_detail = client.get(f"/api/v1/api-intel/sessions/{sess_id}")
    assert res_detail.status_code == 200
    assert res_detail.json()["session_id"] == sess_id

    # GET /api/v1/api-intel/sessions/{id}/endpoints
    res_eps = client.get(f"/api/v1/api-intel/sessions/{sess_id}/endpoints")
    assert res_eps.status_code == 200
    assert len(res_eps.json()) >= 2

    # GET /api/v1/api-intel/sessions/{id}/groups
    res_groups = client.get(f"/api/v1/api-intel/sessions/{sess_id}/groups")
    assert res_groups.status_code == 200

    # GET /api/v1/api-intel/sessions/{id}/export?fmt=openapi
    res_exp = client.get(f"/api/v1/api-intel/sessions/{sess_id}/export?fmt=openapi")
    assert res_exp.status_code == 200
    assert res_exp.json()["openapi"] == "3.0.3"


# ---------------------------------------------------------------------------
# 15. Dashboard V2 Structural Invariance
# ---------------------------------------------------------------------------

def test_dashboard_v2_invariance_stage34():
    dashboard_path = Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html"
    if not dashboard_path.exists():
        dashboard_path = Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html"
    assert dashboard_path.exists()
    html = dashboard_path.read_text(encoding="utf-8")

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
