# ReconX Stage 38 — Reporting and Export

## 1. Redacted Multi-Format Exporter (`src/reconx/core/tech_intel/exporter.py`)

Supports four formats selectable via config toggles, CLI `-f`, API `?fmt=`, and Dashboard V2 export buttons:
- **JSON (`to_json`)**: Structured session summary, detections, versions, conflicts, FP overrides, snapshot IDs, and `is_redacted: true`.
- **Markdown (`to_markdown`)**: Analyst-readable summary tables with redacted source URLs and pattern excerpts.
- **HTML (`to_html`)**: Strictly escapes every rendered field (`html.escape(...)`) and uses `X-Content-Type-Options: nosniff` on API delivery to neutralize reflected/stored XSS vectors.
- **CSV (`to_csv`)**: Passes every string cell through `sanitize_csv_cell(...)` prefixing spreadsheet formula triggers (`=`, `+`, `-`, `@`, `\t`, `\r`) with `'`.

Export paths on CLI (`-o`) enforce `validate_safe_export_path(str(output))` against null bytes and directory traversal.
