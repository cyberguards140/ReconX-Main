# ReconX Stage 39 — Reporting & Export Report

**Source:** [exporter.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/exporter.py), [security.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/security.py)

## 1. Multi-Format Redacted Export Architecture
`InfraExporter` supports 4 deterministic formats (`json`, `markdown`, `html`, `csv`):
- **JSON:** Structured session summary, classifications (`is_redacted=True`), redacted evidence excerpts, DNS chains, ASN/IP records, TLS correlations, conflicts, and graph metrics.
- **Markdown:** Human-readable executive summary table, role/WAF/origin-edge breakdown, and conflict section.
- **HTML:** All cell strings escaped with `html.escape(..., quote=True)` against stored XSS.
- **CSV:** Formula injection (`=`, `+`, `-`, `@`, `\t`, `\r`) neutralized via `sanitize_csv_cell` (`'` prefix).
- **Mandatory Redaction & Path Safety:** Cookie values (`redact_cookie_values`), sensitive headers (`redact_sensitive_headers`), inline tokens/JWTs (`redact_secrets`), query secrets (`sanitize_source_location`), and export paths (`validate_safe_export_path` rejecting `..`, null bytes, and non-report extensions) are unconditionally enforced. API downloads include `X-Content-Type-Options: nosniff`.

## 2. Verification & Limitations
- All 4 export formats verified in `test_stage39_redaction_xss_csv_traversal_and_fk_cascade` and `test_stage39_cli_authenticated_api_and_dashboard_v2` (confirming JWT, Stripe keys, cookies, `<script>`, and `=cmd|...` neutralization).
- Single-quote CSV prefix neutralization follows OWASP CSV guidelines; does not generate binary `.pdf`/`.xlsx` documents.
