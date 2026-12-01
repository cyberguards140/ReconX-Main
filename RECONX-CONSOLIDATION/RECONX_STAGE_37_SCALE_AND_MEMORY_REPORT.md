# ReconX Stage 37 — Scale & Memory Report

## 1. Bounded Execution & Memory Profile
- Across 1,200 static JS API call sites correlated against 500 parameterized backend templates, SQLite persistence + Stage 22 projection stayed at **`8.36 MiB` peak traced heap** (`tracemalloc`).
- Configurable runtime ceilings in `AppCommConfig`:
  - `max_expression_depth` (default `12`)
  - `max_resolved_fragments` (default `200`)
  - `max_source_references` (default `2000`)
  - `max_call_sites_per_asset` (default `500`)
  - `max_relationships_per_app` (default `2500`)
  - `max_graph_expansion` (default `500`)
  - `max_graph_nodes` (`400`) & `max_graph_edges` (`1000`)
- Cooperative cancellation checks (`allow_cancellation`, `cancel_session`) allow aborting large correlation batches cleanly with `"cancelled"` DB status.
