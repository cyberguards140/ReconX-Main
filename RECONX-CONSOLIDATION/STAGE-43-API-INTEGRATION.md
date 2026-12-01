# STAGE 43 — Authenticated REST API Integration (`/api/v1/dedup`)

**Router:** [api/routes/dedup.py](file:///data/home/Downloads/ReconX/src/reconx/api/routes/dedup.py) (`340` lines) mounted on `/api/v1/dedup` & `/api/dedup` (`42` OpenAPI paths verified cleanly).

- `GET /profiles`, `GET /overview`, `GET /entities` (paginated + multi-form search), `GET /entities/{canonical_id}`, `GET /entities/{canonical_id}/observations`, `GET /entities/{canonical_id}/aliases`, `POST /normalize` -> `get_current_user` (read-only).
- `POST /ingest`, `POST /candidates/{candidate_id}/reject`, `POST /merge/confirm` (strict `403 Forbidden` unless `confirm=True`), `POST /decisions/{decision_id}/rollback`, `POST /reconcile`, `POST /reconcile/preview`, `POST /jobs/{job_id}/cancel` -> `require_operator` with workspace/input validation.
- `GET /jobs`, `GET /jobs/{job_id}`, `GET /unresolved`, `GET /conflicts`, `GET /export` (streams redacted formats with `X-Content-Type-Options: nosniff`).
