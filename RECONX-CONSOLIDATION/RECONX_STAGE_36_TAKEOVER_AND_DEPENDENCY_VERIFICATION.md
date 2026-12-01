# ReconX Stage 36 — Takeover & Dependency Verification Report

**Generated:** 2026-11-28  
**Canonical Repository Root:** `/data/home/Downloads/ReconX`  
**Active Branch / Commit:** `main` (`f16880d` baseline + verified Stage 35 working tree changes)

---

## 1. Environment, Database & Prerequisite Status

| Check | Verified Observation |
|---|---|
| Repository Root & FS | `/data/home/Downloads/ReconX` on `/dev/vdb` (ext4, ~14 GB free, read-write). |
| Python Environment | `/data/home/.venv/bin/python` (Python 3.13.5), global CLI `/reconx` & `/usr/local/bin/reconx`. |
| Active Database & Alembic Head | `/data/home/Downloads/ReconX/reconx.db` (`886` tables), `alembic current` == `p400_26 (head)`. Next valid sequence ID confirmed: **`p400_27`**. |
| Stage 34 Operational Verification | `src/reconx/core/api_intelligence/` active; endpoints, parameters (`ApiParameter`), methods, grouping (`api_intel_service._sessions`) operational. Stage 34 `api_intel` routes remain unauthenticated & in-memory only (not modified). |
| Stage 35 Operational Verification | `src/reconx/core/api_schema/` active; formats (`OAS 3.0/3.1/3.2`, `Swagger 2.0`, `JSON Schema`), `$ref` resolver, correlation, snapshots/diffs, CLI (`reconx api-schema`), authenticated REST API (`/api/v1/api-schema`), Dashboard V2 drawer/panel, and `api_schema_*` SQLite tables verified operational (`31 passed` in joint Stage 34 + Stage 35 pytest verification). |
| Parameter Registry State | `parameter_registry` (`UniversalParameterRegistry`) holds `23` CLI binary schemas in `_schemas` (`test_stage5_parameters.py` strictly asserts `len == 23` / `272` params / `144` booleans) and supports `_subsystem_schemas` (`api_schema` currently registered). Stage 36 will register as subsystem `"api_parameters"` preserving 100% Stage 5 compatibility. |
| Report Directory | `/data/home/Downloads/ReconX/RECONX-CONSOLIDATION/` (`19` Stage 34 + `36` Stage 35 reports currently present). |

---

## 2. Upstream Parameter Evidence Models Inspected

1. **Stage 35 (`src/reconx/core/api_schema/models.py`)**: `NormalizedSpecDocument`, `NormalizedOperation`, `NormalizedParameter`, `NormalizedRequestBody`, `NormalizedResponse`, `NormalizedComponent` (`properties`, `required_fields`, `composition_kind`), `NormalizedSecurityScheme`, `CorrelationRecord`, and `raw_redacted_text` / SQLite `api_schema_*` tables.
2. **Stage 34 (`src/reconx/core/api_intelligence/models.py`)**: `ApiEndpoint`, `ApiEndpointGroup`, `ApiParameter` (`name`, `location`, `data_type`, `required`, `example_value`), methods & `auth_required`.
3. **Stage 33 (`src/reconx/core/js_endpoints/models.py`, `parameters.py`, `graphql.py`)**: `JsExtractionSession` (`endpoints`, `parameters`, `graphql_refs`, `websocket_refs`). Stage 33's `ParameterExtractor` collapses repeated query keys and skips nested/bracket notation, `FormData`/`URLSearchParams` mutations, and GraphQL variable lists; Stage 36 consumes Stage 33 outputs **and** provides rich query-string/JS/GraphQL static extraction without modifying Stage 33 behavior.
4. **Stage 25 / Stage 30 (`crawler/models.py`, `app_structure/models.py`)**: `DiscoveredResource`, `FormMetadata` / `FormField`, `LinkObservation`, `ApplicationForm`, `ApplicationApiReference`.
5. **Stage 27 (`archive/models.py`)**: `HistoricalUrlSummary`, `HistoricalQueryParameter`, `HistoricalRecord`.
6. **Stage 24 (`http/models.py`)**: `HttpResponseObservation` (`requested_url`, `final_url`, `headers`, `header_observations`, `cookies` with `CookieMetadata.raw_value_masked`, `method`, `content_type_declared`) plus SQLite `http_response_observations` fallback when populated.
7. **Existing `*param*` DB Tables**: `api_endpoint_parameters`, `api_schema_parameters`, `historical_query_parameters`, `js_endpoint_parameters`, `parameter_differentials`, `parameter_intelligence`, `parameter_profiles`, `parameter_reflections`, `research_parameter_interactions`, `research_parameters`, `spa_route_parameters`, `web_parameters`. Stage 36 uses `api_param_*` tables in migration `p400_27` to guarantee zero collision.

---

## 3. Dependency Gaps & Design Guardrails

- **No In-Memory Stage 24 Session Store**: `HttpIntelligenceService` does not store an in-memory `_sessions` dictionary; Stage 36 ingests caller-supplied `HttpResponseObservation`s, URLs/headers/cookies directly passed in requests, and optional SQLite rows from `http_response_observations`.
- **Strict Non-Overridable Redaction Rule (Section 15.5 & Section 20)**: Regardless of CLI/API/Dashboard toggles for auxiliary display fields, **mandatory sensitive-value redaction** (`token`, `access_token`, `refresh_token`, `api_key`, `apikey`, `authorization`, `password`, `passwd`, `secret`, `client_secret`, `session`, `sessionid`, `cookie`, `credential`, `private_key`, `signature`, plus high-confidence secret patterns & URL userinfo) MUST ALWAYS remain active on storage, logs, UI previews, and exports, preventing unsafe user override.
