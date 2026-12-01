# ReconX Stage 40 — Reporting & Export Report

**Exporter:** [exporter.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/exporter.py) (`ExternalIntelExporter`)  
**CLI:** `reconx external-intel export <session_id> --fmt {json|markdown|html|csv}`  
**API:** `GET /api/v1/external-intel/sessions/{session_id}/export?fmt=...` (`X-Content-Type-Options: nosniff`)

---

## 1. Secret-Free Multi-Format Export Controls
- **Zero Credential Export:** `to_json` explicitly emits `"credentials_exported": False, "is_redacted": True`; all formats pass full content through `redact_secrets_from_text(..., max_len=None)` stripping runtime secrets, Bearer/Basic headers, and API query params cleanly.
- **Cross-Format Coverage:**
  1. `json`: Structured results, provenance evidence, correlations, conflicts, disclosures, executions, respects `include_*` toggles.
  2. `markdown`: Table summarizing providers, categories, queries, entities, cache state, confidence + conflicts section.
  3. `html`: Escapes all target inputs, attributes, and entity labels via `html.escape(..., quote=True)`.
  4. `csv`: Protects every spreadsheet cell with `sanitize_csv_cell(...)` prefixing leading `=`, `+`, `-`, `@`, `\t`, `\r` with `'`.
- **Safe Path Guard:** CLI `--out` validates targets via `validate_safe_export_path(...)` blocking directory traversal (`../../etc/passwd`).

## 2. Verification Summary
- Passed `test_stage40_secret_redaction_xss_csv_and_traversal` across all 4 formats, XSS `<script>`/`<img onerror>` payloads, CSV formulas, and traversal attempts.
