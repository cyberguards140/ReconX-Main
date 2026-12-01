# STAGE 46 — Relationship Path Exploration

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## Bounded Direct vs Multi-Hop Path Finder

`GraphTraversalAndLayoutEngine.find_paths()` enforces `max_depth <= 5` and `max_paths <= 25`, preserves edge direction, returns `is_direct` (1-hop vs multi-hop), minimum path confidence, contributing sources, and a non-ownership/non-exploitability disclaimer.
