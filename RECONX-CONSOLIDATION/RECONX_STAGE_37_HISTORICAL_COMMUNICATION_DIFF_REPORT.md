# ReconX Stage 37 — Historical Communication Diff Report

## 1. Snapshot Digest & Deterministic Hashing
`CommunicationHistoryTracker` (`src/reconx/core/app_communication/history.py`):
- `build_digest(relationships)` builds a canonically sorted key-value map keyed on `"{app_id}::{endpoint_host}::{http_method}::{endpoint_path}::{asset_id}"`.
- Computes deterministic SHA-256 `content_sha256` and `canonical_key` (`CommunicationSnapshot` saved to `app_comm_snapshots`).

## 2. Non-Presumptuous Diff Taxonomy (`CommunicationChangeType`)
Comparing two snapshots or sessions computes:
- `added`: Communication key present in current snapshot but absent from baseline.
- `no_longer_observed`: Baseline key missing from current snapshot — explicitly avoids claiming server-side deletion (`after_summary="no_longer_observed_in_current_evidence"`).
- `reassociated`: `api_group` changed between baseline and current snapshot.
- `reclassified`: `service_category` changed between snapshots.
- `modified`: `classification`, `evidence_state`, `spec_operation_id`, or `endpoint_url` changed.

Persisted to `app_comm_changes` via `AppCommunicationRepository.save_changes()`.
