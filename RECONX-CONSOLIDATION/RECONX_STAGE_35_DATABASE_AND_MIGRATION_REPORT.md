# ReconX Stage 35 — Database & Migration Report

## 1. Pre-Existing Broken Alembic Chain Remediation

During pre-implementation inspection (`RECONX_STAGE_35_TAKEOVER_AND_DEPENDENCY_VERIFICATION.md`), `alembic current` failed with `KeyError: '98af5f1e3d81'` because commit `55ef7dc` overwrote `98af5f1e3d81_add_intelligence_models.py` (`p400_18`) and `p400_07_provenance_audit_tables.py` (`p400_08`) while leaving `p400_07`..`p400_25` missing from `migrations/versions/`. Meanwhile, `/data/home/Downloads/ReconX/reconx.db` sat at `alembic_version = p400_25` with all 872 tables already created.

**Non-Destructive Resolution Applied:**
1. Preserved `p400_08` (`p400_08_stage7_unified_intelligence.py`) and `p400_18` (`p400_18_stage27_historical_url_intelligence.py`) under their proper revision filenames.
2. Restored original `98af5f1e3d81_add_intelligence_models.py` and `p400_07_provenance_audit_tables.py` from `git show a12883e:...`.
3. Restored exact `p400_25_stage34_api_endpoint_intelligence.py` (`Stage 34`) and regenerated idempotent schema-matched revisions `p400_09`..`p400_17` and `p400_19`..`p400_24` matching the existing columns/indexes of `reconx.db`.

## 2. Stage 35 Migration (`p400_26`)

- **File**: `migrations/versions/p400_26_stage35_api_schema_intelligence.py`
- **Revision**: `p400_26` (`down_revision = "p400_25"`)
- **Verified**:
  - `tests/database/test_migrations.py` (`base -> p400_26 -> base -> p400_26`): **PASSED**.
  - Verified on isolated copy of `reconx.db` (`p400_25 -> p400_26 -> p400_25 -> p400_26`).
  - Upgraded `/data/home/Downloads/ReconX/reconx.db` to `p400_26 (head)`: **886 total tables** (872 preserved + 14 Stage 35 tables).

## 3. Normalized Stage 35 Tables (`14` Tables)

| Table Name | Primary Key | Key Foreign Keys / Indexes | Purpose |
|---|---|---|---|
| `api_schema_sessions` | `session_id` | `target`, `created_at`, `status` | Execution sessions & metrics |
| `api_schema_documents` | `spec_id` | `session_id` (FK CASCADE), `detected_format`, `content_sha256`, `validation_status` | Normalized specs & redacted source |
| `api_schema_snapshots` | `snapshot_id` | `spec_id` (FK CASCADE), `content_sha256`, `canonical_key` | Content-addressed immutable digests |
| `api_schema_servers` | `server_id` | `spec_id` (FK CASCADE) | Server & variable URLs |
| `api_schema_operations` | `op_id` | `spec_id` (FK CASCADE), `session_id`, `normalized_path`, `http_method` | Documented HTTP operations |
| `api_schema_parameters` | `param_id` | `op_id` (FK CASCADE), `spec_id`, `name` | Path/query/header/cookie params |
| `api_schema_request_bodies` | `body_id` | `op_id` (FK CASCADE), `content_type` | Request content types & summaries |
| `api_schema_responses` | `resp_id` | `op_id` (FK CASCADE), `status_code` | Documented status codes & schemas |
| `api_schema_components` | `component_id` | `spec_id` (FK CASCADE), `name` | Reusable schemas & definitions |
| `api_schema_security_schemes` | `scheme_id` | `spec_id` (FK CASCADE), `scheme_name` | Declared auth schemes & flows |
| `api_schema_references` | `ref_id` | `spec_id` (FK CASCADE), `resolution_status` | Internal/external `$ref` audit records |
| `api_schema_correlations` | `correlation_id` | `session_id`, `spec_id`, `classification` | Operation-to-Stage-34 match results |
| `api_schema_changes` | `change_id` | `baseline_snapshot_id`, `current_snapshot_id` | Historical schema diff records |
| `api_schema_sources` | `source_id` | `session_id`, `status` | Provenance & retrieval outcomes |
