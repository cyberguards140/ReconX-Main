# ReconX Stage 37 — Graph Traversal & Bounded Query Report

**Module:** `src/reconx/core/app_communication/graph.py` (`CommunicationGraphAdapter`) & `service.py::get_graph_view()`

## 1. Query Bounds Enforced
- `GET /api/v1/app-communication/sessions/{id}/graph` enforces API limits `max_nodes` (`10..1000`), `max_edges` (`10..2500`), `max_depth` (`1..8`), and optional `min_confidence` (`0.0..1.0`).
- When `seed_id` is supplied, delegates directly to `topology_service.query_neighborhood(seed_id, TopologyGraphQuery(seed_entity_id=seed_id, max_depth=m_depth, limit=m_nodes, min_confidence=m_conf), target_hint=sess.target)`.
- When `seed_id` is omitted, filters Stage 37 `comm_*` nodes and `edge_s37_*` edges from `topology_service.get_raw_elements()`, capping returned nodes/edges cleanly and setting `"truncated": bool`.

## 2. Observed Query Latencies
- `50 x 50` graph (`152` nodes, `151` edges): **`1.47 ms`**
- `300 x 300` graph (capped `250` nodes, `296` edges): **`1.83 ms`**
- `1,200 x 500` graph (capped `250` nodes, `296` edges): **`2.19 ms`**
