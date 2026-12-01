# ReconX Stage 36 — Implementation Report

**Stage**: Stage 36 — API Parameter & Query-String Intelligence  
**Canonical Repository**: `/data/home/Downloads/ReconX`  
**Migration Head**: `p400_27 (head)` (`899` total SQLite tables, `13` `api_param_*` tables)  

## 1. Delivered Modules & Entrypoints

| Layer | File Path | Verified Purpose |
|---|---|---|
| Core Models | `src/reconx/core/api_parameters/models.py` | 12 Enums + Pydantic V2 models (`ParameterConfig`, `ParameterRecord`, `ParameterOccurrence`, `QueryStringStructure`, `BodyPropertyRecord`, `HeaderCookieRecord`, `GraphQLParamRecord`, `ParameterCorrelationRecord`, `SharedParameterGroup`, `ParameterConflictRecord`, `ParameterSnapshot`, `ParameterChangeRecord`, `ParameterDiffReport`, `ParameterSession`) |
| Security & Redaction | `src/reconx/core/api_parameters/security.py` | Heuristic sensitivity classifier, mandatory value/URL/header/cookie redaction (`redact_parameter_value`, `redact_url_query_values`, `redact_header_value`), `sanitize_param_name`, `sanitize_csv_cell`, `validate_safe_export_path` |
| Catalogue & Profiles | `src/reconx/core/api_parameters/catalogue.py` | 42-parameter Stage 36 schema (`31` booleans, `11` non-booleans), 5 profiles, `SEMANTIC_CATEGORY_CATALOGUE`, non-overridable `MANDATORY_REDACTION_FLAGS` enforcement in `resolve_stage36_config` |
| Query-String Engine | `src/reconx/core/api_parameters/query_string.py` | `QueryStringAnalyzer`, `extract_path_parameters_from_url`, `decode_key_component`, `normalize_key_for_comparison`, `detect_notation_and_structural_path` |
| Nested Body Engine | `src/reconx/core/api_parameters/body_extractor.py` | `BodyPropertyExtractor`, `map_structural_type` supporting OpenAPI/JSON Schema `$ref`/`allOf`/`oneOf`/`anyOf`/`additionalProperties`, raw JSON payloads, and `defusedxml` XML parsing |
| Headers & Cookies | `src/reconx/core/api_parameters/headers_cookies.py` | `HeaderCookieAnalyzer`, `classify_header_or_cookie` separating header/cookie metadata with mandatory secret redaction |
| JS & GraphQL Extractor | `src/reconx/core/api_parameters/graphql_params.py` | `JsAndGraphQLParamExtractor` extracting static JS (`URLSearchParams`, `FormData`, `fetch`, Axios, jQuery, Angular, template literals) and GraphQL variables/arguments without code execution |
| Cross-Stage Ingestion | `src/reconx/core/api_parameters/ingestion.py` | `StageParameterIngestor` harvesting Stages 34, 35, 33, 25, 30, 27, and 24 with strict target/subdomain isolation (`_matches_target`) |
| Correlator & Conflicts | `src/reconx/core/api_parameters/correlator.py` | `ParameterCorrelator` consolidating strict boundaries, preserving ambiguity, detecting doc-vs-observed conflicts, and assembling `SharedParameterGroup`s |
| Topology Adapter | `src/reconx/core/api_parameters/graph.py` | `ParameterGraphAdapter` projecting `APPLICATION`, `API_ENDPOINT`, `API_PARAMETER`, `FRONTEND_ASSET`, `SHARED_PARAMETER_GROUP` nodes into Stage 22 `topology_service` |
| History & Diff Engine | `src/reconx/core/api_parameters/history.py` | `ParameterHistoryTracker` generating SHA-256 content-addressed snapshots and temporal diffs (`NO_LONGER_OBSERVED` vs deletion fidelity) |
| Persistence Repository | `src/reconx/core/api_parameters/persistence.py` | `ApiParameterRepository` using parameterized bulk SQLAlchemy inserts across all 13 `api_param_*` tables with cascading foreign keys |
| Multi-Format Exporter | `src/reconx/core/api_parameters/exporter.py` | `ParameterExporter` emitting redacted `json`, `markdown`, escaped `html`, and formula-safe `csv` |
| Orchestrator Service | `src/reconx/core/api_parameters/service.py` | `ApiParameterService` (`api_param_service`) coordinating config resolution, ingestion, correlation, FK linking, snapshots, graph projection, querying, diffing, cancellation & export |
| Parameter Registry | `src/reconx/core/parameters/registry.py` | Lazy subsystem registration of `"api_parameters"` preserving Stage 5 23-tool counts |
| Alembic Migration | `migrations/versions/p400_27_stage36_api_parameter_intelligence.py` | Revision `p400_27` (`down_revision = "p400_26"`) creating 13 normalized `api_param_*` tables |
| CLI Module | `src/reconx/cli/api_parameters.py`, `src/reconx/cli/main.py` | `reconx api-parameters` (aliases `api-params`, `params`) with 14 commands and all 42 CLI parameters |
| Authenticated REST API | `src/reconx/api/routes/api_parameters.py`, `src/reconx/api/main.py` | 16 FastAPI endpoints under `/api/v1/api-parameters/*` & `/api/api-parameters/*` guarded by `get_current_user` and `require_operator` |
| Dashboard V2 | `src/reconx/dashboard/reconx-dashboard-v2.html` | Tool card, `TOOL_PARAMETER_CATALOG["api_parameters"]` (`42` params / `31` toggles), mandatory redaction UI guard, and `#stage36ParamSection` multi-view workbench |
