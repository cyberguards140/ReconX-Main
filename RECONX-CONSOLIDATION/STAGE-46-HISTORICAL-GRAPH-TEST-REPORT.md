# STAGE 46 — Historical Graph Test Report

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Stage 45 Snapshot & Delta Overlay Tests

Verified `get_historical_graph()` and `compare_historical_graphs()` preserve bounded Stage 45 collection intervals, detect added nodes (`1`), preserve `no_longer_observed_nodes` (`1`) with explicit note that items are never marked deleted, and project Stage 45 relationship deltas accurately.
