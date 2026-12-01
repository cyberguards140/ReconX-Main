"""
ReconX Stage 35 — Comprehensive Unit & Integration Test Suite:
OpenAPI / Swagger / JSON Schema Discovery & Intelligence.

Tests format detection, version fidelity, OpenAPI 3.0/3.1/3.2, Swagger 2.0,
JSON Schema Draft 4–2020-12, $ref resolution, validation, cross-stage correlation,
snapshots/diffs, tri-state booleans, DB persistence, CLI, authenticated FastAPI API,
and Dashboard V2 parity.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import sqlite3
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient
import pytest
from typer.testing import CliRunner

from reconx.api.dependencies import get_current_user, require_operator
from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.api_intelligence.models import (
    ApiEndpoint,
    ApiEndpointCategory,
    ApiEndpointGroup,
    ApiIntelligenceSession,
    ApiParameter,
    ApiStyle,
    ParameterLocation,
    ResolutionFidelity,
    ScopeBoundary,
)
from reconx.core.api_intelligence.service import api_intel_service
from reconx.core.api_schema.catalogue import (
    STAGE35_PROFILES,
    get_stage35_parameter_schema,
    resolve_stage35_config,
)
from reconx.core.api_schema.models import (
    ApiSchemaConfig,
    ConfigValueSource,
    CorrelationClassification,
    RefResolutionStatus,
    SchemaChangeImpact,
    SchemaChangeType,
    SourceKind,
    SpecFormat,
    SpecFormatFamily,
    SpecValidationStatus,
)
from reconx.core.api_schema.service import ApiSchemaService, api_schema_service
from reconx.core.js_endpoints.models import EndpointCategory, JsEndpointReference, JsExtractionConfig, JsExtractionSession
from reconx.core.js_endpoints.service import js_endpoint_service
from reconx.core.parameters.registry import parameter_registry
from reconx.core.topology.service import topology_service


runner = CliRunner()


OPENAPI_30_YAML = """
openapi: "3.0.3"
info:
  title: "Orders & Users Service"
  version: "1.4.2"
servers:
  - url: "https://{env}.api.example.com/api/v1"
    variables:
      env:
        default: prod
security:
  - BearerAuth: []
components:
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
    ApiKeyHeader:
      type: apiKey
      in: header
      name: X-API-Key
  schemas:
    User:
      type: object
      required: [id, email]
      properties:
        id:
          type: integer
        email:
          type: string
        password_hash:
          type: string
          example: "secret_token_should_redact_12345"
paths:
  /users/{id}:
    parameters:
      - name: id
        in: path
        required: true
        schema:
          type: string
    get:
      operationId: getUserById
      tags: [users]
      parameters:
        - name: expand
          in: query
          required: false
          schema:
            type: string
      responses:
        "200":
          description: User found
          content:
            application/json:
              schema:
                $ref: "#/components/schemas/User"
    post:
      operationId: createUser
      tags: [users]
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: "#/components/schemas/User"
      responses:
        "201":
          description: Created
  /health:
    get:
      operationId: healthCheck
      security: []
      responses:
        "200":
          description: OK
"""


SWAGGER_20_JSON = json.dumps({
    "swagger": "2.0",
    "info": {"title": "Legacy Billing API", "version": "2.1.0"},
    "host": "billing.example.com",
    "basePath": "/v2",
    "schemes": ["https"],
    "consumes": ["application/json"],
    "produces": ["application/json"],
    "securityDefinitions": {
        "BasicAuth": {"type": "basic"},
        "OAuth2": {
            "type": "oauth2",
            "flow": "accessCode",
            "authorizationUrl": "https://auth.example.com/authorize",
            "tokenUrl": "https://auth.example.com/token",
            "scopes": {"read:invoices": "Read invoices", "write:invoices": "Write invoices"},
        },
    },
    "security": [{"OAuth2": ["read:invoices"]}],
    "definitions": {
        "Invoice": {
            "type": "object",
            "required": ["invoice_id"],
            "properties": {"invoice_id": {"type": "string"}, "amount": {"type": "number"}},
        }
    },
    "paths": {
        "/invoices": {
            "post": {
                "operationId": "createInvoice",
                "parameters": [
                    {
                        "name": "body",
                        "in": "body",
                        "required": True,
                        "schema": {"$ref": "#/definitions/Invoice"},
                    }
                ],
                "responses": {
                    "200": {"description": "OK", "schema": {"$ref": "#/definitions/Invoice"}}
                },
            }
        }
    },
})


def test_supported_formats_and_exact_version_preservation(tmp_path: Path):
    svc = ApiSchemaService(db_url=f"sqlite:///{tmp_path}/s35_formats.db")

    # 1. OpenAPI 3.0 YAML + 3.1 + 3.2
    oas31 = json.dumps({
        "openapi": "3.1.0",
        "info": {"title": "Webhook API", "version": "3.1-app"},
        "webhooks": {"newOrder": {"post": {"operationId": "onNewOrder", "responses": {"200": {"description": "ok"}}}}},
        "components": {"schemas": {"Note": {"type": ["string", "null"]}}},
    })
    oas32 = json.dumps({
        "openapi": "3.2.0",
        "info": {"title": "Query Spec", "version": "1.0"},
        "paths": {"/search": {"query": {"operationId": "queryItems", "responses": {"200": {"description": "ok"}}}}},
    })
    unsupported_oas = json.dumps({"openapi": "4.5.0", "info": {"title": "Future", "version": "1.0"}, "paths": {}})
    asyncapi = json.dumps({"asyncapi": "2.6.0", "info": {"title": "Events", "version": "1.0"}, "channels": {}})
    graphql_sdl = "type Query { users: [User!]! }\ntype User { id: ID! email: String! }"
    postman = json.dumps({"info": {"name": "PM", "_postman_id": "123", "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"}, "item": []})

    sess = svc.import_raw_specs(
        target="example.com",
        raw_specs=[
            ("openapi.yaml", OPENAPI_30_YAML, SourceKind.INLINE),
            ("oas31.json", oas31, SourceKind.INLINE),
            ("oas32.json", oas32, SourceKind.INLINE),
            ("swagger.json", SWAGGER_20_JSON, SourceKind.INLINE),
            ("future.json", unsupported_oas, SourceKind.INLINE),
            ("events.json", asyncapi, SourceKind.INLINE),
            ("schema.graphql", graphql_sdl, SourceKind.INLINE),
            ("collection.json", postman, SourceKind.INLINE),
        ],
    )

    by_loc = {s.source_location: s for s in sess.specs}
    assert by_loc["openapi.yaml"].detected_format == SpecFormat.OPENAPI_3_0
    assert by_loc["openapi.yaml"].declared_version == "3.0.3"
    assert by_loc["openapi.yaml"].validation_status == SpecValidationStatus.VALID
    assert len(by_loc["openapi.yaml"].operations) == 3

    # Verify global security inheritance vs explicit override security: []
    ops_30 = {o.operation_id: o for o in by_loc["openapi.yaml"].operations}
    assert len(ops_30["getUserById"].security_requirements) == 1
    assert ops_30["getUserById"].security_inherited_from_global is True
    assert ops_30["healthCheck"].security_requirements == []
    assert by_loc["openapi.yaml"].servers[0].resolved_base_url == "https://prod.api.example.com/api/v1"

    # OAS 3.1 exact version + webhook + nullable type array
    assert by_loc["oas31.json"].detected_format == SpecFormat.OPENAPI_3_1
    assert by_loc["oas31.json"].declared_version == "3.1.0"
    assert any(o.normalized_path == "/webhooks/newOrder" for o in by_loc["oas31.json"].operations)

    # OAS 3.2 exact version + QUERY operation
    assert by_loc["oas32.json"].detected_format == SpecFormat.OPENAPI_3_2
    assert by_loc["oas32.json"].declared_version == "3.2.0"
    assert by_loc["oas32.json"].operations[0].http_method == "QUERY"

    # Swagger 2.0 normalization & legacy preservation
    sw = by_loc["swagger.json"]
    assert sw.detected_format == SpecFormat.SWAGGER_2_0
    assert sw.swagger_legacy_metadata["basePath"] == "/v2"
    assert sw.servers[0].resolved_base_url == "https://billing.example.com/v2"
    assert sw.operations[0].normalized_path == "/v2/invoices"
    assert sw.operations[0].request_bodies[0].required_fields == ["invoice_id"]

    # Unsupported / External formats NOT silently coerced to valid OpenAPI
    assert by_loc["future.json"].is_supported is False
    assert by_loc["future.json"].validation_status == SpecValidationStatus.UNSUPPORTED_VERSION
    assert by_loc["events.json"].detected_format == SpecFormat.ASYNCAPI
    assert by_loc["events.json"].validation_status == SpecValidationStatus.UNSUPPORTED_FORMAT
    assert by_loc["schema.graphql"].detected_format == SpecFormat.GRAPHQL_SDL
    assert by_loc["collection.json"].detected_format == SpecFormat.POSTMAN_COLLECTION


def test_json_schema_draft_detection_and_internal_ref_resolution(tmp_path: Path):
    svc = ApiSchemaService(db_url=f"sqlite:///{tmp_path}/s35_jsschema.db")
    draft7 = json.dumps({
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "CustomerProfile",
        "type": "object",
        "definitions": {"Address": {"type": "object", "required": ["city"], "properties": {"city": {"type": "string"}}}},
        "properties": {"address": {"$ref": "#/definitions/Address"}},
    })
    draft2020 = json.dumps({
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://example.com/schemas/order.json",
        "title": "Order",
        "type": "object",
        "$defs": {
            "Node": {"type": "object", "properties": {"next": {"$ref": "#/$defs/Node"}}},
        },
        "properties": {
            "node": {"$ref": "#/$defs/Node"},
            "external_item": {"$ref": "https://remote.example.com/item.json#/Item"},
            "missing_item": {"$ref": "#/$defs/DoesNotExist"},
        },
    })

    sess = svc.import_raw_specs(
        target="example.com",
        raw_specs=[("d7.json", draft7, SourceKind.INLINE), ("d2020.json", draft2020, SourceKind.INLINE)],
    )
    by_loc = {s.source_location: s for s in sess.specs}
    assert by_loc["d7.json"].detected_format == SpecFormat.JSON_SCHEMA_DRAFT_07
    assert any(c.name == "Address" for c in by_loc["d7.json"].components)
    assert all(r.resolution_status == RefResolutionStatus.RESOLVED for r in by_loc["d7.json"].references)

    d20 = by_loc["d2020.json"]
    assert d20.detected_format == SpecFormat.JSON_SCHEMA_DRAFT_2020_12
    statuses = {r.raw_ref: r.resolution_status for r in d20.references}
    assert statuses["#/$defs/Node"] in (RefResolutionStatus.RESOLVED, RefResolutionStatus.CIRCULAR)
    assert any(r.resolution_status == RefResolutionStatus.CIRCULAR for r in d20.references)
    assert statuses["https://remote.example.com/item.json#/Item"] == RefResolutionStatus.UNRESOLVED_EXTERNAL_BLOCKED
    assert statuses["#/$defs/DoesNotExist"] == RefResolutionStatus.UNRESOLVED_MISSING


def test_validation_catches_duplicates_missing_fields_and_partial_specs(tmp_path: Path):
    svc = ApiSchemaService(db_url=f"sqlite:///{tmp_path}/s35_val.db")
    flawed_spec = json.dumps({
        "openapi": "3.0.1",
        "info": {"title": "Flawed"},
        "paths": {
            "no-leading-slash/{uid}": {
                "get": {
                    "operationId": "dupId",
                    "parameters": [{"name": "uid", "in": "path", "required": False}],
                    "security": [{"MissingScheme": []}],
                    "responses": {"200": {"description": "ok"}},
                }
            },
            "/second/{missing_decl}": {
                "post": {
                    "operationId": "dupId",
                    "responses": {"200": {"description": "ok"}},
                }
            },
        },
    })
    sess = svc.import_raw_specs(target="example.com", raw_specs=[("flawed.json", flawed_spec, SourceKind.INLINE)])
    doc = sess.specs[0]
    codes = {i.code for i in doc.validation_issues}
    assert doc.validation_status == SpecValidationStatus.PARTIALLY_PARSED
    assert "MISSING_INFO_VERSION" in codes
    assert "INVALID_PATH_LEADING_SLASH" in codes
    assert "DUPLICATE_OPERATION_ID" in codes
    assert "UNDECLARED_PATH_PARAMETER" in codes
    assert "PATH_PARAM_NOT_REQUIRED" in codes
    assert "UNDEFINED_SECURITY_SCHEME" in codes


def test_cross_stage_correlation_ambiguity_coverage_and_graph(tmp_path: Path):
    svc = ApiSchemaService(db_url=f"sqlite:///{tmp_path}/s35_corr.db")

    # Seed isolated Stage 34 endpoints & Stage 33 JS assets
    s34_id = "test-s34-corr"
    s33_id = "test-s33-corr"
    api_intel_service._sessions[s34_id] = ApiIntelligenceSession(
        session_id=s34_id,
        target="api.example.com",
        profile="minimal_api_audit",
        endpoints=[
            ApiEndpoint(
                endpoint_id="ep_users_get",
                session_id=s34_id,
                raw_reference="/api/v1/users/42",
                canonical_url="https://api.example.com/api/v1/users/{id}",
                canonical_path="/api/v1/users/{id}",
                base_url="https://api.example.com",
                http_method="GET",
                methods_observed=["GET"],
                category=ApiEndpointCategory.REST_API,
                style=ApiStyle.RESTFUL,
                host="api.example.com",
                auth_required=True,
                parameters=[ApiParameter(name="debug_flag", location=ParameterLocation.QUERY)],
            ),
            ApiEndpoint(
                endpoint_id="ep_users_delete",
                session_id=s34_id,
                raw_reference="/api/v1/users/{id}",
                canonical_url="https://api.example.com/api/v1/users/{id}",
                canonical_path="/api/v1/users/{id}",
                base_url="https://api.example.com",
                http_method="DELETE",
                methods_observed=["DELETE"],
                category=ApiEndpointCategory.REST_API,
                style=ApiStyle.RESTFUL,
                host="api.example.com",
                auth_required=True,
            ),
            ApiEndpoint(
                endpoint_id="ep_shadow",
                session_id=s34_id,
                raw_reference="/api/v1/internal-debug",
                canonical_url="https://api.example.com/api/v1/internal-debug",
                canonical_path="/api/v1/internal-debug",
                base_url="https://api.example.com",
                http_method="POST",
                methods_observed=["POST"],
                category=ApiEndpointCategory.REST_API,
                style=ApiStyle.RESTFUL,
                host="api.example.com",
            ),
            # Two ambiguous endpoints in different versions
            ApiEndpoint(
                endpoint_id="ep_ambig_v1",
                session_id=s34_id,
                raw_reference="/v1/ambig",
                canonical_url="https://api.example.com/v1/ambig",
                canonical_path="/v1/ambig",
                base_url="https://api.example.com",
                http_method="GET",
                methods_observed=["GET"],
                category=ApiEndpointCategory.REST_API,
                style=ApiStyle.RESTFUL,
                host="api.example.com",
            ),
            ApiEndpoint(
                endpoint_id="ep_ambig_v2",
                session_id=s34_id,
                raw_reference="/v2/ambig",
                canonical_url="https://api.example.com/v2/ambig",
                canonical_path="/v2/ambig",
                base_url="https://api.example.com",
                http_method="GET",
                methods_observed=["GET"],
                category=ApiEndpointCategory.REST_API,
                style=ApiStyle.RESTFUL,
                host="api.example.com",
            ),
        ],
    )
    js_endpoint_service._sessions[s33_id] = JsExtractionSession(
        session_id=s33_id,
        target="api.example.com",
        config=JsExtractionConfig(target="api.example.com"),
        endpoints=[
            JsEndpointReference(
                endpoint_id="js_ep_users_1",
                raw_reference="/api/v1/users/{id}",
                normalized_endpoint="/api/v1/users/{id}",
                base_path="/users/{id}",
                category=EndpointCategory.REST_API,
                source_script_url="https://app.example.com/static/users.bundle.js",
                referring_page="https://app.example.com/dashboard",
            )
        ],
    )

    spec_for_corr = json.dumps({
        "openapi": "3.0.3",
        "info": {"title": "Corr API", "version": "1.0"},
        "servers": [{"url": "https://api.example.com/api/v1"}],
        "paths": {
            "/users/{id}": {
                "get": {"operationId": "getUser", "responses": {"200": {"description": "ok"}}},
            },
            "/ambig": {
                "get": {"operationId": "ambigOp", "responses": {"200": {"description": "ok"}}},
            },
            "/doc-only-unused": {
                "get": {"operationId": "docOnly", "responses": {"200": {"description": "ok"}}},
            },
        },
    })

    try:
        sess = svc.import_raw_specs(
            target="api.example.com",
            raw_specs=[("corr.json", spec_for_corr, SourceKind.INLINE)],
            stage34_session_id=s34_id,
        )
        cov = sess.coverage
        assert cov.documented_and_observed_count >= 1
        assert cov.documented_only_count >= 1
        assert cov.undocumented_observed_count >= 1
        assert cov.ambiguous_match_count >= 1

        classes = {c.classification for c in sess.correlations}
        assert CorrelationClassification.AMBIGUOUS_MATCH in classes
        assert CorrelationClassification.DOCUMENTED_ONLY in classes
        assert CorrelationClassification.UNDOCUMENTED_ENDPOINT in classes

        matched_get = next(c for c in sess.correlations if c.spec_path == "/users/{id}" and c.spec_method == "GET")
        assert matched_get.auth_discrepancy is True  # doc had no security while ep had auth_required=True
        assert "observed_undocumented_param:debug_flag" in matched_get.parameter_discrepancies
        assert "https://app.example.com/static/users.bundle.js" in matched_get.frontend_assets

        # Verify topology projection
        topo_nodes, topo_edges = topology_service.get_raw_elements("api.example.com")
        assert len(topo_nodes) > 0
        assert len(topo_edges) > 0
    finally:
        api_intel_service._sessions.pop(s34_id, None)
        js_endpoint_service._sessions.pop(s33_id, None)


def test_historical_snapshot_and_semantic_diff(tmp_path: Path):
    svc = ApiSchemaService(db_url=f"sqlite:///{tmp_path}/s35_diff.db")

    v1 = json.dumps({
        "openapi": "3.0.3",
        "info": {"title": "Catalog API", "version": "1.0.0"},
        "paths": {
            "/items": {
                "get": {
                    "operationId": "listItems",
                    "parameters": [{"name": "limit", "in": "query", "required": False, "schema": {"type": "integer"}}],
                    "responses": {"200": {"description": "OK"}},
                },
                "delete": {
                    "operationId": "purgeItems",
                    "responses": {"204": {"description": "Purged"}},
                },
            }
        },
    })
    v2 = json.dumps({
        "openapi": "3.0.3",
        "info": {"title": "Catalog API", "version": "2.0.0"},
        "paths": {
            "/items": {
                "get": {
                    "operationId": "listItems",
                    "deprecated": True,
                    "parameters": [{"name": "limit", "in": "query", "required": True, "schema": {"type": "string"}}],
                    "responses": {"200": {"description": "OK"}, "400": {"description": "Bad"}},
                },
            },
            "/items/v2": {
                "get": {"operationId": "listItemsV2", "responses": {"200": {"description": "OK"}}},
            },
        },
    })

    s1 = svc.import_raw_specs(target="diff.example.com", raw_specs=[("v1.json", v1, SourceKind.INLINE)])
    s2 = svc.import_raw_specs(target="diff.example.com", raw_specs=[("v2.json", v2, SourceKind.INLINE)])

    diff = svc.compare_snapshots(s1.snapshots[0].snapshot_id, s2.snapshots[0].snapshot_id)
    assert diff.total_changes >= 4
    assert diff.breaking_candidate_count >= 2  # DELETE removed + limit became required & type changed
    assert diff.deprecated_count >= 1
    assert any(c.change_type == SchemaChangeType.ADDED and c.subject_path == "GET /items/v2" for c in diff.changes)
    assert any(c.change_type == SchemaChangeType.REMOVED and c.impact == SchemaChangeImpact.BREAKING_CANDIDATE for c in diff.changes)

    # Verify DB persistence of both sessions & changes
    conn = sqlite3.connect(f"{tmp_path}/s35_diff.db")
    sess_count = conn.execute("SELECT COUNT(*) FROM api_schema_sessions").fetchone()[0]
    chg_count = conn.execute("SELECT COUNT(*) FROM api_schema_changes").fetchone()[0]
    conn.close()
    assert sess_count == 2
    assert chg_count == diff.total_changes


def test_tristate_booleans_and_parameter_registry_parity():
    # Registry preserves 23 CLI binary tools while exposing api_schema as subsystem schema
    assert len(parameter_registry.list_schemas()) == 23
    s35_schema = parameter_registry.get_schema("api_schema")
    assert s35_schema is not None
    assert s35_schema.total_parameters == 34
    assert s35_schema.boolean_count == 21

    # 1. Not provided -> inherits passive_local default (enable_retrieval=False, enable_validation=True)
    cfg1, flags1 = resolve_stage35_config(profile="passive_local")
    assert cfg1.enable_retrieval is False
    assert flags1["enable_retrieval"].source == ConfigValueSource.INHERITED_DEFAULT
    assert flags1["enable_validation"].source == ConfigValueSource.INHERITED_DEFAULT
    assert flags1["enable_validation"].value is True

    # 2. Explicitly OFF overrides deep_schema_audit profile default ON
    cfg2, flags2 = resolve_stage35_config(
        profile="deep_schema_audit",
        explicit_overrides={"enable_validation": False, "enable_retrieval": True},
    )
    assert cfg2.enable_validation is False
    assert flags2["enable_validation"].source == ConfigValueSource.EXPLICITLY_OFF
    assert cfg2.enable_retrieval is True
    assert flags2["enable_retrieval"].source == ConfigValueSource.EXPLICITLY_ON


@pytest.mark.asyncio
async def test_passive_by_default_and_controlled_http_retrieval(tmp_path: Path):
    svc = ApiSchemaService(db_url=f"sqlite:///{tmp_path}/s35_net.db")

    # Seed Stage 34 reference that looks like an OpenAPI endpoint
    s34_id = "s34-passive-check"
    api_intel_service._sessions[s34_id] = ApiIntelligenceSession(
        session_id=s34_id,
        target="api.example.com",
        profile="minimal_api_audit",
        endpoints=[
            ApiEndpoint(
                endpoint_id="ep_doc_1",
                session_id=s34_id,
                raw_reference="https://api.example.com/openapi.json",
                canonical_url="https://api.example.com/openapi.json",
                canonical_path="/openapi.json",
                base_url="https://api.example.com",
                category=ApiEndpointCategory.DOCS_SPEC,
                style=ApiStyle.OPENAPI_SPEC,
                host="api.example.com",
            )
        ],
    )

    try:
        # In passive_local profile, network must NOT be contacted!
        with patch("httpx.AsyncClient.stream") as mock_stream:
            sess = await svc.discover_and_analyze(
                target="api.example.com",
                profile="passive_local",
                stage34_session_id=s34_id,
            )
            mock_stream.assert_not_called()
        assert any(s.status.value == "skipped_passive" for s in sess.sources)

        # Explicitly authorized retrieval fetches URL safely (with DNS pinning check mocked)
        class FakeOkResp:
            status_code = 200
            headers = {"content-type": "application/json"}

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def aiter_bytes(self):
                yield json.dumps({
                    "openapi": "3.0.3",
                    "info": {"title": "Remote", "version": "1.0"},
                    "paths": {"/ping": {"get": {"responses": {"200": {"description": "pong"}}}}},
                }).encode("utf-8")

        with patch(
            "reconx.core.api_schema.discovery.validate_retrieval_url",
            return_value=(True, "https://api.example.com/openapi.json", "api.example.com", ["93.184.216.34"]),
        ), patch("httpx.AsyncClient.stream", return_value=FakeOkResp()):
            sess2 = await svc.discover_and_analyze(
                target="api.example.com",
                profile="authorized_url_fetch",
                stage34_session_id=s34_id,
            )
            assert any(s.status.value == "fetched" for s in sess2.sources)
            assert sess2.summary_counts["total_operations"] == 1
            assert svc.cancel_session(sess2.session_id) is True
            assert svc.get_session(sess2.session_id).status == "cancelled"
    finally:
        api_intel_service._sessions.pop(s34_id, None)


def test_cli_api_schema_commands_and_exports(tmp_path: Path):
    spec_file = tmp_path / "petstore.yaml"
    spec_file.write_text(OPENAPI_30_YAML, encoding="utf-8")

    # 1. profiles
    res_prof = runner.invoke(cli_app, ["api-schema", "profiles"])
    assert res_prof.exit_code == 0
    assert "passive_local" in res_prof.stdout

    # 2. import-file
    res_imp = runner.invoke(
        cli_app,
        ["api-schema", "import-file", str(spec_file), "--target", "api.example.com", "--json-out"],
    )
    assert res_imp.exit_code == 0
    imp_json = json.loads(res_imp.stdout)
    sess_id = imp_json["session_id"]
    assert imp_json["summary"]["specs_valid"] == 1

    # 3. show, operations, components, security-schemes, refs, export
    assert runner.invoke(cli_app, ["api-schema", "show", sess_id]).exit_code == 0
    res_ops = runner.invoke(cli_app, ["api-schema", "operations", sess_id, "--method", "GET", "--json-out"])
    assert res_ops.exit_code == 0
    assert len(json.loads(res_ops.stdout)) == 2
    assert runner.invoke(cli_app, ["api-schema", "components", sess_id]).exit_code == 0
    assert runner.invoke(cli_app, ["api-schema", "security-schemes", sess_id]).exit_code == 0
    assert runner.invoke(cli_app, ["api-schema", "refs", sess_id]).exit_code == 0

    for fmt in ("json", "markdown", "html", "csv"):
        res_exp = runner.invoke(cli_app, ["api-schema", "export", sess_id, "--format", fmt])
        assert res_exp.exit_code == 0
        assert len(res_exp.stdout) > 20


def test_fastapi_api_schema_routes_auth_and_flows():
    client = TestClient(fastapi_app)

    # Verify auth enforcement when no dependency override & dev auto-login disabled
    with patch.dict("os.environ", {"RECONX_DEV_AUTO_LOGIN": "false"}):
        unauth = client.get("/api/v1/api-schema/profiles")
        assert unauth.status_code == 401

    mock_user = SimpleNamespace(id="usr-35", username="tester", role="admin", is_active=True)
    fastapi_app.dependency_overrides[get_current_user] = lambda: mock_user
    fastapi_app.dependency_overrides[require_operator] = lambda: mock_user

    try:
        r_prof = client.get("/api/v1/api-schema/profiles")
        assert r_prof.status_code == 200
        assert "passive_local" in r_prof.json()["profiles"]

        r_imp = client.post(
            "/api/v1/api-schema/import",
            json={
                "target": "api.example.com",
                "profile": "passive_local",
                "source_label": "api.yaml",
                "raw_content": OPENAPI_30_YAML,
            },
        )
        assert r_imp.status_code == 200
        sid = r_imp.json()["session_id"]

        assert client.get(f"/api/v1/api-schema/sessions/{sid}").status_code == 200
        ops = client.get(f"/api/v1/api-schema/sessions/{sid}/operations?method=POST").json()
        assert len(ops) == 1
        assert ops[0]["operation_id"] == "createUser"
        assert client.get(f"/api/v1/api-schema/sessions/{sid}/components").status_code == 200
        assert client.get(f"/api/v1/api-schema/sessions/{sid}/security-schemes").status_code == 200
        assert client.get(f"/api/v1/api-schema/sessions/{sid}/references").status_code == 200
        assert client.get(f"/api/v1/api-schema/sessions/{sid}/coverage").status_code == 200

        r_html = client.get(f"/api/v1/api-schema/sessions/{sid}/export?fmt=html")
        assert r_html.status_code == 200
        assert r_html.headers.get("x-content-type-options") == "nosniff"
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user, None)
        fastapi_app.dependency_overrides.pop(require_operator, None)


def test_dashboard_v2_stage35_wiring_and_layout_invariance():
    dash_path = Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html"
    html = dash_path.read_text(encoding="utf-8")

    # Preserved existing tabs & containers
    for tab in ("recon", "subdomain", "fuzzing", "exposure", "web", "cloud"):
        assert f"switchTab(this,'{tab}')" in html
    for rtab in ("tab-terminal", "tab-subdomains", "tab-fuzzing", "tab-findings", "tab-graph", "tab-tech", "tab-email", "tab-timeline", "tab-report", "tab-history"):
        assert f'id="{rtab}"' in html

    # Stage 35 integrations
    assert '"api_schema":' in html
    assert "API Schema Intel (Stage 35)" in html
    assert 'id="stage35SchemaSection"' in html
    assert "runStage35Discover" in html
    assert "importStage35Inline" in html
    assert "/api/v1/api-schema/discover" in html
