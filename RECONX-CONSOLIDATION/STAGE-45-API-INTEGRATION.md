# STAGE 45 — REST API Integration

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Authenticated Dual-Prefix FastAPI Router

Mounted `reconx.api.routes.evolution` on `/api/v1/evolution` and `/api/evolution` (`32` OpenAPI paths / `34` HTTP operations).

`GET` endpoints enforce `get_current_user`; mutating `POST` endpoints (`/snapshots`, `/compare`, `/changes/{id}/reverse`, `/backfill`, `/jobs/{id}/cancel`) enforce `require_operator` (403 for viewers).
