# ReconX Stage 36 — Reporting & Export Intelligence Report

## 1. Export Formats (`src/reconx/core/api_parameters/exporter.py`)

`ParameterExporter` supports four privacy-preserving export formats exposed via CLI (`reconx api-parameters export -f ...`), REST API (`GET /api/v1/api-parameters/sessions/{id}/export?fmt=...`), and Dashboard V2:

1. **JSON (`json`)**: Complete structured payload preserving optional toggle fidelity (`include_provenance`, `include_source_locations`, `include_confidence`) alongside query structures, body properties, headers/cookies, GraphQL parameters, correlations, conflicts, shared groups, and warnings.
2. **Markdown (`markdown` / `md`)**: Summary counts plus capped tables for canonical parameter inventory (redacted values only), cross-source conflicts, and shared parameter catalogue.
3. **HTML (`html`)**: Self-contained dark-themed report where every dynamic string (`target`, `endpoint_path`, `original_name`, `structural_path`, conflict details) is sanitized with `html.escape`, blocking stored `<script>` and event-handler XSS injection; API serves responses with `X-Content-Type-Options: nosniff`.
4. **CSV (`csv`)**: Tabular inventory where every text cell passes through `sanitize_csv_cell` prefixing leading `=`, `+`, `-`, `@`, `\t`, or `\r` characters with `'` to neutralize spreadsheet formula injection.
