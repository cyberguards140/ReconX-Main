# STAGE 46 — Graph Search & Filtering

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Multi-Facet Search & Filter Capabilities

`search_nodes()` and `GraphFilterSpec` filter across node types, relationship types, source tools, external providers, confidence bounds (`min_confidence`/`max_confidence`), evidence states, time bounds, target scope, snapshot ID, and canonical/label substrings without mutating underlying intelligence.
