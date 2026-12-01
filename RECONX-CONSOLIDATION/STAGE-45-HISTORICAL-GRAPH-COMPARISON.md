# STAGE 45 — Historical Graph Comparison

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## HistoricalGraphDelta Architecture

Every snapshot comparison builds a structured `HistoricalGraphDelta` (`hist_graph_deltas`) tracking `added_nodes`, `no_longer_observed_nodes`, `reappeared_nodes`, `added_edges`, `changed_edges`, `no_longer_observed_edges`, `restored_edges`, and `confidence_deltas`, queryable via `GET /api/v1/evolution/comparisons/{id}/graph-delta`, `reconx evolution graph-delta`, and Dashboard V2 Graph Delta tab.
