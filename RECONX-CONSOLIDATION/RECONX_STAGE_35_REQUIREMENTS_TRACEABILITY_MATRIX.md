# ReconX Stage 35 — Requirements Traceability Matrix

| Prompt Section / Requirement | Implementing Component / Symbol | Verification Evidence |
|---|---|---|
| 1.1 Server, Git, Python, DB & Stage 34 Verification | Canonical `/data/home/Downloads/ReconX`, Alembic audit & `p400_07..p400_25` restoration + `p400_26` | `RECONX_STAGE_35_TAKEOVER_AND_DEPENDENCY_VERIFICATION.md`, `test_migrations.py` |
| 2. Stage 35 API Schema Intelligence Objective | `src/reconx/core/api_schema/service.py` (`ApiSchemaService`, `api_schema_service`) | `test_stage35_api_schema.py` |
| 3.1 OpenAPI 3.0.x / 3.1.x / 3.2.x JSON & YAML | `src/reconx/core/api_schema/parsers.py` (`detect_format_from_dict`, `_normalize_openapi3`) | `test_supported_formats_and_exact_version_preservation` |
| 3.2 Swagger 2.0 JSON & YAML + legacy metadata | `parsers.py` (`_normalize_swagger2`, `swagger_legacy_metadata`) | `test_supported_formats_and_exact_version_preservation` |
| 3.3 Standalone JSON Schema Draft 4/6/7/2019-09/2020-12 | `parsers.py` (`_JSON_SCHEMA_DRAFTS`, `_normalize_json_schema`) | `test_json_schema_draft_detection_and_internal_ref_resolution` |
| 3.4 Detected-but-Unsupported Format Registry | `parsers.py` (`detect_non_structured_format`, `SpecFormat.ASYNCAPI`, `GRAPHQL_SDL`, `POSTMAN_COLLECTION`, `INSOMNIA_EXPORT`, `RAML`, `API_BLUEPRINT`) | `test_supported_formats_and_exact_version_preservation` |
| 4. Bounded `$ref` Resolution & External Protection | `src/reconx/core/api_schema/ref_resolver.py` (`BoundedRefResolver`, `resolve_json_pointer`) | `test_json_schema_draft_detection_and_internal_ref_resolution` |
| 5. Structural Validation & Explicit Diagnostic States | `src/reconx/core/api_schema/validator.py` (`SpecValidator`, `SpecValidationStatus`) | `test_validation_catches_duplicates_missing_fields_and_partial_specs` |
| 6–7. Passive Cross-Stage Discovery & Controlled URL Fetch | `src/reconx/core/api_schema/discovery.py` (`gather_cross_stage_intelligence`, `SafeSpecRetriever`) | `test_passive_by_default_and_controlled_http_retrieval` |
| 8. Security Schemes & Auth Requirement Modeling | `models.py` (`NormalizedSecurityScheme`, `NormalizedSecurityRequirement`), `parsers.py` | `test_supported_formats_and_exact_version_preservation` |
| 9. Stage 34 Correlation & Ambiguity Preservation | `src/reconx/core/api_schema/correlator.py` (`SchemaEndpointCorrelator`) | `test_cross_stage_correlation_ambiguity_coverage_and_graph` |
| 10. Graph & Frontend Asset Linkage | `src/reconx/core/api_schema/graph.py` (`SchemaGraphAdapter`), `discovery.py` | `test_cross_stage_correlation_ambiguity_coverage_and_graph` |
| 11. Historical Snapshots & Semantic Diffing | `src/reconx/core/api_schema/history.py` (`SchemaHistoryTracker`) | `test_historical_snapshot_and_semantic_diff` |
| 12. SQLite Persistence & Migration `p400_26` | `migrations/versions/p400_26_stage35_api_schema_intelligence.py`, `persistence.py` | `alembic upgrade head`, `test_migrations.py`, `test_historical_snapshot_and_semantic_diff` |
| 13. Universal Parameter Registry & Tri-State Booleans | `src/reconx/core/api_schema/catalogue.py`, `src/reconx/core/parameters/registry.py` | `test_tristate_booleans_and_parameter_registry_parity`, `test_stage5_parameters.py` |
| 14. CLI Subcommands & Tri-State Flags | `src/reconx/cli/api_schema.py`, `src/reconx/cli/main.py` | `test_cli_api_schema_commands_and_exports` |
| 15. Authenticated REST API Routes | `src/reconx/api/routes/api_schema.py`, `src/reconx/api/main.py` | `test_fastapi_api_schema_routes_auth_and_flows` |
| 16. Dashboard V2 Parameter & Panel Integration | `src/reconx/dashboard/reconx-dashboard-v2.html` (`TOOL_PARAMETER_CATALOG`, `#stage35SchemaSection`) | `test_dashboard_v2_stage35_wiring_and_layout_invariance` |
| 17–19. Security Hardening, Secret Redaction & Scale | `src/reconx/core/api_schema/security.py`, `exporter.py` | `test_stage35_security_and_scale.py` |
