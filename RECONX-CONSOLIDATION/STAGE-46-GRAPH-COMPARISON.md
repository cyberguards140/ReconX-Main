# STAGE 46 — Historical Graph Comparison

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Before-and-After Overlay

`GraphHistoryBridge.compare_graphs()` retrieves Stage 45 `hist_comparisons` and `hist_graph_deltas` (or runs dry-run Stage 45 comparison when explicit snapshot pair supplied), displaying `added_nodes`, `no_longer_observed_nodes` (explicitly noting missing observations are never deleted), `reappeared_nodes`, `added_edges`, `changed_edges`, `no_longer_observed_edges`, and `restored_edges`.
