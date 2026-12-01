# ReconX Stage 35 — Export & Reporting Formats Report

Implemented in `SchemaExporter` (`src/reconx/core/api_schema/exporter.py`), exposed identically via CLI (`reconx api-schema export --format ...`) and API (`GET /api/v1/api-schema/sessions/{id}/export?fmt=...`):

| Format | MIME Type | Safety & Structure Guarantees |
|---|---|---|
| `json` | `application/json` | Excludes unparsed raw text secrets; outputs session summary, coverage, normalized specs, correlations, sources, warnings. |
| `markdown` | `text/markdown; charset=utf-8` | Executive metrics, specification inventory table, documented operations & auth table, undocumented & discrepancy highlights. |
| `html` | `text/html; charset=utf-8` | Every specification title, operation ID, path, auth scheme, and correlation field escaped via `html.escape` (neutralizing `<script>`/`onerror` injection) plus HTTP header `X-Content-Type-Options: nosniff`. |
| `csv` | `text/csv; charset=utf-8` | Flat tabular export per operation (method, path, format, declared version, validation status, param count, auth schemes, correlation status) cleanly using Python `csv.writer`. |
