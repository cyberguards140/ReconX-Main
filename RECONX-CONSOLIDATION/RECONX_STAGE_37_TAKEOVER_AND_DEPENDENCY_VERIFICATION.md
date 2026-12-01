# ReconX Stage 37 — Takeover & Dependency Verification Report

**Generated:** 2026-11-28  
**Canonical Repository Root:** `/data/home/Downloads/ReconX`  
**Active Branch / Commit Baseline:** `main` (`f16880d` baseline + verified Stage 35 & Stage 36 working tree)  
**Writable Filesystem:** `/dev/vdb` ext4 mounted on `/data`, `13G` free  
**Python Environment:** `/data/home/.venv/bin/python` (Python 3.13.5)  

---

## 1. Database & Migration Verification

- Active SQLite database: `/data/home/Downloads/ReconX/reconx.db` (`899` tables verified via `sqlite3`).
- `alembic current`: **`p400_27 (head)`** (Stage 36 `api_param_*` tables applied cleanly).
- Confirmed next migration identifier: **`p400_28`** (`down_revision = "p400_27"`).
- Stage 37 tables will use the `app_comm_*` namespace (`12` tables) to guarantee zero collision with existing `applications`, `app_pages`, `app_resources`, `js_*`, `web_*`, `api_*`, and `topology_*` tables.

---

## 2. Upstream Dependencies Verified Operational

Command executed: `pytest tests/unit/test_stage30_app_structure.py tests/unit/test_stage31_web_assets.py tests/unit/test_stage33_js_endpoints.py tests/unit/test_stage34_api_intelligence.py tests/unit/test_stage35_api_schema.py tests/unit/test_stage36_api_parameters.py -q` -> **82 passed, 2 warnings in 10.38s**, plus Python import & singleton instantiation verified across all upstream services:

1. **Stage 22 (`src/reconx/core/topology/`)**: `topology_service`, `TopologyRelationshipType` (`37` fixed relationship types verified by `test_stage22_topology.py`), `TopologyNode`, `TopologyEdge`, `TopologyView`, `TopologyGraphQuery`, `query_neighborhood`, `store_topology`.
2. **Stage 24 (`src/reconx/core/http/`)**: `HttpResponseObservation` (`target`, `requested_url`, `final_url`, `method`, `status_code`, `headers`, `header_observations`, `cookies`, `content_type_declared`, `redirect_chain`, `timestamp`). No in-memory `_sessions` dict on `HttpIntelligenceService`; consumes passed observations and safe DB fallbacks.
3. **Stage 30 (`src/reconx/core/app_structure/`)**: `application_structure_service` (`_snapshots`, `_pages_by_snapshot`, `_resources_by_snapshot`, `_routes_by_snapshot`, `_apis_by_snapshot`, `_forms_by_snapshot`, `_references_by_snapshot`), `ApplicationBoundary`, `ApplicationPage`, `ApplicationResource`, `ApplicationApiReference`.
4. **Stage 31 (`src/reconx/core/assets/`)**: `asset_intelligence_service` (`_sessions`), `AssetIntelligenceSession`, `WebAsset`, `AssetDependency`, `AssetLibraryIdentification`.
5. **Stage 32 (`src/reconx/core/js_discovery/`)**: `js_discovery_service` (`_sessions`), `JsDiscoverySession`, `JsAssetInventoryItem`, `InlineScriptBlock`, `ManifestAssetReference`, `JsDependencyEdge` (note: no dedicated `test_stage32*.py` unit file exists; core service and models verified directly).
6. **Stage 33 (`src/reconx/core/js_endpoints/`)**: `js_endpoint_service` (`_sessions`), `JsExtractionSession`, `JsEndpointReference` (`http_client`, `resolution_status`, `ast_node_type`, `extraction_method`, `confidence_level`, `query_parameters`, `path_parameters`, `headers_referenced`), `JsParameterReference`, `JsGraphQLReference`, `JsWebSocketReference`, `JsHostReference`, `HttpClientPatternRecognizer`.
7. **Stage 34 (`src/reconx/core/api_intelligence/`)**: `api_intel_service` (`_sessions`), `ApiIntelligenceSession`, `ApiEndpoint`, `ApiEndpointGroup`, `ApiParameter`.
8. **Stage 35 (`src/reconx/core/api_schema/`)**: `api_schema_service` (`_sessions`, SQLite `api_schema_*`), `ApiSchemaSession`, `NormalizedSpecDocument`, `NormalizedOperation`, `CorrelationCoverageSummary`.
9. **Stage 36 (`src/reconx/core/api_parameters/`)**: `api_param_service` (`_sessions`, SQLite `api_param_*`), `ParameterSession`, `ParameterRecord`, `ParameterOccurrence`, `GraphQLParamRecord`.

---

## 3. UI, Registry & Architecture Integration Points Verified

- **Dashboard V2 (`src/reconx/dashboard/reconx-dashboard-v2.html`)**: Single authoritative UI containing TopNav tabs, 10 Right Cockpit tabs, `#view-graph` (`<canvas id="attackSurfaceCanvas">` + `loadAttackSurfaceGraph()`), `#view-fuzzing` panels (`#stage35SchemaSection`, `#stage36ParamSection`), and `TOOL_PARAMETER_CATALOG`.
- **Universal Parameter Registry (`src/reconx/core/parameters/registry.py`)**: Maintains `23` CLI binary schemas in `_schemas` (Stage 5 assertions preserved) and `_subsystem_schemas` (`api_schema`, `api_parameters`). Stage 37 will register lazily as subsystem `"app_communication"`.
- **Report Directory**: `/data/home/Downloads/ReconX/RECONX-CONSOLIDATION/` containing `36` Stage 35 and `38` Stage 36 reports.
