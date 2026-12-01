# STAGE 45 — Security & Data Integrity

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## Defense-in-Depth Controls

- Cross-workspace, cross-target, and scope-definition mismatches rejected (`ValueError` / HTTP 400).
- `validate_snapshot_id` regex enforcement prevents path/ID injection.
- Parameterized SQL queries throughout `EvolutionRepository`.
- `redact_secrets_from_text` and `scrub_payload_secrets` scrub tokens/API keys/JWTs before storage & export.
- `EvolutionExporter` escapes HTML `<script>` payloads (`html.escape`) and neutralizes CSV formulas (`csv_safe_cell`).
- `validate_safe_export_path` prevents arbitrary path writes.
