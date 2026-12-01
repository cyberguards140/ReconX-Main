# ReconX Stage 36 — API Integration Report

## 1. Authenticated REST Endpoints (`src/reconx/api/routes/api_parameters.py`)

Mounted in `src/reconx/api/main.py` at `/api/v1/api-parameters` and `/api/api-parameters` without disturbing Stage 34 or Stage 35 routers:

| Method & Route | Auth Guard | Responsibility |
|---|---|---|
| `GET /profiles` | `get_current_user` | Return 5 profiles & 42-parameter schema |
| `POST /build` | `require_operator` | Build inventory from upstream stages + optional URLs/JS/JSON bodies (`explicit_options`) |
| `GET /sessions` | `get_current_user` | Paginated session list (`limit`, `offset`) |
| `GET /sessions/{session_id}` | `get_current_user` | Full session summary, location/type/sensitivity distributions, snapshots, warnings |
| `POST /sessions/{session_id}/cancel` | `require_operator` | Cancel session (`404` if missing/inactive) |
| `GET /sessions/{session_id}/parameters` | `get_current_user` | Filtered parameter inventory (`application`, `host`, `endpoint`, `method`, `location`, `structural_type`, `source_stage`, `sensitivity`, `requiredness`, `semantic_category`, `name_contains`, `limit`, `offset`) |
| `GET /sessions/{session_id}/parameters/{param_key_id}` | `get_current_user` | Detailed parameter provenance & redacted occurrences |
| `GET /sessions/{session_id}/query-strings` | `get_current_user` | Ordered query-string structures |
| `GET /sessions/{session_id}/body-properties` | `get_current_user` | Nested request/response body property hierarchy |
| `GET /sessions/{session_id}/headers-cookies` | `get_current_user` | Separated headers & cookies (`kind` filter) |
| `GET /sessions/{session_id}/graphql` | `get_current_user` | Static GraphQL variables & arguments |
| `GET /sessions/{session_id}/correlations` | `get_current_user` | Cross-source correlations |
| `GET /sessions/{session_id}/conflicts` | `get_current_user` | Documented vs observed discrepancies (`kind` filter) |
| `GET /sessions/{session_id}/shared` | `get_current_user` | Shared cross-endpoint parameter groups |
| `POST /diff` | `get_current_user` | Deterministic diff report between snapshots or sessions |
| `GET /sessions/{session_id}/export` | `get_current_user` | Download redacted `json`, `markdown`, `html`, or `csv` with `X-Content-Type-Options: nosniff` |

Verified with `RECONX_DEV_AUTO_LOGIN=false`: unauthenticated GET `/profiles` and POST `/build` return HTTP `401`.
