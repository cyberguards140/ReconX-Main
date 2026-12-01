# ReconX Stage 37 — Export & Reporting Verification Report

**Module:** `src/reconx/core/app_communication/exporter.py` (`CommunicationExporter`)

## 1. Supported Formats (`export(session, fmt)`)
1. `json`: Structured session summary, applications, sanitized pages/assets, redacted clients & call sites, relationships, group associations, parameter flows, unmatched/orphans, optional snapshots & graph metrics.
2. `markdown` / `md`: Tabular matrix covering relationships, API groups, and unmatched/orphan audit items.
3. `html`: Escaped standalone HTML report (`html.escape()` on all interpolated values).
4. `csv`: Spreadsheet-safe CSV (`sanitize_csv_cell()` neutralizing `=`, `+`, `-`, `@`, `\t`, `\r`).

## 2. Config Toggle Compliance & HTTP Hardening
- Honors `include_provenance`, `include_confidence`, `include_source_locations`, `include_historical_changes`, `include_graph_relationships`, and provides `enabled_formats()` reading `output_json`, `output_markdown`, `output_html`, `output_csv`.
- Mandatory redaction holds unconditionally regardless of `redact_exports=False`.
- FastAPI `/sessions/{id}/export` sets `X-Content-Type-Options: nosniff` header across every format.
