# ReconX Stage 36 — Application & Topology Graph Relationship Report

## 1. Stage 22 Graph Integration (`src/reconx/core/api_parameters/graph.py`)

`ParameterGraphAdapter.project` integrates Stage 36 parameter entities directly into Stage 22 `topology_service.store_topology(target, nodes, edges)` without breaking Stage 22's strict 37-member `TopologyRelationshipType` contract (verified by `tests/unit/test_stage22_topology.py` passing `100%`):

- **Entity Types Projected**:
  - `APPLICATION`: Target root node (`app_target:{target}`)
  - `API_ENDPOINT`: Endpoint nodes (`param_ep:{host}:{method}:{endpoint_path}`) linked from `APPLICATION` via `HOST_RUNS_SERVICE` (`relation: APP_TO_ENDPOINT`)
  - `API_PARAMETER`: Parameter nodes (`param_node:{param_key_id}`) linked from `API_ENDPOINT` via `SUBDOMAIN_TO_HOSTNAME` (`relation: ENDPOINT_HAS_PARAMETER`) carrying metadata (`structural_path`, `structural_type`, `requiredness`, `sensitivity`)
  - `FRONTEND_ASSET`: Source script nodes (`frontend_asset:{source_location}`) linked to `API_PARAMETER` via `SERVICE_USES_PRODUCT` (`relation: JS_REFERENCES_PARAMETER`) when referenced in Stage 33/36 JS
  - `SHARED_PARAMETER_GROUP`: Reusable cross-endpoint parameter groups (`shared_param:{normalized_name}`, `endpoint_count >= 2`) linked via `SERVICE_HAS_VERSION` (`relation: MEMBER_OF_SHARED_GROUP`)
- **Cross-Application Isolation**: `StageParameterIngestor._matches_target` matches exact `target_host` or subdomains (`ch.endswith(f".{target_host}")`) only—never pulling parent or unrelated sibling application sessions.
