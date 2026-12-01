# STAGE 46 — GUI Boolean Toggle Audit

**Stage:** Stage 46 — Attack Surface Relationship Visualization, Interactive Graph Intelligence & Topology Exploration  
**Date:** 2026-11-29  
**Engine Version:** `46.1.0`  
**Alembic Head:** `p400_37` (`6` `viz_*` tables)  

---

## All 39 Boolean Controls & 5 Locked Guards

`TOOL_PARAMETER_CATALOG['graph_explorer']` exposes all `39` boolean switches via `renderToolDrawer('graph_explorer', true)` with 1:1 parameter ID parity, preserving omitted vs explicit OFF vs ON semantics and locking all `5` `MANDATORY_GRAPH_GUARDS` (`require_evidence_provenance_edge`, `forbid_visual_proximity_fact_inference`, `enforce_target_scope_isolation`, `forbid_active_network_fetching`, `redact_secrets_and_sanitize_labels`) in Python and JS `MANDATORY_GUARDS`.
