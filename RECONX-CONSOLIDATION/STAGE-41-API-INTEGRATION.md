# STAGE 41 — REST API Integration (`/api/v1/tech-lifecycle` & `/api/tech-lifecycle`)

**Audit Date:** 2026-11-29  
**Source Modules:** [api/routes/tech_lifecycle.py](file:///data/home/Downloads/ReconX/src/reconx/api/routes/tech_lifecycle.py) (`335` lines), mounted in [api/main.py](file:///data/home/Downloads/ReconX/src/reconx/api/main.py)

---

## 1. OpenAPI Route Coverage (20 Routes × 2 Prefixes = 40 OpenAPI Operations)

Mounted identically under `/api/v1/tech-lifecycle/*` and `/api/tech-lifecycle/*` (`OPENAPI_TL_PATHS = 40` verified via `fastapi_app.openapi()["paths"]`):

| Method | Path Suffix | Purpose & Auth Dependency |
|---|---|---|
| `GET` | `/profiles` | Return 5 profiles + 52-param schema summary (`get_current_user`) |
| `GET` | `/catalogue` | Filter products by category/vendor/search (`get_current_user`) |
| `GET` | `/catalogue/{product_id}` | Single product policies, releases & URLs (`get_current_user`) |
| `GET` | `/providers` | List all 7 Stage 40 external lifecycle adapters (`get_current_user`) |
| `GET` | `/refresh-history` | Recent external refresh audit log (`get_current_user`) |
| `POST` | `/import-dataset` | Validate & import JSON lifecycle dataset (`require_operator`) |
| `POST` | `/refresh` | Explicit-consent external feed refresh (`require_operator`) |
| `POST` | `/compare-versions` | Direct normalized comparison API (`get_current_user`) |
| `POST` | `/dry-run` | Compute lifecycle scope plan without external calls (`get_current_user`) |
| `POST` | `/evaluate` | Full lifecycle evaluation (`require_operator`) |
| `GET` | `/sessions` | List saved sessions (`get_current_user`) |
| `GET` | `/sessions/{session_id}` | Session detail (`get_current_user`) |
| `POST` | `/sessions/{session_id}/cancel` | Cancel running session (`require_operator`) |
| `GET` | `/sessions/{session_id}/evaluations` | Query & filter evaluations (`category`, `vendor`, `status`, `search`) (`get_current_user`) |
| `GET` | `/sessions/{session_id}/timeline` | Lifecycle milestone timeline dates (`get_current_user`) |
| `GET` | `/sessions/{session_id}/conflicts` | Version/date/status conflicts (`get_current_user`) |
| `GET` | `/sessions/{session_id}/unknowns` | Unknown/uncertain inventory items (`get_current_user`) |
| `GET` | `/sessions/{session_id}/provenance` | Provenance links & confidence (`get_current_user`) |
| `POST` | `/diff` | Historical snapshot diff (`get_current_user`) |
| `GET` | `/sessions/{session_id}/export` | Safe export download (`json`/`markdown`/`html`/`csv`, `X-Content-Type-Options: nosniff`) |

## 2. Verification Highlights

- Unauthenticated calls (`GET /profiles`, `POST /evaluate`) strictly return HTTP `401`.
- Unit test run initially exposed an explicit keyword bug (`explicit_options` vs `explicit_overrides` in `/dry-run` & `/evaluate`), immediately repaired in `src/reconx/api/routes/tech_lifecycle.py` and re-verified `200 OK` across evaluation, timeline, and HTML export (`X-Content-Type-Options: nosniff`).
