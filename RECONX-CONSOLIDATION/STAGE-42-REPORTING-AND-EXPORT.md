# STAGE 42 — Reporting & Multi-Format Export Architecture

**Implementation:** [exporter.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/exporter.py)

---

## 1. Supported Formats & Report Views

`ToolHealthExporter.export(session, fmt, report_kind=...)` supports 4 formats across 8 filtered views (`inventory`, `installed`, `missing`, `versions`, `tool_compatibility`, `updates`, `unsupported`, `providers`, `dependencies`, `history`, `evidence`):

| Format | Security Controls Enforced | Verified Output Properties |
|---|---|---|
| **JSON** (`json`) | Secret & env variable redaction (`[REDACTED]`), bounded payloads | Includes `policy_notice`, `metrics`, tools, deps, providers, updates, changes, evidence, warnings |
| **Markdown** (`markdown`) | Secret redaction across explanations & remediation guidance | Pipe-delimited inventory table with explicit health/compatibility/version/remediation columns |
| **HTML** (`html`) | Strict `html.escape(...)` across tool name, vendor, category, health, version, path & explanation + secret redaction + `X-Content-Type-Options: nosniff` in API download | `<script>alert(1)</script>` escaped safely as `&lt;script&gt;alert(1)&lt;/script&gt;`; tested directly in security suite |
| **CSV** (`csv`) | Formula injection neutralization (`sanitize_csv_cell`: prefixes `'`, `=`, `+`, `-`, `@`, tab, CR with leading `'`) + secret redaction | `=CMD|'/C calc'!A0` exported safely as `'=CMD|'/C calc'!A0` |
