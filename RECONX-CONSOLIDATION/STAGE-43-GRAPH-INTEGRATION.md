# STAGE 43 — Relationship Graph Integration Report (`Stages 7 & 22`)

**Implementation:** [graph_bridge.py](file:///data/home/Downloads/ReconX/src/reconx/core/deduplication/graph_bridge.py) & [topology/service.py](file:///data/home/Downloads/ReconX/src/reconx/core/topology/service.py)

- **Composite Edge Identity Guard (`uq_dedup_graph_edge_identity`):**
  Graph reconciliation indexes edges uniquely by `(workspace_id, source_canonical_id, target_canonical_id, relationship_type, direction, context_key)` in `dedup_graph_references`.
- **Semantic Edge Distinction Guarantee:**
  Two distinct relationships between identical endpoints (e.g., `HOSTNAME_RESOLVES_TO_IPV4` vs `IP_HOSTED_BY`, or `hosts` vs `references` vs `communicates_with`) NEVER collapse into one edge.
- **Evidence Fan-In & Alias Rewriting:**
  When equivalent entities are merged cleanly, `apply_merge_transaction(...)` re-points `dedup_graph_references.canonical_id` onto the survivor while `DedupGraphBridge.reconcile_edges(...)` merges duplicate identical-semantic edges and accumulates all `evidence_refs` lists cleanly.
- Verified in `test_stage43_stage7_pipeline_stage22_graph_and_unified_search_integration` (`reconciled_references == 2` preserving both `HOSTNAME_RESOLVES_TO_IPV4` and `IP_HOSTED_BY`).
