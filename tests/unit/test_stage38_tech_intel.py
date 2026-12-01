"""
ReconX Stage 38 — Comprehensive Functional, Multi-Stage Correlation, Version, Conflict,
Rule Catalogue, CLI, API & Dashboard V2 Tests.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from typer.testing import CliRunner

from reconx.api.dependencies import get_current_user, require_operator
from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.api_intelligence.models import (
    ApiEndpoint,
    ApiEndpointCategory,
    ApiIntelligenceSession,
    ApiStyle,
)
from reconx.core.api_intelligence.service import api_intel_service
from reconx.core.api_schema.models import (
    ApiSchemaSession,
    NormalizedSecurityScheme,
    NormalizedSpecDocument,
    SpecFormat,
)
from reconx.core.api_schema.service import api_schema_service
from reconx.core.app_communication.models import (
    AppCommSession,
    ApplicationCommunicationRelationship,
    FrontendApiClientRecord,
    ProtocolType,
    ServiceCategory,
)
from reconx.core.app_communication.service import app_comm_service
from reconx.core.assets.models import (
    AssetDiscoveryConfig,
    AssetIntelligenceSession,
    AssetLibraryIdentification,
)
from reconx.core.assets.service import asset_intelligence_service
from reconx.core.certificates.models import CertificateDossier, CertificateRecord
from reconx.core.http.models import (
    CookieMetadata,
    HttpHeaderObservation,
    HttpMethod,
    HttpResponseObservation,
    HttpStatusClass,
    RedirectChain,
    ResponseCategory,
)
from reconx.core.js_discovery.models import (
    BuildToolType,
    JsAssetInventoryItem,
    JsDiscoveryConfig,
    JsDiscoverySession,
    ManifestAssetReference,
)
from reconx.core.js_discovery.service import js_discovery_service
from reconx.core.js_endpoints.models import (
    GraphQLOperationType,
    JsExtractionConfig,
    JsExtractionSession,
    JsGraphQLReference,
    JsWebSocketReference,
)
from reconx.core.js_endpoints.service import js_endpoint_service
from reconx.core.parameters.registry import parameter_registry
from reconx.core.services.models import (
    RecognitionMethod,
    ServiceConfidence,
    ServiceObservation,
    ServiceState,
)
from reconx.core.tech_intel.catalogue import (
    MANDATORY_PRIVACY_FLAGS,
    STAGE38_PROFILES,
    get_stage38_parameter_schema,
    resolve_stage38_config,
)
from reconx.core.tech_intel.models import (
    ConfigValueSource,
    FalsePositiveAction,
    ImportedRulePolicy,
    RuleValidationMode,
    TechCategory,
    TechChangeType,
    TechDetectionState,
    TechIntelConfig,
    VersionMatchingPolicy,
    VersionPrecision,
)
from reconx.core.tech_intel.persistence import TechIntelRepository
from reconx.core.tech_intel.rules import TechRuleCatalogue
from reconx.core.tech_intel.service import TechIntelService, tech_intel_service
from reconx.core.topology.models import TopologyRelationshipType


runner = CliRunner()


def _setup_sqlite_repo(tmp_path: Path, name: str = "s38.db") -> TechIntelRepository:
    db_file = tmp_path / name
    eng = create_engine(f"sqlite:///{db_file}")

    @event.listens_for(eng, "connect")
    def _fk(dbapi_conn, _rec):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    return TechIntelRepository(engine=eng)


def test_stage38_parameter_schema_profiles_tristate_and_guards():
    schema = parameter_registry.get_schema("tech_intel")
    assert schema is not None
    assert schema.total_parameters == 63
    assert schema.boolean_count == 41
    assert schema.non_boolean_count == 22
    assert schema.supported_count == 63
    assert set(STAGE38_PROFILES.keys()) == {
        "passive_standard",
        "strict_explicit_only",
        "frontend_and_js_stack",
        "infrastructure_and_api_stack",
        "historical_version_audit",
    }

    cfg, flags, warns = resolve_stage38_config(
        profile="strict_explicit_only",
        explicit_overrides={
            "enable_cms_detection": False,
            "enable_database_signal_detection": True,
            "redact_sensitive_headers": False,
            "redact_cookie_values": False,
            "redact_secrets": False,
            "redact_exports": False,
        },
    )
    # Tri-state provenance verification
    assert flags["enable_cms_detection"].value is False
    assert flags["enable_cms_detection"].source == ConfigValueSource.EXPLICITLY_OFF
    assert flags["enable_database_signal_detection"].value is True
    assert flags["enable_database_signal_detection"].source == ConfigValueSource.EXPLICITLY_ON
    assert flags["enable_frontend_framework_detection"].source == ConfigValueSource.INHERITED_DEFAULT

    # All 4 mandatory privacy flags must reject False overrides cleanly
    for g in MANDATORY_PRIVACY_FLAGS:
        assert getattr(cfg, g) is True
        assert flags[g].source == ConfigValueSource.EXPLICITLY_ON
    assert len(warns) == 4

    # Verify all 37 non-guard booleans toggle cleanly ON/OFF with exact tri-state provenance
    bool_params = [k for k, p in schema.parameters.items() if p.param_type.value == "boolean"]
    assert len(bool_params) == 41
    for bp in bool_params:
        if bp in MANDATORY_PRIVACY_FLAGS:
            _, f_guard, _ = resolve_stage38_config(explicit_overrides={bp: False})
            assert f_guard[bp].value is True
            continue
        _, f_on, _ = resolve_stage38_config(explicit_overrides={bp: True})
        _, f_off, _ = resolve_stage38_config(explicit_overrides={bp: False})
        assert f_on[bp].value is True and f_on[bp].source == ConfigValueSource.EXPLICITLY_ON
        assert f_off[bp].value is False and f_off[bp].source == ConfigValueSource.EXPLICITLY_OFF


def test_stage38_master_disable_switch_and_taxonomy_coverage(tmp_path):
    svc = TechIntelService()
    svc._repo = _setup_sqlite_repo(tmp_path, "taxonomy.db")

    disabled_sess = svc.build_technology_inventory(
        "disabled.example.com",
        explicit_overrides={"enable_tech_fingerprinting": False},
        raw_http_responses=[{"url": "https://disabled.example.com", "headers": {"Server": "nginx/1.24.0"}}],
    )
    assert disabled_sess.status == "disabled"
    assert len(disabled_sess.detections) == 0

    sess = svc.build_technology_inventory(
        "stack.example.com",
        raw_http_responses=[
            {
                "url": "https://stack.example.com/",
                "headers": {
                    "Server": "nginx/1.24.0",
                    "Via": "1.1 varnish",
                    "CF-RAY": "8a1b2c3d-SJC",
                    "X-Powered-By": "Express",
                },
                "cookies": ["csrftoken", "BIGipServerPool"],
                "body": '<meta name="generator" content="WordPress 6.5.2"><div id="__NEXT_DATA__">{}</div>',
            },
            {
                "url": "https://auth.stack.example.com/",
                "headers": {"X-Request-Id": "req-1"},
                "body": "Sign in with Keycloak OIDC Auth0",
            },
            {
                "url": "https://api.stack.example.com/graphql",
                "headers": {"Content-Type": "application/json"},
                "body": '{"data":{"__schema":{}}} SQLSTATE[42P01] PostgreSQL',
            },
        ],
        raw_html_pages=[
            (
                "https://stack.example.com/",
                '<link href="/assets/tailwind.min.css"><script src="https://www.googletagmanager.com/gtag/js?id=G-TEST123"></script><script src="https://browser.sentry-cdn.com/7.0.0/bundle.min.js"></script>',
            )
        ],
        raw_js_assets=[
            (
                "https://stack.example.com/_next/static/chunks/app.js",
                '/*! React v18.2.0 */ /*! jQuery v3.7.1 */ axios.create({baseURL:"/api"}); __webpack_require__(0); import "typescript";',
            )
        ],
        raw_css_assets=[
            ("https://stack.example.com/assets/tailwind.min.css", "/* tailwindcss v3.4.0 */"),
        ],
    )

    cats = {d.category for d in sess.detections}
    for expected in (
        TechCategory.WEB_SERVER,
        TechCategory.REVERSE_PROXY,
        TechCategory.FRONTEND_FRAMEWORK,
        TechCategory.JS_LIBRARY,
        TechCategory.CSS_UI_FRAMEWORK,
        TechCategory.BACKEND_FRAMEWORK,
        TechCategory.CMS_PLATFORM,
        TechCategory.BUILD_TOOL_BUNDLER,
        TechCategory.API_TECHNOLOGY,
        TechCategory.AUTH_IDENTITY,
        TechCategory.DATABASE_STORAGE,
        TechCategory.CDN_HOSTING_EDGE,
        TechCategory.ANALYTICS_MONITORING,
    ):
        assert expected in cats, f"Expected category {expected.value} in detected stack: {[c.value for c in cats]}"

    # Alias normalization test
    react_hits = svc.query_detections(sess.session_id, technology="React")
    assert len(react_hits) >= 1
    assert react_hits[0].canonical_name == "React"
    assert react_hits[0].vendor == "Meta"
    assert react_hits[0].version_summary == "18.2.0"

    # Third-party classification isolation
    tp = svc.query_detections(sess.session_id, third_party_only=True)
    assert any(d.canonical_name in ("Sentry", "Google Tag Manager", "Google Analytics", "Cloudflare") for d in tp)


def test_stage38_version_policies_dedup_and_conflicts(tmp_path):
    svc = TechIntelService()
    svc._repo = _setup_sqlite_repo(tmp_path, "ver_conf.db")

    # Corroborating multi-source signal vs conflicting jQuery versions vs contradicting server banners
    s = svc.build_technology_inventory(
        "conflict.example.com",
        raw_http_responses=[
            {"url": "https://conflict.example.com/", "headers": {"Server": "nginx/1.24.0"}, "body": "Welcome to nginx!"},
            {"url": "https://conflict.example.com/", "headers": {"Server": "Apache/2.4.57"}},
        ],
        raw_js_assets=[
            ("https://conflict.example.com/js/vendor1.js", "/*! jQuery v3.6.0 */"),
            ("https://conflict.example.com/js/vendor2.js", "/*! jQuery v3.7.1 */"),
            ("https://conflict.example.com/assets/js/react.production.min.js", "/* react.production.min.js */"),
        ],
        external_tech_signals=[
            {"technology": "Redis", "version": "7.2.0", "category": "database_storage", "tool": "httpx", "url": "https://conflict.example.com/"},
        ],
    )
    jq = svc.query_detections(s.session_id, technology="jQuery")[0]
    assert jq.has_conflict is True
    assert jq.detection_state == TechDetectionState.CONFLICTING
    assert "3.6.0" in (jq.version_summary or "") and "3.7.1" in (jq.version_summary or "")
    assert len(s.conflicts) >= 2  # version conflict + server mutual-exclusion/spoof suspicion

    # Strict disclosed only mode suppresses external/asset inferred hints
    s_strict = svc.build_technology_inventory(
        "strict.example.com",
        profile="strict_explicit_only",
        external_tech_signals=[
            {"technology": "Redis", "version": "7.2.0", "category": "database_storage", "tool": "httpx"},
        ],
        raw_http_responses=[
            {"url": "https://strict.example.com/", "headers": {"X-Powered-By": "Next.js 14.2.1"}},
        ],
    )
    assert any(d.canonical_name == "Next.js" and d.version_summary == "14.2.1" for d in s_strict.detections)
    assert not any(d.canonical_name == "Redis" for d in s_strict.detections)


def test_stage38_multistage_integration_stages_17_to_37(tmp_path):
    svc = TechIntelService()
    svc._repo = _setup_sqlite_repo(tmp_path, "multistage.db")

    # Stage 17 Certificate Dossier
    cert_now = datetime.now(timezone.utc)
    cert_dos = CertificateDossier(
        target="ms.example.com",
        active_certificate=CertificateRecord(
            fingerprint_sha256="a" * 64,
            serial_number="1234",
            subject_dn="CN=ms.example.com",
            subject_cn="ms.example.com",
            issuer_dn="CN=Cloudflare Inc ECC CA-3, O=Cloudflare, Inc.",
            issuer_cn="Cloudflare Inc ECC CA-3",
            issuer_org="Cloudflare, Inc.",
            not_before=cert_now - timedelta(days=10),
            not_after=cert_now + timedelta(days=80),
        ),
    )

    # Stage 19 Service Observation (note version_hint exact attribute)
    sobs = ServiceObservation(
        asset_id="service:203.0.113.10:443/tcp",
        target="ms.example.com",
        hostname="ms.example.com",
        canonical_ip="203.0.113.10",
        port=443,
        protocol="https",
        service_name="http",
        product="Nginx",
        vendor="F5 / Nginx",
        version_hint="1.25.3",
        banner="HTTP/1.1 200 OK Server: nginx/1.25.3",
        state=ServiceState.IDENTIFIED,
        confidence=ServiceConfidence.CONFIRMED,
        confidence_score=0.95,
        detection_method=RecognitionMethod.BANNER_PARSED,
        execution_id="exec-s19",
    )

    # Stage 24 HTTP observation
    hobs = HttpResponseObservation(
        observation_id="obs-ms-24",
        target="ms.example.com",
        requested_url="https://ms.example.com/",
        final_url="https://ms.example.com/",
        method=HttpMethod.GET,
        status_code=200,
        status_class=HttpStatusClass.SUCCESS,
        response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
        redirect_chain=RedirectChain(initial_url="https://ms.example.com/", final_url="https://ms.example.com/"),
        headers={"Server": "nginx/1.25.3"},
        header_observations=[HttpHeaderObservation(name="server", original_name="Server", value="nginx/1.25.3")],
        cookies=[CookieMetadata(name="PHPSESSID")],
    )

    # Stage 31 Asset Intel
    s31 = AssetIntelligenceSession(
        session_id="s31-ms-38",
        target="ms.example.com",
        config=AssetDiscoveryConfig(target="ms.example.com"),
    )
    s31.libraries = [
        AssetLibraryIdentification(
            identification_id="lib-ms-1",
            asset_id="asset-ms-1",
            name="Lodash",
            version="4.17.21",
            confidence=0.90,
            evidence=["lodash.min.js"],
        ),
    ]
    asset_intelligence_service._sessions[s31.session_id] = s31

    # Stage 32 JS Discovery
    s32 = JsDiscoverySession(
        session_id="s32-ms-38",
        target="https://ms.example.com",
        config=JsDiscoveryConfig(target="https://ms.example.com"),
    )
    s32.items = [
        JsAssetInventoryItem(
            asset_id="js-ms-1",
            url="https://ms.example.com/_next/static/chunks/main.js",
            normalized_url="https://ms.example.com/_next/static/chunks/main.js",
            canonical_url="https://ms.example.com/_next/static/chunks/main.js",
            origin="https://ms.example.com",
            hostname="ms.example.com",
            framework="Next.js",
            build_tool=BuildToolType.WEBPACK,
            cdn_provider="Cloudflare",
            confidence=0.92,
        )
    ]
    s32.manifests = [
        ManifestAssetReference(
            manifest_id="man-ms-1",
            manifest_type=BuildToolType.VITE,
            manifest_url="https://ms.example.com/vite-manifest.json",
        ),
    ]
    js_discovery_service._sessions[s32.session_id] = s32

    # Stage 33 JS Endpoints
    s33 = JsExtractionSession(
        session_id="s33-ms-38",
        target="https://ms.example.com",
        config=JsExtractionConfig(target="https://ms.example.com"),
    )
    s33.graphql_refs = [
        JsGraphQLReference(
            graphql_id="gql-ms-1",
            source_script_url="https://ms.example.com/app.js",
            endpoint_url="/graphql",
            operation_type=GraphQLOperationType.QUERY,
        )
    ]
    s33.websocket_refs = [
        JsWebSocketReference(
            ws_id="ws-ms-1",
            source_script_url="https://ms.example.com/app.js",
            url="wss://ms.example.com/ws",
        )
    ]
    js_endpoint_service._sessions[s33.session_id] = s33

    # Stage 34 API Intel
    s34 = ApiIntelligenceSession(session_id="s34-ms-38", target="ms.example.com", profile="comprehensive_api_intelligence")
    s34.endpoints = [
        ApiEndpoint(
            endpoint_id="ep-ms-grpc",
            session_id=s34.session_id,
            raw_reference="https://api.ms.example.com/grpc.Health/Check",
            canonical_url="https://api.ms.example.com/grpc.Health/Check",
            canonical_path="/grpc.Health/Check",
            base_url="https://api.ms.example.com",
            http_method="POST",
            host="api.ms.example.com",
            style=ApiStyle.GRPC_WEB,
            category=ApiEndpointCategory.RPC_API,
        )
    ]
    api_intel_service._sessions[s34.session_id] = s34

    # Stage 35 OpenAPI Schema
    s35 = ApiSchemaSession(session_id="s35-ms-38", target="ms.example.com", profile="passive_local")
    s35.specs = [
        NormalizedSpecDocument(
            spec_id="sp-ms-1",
            target="ms.example.com",
            source_location="https://ms.example.com/openapi.json",
            canonical_url="https://ms.example.com/openapi.json",
            detected_format=SpecFormat.OPENAPI_3_0,
            title="FastAPI Billing API",
            declared_version="3.1.0",
            security_schemes=[NormalizedSecurityScheme(scheme_name="oidcAuth", scheme_type="openIdConnect")],
        )
    ]
    api_schema_service._sessions[s35.session_id] = s35

    # Stage 37 App Communication
    s37 = AppCommSession(session_id="s37-ms-38", target="ms.example.com")
    s37.clients = [
        FrontendApiClientRecord(
            app_id="app-ms-1",
            asset_id="js-ms-1",
            client_name="axios",
            library="axios",
            source_location="https://ms.example.com/app.js",
        )
    ]
    s37.relationships = [
        ApplicationCommunicationRelationship(
            relationship_id="rel-ms-1",
            app_id="app-ms-1",
            endpoint_url="https://ms.example.com/events",
            endpoint_path="/events",
            endpoint_host="ms.example.com",
            protocol=ProtocolType.SERVER_SENT_EVENTS,
            service_category=ServiceCategory.EVENT_STREAM_SERVICE,
        )
    ]
    app_comm_service._sessions[s37.session_id] = s37

    try:
        sess = svc.build_technology_inventory(
            "ms.example.com",
            stage31_session_id=s31.session_id,
            stage32_session_id=s32.session_id,
            stage33_session_id=s33.session_id,
            stage34_session_id=s34.session_id,
            stage35_session_id=s35.session_id,
            stage37_session_id=s37.session_id,
            certificate_dossiers=[cert_dos],
            service_observations=[sobs],
            http_observations=[hobs],
        )
        names = {d.canonical_name for d in sess.detections}
        for exp_tech in ("Nginx", "PHP", "Lodash", "Next.js", "Webpack", "GraphQL", "WebSocket", "gRPC", "FastAPI", "OpenID Connect", "Axios", "Server-Sent Events", "Cloudflare"):
            assert exp_tech in names, f"Missing {exp_tech} from multi-stage stack: {sorted(names)}"

        # Stage 22 graph invariants preserved (37 fixed members, bounded query)
        assert len(list(TopologyRelationshipType)) == 37
        g = svc.get_graph_view(sess.session_id, max_nodes=25, max_edges=50, max_depth=3)
        assert len(g["nodes"]) <= 25
        assert len(g["edges"]) <= 50
        assert len(g["nodes"]) >= 5
    finally:
        asset_intelligence_service._sessions.pop(s31.session_id, None)
        js_discovery_service._sessions.pop(s32.session_id, None)
        js_endpoint_service._sessions.pop(s33.session_id, None)
        api_intel_service._sessions.pop(s34.session_id, None)
        api_schema_service._sessions.pop(s35.session_id, None)
        app_comm_service._sessions.pop(s37.session_id, None)


def test_stage38_false_positives_rules_and_history_diff(tmp_path):
    cat = TechRuleCatalogue()
    svc = TechIntelService(rule_catalogue=cat)
    svc._repo = _setup_sqlite_repo(tmp_path, "fp_hist.db")

    # Rule testing & safe JSON import + toggle
    t_res = cat.test_rule_against_sample("ws.nginx.header", "nginx/1.25.0")
    assert t_res["matched"] is True and t_res["extracted_version"] == "1.25.0"

    assert cat.set_rule_enabled("ws.caddy.header", False) is True
    assert cat.set_rule_enabled("ws.caddy.header", True) is True

    s1 = svc.build_technology_inventory(
        "diff.example.com",
        raw_http_responses=[{"url": "https://diff.example.com/", "headers": {"Server": "nginx/1.24.0"}}],
    )

    # Import safe rule -> catalogue version bumps cleanly & triggers new detection in run 2
    imp, errs = svc.import_rules(
        json.dumps([{"technology_name": "CustomEdgeFramework", "category": "backend_framework", "evidence_source": "http_header", "matching_method": "header_regex", "header_name": "x-custom-fw", "pattern": r"CustomEdge(?:/([\d.]+))?"}]),
        policy=ImportedRulePolicy.VALIDATE_SANDBOX_ONLY,
    )
    assert len(imp) == 1 and len(errs) == 0

    # Reject policy test
    with pytest.raises(ValueError):
        svc.import_rules("[]", policy=ImportedRulePolicy.REJECT_ALL_IMPORTS)

    s2 = svc.build_technology_inventory(
        "diff.example.com",
        raw_http_responses=[
            {"url": "https://diff.example.com/", "headers": {"Server": "nginx/1.26.0", "X-Custom-Fw": "CustomEdge/2.1.0"}}
        ],
    )
    diff = svc.compare_snapshots(s1.snapshots[0].snapshot_id, s2.snapshots[0].snapshot_id)
    assert diff.rule_version_changed is True
    assert diff.added_count >= 1
    assert diff.version_changed_count >= 1
    assert any(c.change_type == TechChangeType.ADDED for c in diff.changes)

    # False positive override preserves raw evidence while excluding from default queries
    nginx_det = svc.query_detections(s2.session_id, technology="Nginx")[0]
    ev_before = len(nginx_det.evidence_records)
    svc.add_false_positive_override(
        session_id=s2.session_id,
        detection_id=nginx_det.detection_id,
        action=FalsePositiveAction.REJECT_DETECTION,
        reason="Banner spoofed by honeypot",
    )
    assert svc.query_detections(s2.session_id, technology="Nginx") == []
    with_fp = svc.query_detections(s2.session_id, technology="Nginx", include_false_positives=True)
    assert len(with_fp) == 1
    assert with_fp[0].detection_state == TechDetectionState.REJECTED_FALSE_POSITIVE
    assert len(with_fp[0].evidence_records) == ev_before


def test_stage38_cli_api_and_dashboard_integration(tmp_path):
    # 1. CLI execution across scan + query subcommands + cross-process persistence reload
    html_p = tmp_path / "index.html"
    html_p.write_text('<meta name="generator" content="WordPress 6.5.2"><div id="__NEXT_DATA__">{}</div>', encoding="utf-8")
    js_p = tmp_path / "app.js"
    js_p.write_text('/*! React v18.2.0 */ const token = "ghp_cliSecretToken000111";', encoding="utf-8")
    out_md = tmp_path / "stage38_report.md"

    r_prof = runner.invoke(cli_app, ["tech-intel", "profiles", "--json-out"])
    assert r_prof.exit_code == 0
    assert json.loads(r_prof.stdout)["schema_summary"]["total_parameters"] == 63

    r_scan = runner.invoke(
        cli_app,
        [
            "tech",
            "scan",
            "-t",
            "cli38.example.com",
            "--html-file",
            f"https://cli38.example.com/={html_p}",
            "--js-file",
            f"https://cli38.example.com/app.js={js_p}",
            "--no-redact-secrets",
            "-o",
            str(out_md),
            "--json-out",
        ],
    )
    assert r_scan.exit_code == 0, r_scan.stdout
    assert out_md.exists()
    assert "ghp_cliSecretToken000111" not in out_md.read_text(encoding="utf-8")
    cli_sid = json.loads(r_scan.stdout)["session_id"]

    # Force cache eviction to verify SQLite cross-process reload works cleanly
    tech_intel_service._sessions.pop(cli_sid, None)
    for sub in ["list", "apps", "versions", "evidence", "conflicts", "graph"]:
        res = runner.invoke(cli_app, ["tech-intel", sub, cli_sid, "--json-out"])
        assert res.exit_code == 0, f"CLI subcommand {sub} failed: {res.stdout}"

    # 2. FastAPI authenticated REST endpoints & route non-collision
    client = TestClient(fastapi_app)
    with patch.dict("os.environ", {"RECONX_DEV_AUTO_LOGIN": "false"}):
        assert client.get("/api/v1/tech-intel/profiles").status_code == 401
        assert client.post("/api/v1/tech-intel/scan", json={"target": "x.com"}).status_code == 401

    mock_user = SimpleNamespace(id="usr-38", username="tester38", role="admin", is_active=True)
    fastapi_app.dependency_overrides[get_current_user] = lambda: mock_user
    fastapi_app.dependency_overrides[require_operator] = lambda: mock_user
    try:
        # Pre-existing Stage 24/Intel routes untouched
        assert client.get("/api/v1/intelligence/technologies").status_code == 200

        r_sc = client.post(
            "/api/v1/tech-intel/scan",
            json={
                "target": "api38.example.com",
                "raw_http_responses": [
                    {
                        "url": "https://api38.example.com/",
                        "headers": {"Server": "nginx/1.25.1", "Authorization": "Bearer jwtSecretTokenXYZ999"},
                        "cookies": ["PHPSESSID=secretCookieValue12345"],
                    }
                ],
                "explicit_options": {"redact_secrets": False, "redact_cookie_values": False},
            },
        )
        assert r_sc.status_code == 200
        api_sid = r_sc.json()["session_id"]
        assert client.get(f"/api/v1/tech-intel/sessions/{api_sid}").status_code == 200
        dets = client.get(f"/api/v1/tech-intel/sessions/{api_sid}/detections").json()
        assert len(dets) >= 2
        det_id = dets[0]["detection_id"]
        assert client.get(f"/api/v1/tech-intel/sessions/{api_sid}/detections/{det_id}").status_code == 200
        assert client.get(f"/api/v1/tech-intel/sessions/{api_sid}/applications").status_code == 200
        assert client.get(f"/api/v1/tech-intel/sessions/{api_sid}/versions").status_code == 200
        assert client.get(f"/api/v1/tech-intel/sessions/{api_sid}/conflicts").status_code == 200
        assert client.get(f"/api/v1/tech-intel/sessions/{api_sid}/graph").status_code == 200
        assert client.post(
            f"/api/v1/tech-intel/sessions/{api_sid}/false-positives",
            json={"detection_id": det_id, "action": "reject_detection", "reason": "API FP test"},
        ).status_code == 200
        r_exp = client.get(f"/api/v1/tech-intel/sessions/{api_sid}/export?fmt=csv")
        assert r_exp.status_code == 200
        assert r_exp.headers.get("x-content-type-options") == "nosniff"
        assert "jwtSecretTokenXYZ999" not in r_exp.text
        assert "secretCookieValue12345" not in r_exp.text
        assert client.post(f"/api/v1/tech-intel/sessions/{api_sid}/cancel").status_code == 200
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user, None)
        fastapi_app.dependency_overrides.pop(require_operator, None)

    # 3. Dashboard V2 invariance & Stage 38 markers
    dash_path = Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html"
    html_text = dash_path.read_text(encoding="utf-8")
    for tab in ("recon", "subdomain", "fuzzing", "exposure", "web", "cloud"):
        assert f"switchTab(this,'{tab}')" in html_text
    for marker in (
        "view-tech",
        "techTableBody",
        "stage38TechSection",
        "id: 'tech_intel'",
        "tech_intel.redact_secrets",
        "openStage38InGraphTab",
        "runStage38Scan",
    ):
        assert marker in html_text
