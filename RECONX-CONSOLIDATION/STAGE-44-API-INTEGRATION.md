# STAGE 44 — REST API Integration

Implemented in [src/reconx/api/routes/correlation.py](file:///data/home/Downloads/ReconX/src/reconx/api/routes/correlation.py) (`376` lines) and mounted dual-prefix (`/api/v1/correlation` and `/api/correlation` = `44` OpenAPI paths across `22` unique endpoints) in [src/reconx/api/main.py](file:///data/home/Downloads/ReconX/src/reconx/api/main.py).

## Endpoint Inventory (`22` Endpoints × Dual Prefixes)
- `GET /overview` (`get_current_user`)
- `GET /profiles` (`get_current_user`)
- `GET /relationships` (paginated, multi-filter search, `get_current_user`)
- `GET /relationships/{relationship_id}` (`get_current_user`)
- `GET /relationships/{relationship_id}/evidence` (`get_current_user`)
- `GET /graph` (depth `1..5`, node `1..500`, edge `1..1500`, `get_current_user`)
- `POST /graph/expand` (`get_current_user`)
- `GET /views/application`, `GET /views/infrastructure`, `GET /views/cross-application` (`get_current_user`)
- `GET /rules` (`get_current_user`) & `POST /rules/{rule_id}/configure` (`require_operator`)
- `POST /run` (`require_operator`)
- `GET /jobs`, `GET /jobs/{job_id}` (`get_current_user`) & `POST /jobs/{job_id}/cancel` (`require_operator`)
- `GET /conflicts`, `GET /conflicts/{conflict_id}` (`get_current_user`) & `POST /conflicts/{conflict_id}/resolve` (`require_operator`)
- `GET /history`, `GET /history/compare` (`get_current_user`)
- `GET /export` (secret-redacted JSON/Markdown/HTML/CSV, `get_current_user`)

Verified unauthenticated denial (`401`/`403`), viewer role restriction on mutating endpoints (`403`), Pydantic bounds rejection (`max_depth=99` -> `422`), and end-to-end operator execution (`200`).
