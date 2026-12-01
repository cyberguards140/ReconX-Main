# STAGE 48 — FastAPI REST Endpoints & RBAC Integration

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Registered Routes (`src/reconx/api/routes/visual_intel.py` -> `src/reconx/api/main.py`)

Mounted under both `/api/v1/visual-intel` and `/api/visual-intel`:
- `GET /profiles`, `GET /overview`, `GET /captures`, `GET /captures/{capture_id}`, `GET /clusters`, `GET /comparisons`, `GET /export` (require `get_current_user`)
- `GET /artifacts/{artifact_id}/image` & `GET /comparisons/{cmp_id}/diff` (require `get_current_user`, workspace-isolated `404` across workspaces, safe path traversal checks, served with `X-Content-Type-Options: nosniff` + audit logging)
- `POST /analyze`, `POST /compare`, `POST /review/{kind}/{item_id}` (require `require_operator`, returning `403` for `viewer` role and `400` on mandatory guard violations)
