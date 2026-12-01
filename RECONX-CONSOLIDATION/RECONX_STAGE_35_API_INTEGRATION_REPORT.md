# ReconX Stage 35 — REST API Integration Report

## 1. Router Registration & Authentication

- Module: `src/reconx/api/routes/api_schema.py`
- Mounted in `src/reconx/api/main.py` at `/api/v1/api-schema` and `/api/api-schema` (without modifying or duplicating Stage 34 `/api/v1/api-intel`).
- Auth Enforcement: Read endpoints require `Depends(get_current_user)`; execution, import, and cancellation endpoints require `Depends(require_operator)`—compatible with JWT Bearer auth, `RECONX_DEV_AUTO_LOGIN`, and FastAPI test dependency overrides. Unauthenticated access verified returning `HTTP 401` in `test_fastapi_api_schema_routes_auth_and_flows`.

## 2. Implemented Endpoints

| Method & Path | Auth | Validation / Query Params | Response & Headers |
|---|---|---|---|
| `GET /profiles` | `get_current_user` | — | Profiles + full `parameter_schema` |
| `POST /discover` | `require_operator` | `ApiSchemaDiscoverRequest` (bounded `spec_urls<=100`, `local_files<=50`) | Session counts, coverage, snapshots, `resolved_flags` |
| `POST /import` | `require_operator` | `ApiSchemaImportRequest` (`raw_content` or confined `file_path`) | Redacted normalized specs + snapshots (`403` on traversal) |
| `GET /sessions` | `get_current_user` | `limit` (1..200), `offset` (>=0) | Paginated session summaries |
| `GET /sessions/{id}` | `get_current_user` | Path `session_id` | Redacted specs, sources, coverage, snapshots |
| `POST /sessions/{id}/cancel` | `require_operator` | Path `session_id` | Cancellation status |
| `GET /sessions/{id}/operations` | `get_current_user` | `method`, `path`, `tag`, `deprecated`, `correlation_status`, `limit`, `offset` | Filtered & paginated operations |
| `GET /sessions/{id}/components` | `get_current_user` | `kind`, `limit`, `offset` | Component schemas & definitions |
| `GET /sessions/{id}/security-schemes` | `get_current_user` | Path `session_id` | Security schemes |
| `GET /sessions/{id}/references` | `get_current_user` | `unresolved_only`, `limit`, `offset` | `$ref` status records |
| `GET /sessions/{id}/coverage` | `get_current_user` | Path `session_id` | Coverage summary & correlation list |
| `POST /diff` | `get_current_user` | `baseline_id`, `current_id`, `by_sessions` | `SchemaDiffReport` |
| `GET /sessions/{id}/export` | `get_current_user` | `fmt` (`json|markdown|html|csv`) | Raw export + `X-Content-Type-Options: nosniff` |
