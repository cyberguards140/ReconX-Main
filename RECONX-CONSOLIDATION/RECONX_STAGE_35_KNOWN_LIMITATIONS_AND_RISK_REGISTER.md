# ReconX Stage 35 — Known Limitations & Risk Register

## 1. Intentional Scope & Technical Boundaries

| Item / Area | Limitation / Boundary | Impact & Mitigation / Rationale |
|---|---|---|
| **Third-Party Validator Dependencies** | `jsonschema` and `openapi-spec-validator` are not installed in `/data/home/.venv`. | Implemented bounded offline pure-Python `SpecValidator`, `BoundedRefResolver`, and `yaml.SafeLoader` guards requiring zero new PyPI dependencies. |
| **External `$ref` Resolution** | Remote HTTP/HTTPS and external filesystem `$ref` pointers are never auto-fetched. | Preserved explicitly as `UNRESOLVED_EXTERNAL_BLOCKED` to prevent implicit SSRF or local file disclosure; analysts see every external dependency cleanly. |
| **Non-REST Format Operation Parsing** | AsyncAPI, GraphQL SDL, Postman Collections, Insomnia exports, RAML, and API Blueprint are detected and classified without coercion, but operations are not translated into REST paths. | Explicitly avoids silently misrepresenting async/RPC/collection schemas as OpenAPI REST operations. |
| **Legacy Stage 34 DB Read Fallback** | Stage 34 (`api_intel_service`) persists only in memory (`_sessions`) rather than reading/writing Stage 34 SQLite tables. | Stage 35 natively consumes in-memory Stage 34 sessions and persists Stage 35 artifacts in SQLite across restarts without rewriting Stage 34. |
| **Legacy Stage 7 Migration Hardening Tests** | `test_stepwise_migration_downgrade_and_reupgrade` in `test_database_hardening.py` & `test_db_hardening.py` hardcode `p400_07`/`p400_08` as `head`. | Reported transparently rather than altering historical Stage 7 tests; generic `test_alembic_migrations_lifecycle` passes cleanly at `p400_26`. |
| **Graph Node Cap & Re-hydration Across Restarts** | Topology projection caps per-spec operation nodes at `500`; full `ApiSchemaService.get_session()` detail objects currently read from in-memory session cache while SQLite `list_sessions_rows` handles restarted session summaries. | Prevents UI graph slowness on massive schemas; full SQLite-to-model lazy hydration for `get_operations` across restarts can be added cleanly if long-lived CLI cross-process operation inspection is required later. |
