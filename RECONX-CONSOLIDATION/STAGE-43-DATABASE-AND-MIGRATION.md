# STAGE 43 — Database Architecture & Alembic Migration (`p400_34`)

**Migration:** [p400_34_stage43_universal_dedup_identity.py](file:///data/home/Downloads/ReconX/migrations/versions/p400_34_stage43_universal_dedup_identity.py) (`revision = "p400_34"`, `down_revision = "p400_33"`)

## 15 Persistent Tables & Integrity Constraints Verified

1. `dedup_normalization_rules` (`rule_id` PK)
2. `dedup_canonical_entities` (`canonical_id` PK, `UNIQUE (workspace_id, entity_type, canonical_key)`)
3. `dedup_raw_observations` (`raw_obs_id` PK, `is_immutable=1`)
4. `dedup_normalized_identities` (`norm_id` PK, FK `raw_obs_id` `ON DELETE CASCADE`)
5. `dedup_identity_aliases` (`alias_id` PK, FK `canonical_id` `ON DELETE CASCADE`, `UNIQUE (workspace_id, canonical_id, alias_key)`)
6. `dedup_entity_associations` (`assoc_id` PK, FK `raw_obs_id` & `canonical_id` `ON DELETE CASCADE`)
7. `dedup_association_history` (`hist_id` PK)
8. `dedup_duplicate_candidates` (`cand_id` PK, FK `left_canonical_id` & `right_canonical_id` `ON DELETE CASCADE`)
9. `dedup_match_evaluations` (`eval_id` PK, FK `raw_obs_id` `ON DELETE CASCADE`)
10. `dedup_decisions` (`decision_id` PK)
11. `dedup_identity_conflicts` (`conflict_id` PK)
12. `dedup_reconciliation_jobs` (`job_id` PK)
13. `dedup_reconciliation_checkpoints` (`ckpt_id` PK, FK `job_id` `ON DELETE CASCADE`)
14. `dedup_reconciliation_errors` (`err_id` PK, FK `job_id` `ON DELETE CASCADE`)
15. `dedup_graph_references` (`ref_id` PK, FK `canonical_id` `ON DELETE CASCADE`, `UNIQUE (workspace_id, source_canonical_id, target_canonical_id, relationship_type, direction, context_key)`)

Verified via copy-DB `upgrade p400_34 -> downgrade p400_33 -> upgrade p400_34`, `tests/database/test_migrations.py` (`PASSED`), and `test_stage43_sqlite_fk_cascade_under_pragma_on` (`PASSED` under `PRAGMA foreign_keys=ON`).
