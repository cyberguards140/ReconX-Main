# STAGE 46 — API Integration

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Dual-Prefix Authenticated FastAPI Router

Mounted `reconx.api.routes.graph_explorer` on `/api/v1/graph-explorer` and `/api/graph-explorer` (`40` OpenAPI paths, `44` HTTP operations). Read-only endpoints enforce `get_current_user`; mutating saved-view/annotation/preference POST/DELETE routes enforce `require_operator`.
