# ReconX Stage 35 — Historical Snapshots & Semantic Schema Diff Report

## 1. Content-Addressed Immutable Snapshots (`SchemaHistoryTracker`)

Whenever `enable_snapshot_history=True`, Stage 35 creates an immutable `SchemaSnapshot` (`src/reconx/core/api_schema/history.py`):
- Keyed by deterministic `canonical_key` (`sha256(target :: canonical_url_or_title)[:24]`).
- Fingerprinted via post-redaction `content_sha256` and `normalized_digest` covering `declared_version`, `api_version`, sorted servers, operations, parameters, request bodies, responses, operation security, components, and security schemes.
- Persisted cleanly into `api_schema_snapshots`.

## 2. Semantic Diffing & Breaking-Change Candidate Classification

`compare_snapshots` and `compare_sessions` compute structured `SchemaChangeRecord` diffs across all categories (`version`, `server`, `security`, `operation`, `parameter`, `request_body`, `response`, `component`) tagging:
- `SchemaChangeType`: `added`, `removed`, `modified`, `deprecated`.
- `SchemaChangeImpact`:
  - `breaking_candidate`: removed server, removed security scheme, removed operation, removed parameter, new required parameter, parameter optional->required promotion, parameter type change, removed request body or added required body field, new authentication on previously unauthenticated operation, removed component or new required component field.
  - `non_breaking_candidate`: added server/scheme/operation, optional parameter/body/response additions, deprecation markers, metadata version updates.
  - `unknown_impact`: nuanced security/auth modifications requiring analyst review.
- Every diff persists into `api_schema_changes` with explicit before/after summaries.
