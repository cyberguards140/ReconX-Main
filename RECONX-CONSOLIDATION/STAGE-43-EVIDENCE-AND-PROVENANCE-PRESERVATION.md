# STAGE 43 — Evidence & Provenance Preservation Report

**Invariant Guarded by Locked Security Flags:** `forbid_destructive_obs_deletion=True`, `preserve_source_provenance=True`, `redact_secrets_in_keys=True`.

1. **Immutable Source Record (`dedup_raw_observations`):** Persists `raw_obs_id`, `workspace_id`, `target_scope`, `source_stage`, `source_tool`, `source_provider`, `source_record_id`, `raw_value`, scrubbed `raw_payload_json`, `evidence_ref`, `evidence_sha256`, `original_confidence`, `collected_at`, `observed_at`, `ingested_at`, and `is_immutable=1` using append-only `INSERT OR IGNORE`.
2. **Independent Corroboration vs Repetition (`compute_agreement_state`):**
   - `SINGLE_SOURCE`: `1` tool, `1` observation.
   - `SAME_SOURCE_REPEATED`: same `source_tool`/`source_provider` reporting twice (`distinct_source_count=1`, `observation_count=2`).
   - `MULTI_SOURCE_CORROBORATED`: distinct independent tools/providers (`subfinder` + `amass` -> `distinct_source_count=2`, `observation_count=3`).
   - `SINGLE_SOURCE_CONFLICT` / `MULTI_SOURCE_CONFLICT`: tracks disagreements explicitly without losing either side's evidence!
