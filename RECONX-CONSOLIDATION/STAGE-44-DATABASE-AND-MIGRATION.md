# STAGE 44 — Database Architecture & Alembic Migration (`p400_35`)

Implemented in [p400_35_stage44_cross_source_correlation.py](file:///data/home/Downloads/ReconX/migrations/versions/p400_35_stage44_cross_source_correlation.py) (`revision = "p400_35"`, `down_revision = "p400_34"`).

## Schema & Tables Created (`14` Normalized `corr_*` Tables)
1. `corr_rules` & `corr_rule_versions` — Versioned correlation rule catalogue and immutable definition snapshots.
2. `corr_source_independence` — Canonical upstream lineage registry preventing replicated dataset inflation.
3. `corr_relationships` — Unique typed relationship edges (`uq_corr_relationship_identity` over `(workspace_id, source_canonical_id, target_canonical_id, relationship_type, direction, context_key)`) preserving Stage 43 canonical entity IDs and epistemic classes.
4. `corr_relationship_evidence` — FK-cascaded (`ON DELETE CASCADE`) source observation links, directness, upstream origin, and redacted payloads.
5. `corr_relationship_assessments` — Confidence math breakdown audit snapshots.
6. `corr_conflicts`, `corr_conflict_evidence`, `corr_conflict_resolutions` — Non-destructive conflict storage and reversible operator resolution records.
7. `corr_historical_states`, `corr_graph_snapshots` — Full timeline events (`newly_discovered`, `restored`, `no_longer_observed`, etc.) and snapshot digests.
8. `corr_jobs`, `corr_checkpoints`, `corr_errors` — Execution audit logs, rule checkpoints, and isolated per-rule errors.

## Verified Migration & FK Integrity
- Isolated copy DB verified clean `upgrade p400_34 -> p400_35 -> downgrade p400_34 -> upgrade p400_35`.
- Live `reconx.db` migrated cleanly (`alembic current` -> `p400_35 (head)`).
- `tests/database/test_migrations.py` passed cleanly inside cross-stage run (`129 passed` total).
- `PRAGMA foreign_keys=ON` verified via `DELETE FROM corr_relationships` cascading cleanly across `corr_relationship_evidence` (`0` orphan rows).
