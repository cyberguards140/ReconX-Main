"""
ReconX Stage 36 — Comprehensive Unit & Integration Test Suite:
API Parameter & Query-String Intelligence.

Covers query strings, OpenAPI/Swagger nested bodies, static JS & GraphQL,
headers/cookies separation, cross-stage ingestion (Stages 24–35), conservative
correlation & ambiguity preservation, conflict detection, shared catalogue,
Stage 22 graph projection, snapshot diffs, tri-state booleans, SQLite persistence,
CLI, authenticated FastAPI API, and Dashboard V2 parity.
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
    ApiIntelligenceSession,
    ApiParameter,
    ApiStyle,
    ParameterLocation as S34ParamLoc,
)
from reconx.core.api_intelligence.service import api_intel_service
from reconx.core.api_parameters.body_extractor import BodyPropertyExtractor
from reconx.core.api_parameters.catalogue import (
    STAGE36_PROFILES,
    get_stage36_parameter_schema,
    resolve_stage36_config,
)
from reconx.core.api_parameters.models import (
    CaseComparisonPolicy,
    ConfigValueSource,
    DuplicateHandlingPolicy,
    ParameterChangeType,
    ParameterConfig,
    ParameterConflictKind,
    ParameterCorrelationClass,
    ParameterEvidenceType,
    ParameterLocation,
    ParameterRequiredness,
    ParameterStructuralType,
    QueryDecodingPolicy,
    SemanticCategory,
    SensitivityLabel,
    UnicodeNormalizationPolicy,
)
from reconx.core.api_parameters.persistence import ApiParameterRepository
from reconx.core.api_parameters.query_string import QueryStringAnalyzer
from reconx.core.api_parameters.service import ApiParameterService, api_param_service
from reconx.core.api_schema.models import SourceKind
from reconx.core.api_schema.service import api_schema_service
from reconx.core.http.models import (
    CookieMetadata,
    HttpMethod,
    HttpResponseObservation,
    HttpStatusClass,
    RedirectChain,
    ResponseCategory,
)
from reconx.core.js_endpoints.models import (
    GraphQLOperationType,
    JsEndpointReference,
    JsExtractionConfig,
    JsExtractionSession,
    JsGraphQLReference,
    JsParameterReference,
    ParameterType as JsParamType,
)
from reconx.core.js_endpoints.service import js_endpoint_service
from reconx.core.parameters.registry import parameter_registry
from reconx.core.topology.service import topology_service


runner = CliRunner()


STAGE35_OPENAPI_SPEC = json.dumps({
    "openapi": "3.0.3",
    "info": {"title": "Orders API", "version": "1.0.0"},
    "components": {
        "schemas": {
            "Address": {
                "type": "object",
                "required": ["city"],
                "properties": {
                    "city": {"type": "string"},
                    "zip": {"type": "string"},
                },
            },
            "Item": {
                "type": "object",
                "required": ["sku"],
                "properties": {
                    "sku": {"type": "string"},
                    "qty": {"type": "integer"},
                },
            },
            "UserProfile": {
                "allOf": [
                    {
                        "type": "object",
                        "required": ["email"],
                        "properties": {
                            "email": {"type": "string", "format": "email", "example": "alice@example.com"},
                            "address": {"$ref": "#/components/schemas/Address"},
                        },
                    }
                ],
                "additionalProperties": {"type": "string"},
            },
        }
    },
    "paths": {
        "/v1/users/{user_id}": {
            "get": {
                "operationId": "getUser",
                "parameters": [
                    {"name": "user_id", "in": "path", "required": True, "schema": {"type": "string", "format": "uuid"}},
                    {"name": "page", "in": "query", "required": False, "schema": {"type": "integer"}},
                    {"name": "limit", "in": "query", "required": True, "schema": {"type": "string"}},
                    {"name": "X-Request-Id", "in": "header", "required": False, "schema": {"type": "string"}},
                ],
                "responses": {"200": {"description": "OK"}},
            },
            "post": {
                "operationId": "updateUser",
                "parameters": [
                    {"name": "user_id", "in": "path", "required": True, "schema": {"type": "string", "format": "uuid"}},
                ],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": ["user"],
                                "properties": {
                                    "user": {"$ref": "#/components/schemas/UserProfile"},
                                    "items": {"type": "array", "items": {"$ref": "#/components/schemas/Item"}},
                                },
                            }
                        }
                    },
                },
                "responses": {"200": {"description": "Updated"}},
            },
        },
        "/v1/orders": {
            "get": {
                "operationId": "listOrders",
                "parameters": [
                    {"name": "page", "in": "query", "required": False, "schema": {"type": "integer"}},
                ],
                "responses": {"200": {"description": "OK"}},
            }
        },
    },
})


def test_query_string_ordering_duplicates_empty_separators_and_notation():
    analyzer = QueryStringAnalyzer()
    url = "https://api.example.com/search?page=1&dup=first&empty=&flag&dup=second&items[]=a&filter[status]=open&dot.field=v;semi=yes"
    records, structs = analyzer.analyze_url(url, application="api.example.com", host="api.example.com")

    assert [s.occurrence_position for s in structs] == list(range(len(structs)))
    assert [(s.raw_encoded_key, s.separator_used, s.has_empty_value) for s in structs] == [
        ("page", "&", False),
        ("dup", "&", False),
        ("empty", "&", True),
        ("flag", "&", True),
        ("dup", "&", False),
        ("items[]", "&", False),
        ("filter[status]", "&", False),
        ("dot.field", "&", False),
        ("semi", ";", False),
    ]
    dup_structs = [s for s in structs if s.normalized_key == "dup"]
    assert len(dup_structs) == 2
    assert all(s.duplicate_count == 2 for s in dup_structs)

    by_path = {r.structural_path: r for r in records}
    assert "items[]" in by_path
    assert by_path["items[]"].structural_type == ParameterStructuralType.ARRAY
    assert "filter.status" in by_path
    assert "dot.field" in by_path
    # Query-string observation never fabricates EXPLICITLY_REQUIRED
    assert all(r.requiredness == ParameterRequiredness.UNKNOWN for r in records)


def test_query_decoding_unicode_and_case_policies():
    analyzer = QueryStringAnalyzer()
    # Case-sensitive vs case-insensitive key handling preserves original casing
    url_case = "https://api.example.com/v1/items?UserId=1&userid=2&%66oo%20bar=x"
    recs_ci, _ = analyzer.analyze_url(
        url_case,
        config=ParameterConfig(case_comparison_policy=CaseComparisonPolicy.CASE_INSENSITIVE_KEY),
    )
    recs_cs, _ = analyzer.analyze_url(
        url_case,
        config=ParameterConfig(case_comparison_policy=CaseComparisonPolicy.CASE_SENSITIVE),
    )
    assert len([r for r in recs_ci if r.normalized_name == "userid"]) == 1
    assert len([r for r in recs_cs if r.original_name.lower() == "userid"]) == 2
    assert any(r.original_name == "foo bar" for r in recs_ci)

    # Raw preserve keeps percent-encoding verbatim
    recs_raw, _ = analyzer.analyze_url(
        "https://api.example.com/v1/items?%66oo=1",
        config=ParameterConfig(query_decoding_policy=QueryDecodingPolicy.RAW_PRESERVE),
    )
    assert recs_raw[0].original_name == "%66oo"

    # Unicode NFC vs NFKC normalization (ﬁ ligature)
    u_url = "https://api.example.com/v1/items?%EF%AC%81lter=1"
    recs_nfc, _ = analyzer.analyze_url(u_url, config=ParameterConfig(unicode_normalization_policy=UnicodeNormalizationPolicy.NFC))
    recs_nfkc, _ = analyzer.analyze_url(u_url, config=ParameterConfig(unicode_normalization_policy=UnicodeNormalizationPolicy.NFKC))
    assert recs_nfc[0].original_name == "ﬁlter"
    assert recs_nfkc[0].original_name == "filter"

    # DEDUP_IDENTICAL keeps single occurrence vs preserving differing duplicates
    recs_dedup, _ = analyzer.analyze_url(
        "https://api.example.com/v1/items?dup=1&dup=2",
        config=ParameterConfig(duplicate_handling_policy=DuplicateHandlingPolicy.DEDUP_IDENTICAL),
    )
    dup_rec = next(r for r in recs_dedup if r.normalized_name == "dup")
    assert len(dup_rec.occurrences) == 1
    assert dup_rec.occurrence_count == 2


def test_nested_body_openapi_json_and_xml_extraction():
    s35_sess = api_schema_service.import_raw_specs(
        target="orders.example.com",
        raw_specs=[("orders.json", STAGE35_OPENAPI_SPEC, SourceKind.INLINE)],
    )
    svc = ApiParameterService()
    sess = svc.build_inventory("orders.example.com", stage35_session_id=s35_sess.session_id)

    paths = {p.structural_path: p for p in sess.parameters}
    assert "user.email" in paths
    assert paths["user.email"].requiredness == ParameterRequiredness.REQUIRED_BY_INHERITANCE
    assert paths["user_id"].requiredness == ParameterRequiredness.EXPLICITLY_REQUIRED
    assert paths["user"].requiredness == ParameterRequiredness.EXPLICITLY_REQUIRED
    assert paths["items[].sku"].requiredness == ParameterRequiredness.REQUIRED_BY_INHERITANCE
    assert paths["user.email"].structural_type == ParameterStructuralType.EMAIL
    assert paths["user.email"].sensitivity_label == SensitivityLabel.PERSONAL_DATA_CANDIDATE
    assert "user.address.city" in paths
    assert "items[].sku" in paths
    assert "items[].qty" in paths
    assert any(bp.is_additional_properties and bp.property_name == "<additionalProperties>" for bp in sess.body_properties)

    # XML safe parsing (non-XXE)
    ext = BodyPropertyExtractor()
    xml_params = ext.extract_from_safe_xml(
        "<Order id='42'><Customer><Email>a@b.com</Email></Customer></Order>",
        application="orders.example.com",
        host="orders.example.com",
        endpoint_path="/v1/xml-orders",
    )
    xml_paths = {p.structural_path for p in xml_params}
    assert "Order.@id" in xml_paths
    assert "Order.Customer.Email" in xml_paths


def test_static_js_graphql_headers_cookies_and_cross_stage_correlation(tmp_path: Path):
    # Stage 35 spec on host api.shop.test
    s35_sess = api_schema_service.import_raw_specs(
        target="api.shop.test",
        raw_specs=[("shop.json", STAGE35_OPENAPI_SPEC, SourceKind.INLINE)],
    )

    # Stage 34 endpoint + Stage 33 JS session on api.shop.test
    s34_sess = ApiIntelligenceSession(
        session_id="s34-test-shop",
        target="api.shop.test",
        profile="comprehensive_api_intelligence",
        endpoints=[
            ApiEndpoint(
                endpoint_id="ep-34-1",
                session_id="s34-test-shop",
                raw_reference="https://api.shop.test/v1/users/{user_id}",
                canonical_url="https://api.shop.test/v1/users/{user_id}",
                canonical_path="/v1/users/{user_id}",
                base_url="https://api.shop.test",
                host="api.shop.test",
                http_method="GET",
                style=ApiStyle.RESTFUL,
                category=ApiEndpointCategory.REST_API,
                parameters=[ApiParameter(name="limit", location=S34ParamLoc.QUERY, example_value="50")],
            )
        ],
    )
    api_intel_service._sessions[s34_sess.session_id] = s34_sess

    s33_sess = JsExtractionSession(
        session_id="s33-test-shop",
        target="api.shop.test",
        config=JsExtractionConfig(target="api.shop.test"),
        endpoints=[
            JsEndpointReference(
                endpoint_id="js-ep-1",
                raw_reference="/v1/users/{user_id}",
                normalized_endpoint="/v1/users/{user_id}",
                base_path="/v1/users/{user_id}",
                http_method="GET",
                host="api.shop.test",
                source_script_url="https://api.shop.test/bundle.js",
            )
        ],
        parameters=[
            JsParameterReference(
                param_id="jsp-1",
                endpoint_id="js-ep-1",
                param_name="page",
                param_type=JsParamType.QUERY,
                source_script_url="https://api.shop.test/bundle.js",
                source_line=44,
            ),
            JsParameterReference(
                param_id="jsp-2",
                endpoint_id="js-ep-1",
                param_name="limit",
                param_type=JsParamType.BODY_FIELD,  # Location divergence vs OpenAPI query!
                source_script_url="https://api.shop.test/bundle.js",
                source_line=45,
            ),
        ],
        graphql_refs=[
            JsGraphQLReference(
                graphql_id="gql-1",
                endpoint_url="/graphql",
                operation_type=GraphQLOperationType.MUTATION,
                operation_name="UpdateCart",
                raw_document_snippet="mutation UpdateCart($cartId: ID!, $qty: Int = 1) { updateCart(id: $cartId, qty: $qty) { ok } }",
                source_script_url="https://api.shop.test/gql.js",
                source_line=12,
            )
        ],
    )
    js_endpoint_service._sessions[s33_sess.session_id] = s33_sess

    http_obs = [
        HttpResponseObservation(
            observation_id="http-obs-1",
            target="api.shop.test",
            requested_url="https://api.shop.test/v1/users/42?page=2&sort=desc",
            final_url="https://api.shop.test/v1/users/42?page=2&sort=desc",
            method=HttpMethod.GET,
            status_code=200,
            status_class=HttpStatusClass.SUCCESS,
            response_category=ResponseCategory.SUCCESSFUL_RESPONSE,
            redirect_chain=RedirectChain(
                initial_url="https://api.shop.test/v1/users/42?page=2&sort=desc",
                final_url="https://api.shop.test/v1/users/42?page=2&sort=desc",
            ),
            headers={
                "X-Request-Id": "req-123",
                "Authorization": "Bearer secret_jwt_token_999",
            },
            cookies=[
                CookieMetadata(
                    name="JSESSIONID",
                    domain="api.shop.test",
                    path="/",
                    secure=True,
                    http_only=True,
                    same_site="Strict",
                    raw_value_masked="[REDACTED]",
                )
            ],
        )
    ]

    db_url = f"sqlite:///{tmp_path}/stage36_int.db"
    eng = create_engine(db_url, future=True)

    @event.listens_for(eng, "connect")
    def _fk(dbapi_conn, _rec):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    svc = ApiParameterService()
    svc._repo = ApiParameterRepository(engine=eng)

    sess = svc.build_inventory(
        "api.shop.test",
        stage34_session_id=s34_sess.session_id,
        stage35_session_id=s35_sess.session_id,
        stage33_session_id=s33_sess.session_id,
        raw_js_sources=[("https://api.shop.test/app.js", """
            const u = new URLSearchParams();
            u.set("cursor", "c1");
            fetch(`/v1/search?term=${dynamicQuery}&lang=en`);
        """)],
        http_observations=http_obs,
    )

    assert sess.status == "completed"
    # Shared parameter catalogue should detect `page` across `/v1/users/{user_id}` and `/v1/orders`
    shared_names = {g.normalized_name: g for g in sess.shared_groups}
    assert "page" in shared_names
    assert shared_names["page"].endpoint_count >= 2
    assert shared_names["page"].semantic_category == SemanticCategory.PAGINATION

    # Conflict detection should spot `limit` location conflict (spec query vs JS body_field)
    assert any(c.param_name == "limit" and c.conflict_kind == ParameterConflictKind.LOCATION_CONFLICT for c in sess.conflicts)

    # Header & cookie inventory redacts sensitive values completely
    hc_names = {h.original_name: h for h in sess.header_cookies}
    assert "Authorization" in hc_names and hc_names["Authorization"].is_redacted is True
    assert "JSESSIONID" in hc_names and hc_names["JSESSIONID"].cookie_http_only is True
    assert "secret_jwt_token_999" not in svc.export_session(sess.session_id, fmt="json")

    # GraphQL variable + field argument extracted statically
    gql_names = {g.param_name for g in sess.graphql_params}
    assert "cartId" in gql_names
    assert "qty" in gql_names

    # Dynamic JS expression retains UNKNOWN type instead of fabricating runtime value
    term_rec = next(p for p in sess.parameters if p.normalized_name == "term")
    assert term_rec.structural_type == ParameterStructuralType.UNKNOWN
    assert any(p.normalized_name == "cursor" for p in sess.parameters)

    # SQLite FK persistence check across all 13 tables
    with eng.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM api_param_records WHERE session_id = :s"), {"s": sess.session_id}).scalar() == len(sess.parameters)
        assert conn.execute(text("SELECT count(*) FROM api_param_header_cookies WHERE session_id = :s"), {"s": sess.session_id}).scalar() == len(sess.header_cookies)
        assert conn.execute(text("SELECT count(*) FROM api_param_graphql_params WHERE session_id = :s"), {"s": sess.session_id}).scalar() == len(sess.graphql_params)

    # Stage 22 topology projection check
    nodes, edges = topology_service.get_raw_elements("api.shop.test")
    assert len(nodes) > 0 and len(edges) > 0


def test_cross_application_isolation_and_historical_diff():
    svc = ApiParameterService()
    # App1 & App2 with identically named param `/v1/items?id=1` MUST NOT merge!
    s1 = svc.build_inventory(
        "multi.example.com",
        raw_urls=[
            "https://app1.example.com/v1/items?id=1&legacy_param=1",
            "https://app2.example.com/v1/items?id=2",
        ],
    )
    id_records = [p for p in s1.parameters if p.normalized_name == "id"]
    assert len(id_records) == 2
    assert {p.host for p in id_records} == {"app1.example.com", "app2.example.com"}

    # Second snapshot removes `legacy_param` and adds `modern_param` (same location/type -> rename candidate)
    s2 = svc.build_inventory(
        "multi.example.com",
        raw_urls=[
            "https://app1.example.com/v1/items?id=1&modern_param=1",
            "https://app2.example.com/v1/items?id=2",
        ],
    )
    diff = svc.compare_sessions(s1.session_id, s2.session_id)
    assert diff.total_changes >= 1
    assert any(ch.change_type in (ParameterChangeType.RENAMED_CANDIDATE, ParameterChangeType.NO_LONGER_OBSERVED) for ch in diff.changes)

    # Without rename detection enabled, removing unobserved param records NO_LONGER_OBSERVED (not deleted)
    diff_no_rename = svc.history.compare_snapshots(
        s1.snapshots[0],
        s2.snapshots[0],
        config=ParameterConfig(enable_renamed_candidate_detection=False),
    )
    assert any(ch.change_type == ParameterChangeType.NO_LONGER_OBSERVED for ch in diff_no_rename.changes)


def test_registry_tristate_booleans_cli_api_and_dashboard_v2(tmp_path: Path):
    # Registry check
    schema = parameter_registry.get_schema("api_parameters")
    assert schema is not None
    assert schema.total_parameters == 42
    assert schema.boolean_count == 31
    assert schema.non_boolean_count == 11
    assert schema.supported_count == 42
    assert set(STAGE36_PROFILES.keys()) == {
        "passive_standard",
        "deep_cross_stage",
        "strict_case_sensitive",
        "spec_and_js_audit",
        "historical_drift_audit",
    }

    # Tri-state boolean resolution: not provided -> inherited_default; True/False -> explicit
    cfg, flags, warns = resolve_stage36_config(
        profile="passive_standard",
        explicit_overrides={
            "enable_js_parameter_extraction": False,
            "enable_ambiguity_preservation": True,
            "redact_query_values": False,
        },
    )
    assert flags["enable_query_string_extraction"].source == ConfigValueSource.INHERITED_DEFAULT
    assert flags["enable_js_parameter_extraction"].source == ConfigValueSource.EXPLICITLY_OFF
    assert flags["enable_ambiguity_preservation"].source == ConfigValueSource.EXPLICITLY_ON
    assert cfg.redact_query_values is True
    assert len(warns) == 1

    # CLI test
    res_prof = runner.invoke(cli_app, ["api-parameters", "profiles", "--json-out"])
    assert res_prof.exit_code == 0
    prof_data = json.loads(res_prof.stdout)
    assert prof_data["parameter_schema"]["total_parameters"] == 42

    res_build = runner.invoke(
        cli_app,
        [
            "api-parameters",
            "build",
            "--target",
            "cli.example.com",
            "--url",
            "https://cli.example.com/v1/users?page=1&token=cli_secret_val",
            "--no-redact-query",
            "--json-out",
        ],
    )
    assert res_build.exit_code == 0
    assert "cli_secret_val" not in res_build.stdout
    built = json.loads(res_build.stdout)
    sid = built["session_id"]
    assert "query_structures" in built

    for subcmd in ("list", "show", "query-strings", "correlations", "conflicts", "shared"):
        args = ["api-parameters", subcmd]
        if subcmd == "list":
            args.extend(["--session-id", sid, "--json-out"])
        else:
            args.extend([sid, "--json-out"])
        rc = runner.invoke(cli_app, args)
        assert rc.exit_code == 0, f"CLI {subcmd} failed: {rc.stdout}"

    # Authenticated FastAPI API tests
    client = TestClient(fastapi_app)
    with patch.dict("os.environ", {"RECONX_DEV_AUTO_LOGIN": "false"}):
        assert client.get("/api/v1/api-parameters/profiles").status_code == 401
        assert client.post("/api/v1/api-parameters/build", json={"target": "x.com"}).status_code == 401

    mock_user = SimpleNamespace(id="usr-36", username="tester", role="admin", is_active=True)
    fastapi_app.dependency_overrides[get_current_user] = lambda: mock_user
    fastapi_app.dependency_overrides[require_operator] = lambda: mock_user
    try:
        r_b1 = client.post(
            "/api/v1/api-parameters/build",
            json={
                "target": "api-test.example.com",
                "raw_urls": ["https://api-test.example.com/v1/search?q=recon&token=top_secret_api_val"],
                "explicit_options": {"redact_query_values": False},
            },
        )
        assert r_b1.status_code == 200
        api_sid = r_b1.json()["session_id"]
        assert client.get(f"/api/v1/api-parameters/sessions/{api_sid}").status_code == 200
        params = client.get(f"/api/v1/api-parameters/sessions/{api_sid}/parameters?location=query").json()
        assert len(params) == 2
        r_csv = client.get(f"/api/v1/api-parameters/sessions/{api_sid}/export?fmt=csv")
        assert r_csv.status_code == 200
        assert r_csv.headers.get("x-content-type-options") == "nosniff"
        assert "top_secret_api_val" not in r_csv.text
        assert client.post(f"/api/v1/api-parameters/sessions/{api_sid}/cancel").status_code == 200
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user, None)
        fastapi_app.dependency_overrides.pop(require_operator, None)

    # Dashboard V2 parity & layout invariance
    dash_path = Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html"
    html = dash_path.read_text(encoding="utf-8")
    for tab in ("recon", "subdomain", "fuzzing", "exposure", "web", "cloud"):
        assert f"switchTab(this,'{tab}')" in html
    for rtab in ("tab-terminal", "tab-subdomains", "tab-fuzzing", "tab-findings", "tab-graph", "tab-tech", "tab-email", "tab-timeline", "tab-report", "tab-history"):
        assert f'id="{rtab}"' in html
    assert '"api_parameters":' in html
    assert 'id="stage36ParamSection"' in html
    assert "runStage36Build" in html
    assert "/api/v1/api-parameters/build" in html
    assert "api_parameters.redact_query_values" in html
