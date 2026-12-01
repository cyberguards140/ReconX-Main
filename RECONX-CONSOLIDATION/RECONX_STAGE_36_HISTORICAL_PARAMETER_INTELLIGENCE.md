# ReconX Stage 36 — Historical Parameter Intelligence Report

## 1. Snapshots & Historical Sources (`history.py`, `ingestion.py`)

Stage 36 approaches temporal evolution through two complementary mechanisms:

1. **Stage 27 Historical URL Ingestion**: When `enable_historical_ingestion=True`, `StageParameterIngestor` harvests `archive_service` raw records and `HistoricalUrlSummary.query_parameters`, attributing every extracted key cleanly with `ParameterEvidenceType.HISTORICAL_ONLY`, `occurrence_count`, and redacted example values.
2. **Deterministic Parameter Snapshots (`ParameterHistoryTracker`)**:
   - When `enable_snapshot_creation=True`, `create_snapshot` constructs an order-independent normalized digest keyed by `f"{host}::{http_method}::{endpoint_path}::{location}::{structural_path}"`.
   - Computes deterministic SHA-256 `content_sha256` and `canonical_key` digests over redacted, sorted metadata (`original_name`, `normalized_name`, `location`, `structural_type`, `declared_type`, `requiredness`, `sensitivity_label`, `semantic_category`, `constraints`, `enum_values`, `default_value_redacted`, `deprecated`, `application`, `documented`).
   - Persists snapshots in `api_param_snapshots` and temporal delta records in `api_param_changes`.
3. **Retention Control**: Configured via `history_retention_limit` (`50` default, bounds `1..1000`).
