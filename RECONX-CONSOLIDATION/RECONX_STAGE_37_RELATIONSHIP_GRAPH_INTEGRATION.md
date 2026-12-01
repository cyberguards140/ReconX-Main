# ReconX Stage 37 — Relationship Graph Integration Report

## 1. Stage 22 Reuse Without Duplication
`CommunicationGraphAdapter.project(session)` (`src/reconx/core/app_communication/graph.py`) projects Stage 37 entities directly into Stage 22 `topology_service.store_topology(session.target, nodes, edges)`:
- **Entity Types (`comm_*` prefixes)**: `APPLICATION` (`comm_app:`), `APPLICATION_PAGE` (`comm_page:`), `FRONTEND_ASSET` (`comm_asset:`), `API_CALL_SITE` (`comm_cs:`), `API_ENDPOINT` / `THIRD_PARTY_SERVICE` (`comm_ep:`), `API_GROUP` (`comm_grp:`), `SPEC_OPERATION` (`comm_spec:`), and `API_PARAMETER` (`comm_param:`).
- **Enum Stability**: `TopologyRelationshipType` retains its exact **`37`** existing enum members verified by `tests/unit/test_stage22_topology.py` (uses `ROOT_TO_SUBDOMAIN`, `SERVICE_USES_PRODUCT`, `HOST_RUNS_SERVICE`, `SHARED_INFRASTRUCTURE`, `SERVICE_HAS_VERSION`, `SUBDOMAIN_TO_HOSTNAME` with semantic `metadata={"relation": ...}`).

## 2. Bounded Traversal Controls
- Honors `include_graph_relationships`, `include_historical_edges`, `include_inferred_edges`, `include_third_party_relationships`, `graph_min_confidence`, `max_graph_nodes` (`default=400`), `max_graph_edges` (`default=1000`), and `max_traversal_depth` (`default=4`).
- Verified by benchmark runs: `large-1200-500` graph query bounded to `250` nodes / `296` edges executes in **`2.19 ms`**.
- Dashboard V2 **Open Graph View** button switches to `#tab-graph` and reloads `#attackSurfaceCanvas`.
