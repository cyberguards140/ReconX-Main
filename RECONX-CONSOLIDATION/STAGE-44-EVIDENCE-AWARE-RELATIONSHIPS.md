# STAGE 44 — Evidence-Aware Relationship Generation

Every generated relationship persists in `corr_relationships`, `corr_relationship_evidence`, and `corr_relationship_assessments` with complete auditability:
- Deterministic `relationship_id` (`crel_<sha256_24>`) over `(workspace_id, source_canonical_id, target_canonical_id, relationship_type, direction, context_key)`.
- Separate storage of source/target Stage 43 canonical IDs, entity types, display values, rule ID + version, source tools, first/last observation timestamps, assessment timestamp, explainable confidence score + breakdown JSON, contradictions JSON, `ownership_implied` flag, `is_tool_ecosystem` flag, and redacted human-readable explanation.
- Enforced by locked mandatory guard `require_evidence_for_relationship = True` and foreign-key cascades (`PRAGMA foreign_keys=ON`).
- Tested in `test_shared_infrastructure_ownership_guard_and_cdn_origin_block` and live-copy DB verification (`801` evidence-backed relationships created with `0` unattributed edges).
