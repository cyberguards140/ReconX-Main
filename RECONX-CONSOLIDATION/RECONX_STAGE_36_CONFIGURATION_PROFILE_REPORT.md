# ReconX Stage 36 — Configuration Profile Report

## 1. Operating Profiles (`STAGE36_PROFILES` in `catalogue.py`)

| Profile Name | Behavioral Emphasis | Key Defaults | Mandatory Redaction |
|---|---|---|---|
| `passive_standard` | Default local-first ingestion across Stages 24–35 | All 8 discovery booleans `True`; `case_insensitive_key`; all correlation & snapshot flags `True` | Always ON |
| `deep_cross_stage` | Exhaustive multi-stage correlation across specs, deep nested bodies, JS AST/GraphQL, forms & history | Full extraction, conflict detection, ambiguity preservation & rename detection `True` | Always ON |
| `strict_case_sensitive` | Preserves exact character case on parameter keys across extraction & correlation | `case_comparison_policy="case_sensitive"`, `enable_renamed_candidate_detection=False` | Always ON |
| `spec_and_js_audit` | Compares OpenAPI/Swagger documented contracts against JS client references | `enable_html_form_extraction=False`, `enable_http_metadata_correlation=False`, `enable_historical_ingestion=False`, `enable_requiredness_inference=False` | Always ON |
| `historical_drift_audit` | Temporal evolution focus on archive URLs, snapshot diffs & rename candidates | All historical, snapshot, rename, provenance & history output flags `True` | Always ON |

Unknown profile names fail closed with HTTP `400` in API and exit code `1` in CLI.
