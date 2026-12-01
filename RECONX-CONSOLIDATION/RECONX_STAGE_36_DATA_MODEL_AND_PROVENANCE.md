# ReconX Stage 36 — Data Model & Provenance Report

## 1. Pydantic V2 Schemas (`src/reconx/core/api_parameters/models.py`)

All Stage 36 domain models enforce `ConfigDict(extra="ignore")`, UUID-prefixed deterministic/unique identifiers, UTC timestamps, and complete provenance traceability:

- **Session Envelope**: `ParameterSession` (`psess-*`) tracks `target`, `profile`, `status` (`running`, `completed`, `disabled`, `cancelled`), resolved `ParameterConfig` (including `resolved_flags` provenance), `warnings`, and child lists (`parameters`, `query_structures`, `body_properties`, `header_cookies`, `graphql_params`, `correlations`, `shared_groups`, `conflicts`, `sources`, `snapshots`), exposing dynamic `summary_counts`.
- **Canonical Parameter & Provenance**:
  - `ParameterRecord` (`prec-*`): Host/application/endpoint/method/name/structural_path/location, `structural_type`, `declared_type`, `declared_format`, `requiredness`, `evidence_types`, `primary_evidence`, `confidence`, `sensitivity_label`, `sensitivity_reasons`, `semantic_category`, `enum_values`, `constraints`, `default_value_redacted`, `occurrence_count`, `is_redacted=True`.
  - `ParameterOccurrence` (`pocc-*`): Per-observation source attribution (`source_stage`, `source_type`, sanitized `source_location`, `source_line`, `expression_context`, `original_encoded_name`, `decoded_name`, `has_empty_value`, `occurrence_index`, `value_redacted_summary`, `confidence`, `observed_at`).
  - `ParameterSourceRecord` (`psrc-*`): Ingestion ledger per upstream stage (`stage24`..`stage35`, `stage36_js`, `manual`).
