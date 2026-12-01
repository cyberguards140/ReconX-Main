# STAGE 43 — Universal Deduplication Architecture

**Core Package:** `src/reconx/core/deduplication/` (`5,671` total lines across core, CLI, API, Alembic `p400_34`, and Stage 43 unit/security suites)

---

## 1. Four-Layer Identity Separation Model

Stage 43 strictly separates four abstractions rather than mutating a single row:

| Layer | Purpose & Invariant | SQLite Table |
|---|---|---|
| **1. Raw Observation** | Immutable source payload (`source_stage`, `source_tool`, `source_provider`, `source_record_id`, `raw_value`, evidence ref/hash, timestamps, confidence, `is_immutable=1`). Never overwritten. | `dedup_raw_observations` |
| **2. Normalized Representation** | Versioned (`43.1.0`) deterministic normalization output preserving original string alongside normalized key, comparison key, status (`valid`/`ambiguous`/`failed`/`rejected`), and failure diagnostics. | `dedup_normalized_identities` |
| **3. Canonical Entity** | Workspace-scoped stable entity record tracking `distinct_source_count`, `observation_count`, `evidence_count`, `agreement_state`, and `has_conflicts`. | `dedup_canonical_entities` |
| **4. Entity Association & Audit** | Reversible link from `raw_obs_id` to `canonical_id` backed by immutable decision logs, alias mappings, and rollback payloads. | `dedup_entity_associations`, `dedup_association_history`, `dedup_decisions`, `dedup_identity_aliases` |

---

## 2. Traceable 10-Step Data Flow

`Source` -> `Raw Observation (Immutable)` -> `Validation` -> `Normalization (v43.1.0)` -> `Indexed O(1) Key / Typed Candidate Resolution` -> `Multi-Strategy Match & Conflict Evaluation` -> `Match Decision` -> `Reversible Canonical Entity Association` -> `Evidence & Agreement Preservation` -> `History & Graph Reconciliation`

A failed normalization (`failed`/`rejected`) or ambiguous input (`ambiguous`) retains the raw observation in `dedup_raw_observations` and routes cleanly to `unresolved` / `provisional`.
