# ReconX Stage 37 — REST API Integration Report

**Module:** `src/reconx/api/routes/app_communication.py` (`437` lines)  
**Mounts (`src/reconx/api/main.py`):** `/api/v1/app-communication/*` and `/api/app-communication/*` (`40` OpenAPI routes total, `20` per mount)

## 1. Authenticated Route Inventory
- Read endpoints (`Depends(get_current_user)`): `GET /profiles`, `GET /sessions`, `GET /sessions/{session_id}`, `/applications`, `/pages`, `/assets`, `/clients`, `/call-sites`, `/relationships` (16 filters + `limit`/`offset`), `/endpoints/{endpoint_key:path}/applications`, `/groups`, `/third-party`, `/flows`, `/unmatched`, `/orphans`, `/graph` (bounded `max_nodes`, `max_edges`, `max_depth`), `POST /diff`, `GET /sessions/{session_id}/export` (`X-Content-Type-Options: nosniff`).
- Mutating endpoints (`Depends(require_operator)`): `POST /build`, `POST /sessions/{session_id}/cancel`.

## 2. Security & Auth Verification
With `RECONX_DEV_AUTO_LOGIN=false`, unauthenticated requests to `/profiles` and `/build` return HTTP **`401`**. Authenticated operator requests verified build, query filtering, reverse lookup, bounded graph retrieval, redacted CSV download (`X-Content-Type-Options: nosniff`), and cancellation (`200`).
