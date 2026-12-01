# STAGE 46 — Graph Architecture

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## 9-Concept Strict Separation

`src/reconx/core/graph_explorer/models.py` maintains strict boundaries between: (1) Canonical Entity (Stage 43 ID), (2) `GraphNode`, (3) Stage 44/7 Relationship (`GraphEdge`), (4) Supporting/Contradictory Evidence (`EvidenceTrailDetail`), (5) Domain Projection (`GraphProjectionType`), (6) Visual Layout (`GraphLayoutType`), (7) Non-Mutating Filters (`GraphFilterSpec`), (8) Historical Snapshot State (`GraphHistoryBridge`), and (9) Historical Graph Comparison.

## Zero Competing Graph Engine

All factual nodes, relationships, evidence trails, conflicts, and snapshot deltas are queried directly from existing Stage 7, 22, 43, 44, and 45 tables via `UnifiedGraphDataSource` and `GraphHistoryBridge`.
