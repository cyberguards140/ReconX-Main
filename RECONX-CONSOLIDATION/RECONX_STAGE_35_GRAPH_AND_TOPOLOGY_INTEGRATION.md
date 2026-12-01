# ReconX Stage 35 — Graph & Topology Integration Report

## 1. Preserving Stage 22 Contracts

Tests in `tests/unit/test_stage22_topology.py` assert an exact count of `37` members in `TopologyRelationshipType` and `RELATIONSHIP_METADATA_CATALOG`. To preserve Stage 22 without breaking those invariants, `SchemaGraphAdapter` (`src/reconx/core/api_schema/graph.py`) reuses existing `TopologyRelationshipType` edges with structured semantic `entity_type` and `metadata` fields—matching the established Stage 30 & Stage 32 pattern.

## 2. Projected Graph Structure

1. **Application Root (`entity_type="APPLICATION"`)** -> `API_SPECIFICATION` (`SERVICE_USES_PRODUCT`, `relation="EXPOSES_API_SPEC"`, stores format, `declared_version`, `content_sha256`).
2. **`API_SPECIFICATION`** -> `API_SECURITY_SCHEME` (`SERVICE_HAS_VERSION`, `relation="USES_SECURITY_SCHEME"`).
3. **`API_SPECIFICATION`** -> `API_OPERATION` (`SUBDOMAIN_TO_HOSTNAME`, `relation="DOCUMENTS_OPERATION"`, capped cleanly at 500 ops/spec for UI responsiveness).
4. **`FRONTEND_ASSET`** -> `API_OPERATION` (`SERVICE_USES_PRODUCT`, `relation="REFERENCES_API_OPERATION"`).
5. **`API_OPERATION`** -> `OBSERVED_API_ENDPOINT` (`HOST_RUNS_SERVICE`, `relation="CORRELATES_TO_ENDPOINT"`, storing correlation classification and confidence).

All nodes and edges deduplicate cleanly via `topology_service.store_topology(target, nodes, edges)`.
