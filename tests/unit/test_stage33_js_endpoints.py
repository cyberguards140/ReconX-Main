"""ReconX Stage 33 — Unit & Integration Test Suite.

Exhaustively verifies JavaScript endpoint extraction, AST parsing, constant propagation,
HTTP client recognition (fetch, XHR, Axios, jQuery, Angular, etc.), parameter extraction,
secret redaction, GraphQL/WebSocket discovery, host boundary classification,
parameter catalogue, CLI/API parity, SSRF defense, and Dashboard V2 invariance.
"""

import asyncio
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.js_endpoints.ast_parser import (
    AstNodeType,
    BinaryExpressionNode,
    CallExpressionNode,
    IdentifierNode,
    JsAstParser,
    LiteralNode,
    MemberExpressionNode,
    TemplateLiteralNode,
)
from reconx.core.js_endpoints.catalogue import (
    STAGE33_PROFILES,
    get_stage33_js_endpoints_catalogue,
)
from reconx.core.js_endpoints.classifier import EndpointClassifier
from reconx.core.js_endpoints.clients import HttpClientPatternRecognizer
from reconx.core.js_endpoints.graphql import GraphQLReferenceExtractor
from reconx.core.js_endpoints.history import JsEndpointHistoricalTracker
from reconx.core.js_endpoints.hosts import HostReferenceExtractor
from reconx.core.js_endpoints.models import (
    EndpointCategory,
    EndpointProvenance,
    ExtractionConfidence,
    ExtractionMethod,
    GraphQLOperationType,
    HttpClientType,
    JsEndpointReference,
    JsExtractionConfig,
    JsExtractionSession,
    JsGraphQLReference,
    JsHostReference,
    JsHostingBoundary,
    JsParameterReference,
    JsWebSocketReference,
    ParameterType,
    ResolutionStatus,
    WebSocketProtocol,
)
from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterType as UniversalParamType,
)
from reconx.core.js_endpoints.parameters import ParameterExtractor
from reconx.core.js_endpoints.service import JsEndpointExtractionService, js_endpoint_service
from reconx.core.js_endpoints.websockets import WebSocketReferenceExtractor

runner = CliRunner()


# ---------------------------------------------------------------------------
# 1. Enums and Models
# ---------------------------------------------------------------------------

def test_stage33_enums_and_models():
    assert EndpointCategory.REST_API == "rest_api"
    assert EndpointCategory.GRAPHQL == "graphql"
    assert EndpointCategory.AUTH_ROUTE == "auth_route"
    assert EndpointCategory.HEALTH_CHECK == "health_check"

    assert ResolutionStatus.RESOLVED == "resolved"
    assert ResolutionStatus.PARTIALLY_RESOLVED == "partially_resolved"
    assert ResolutionStatus.UNRESOLVED == "unresolved"

    assert HttpClientType.FETCH == "fetch"
    assert HttpClientType.AXIOS == "axios"
    assert HttpClientType.XMLHTTPREQUEST == "xmlhttprequest"
    assert HttpClientType.WEBSOCKET_CTOR == "websocket_ctor"

    config = JsExtractionConfig(target="https://target.com")
    assert config.enable_constant_propagation is True
    assert config.include_fetch_xhr is True
    assert config.include_graphql is True


# ---------------------------------------------------------------------------
# 2. AST Tokenizer & Parser (Literals & Template Strings)
# ---------------------------------------------------------------------------

def test_ast_parser_literals_and_templates():
    source = """
    const str1 = 'hello';
    const str2 = "world";
    const tmpl1 = `plain template`;
    const tmpl2 = `/api/users/${userId}/profile`;
    """
    parser = JsAstParser()
    parser.parse_source(source)

    assert len(parser.all_literals) >= 2
    assert len(parser.all_templates) >= 2

    # Verify template quasis & expression placeholders
    t2 = parser.all_templates[1]
    assert t2.quasis == ["/api/users/", "/profile"]
    assert len(t2.expressions) == 1
    assert getattr(t2.expressions[0], "name", "") == "userId"


# ---------------------------------------------------------------------------
# 3. Binary Expressions & Constant Propagation
# ---------------------------------------------------------------------------

def test_ast_parser_constant_propagation():
    source = """
    const API_BASE = '/api';
    const V1 = API_BASE + '/v1';
    const USERS = V1 + '/users';
    fetch(USERS);
    const DYNAMIC = API_BASE + '/items/' + itemId;
    fetch(DYNAMIC);
    """
    parser = JsAstParser(enable_constant_propagation=True)
    parser.parse_source(source)

    assert parser.constants.get("API_BASE") == "/api"
    assert parser.constants.get("V1") == "/api/v1"
    assert parser.constants.get("USERS") == "/api/v1/users"

    assert len(parser.call_expressions) == 2

    # Call 1: fetch(USERS) -> resolved to '/api/v1/users'
    call1 = parser.call_expressions[0]
    res_str1, status1, vars1 = parser.evaluate_expression_fidelity(call1.arguments[0])
    assert res_str1 == "/api/v1/users"
    assert status1 == ResolutionStatus.RESOLVED
    assert vars1 == []

    # Call 2: fetch(DYNAMIC) -> partially resolved to '/api/items/${itemId}'
    call2 = parser.call_expressions[1]
    res_str2, status2, vars2 = parser.evaluate_expression_fidelity(call2.arguments[0])
    assert res_str2 == "/api/items/${itemId}"
    assert status2 == ResolutionStatus.PARTIALLY_RESOLVED
    assert "itemId" in vars2


# ---------------------------------------------------------------------------
# 4. AST Parser Resource Budgets
# ---------------------------------------------------------------------------

def test_ast_parser_budget_limits():
    # Test max nodes cutoff
    parser = JsAstParser(max_nodes=10)
    huge_source = "const a = 1;\n" * 100
    parser.parse_source(huge_source)
    assert parser.node_count <= 15


# ---------------------------------------------------------------------------
# 5. HTTP Client: Fetch & XMLHttpRequest
# ---------------------------------------------------------------------------

def test_http_client_fetch_and_xhr():
    source = """
    fetch('/api/v1/data', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-API-Key': 'secret'
        }
    });

    const xhr = new XMLHttpRequest();
    xhr.open('PUT', '/api/v2/update');
    """
    parser = JsAstParser()
    parser.parse_source(source)

    assert len(parser.call_expressions) >= 2

    call1 = parser.call_expressions[0]
    req1 = HttpClientPatternRecognizer.analyze_call_expression(call1)
    assert req1 is not None
    assert req1.client_type == HttpClientType.FETCH
    assert req1.method == "POST"
    assert req1.content_type == "application/json"
    assert "X-API-Key" in req1.headers

    # xhr.open call
    open_calls = [c for c in parser.call_expressions if isinstance(c.callee, MemberExpressionNode) and c.callee.property == "open"]
    assert len(open_calls) >= 1
    req2 = HttpClientPatternRecognizer.analyze_call_expression(open_calls[0])
    assert req2 is not None
    assert req2.client_type == HttpClientType.XMLHTTPREQUEST
    assert req2.method == "PUT"


# ---------------------------------------------------------------------------
# 6. HTTP Client: Axios, jQuery, Angular, Superagent, Ky
# ---------------------------------------------------------------------------

def test_http_client_axios_and_libraries():
    source = """
    axios.get('/api/users', { params: { page: 1, limit: 10 } });
    axios.post('/auth/login', { user: 'admin' });
    axios.create({ baseURL: 'https://api.external.com' });
    $.ajax({ url: '/api/cart', method: 'DELETE' });
    this.http.get('/angular/api/items');
    ky.get('/ky/endpoint');
    superagent.post('/superagent/resource');
    """
    parser = JsAstParser()
    parser.parse_source(source)

    clients_found = []
    for call in parser.call_expressions:
        req = HttpClientPatternRecognizer.analyze_call_expression(call)
        if req:
            clients_found.append((req.client_type, req.method))

    client_types = [c[0] for c in clients_found]
    assert HttpClientType.AXIOS in client_types
    assert HttpClientType.JQUERY_AJAX in client_types
    assert HttpClientType.ANGULAR_HTTP in client_types
    assert HttpClientType.KY in client_types
    assert HttpClientType.SUPERAGENT in client_types


# ---------------------------------------------------------------------------
# 7. Endpoint Classifier
# ---------------------------------------------------------------------------

def test_endpoint_classifier():
    # REST API
    cat1, conf1, lvl1, _, ver1, base1 = EndpointClassifier.classify_endpoint("/api/v1/orders", HttpClientType.FETCH)
    assert cat1 == EndpointCategory.REST_API
    assert conf1 >= 0.85
    assert lvl1 in (ExtractionConfidence.HIGH_REQUEST, ExtractionConfidence.CONFIRMED_STATIC)
    assert ver1 == "v1"
    assert base1 == "/api/v1"

    # GraphQL
    cat2, conf2, _, _, _, _ = EndpointClassifier.classify_endpoint("/api/graphql")
    assert cat2 == EndpointCategory.GRAPHQL

    # Auth route
    cat3, conf3, _, _, _, _ = EndpointClassifier.classify_endpoint("/oauth/token")
    assert cat3 == EndpointCategory.AUTH_ROUTE

    # Health check
    cat4, conf4, _, _, _, _ = EndpointClassifier.classify_endpoint("/healthz")
    assert cat4 == EndpointCategory.HEALTH_CHECK

    # Static asset
    cat5, conf5, _, _, _, _ = EndpointClassifier.classify_endpoint("/assets/logo.svg")
    assert cat5 == EndpointCategory.STATIC_ASSET

    # WebSocket
    cat6, conf6, _, _, _, _ = EndpointClassifier.classify_endpoint("wss://stream.target.com/feed")
    assert cat6 == EndpointCategory.WEBSOCKET


# ---------------------------------------------------------------------------
# 8. Parameter Extraction & Redaction
# ---------------------------------------------------------------------------

def test_parameter_extractor_and_redaction():
    url_with_params = "/api/v1/users/:userId/orders/{orderId}?sort=asc&page=2&api_key=SECRET12345&token=JWT98765"
    q_names, p_placeholders, records = ParameterExtractor.extract_from_endpoint(
        endpoint_id="ep_123",
        endpoint_str=url_with_params,
        source_script_url="https://target.com/app.js",
        line=42,
    )

    assert ":userId" in p_placeholders
    assert ":orderId" in p_placeholders
    assert "sort" in q_names
    assert "page" in q_names
    assert "api_key" in q_names
    assert "token" in q_names

    # Check secret redaction
    for rec in records:
        if rec.param_name in ("api_key", "token"):
            assert rec.example_literal == "[REDACTED_SECRET]"
        elif rec.param_name == "sort":
            assert rec.example_literal == "asc"


# ---------------------------------------------------------------------------
# 9. GraphQL Reference Extraction
# ---------------------------------------------------------------------------

def test_graphql_reference_extractor():
    source = """
    const GET_PROFILE = gql`
        query GetUserProfile {
            user { id username email }
        }
    `;

    const MUTATE = gql`
        mutation CreatePayment {
            charge(amount: 100) { success }
        }
    `;

    const client = new GraphQLClient('/api/graphql');
    """
    refs = GraphQLReferenceExtractor.extract_from_source(source, "https://target.com/main.js")
    assert len(refs) >= 3

    op_names = [r.operation_name for r in refs if r.operation_name]
    assert "GetUserProfile" in op_names
    assert "CreatePayment" in op_names

    endpoints = [r.endpoint_url for r in refs if r.endpoint_url]
    assert any("/api/graphql" in ep for ep in endpoints)


# ---------------------------------------------------------------------------
# 10. WebSocket & EventSource Extraction
# ---------------------------------------------------------------------------

def test_websocket_reference_extractor():
    source = """
    const ws = new WebSocket('wss://stream.target.com/v1/realtime');
    const es = new EventSource('/api/sse/notifications');
    const fallbackWs = 'ws://insecure.target.com/chat';
    """
    refs = WebSocketReferenceExtractor.extract_from_source(source, "https://target.com/bundle.js")
    assert len(refs) >= 3

    urls = [r.url for r in refs]
    assert "wss://stream.target.com/v1/realtime" in urls
    assert "/api/sse/notifications" in urls
    assert "ws://insecure.target.com/chat" in urls

    ws_secure = next(r for r in refs if r.url == "wss://stream.target.com/v1/realtime")
    assert ws_secure.is_secure is True
    assert ws_secure.protocol == WebSocketProtocol.WSS

    sse_ref = next(r for r in refs if r.url == "/api/sse/notifications")
    assert sse_ref.protocol == WebSocketProtocol.EVENT_SOURCE
    assert sse_ref.constructor_type == HttpClientType.EVENT_SOURCE_CTOR


# ---------------------------------------------------------------------------
# 11. Hostname, Domain & SaaS Boundary Extraction
# ---------------------------------------------------------------------------

def test_host_reference_extractor():
    source = """
    const stripe = Stripe('https://api.stripe.com/v1/charges');
    const gtm = 'https://www.googletagmanager.com/gtm.js';
    const cdn = 'https://cdnjs.cloudflare.com/ajax/libs/react/18.2.0/react.min.js';
    const apiInternal = 'https://sub.target.com/api';
    const selfHost = 'https://target.com/resource';
    """
    hosts = HostReferenceExtractor.extract_from_source(source, "https://target.com/app.js", "https://target.com")
    assert len(hosts) >= 4

    h_map = {h.hostname: h for h in hosts}
    assert "api.stripe.com" in h_map
    assert h_map["api.stripe.com"].service_name == "Stripe Payments"
    assert h_map["api.stripe.com"].hosting_classification == JsHostingBoundary.EXTERNAL_SAAS

    assert "cdnjs.cloudflare.com" in h_map
    assert h_map["cdnjs.cloudflare.com"].hosting_classification == JsHostingBoundary.CDN_HOSTED

    assert "sub.target.com" in h_map
    assert h_map["sub.target.com"].hosting_classification == JsHostingBoundary.SAME_SITE

    assert "target.com" in h_map
    assert h_map["target.com"].hosting_classification == JsHostingBoundary.SAME_ORIGIN


# ---------------------------------------------------------------------------
# 12. Historical Endpoint Tracker
# ---------------------------------------------------------------------------

def test_js_endpoint_historical_tracker():
    now = JsEndpointReference(
        endpoint_id="ep_1",
        raw_reference="/api/v1/users",
        normalized_endpoint="/api/v1/users",
        category=EndpointCategory.REST_API,
        source_script_url="https://target.com/main.js",
    )
    now_new = JsEndpointReference(
        endpoint_id="ep_2",
        raw_reference="/api/v2/products",
        normalized_endpoint="/api/v2/products",
        category=EndpointCategory.REST_API,
        source_script_url="https://target.com/main.js",
    )

    historical_urls = [
        "/api/v1/users",
        "/api/v1/legacy_checkout",
    ]

    diff = JsEndpointHistoricalTracker.compare_endpoints([now, now_new], historical_urls)
    assert len(diff) >= 3

    statuses = {d["endpoint"]: d["status"] for d in diff}
    assert statuses.get("/api/v1/users") == "active_current_and_historical"
    assert statuses.get("/api/v2/products") == "new_endpoint"
    assert statuses.get("/api/v1/legacy_checkout") == "unobserved_historical_endpoint"


# ---------------------------------------------------------------------------
# 13. Parameter Catalogue Verification
# ---------------------------------------------------------------------------

def test_stage33_catalogue():
    catalogue = get_stage33_js_endpoints_catalogue()
    assert "reconx_native_js_extractor" in catalogue
    assert "jsluice_extractor" in catalogue

    native_schema = catalogue["reconx_native_js_extractor"]
    assert native_schema.total_parameters >= 18
    assert native_schema.boolean_count >= 10

    # Verify all boolean toggles have explicit ON/OFF
    for p in native_schema.parameters.values():
        if p.param_type == UniversalParamType.BOOLEAN:
            assert p.control == ParameterControl.TOGGLE


# ---------------------------------------------------------------------------
# 14. End-to-End Service Mocked Workflow
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_js_endpoint_service_mocked():
    service = JsEndpointExtractionService()
    config = JsExtractionConfig(
        target="https://target.com",
        profile="comprehensive_endpoint_extraction",
        enable_constant_propagation=True,
        include_fetch_xhr=True,
        include_axios_clients=True,
        include_graphql=True,
        include_websockets=True,
        include_parameters=True,
        include_hosts=True,
        include_historical=True,
    )

    mock_scripts = [
        {
            "url": "https://target.com/static/bundle.js",
            "content": """
            const API_ROOT = '/api';
            const V1 = API_ROOT + '/v1';
            fetch(V1 + '/users?sort=desc&limit=50', {
                method: 'GET',
                headers: { 'Accept': 'application/json' }
            });

            axios.post('/auth/token', { grant: 'password' });

            const dynamicOrder = `${API_ROOT}/orders/${orderId}`;
            fetch(dynamicOrder);

            new WebSocket('wss://stream.target.com/live');
            new EventSource('/api/events');

            gql`query GetSettings { config { theme debug } }`;

            const stripeUrl = 'https://api.stripe.com/v1/tokens';
            """,
            "referring_pages": ["https://target.com/"],
        }
    ]

    mock_historical = ["/api/v1/users", "/api/v0/deprecated"]

    session = await service.extract_endpoints(
        config=config,
        cross_stage_scripts=mock_scripts,
        cross_stage_historical=mock_historical,
    )

    assert session.session_id.startswith("js_ep_sess_")
    assert session.total_endpoints >= 4
    assert session.resolved_endpoints >= 2
    assert session.partially_resolved_endpoints >= 1
    assert session.total_parameters >= 2
    assert session.total_graphql_refs >= 1
    assert session.total_websocket_refs >= 2
    assert session.total_host_refs >= 1

    # Verify export
    json_export = service.export_session(session.session_id, "json")
    assert "js_ep_sess_" in json_export

    csv_export = service.export_session(session.session_id, "csv")
    assert "Endpoint ID" in csv_export
    assert "/api/v1/users" in csv_export

    md_export = service.export_session(session.session_id, "markdown")
    assert "JavaScript Endpoint Extraction Report" in md_export

    html_export = service.export_session(session.session_id, "html")
    assert "ReconX JavaScript Endpoint Intelligence" in html_export


# ---------------------------------------------------------------------------
# 15. CLI Command Integration
# ---------------------------------------------------------------------------

def test_js_endpoints_cli():
    # Profiles command
    res_prof = runner.invoke(cli_app, ["js-endpoints", "profiles"])
    assert res_prof.exit_code == 0
    assert "comprehensive_endpoint_extraction" in res_prof.output

    # Extract command
    res_ext = runner.invoke(cli_app, ["js-endpoints", "extract", "https://example.com", "--allow-private-ips"])
    assert res_ext.exit_code == 0
    assert "Endpoint Extraction Completed!" in res_ext.output


# ---------------------------------------------------------------------------
# 16. REST API Integration
# ---------------------------------------------------------------------------

def test_js_endpoints_api():
    client = TestClient(fastapi_app)

    # GET /profiles
    resp_prof = client.get("/api/v1/js-endpoints/profiles")
    assert resp_prof.status_code == 200
    assert "comprehensive_endpoint_extraction" in resp_prof.json()

    # POST /extract
    payload = {
        "target": "https://example.com",
        "profile": "passive_endpoint_inventory",
        "allow_private_ips": True,
        "scripts": [
            {
                "url": "https://example.com/main.js",
                "content": "fetch('/api/v1/profile'); axios.get('/api/v2/feed');",
            }
        ]
    }
    resp_ext = client.post("/api/v1/js-endpoints/extract", json=payload)
    assert resp_ext.status_code == 200
    data = resp_ext.json()
    sess_id = data["session_id"]
    assert sess_id.startswith("js_ep_sess_")

    # GET /sessions/{id}/endpoints
    resp_ep = client.get(f"/api/v1/js-endpoints/sessions/{sess_id}/endpoints")
    assert resp_ep.status_code == 200
    assert len(resp_ep.json()) >= 2


# ---------------------------------------------------------------------------
# 17. Anti-SSRF Rejection Verification
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_anti_ssrf_rejection_stage33():
    service = JsEndpointExtractionService()
    cfg_loopback = JsExtractionConfig(target="http://127.0.0.1:8080", allow_private_ips=False)

    with pytest.raises(ValueError) as excinfo:
        await service.extract_endpoints(cfg_loopback)
    assert "anti-SSRF" in str(excinfo.value)


# ---------------------------------------------------------------------------
# 18. Dashboard V2 Structural Invariance
# ---------------------------------------------------------------------------

def test_dashboard_v2_invariance_stage33():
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
