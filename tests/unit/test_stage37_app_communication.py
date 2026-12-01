"""
ReconX Stage 37 — Comprehensive Functional, Correlation, History, CLI, API & Dashboard V2 Tests.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from typer.testing import CliRunner

from reconx.api.dependencies import get_current_user, require_operator
from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.api_intelligence.models import (
    ApiEndpoint,
    ApiEndpointCategory,
    ApiEndpointGroup,
    ApiIntelligenceSession,
    ApiStyle,
)
from reconx.core.api_intelligence.service import api_intel_service
from reconx.core.api_parameters.models import (
    ParameterConfig,
    ParameterEvidenceType,
    ParameterLocation,
    ParameterRecord,
    ParameterRequiredness,
    ParameterSession,
    ParameterStructuralType,
    SemanticCategory,
    SensitivityLabel,
)
from reconx.core.api_parameters.service import api_param_service
from reconx.core.api_schema.models import (
    ApiSchemaConfig,
    ApiSchemaSession,
    NormalizedOperation,
    NormalizedServer,
    NormalizedSpecDocument,
)
from reconx.core.api_schema.service import api_schema_service
from reconx.core.app_communication.catalogue import (
    MANDATORY_PRIVACY_FLAGS,
    STAGE37_PROFILES,
    get_stage37_parameter_schema,
    resolve_stage37_config,
)
from reconx.core.app_communication.models import (
    AmbiguousHandlingPolicy,
    AppCommConfig,
    ApplicationIdentity,
    CommunicationChangeType,
    ConfigValueSource,
    DynamicReferenceClassification,
    EndpointMatchingPolicy,
    EvidenceState,
    FrontendApiCallSiteRecord,
    FrontendApiClientRecord,
    FrontendAssetIdentity,
    ProtocolType,
    RelationshipClassification,
    ServiceCategory,
    UnmatchedKind,
)
from reconx.core.app_communication.persistence import AppCommunicationRepository
from reconx.core.app_communication.service import AppCommunicationService
from reconx.core.http.models import (
    HttpMethod,
    HttpResponseObservation,
    HttpStatusClass,
    RedirectChain,
    ResponseCategory,
)
from reconx.core.parameters.registry import parameter_registry
from reconx.core.topology.models import TopologyRelationshipType


runner = CliRunner()


def _setup_sqlite_repo(tmp_path: Path, name: str = "s37.db") -> AppCommunicationRepository:
    db_file = tmp_path / name
    eng = create_engine(f"sqlite:///{db_file}")

    @event.listens_for(eng, "connect")
    def _fk(dbapi_conn, _rec):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    return AppCommunicationRepository(engine=eng)


def test_stage37_parameter_catalogue_and_tristate_config():
    # Core 23 Stage 5 tools invariance + Stage 37 subsystem registration
    assert len(parameter_registry.list_schemas()) == 23
    s37 = parameter_registry.get_schema("app_communication")
    assert s37 is not None
    assert s37.total_parameters == 53
    assert s37.boolean_count == 34
    assert s37.non_boolean_count == 19
    assert s37.supported_count == 53
    assert len(STAGE37_PROFILES) == 5

    # Default inheritance
    cfg_def, flags_def, warns_def = resolve_stage37_config(profile="passive_standard")
    assert flags_def["enable_relationship_mapping"].source == ConfigValueSource.INHERITED_DEFAULT
    assert flags_def["enable_relationship_mapping"].value is True
    assert warns_def == []

    # Explicit OFF honors toggle while mandatory privacy guards remain forced ON with warnings
    cfg_off, flags_off, warns_off = resolve_stage37_config(
        profile="deep_frontend_correlation",
        explicit_overrides={
            "enable_spec_correlation": False,
            "redact_secrets": False,
            "redact_exports": False,
            "redact_dashboard_previews": False,
            "safe_source_excerpts": False,
        },
    )
    assert cfg_off.enable_spec_correlation is False
    assert flags_off["enable_spec_correlation"].source == ConfigValueSource.EXPLICITLY_OFF
    for mf in MANDATORY_PRIVACY_FLAGS:
        assert getattr(cfg_off, mf) is True
        assert flags_off[mf].value is True
        assert flags_off[mf].source == ConfigValueSource.EXPLICITLY_ON
    assert len(warns_off) == 4


def test_stage37_master_switch_off_and_cancellation(tmp_path):
    svc = AppCommunicationService()
    svc._repo = _setup_sqlite_repo(tmp_path, "disabled.db")
    sess = svc.build_communication_map(
        "https://app.example.com",
        raw_js_sources=[("https://app.example.com/app.js", 'fetch("/api/users")')],
        explicit_overrides={"enable_relationship_mapping": False},
    )
    assert sess.status == "disabled"
    assert len(sess.relationships) == 0

    svc._cancelled.add("acomm-pre-cancel")
    csess = svc.build_communication_map(
        "https://app.example.com",
        session_id="acomm-pre-cancel",
        raw_js_sources=[("https://app.example.com/app.js", 'fetch("/api/users")')],
    )
    assert csess.status == "cancelled"
    assert csess.cancelled is True


def test_stage37_origin_ports_idn_subdomains_and_matching_paths(tmp_path):
    svc = AppCommunicationService()
    svc._repo = _setup_sqlite_repo(tmp_path, "origins.db")

    s34_sess = ApiIntelligenceSession(session_id="s34-origins", target="app.example.com", profile="comprehensive_api_intelligence")
    s34_sess.endpoints = [
        ApiEndpoint(
            endpoint_id="ep-users-1",
            session_id=s34_sess.session_id,
            raw_reference="https://app.example.com/api/v1/users",
            canonical_url="https://app.example.com/api/v1/users",
            canonical_path="/api/v1/users",
            base_url="https://app.example.com",
            http_method="GET",
            host="app.example.com",
        ),
        ApiEndpoint(
            endpoint_id="ep-users-prof-2",
            session_id=s34_sess.session_id,
            raw_reference="https://app.example.com/api/v1/users/profile",
            canonical_url="https://app.example.com/api/v1/users/profile",
            canonical_path="/api/v1/users/profile",
            base_url="https://app.example.com",
            http_method="GET",
            host="app.example.com",
        ),
        ApiEndpoint(
            endpoint_id="ep-users-8443-3",
            session_id=s34_sess.session_id,
            raw_reference="https://app.example.com:8443/api/v1/users",
            canonical_url="https://app.example.com:8443/api/v1/users",
            canonical_path="/api/v1/users",
            base_url="https://app.example.com:8443",
            http_method="GET",
            host="app.example.com",
        ),
    ]
    api_intel_service._sessions[s34_sess.session_id] = s34_sess

    try:
        js = """
        fetch("https://app.example.com/api/v1/users");
        fetch("https://app.example.com/api/v1/users/profile");
        fetch("https://app.example.com:8443/api/v1/users");
        fetch("https://münchen.example/api/ping");
        """
        sess = svc.build_communication_map(
            "*",
            stage34_session_id=s34_sess.session_id,
            raw_js_sources=[
                ("https://app.example.com/main.js", js),
                ("https://app.example.com:8443/admin.js", 'fetch("/api/v1/users");'),
            ],
            profile="strict_origin_and_method",
        )
        ep_by_url = {r.endpoint_url: r for r in sess.relationships}
        # Distinct path /users vs /users/profile must match their own exact endpoint IDs
        r_users = ep_by_url["https://app.example.com/api/v1/users"]
        r_prof = ep_by_url["https://app.example.com/api/v1/users/profile"]
        r_8443 = ep_by_url["https://app.example.com:8443/api/v1/users"]
        assert r_users.endpoint_id != r_prof.endpoint_id
        assert r_8443.endpoint_id != r_users.endpoint_id
        # Distinct port isolates application identity
        app_origins = {a.origin for a in sess.applications}
        assert "https://app.example.com" in app_origins
        assert "https://app.example.com:8443" in app_origins
        # IDN punycode normalized cleanly in target relationships
        assert "xn--mnchen-3ya.example" in {r.endpoint_host for r in sess.relationships}
    finally:
        api_intel_service._sessions.pop(s34_sess.session_id, None)


def test_stage37_clients_dynamic_refs_specs_params_http_and_unmatched(tmp_path):
    svc = AppCommunicationService()
    svc._repo = _setup_sqlite_repo(tmp_path, "multistage.db")

    # Stage 34 endpoints & group
    s34 = ApiIntelligenceSession(session_id="s34-shop", target="shop.example.com", profile="comprehensive_api_intelligence")
    ep_users = ApiEndpoint(
        endpoint_id="ep-shop-users",
        session_id=s34.session_id,
        raw_reference="https://api.shop.example.com/v1/users",
        canonical_url="https://api.shop.example.com/v1/users",
        canonical_path="/v1/users",
        base_url="https://api.shop.example.com",
        http_method="GET",
        host="api.shop.example.com",
        resource_noun="users",
    )
    ep_order = ApiEndpoint(
        endpoint_id="ep-shop-order",
        session_id=s34.session_id,
        raw_reference="https://api.shop.example.com/v1/orders/{id}",
        canonical_url="https://api.shop.example.com/v1/orders/{id}",
        canonical_path="/v1/orders/{id}",
        base_url="https://api.shop.example.com",
        http_method="GET",
        host="api.shop.example.com",
        resource_noun="orders",
    )
    ep_orphan = ApiEndpoint(
        endpoint_id="ep-shop-orphan",
        session_id=s34.session_id,
        raw_reference="https://api.shop.example.com/v1/internal/healthz",
        canonical_url="https://api.shop.example.com/v1/internal/healthz",
        canonical_path="/v1/internal/healthz",
        base_url="https://api.shop.example.com",
        http_method="GET",
        host="api.shop.example.com",
        resource_noun="internal",
    )
    grp_users = ApiEndpointGroup(
        group_id="grp-shop-users",
        session_id=s34.session_id,
        base_url="https://api.shop.example.com",
        resource_noun="users",
        endpoint_ids=[ep_users.endpoint_id, ep_order.endpoint_id],
    )
    s34.endpoints = [ep_users, ep_order, ep_orphan]
    s34.groups = [grp_users]
    api_intel_service._sessions[s34.session_id] = s34

    # Stage 35 schema operations
    s35 = ApiSchemaSession(target="shop.example.com", config=ApiSchemaConfig())
    doc35 = NormalizedSpecDocument(
        spec_id="spec-1",
        session_id=s35.session_id,
        target="shop.example.com",
        servers=[NormalizedServer(url="https://api.shop.example.com", resolved_base_url="https://api.shop.example.com")],
        operations=[
            NormalizedOperation(
                spec_id="spec-1",
                session_id=s35.session_id,
                operation_id="listUsers",
                path="/v1/users",
                normalized_path="/v1/users",
                http_method="GET",
                base_url="https://api.shop.example.com",
            ),
            NormalizedOperation(
                spec_id="spec-1",
                session_id=s35.session_id,
                operation_id="adminAuditExport",
                path="/v1/admin/audit-export",
                normalized_path="/v1/admin/audit-export",
                http_method="POST",
                base_url="https://api.shop.example.com",
            ),
        ],
    )
    s35.specs = [doc35]
    api_schema_service._sessions[s35.session_id] = s35

    # Stage 36 parameter records
    s36 = ParameterSession(target="shop.example.com", config=ParameterConfig())
    s36.parameters = [
        ParameterRecord(
            session_id=s36.session_id,
            application="shop.example.com",
            host="api.shop.example.com",
            endpoint_path="/v1/users",
            http_method="GET",
            original_name="page_size",
            normalized_name="page_size",
            structural_path="page_size",
            location=ParameterLocation.QUERY,
            original_location="query",
            structural_type=ParameterStructuralType.INTEGER,
            requiredness=ParameterRequiredness.EXPLICITLY_OPTIONAL,
            sensitivity_label=SensitivityLabel.NO_SENSITIVITY_SIGNAL,
            semantic_category=SemanticCategory.PAGINATION,
            evidence_types=[ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS],
            primary_evidence=ParameterEvidenceType.EXPLICITLY_REFERENCED_IN_JS,
        )
    ]
    api_param_service._sessions[s36.session_id] = s36

    # Stage 24 HTTP observation corroborating /v1/users
    obs = HttpResponseObservation(
        observation_id="http-obs-1",
        target="api.shop.example.com",
        requested_url="https://api.shop.example.com/v1/users",
        final_url="https://api.shop.example.com/v1/users",
        method=HttpMethod.GET,
        status_code=200,
        status_class=HttpStatusClass.SUCCESS,
        response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
        redirect_chain=RedirectChain(initial_url="https://api.shop.example.com/v1/users", final_url="https://api.shop.example.com/v1/users"),
    )

    js = """
    const API_ROOT = "https://api.shop.example.com/v1";
    const api = axios.create({ baseURL: API_ROOT, headers: { "X-Client-Version": "3.7" } });
    api.get("/users?page_size=25");
    api.post("/users", payload); // method mismatch vs GET
    fetch("https://api.shop.example.com/v1/orders/42");
    ky.get(`/v1/reports/${reportId}`);
    $.ajax("/api/legacy-unmatched");
    fetch("https://api.stripe.com/v1/payment_intents");
    new WebSocket("wss://ws.shop.example.com/live");
    new EventSource("https://events.shop.example.com/stream");
    """

    try:
        sess = svc.build_communication_map(
            "shop.example.com",
            stage34_session_id=s34.session_id,
            stage35_session_id=s35.session_id,
            stage36_session_id=s36.session_id,
            http_observations=[obs],
            raw_js_sources=[("https://shop.example.com/static/main.js", js)],
            raw_pages=[{"url": "https://shop.example.com/orders", "title": "Orders", "assets": ["https://shop.example.com/static/chunk-empty.js"]}],
        )

        # Verify client detection
        libs = {c.library for c in sess.clients}
        assert "axios" in libs
        assert any(c.configured_base_url == "https://api.shop.example.com/v1" for c in sess.clients)

        # Static reference /v1/users resolved via baseURL, matched Stage 34 endpoint, Stage 35 spec op, Stage 24 HTTP observation preserved
        users_rels = svc.query_relationships(sess.session_id, endpoint="/v1/users", method="GET")
        assert len(users_rels) >= 1
        ru = users_rels[0]
        assert ru.endpoint_id == ep_users.endpoint_id
        assert ru.spec_operation_id == "listUsers"
        assert ru.classification in (RelationshipClassification.EXACT_BASE_URL_RESOLUTION, RelationshipClassification.EXACT_STATIC_REFERENCE)
        assert ru.evidence_state == EvidenceState.STATIC_REFERENCE_DISCOVERED
        assert any("Stage 24 HTTP observation" in s for s in ru.supporting_evidence)

        # Path template /v1/orders/42 -> /v1/orders/{id}
        order_rels = svc.query_relationships(sess.session_id, endpoint="/v1/orders/42")
        assert order_rels and order_rels[0].endpoint_id == ep_order.endpoint_id

        # Third-party Stripe payment_service
        tp = svc.get_third_party_relationships(sess.session_id, service_category="payment_service")
        assert len(tp) == 1
        assert tp[0].endpoint_host == "api.stripe.com"

        # Protocols (WebSocket & SSE)
        assert any(r.protocol == ProtocolType.SECURE_WEBSOCKET for r in sess.relationships)
        assert any(r.protocol == ProtocolType.SERVER_SENT_EVENTS for r in sess.relationships)

        # Parameter flows bridged Stage 36/33
        flows = svc.get_parameter_flows(sess.session_id, param_name="page_size")
        assert len(flows) >= 1

        # Unmatched & Orphaned explanations
        kinds = {u.kind for u in sess.unmatched_orphans}
        assert UnmatchedKind.UNMATCHED_FRONTEND_REF in kinds
        assert UnmatchedKind.ORPHANED_BACKEND_ENDPOINT in kinds
        assert UnmatchedKind.UNREFERENCED_SPEC_OPERATION in kinds

        # Reverse lookup endpoint -> apps
        rev = svc.get_relationships_for_endpoint(sess.session_id, ep_users.endpoint_id)
        assert len(rev) >= 1

        # Stage 22 Topology projection without enum mutation + bounded graph query
        assert len(list(TopologyRelationshipType)) == 37
        assert sess.graph_metrics["nodes_projected"] > 0
        gview = svc.get_graph_view(sess.session_id, max_nodes=25, max_edges=40, max_depth=2)
        assert len(gview["nodes"]) <= 25
        assert len(gview["edges"]) <= 40

        # Method mismatch flagged on conflicting evidence
        post_rels = svc.query_relationships(sess.session_id, endpoint="/v1/users", method="POST")
        assert post_rels and any("Method mismatch" in c for c in post_rels[0].conflicting_evidence)
    finally:
        api_intel_service._sessions.pop(s34.session_id, None)
        api_schema_service._sessions.pop(s35.session_id, None)
        api_param_service._sessions.pop(s36.session_id, None)


def test_stage37_history_snapshots_and_diffs(tmp_path):
    svc = AppCommunicationService()
    svc._repo = _setup_sqlite_repo(tmp_path, "history.db")

    s1 = svc.build_communication_map(
        "https://evo.example.com",
        raw_js_sources=[("https://evo.example.com/a.js", 'fetch("https://api.evo.example.com/v1/old"); fetch("https://api.evo.example.com/v1/keep");')],
    )
    s2 = svc.build_communication_map(
        "https://evo.example.com",
        raw_js_sources=[("https://evo.example.com/a.js", 'fetch("https://api.evo.example.com/v1/new"); fetch("https://api.evo.example.com/v1/keep");')],
    )
    rep = svc.compare_sessions(s1.session_id, s2.session_id)
    assert rep.added_count >= 1
    assert rep.no_longer_observed_count >= 1
    ctypes = {c.change_type for c in rep.changes}
    assert CommunicationChangeType.ADDED in ctypes
    assert CommunicationChangeType.NO_LONGER_OBSERVED in ctypes

    # Verify DB persistence under FK constraints
    with svc.repo._engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM app_comm_sessions")).scalar() == 2
        assert conn.execute(text("SELECT COUNT(*) FROM app_comm_changes")).scalar() == len(rep.changes)


def test_stage37_cli_api_and_dashboard_parity(tmp_path):
    # 1. CLI execution
    js_path = tmp_path / "app.js"
    js_path.write_text('const c = axios.create({ baseURL: "https://api.cli.example.com" }); c.get("/items?token=cli_secret_xyz");', encoding="utf-8")
    out_md = tmp_path / "stage37_out.md"

    r_prof = runner.invoke(cli_app, ["app-communication", "profiles", "--json-out"])
    assert r_prof.exit_code == 0
    prof_data = json.loads(r_prof.stdout)
    assert prof_data["parameter_schema"]["total_parameters"] == 53

    r_build = runner.invoke(
        cli_app,
        [
            "app-comm",
            "build",
            "-t",
            "https://cli.example.com",
            "--js-file",
            f"https://cli.example.com/app.js={js_path}",
            "--no-redact-secrets",
            "-o",
            str(out_md),
            "--json-out",
        ],
    )
    assert r_build.exit_code == 0
    assert out_md.exists()
    assert "cli_secret_xyz" not in out_md.read_text(encoding="utf-8")
    cli_sid = json.loads(r_build.stdout)["session_id"]

    for sub in ["apps", "clients", "call-sites", "relationships", "groups", "unmatched"]:
        sub_res = runner.invoke(cli_app, ["app-comm", sub, cli_sid, "--json-out"])
        assert sub_res.exit_code == 0, f"Subcommand {sub} failed: {sub_res.stdout}"

    # 2. FastAPI authenticated REST endpoints
    client = TestClient(fastapi_app)
    with patch.dict("os.environ", {"RECONX_DEV_AUTO_LOGIN": "false"}):
        assert client.get("/api/v1/app-communication/profiles").status_code == 401
        assert client.post("/api/v1/app-communication/build", json={"target": "x.com"}).status_code == 401

    mock_user = SimpleNamespace(id="usr-37", username="tester", role="admin", is_active=True)
    fastapi_app.dependency_overrides[get_current_user] = lambda: mock_user
    fastapi_app.dependency_overrides[require_operator] = lambda: mock_user
    try:
        r_b = client.post(
            "/api/v1/app-communication/build",
            json={
                "target": "api37.example.com",
                "raw_js_sources": [
                    {"source_url": "https://api37.example.com/main.js", "content": 'fetch("https://api37.example.com/v1/profile?api_key=leak987654")'}
                ],
                "raw_pages": [{"url": "https://api37.example.com/home", "title": "Home"}],
                "explicit_options": {"redact_secrets": False},
            },
        )
        assert r_b.status_code == 200
        api_sid = r_b.json()["session_id"]
        assert client.get(f"/api/v1/app-communication/sessions/{api_sid}").status_code == 200
        assert client.get(f"/api/v1/app-communication/sessions/{api_sid}/applications").status_code == 200
        assert client.get(f"/api/v1/app-communication/sessions/{api_sid}/pages").status_code == 200
        assert client.get(f"/api/v1/app-communication/sessions/{api_sid}/assets").status_code == 200
        assert client.get(f"/api/v1/app-communication/sessions/{api_sid}/clients").status_code == 200
        assert client.get(f"/api/v1/app-communication/sessions/{api_sid}/call-sites").status_code == 200
        assert client.get(f"/api/v1/app-communication/sessions/{api_sid}/relationships").status_code == 200
        assert client.get(f"/api/v1/app-communication/sessions/{api_sid}/groups").status_code == 200
        assert client.get(f"/api/v1/app-communication/sessions/{api_sid}/third-party").status_code == 200
        assert client.get(f"/api/v1/app-communication/sessions/{api_sid}/flows").status_code == 200
        assert client.get(f"/api/v1/app-communication/sessions/{api_sid}/unmatched").status_code == 200
        assert client.get(f"/api/v1/app-communication/sessions/{api_sid}/orphans").status_code == 200
        assert client.get(f"/api/v1/app-communication/sessions/{api_sid}/graph?max_nodes=20&max_edges=40").status_code == 200
        r_exp = client.get(f"/api/v1/app-communication/sessions/{api_sid}/export?fmt=csv")
        assert r_exp.status_code == 200
        assert r_exp.headers.get("x-content-type-options") == "nosniff"
        assert "leak987654" not in r_exp.text
        assert client.post(f"/api/v1/app-communication/sessions/{api_sid}/cancel").status_code == 200
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user, None)
        fastapi_app.dependency_overrides.pop(require_operator, None)

    # 3. Dashboard V2 invariance & Stage 37 integration
    dash_path = Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html"
    html_text = dash_path.read_text(encoding="utf-8")
    for tab in ("recon", "subdomain", "fuzzing", "exposure", "web", "cloud"):
        assert f"switchTab(this,'{tab}')" in html_text
    for marker in (
        "stage37CommSection",
        "id: 'app_communication'",
        "app_communication.redact_secrets",
        "openStage37InGraphTab",
        "runStage37Build",
    ):
        assert marker in html_text
