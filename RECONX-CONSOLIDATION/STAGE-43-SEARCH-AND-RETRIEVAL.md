# STAGE 43 — Multi-Form Canonical Search & Retrieval Report

**Implementation:** `DedupRepository.search_entities(...)` in [persistence.py](file:///data/home/Downloads/ReconX/src/reconx/core/deduplication/persistence.py) & `IntelligenceQueryService.search_unified_with_stage43(...)` in [query.py](file:///data/home/Downloads/ReconX/src/reconx/core/intelligence/query.py)

## Supported Lookup Dimensions (Parameterized SQL, Zero String Concatenation of User Inputs)

- Search simultaneously across: `canonical_id`, `canonical_value`, `canonical_key`, `dedup_identity_aliases` (`alias_value`, `alias_key`), original `dedup_raw_observations.raw_value`, `source_record_id`, and `dedup_normalized_identities.normalized_value`.
- Filter facets: `entity_type`, `min_confidence`, `source_tool`, `duplicate_only`, `unresolved_only`, `limit` & `offset` pagination, workspace boundary (`workspace_id`).
- Verified in `test_stage43_stage7_pipeline_stage22_graph_and_unified_search_integration` (`search(query="CS-998877")` and `search(query="2001:db8::a")` both resolve accurately) and benchmarked at **`823.58 ms` per 100 multi-form queries** (`8.2 ms` avg).
