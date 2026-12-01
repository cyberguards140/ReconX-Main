# STAGE 48 — Post-Certification Remediation & Enhancement Backlog

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

| ID | Priority | Item | Scope | Status |
|---|---|---|---|---|
| S48-R1 | Low | Install `tesseract-ocr` on host to enable native `source_mode='ocr'` alongside `dom_text_fallback` | Environment | Deferred (`dom_text_fallback` operational) |
| S48-R2 | Low | Optionally configure local Ollama vision model on `127.0.0.1` for operator-reviewed `ai_suggested` enrichments | Environment | Deferred (deterministic rules default) |
| S48-R3 | Low | Execute interactive headless browser UI click regression over `/api/v1/visual-intel` + `#view-visual` | UI E2E | Deferred (`node --check` + pytest parity passed) |
| S48-R4 | Upstream | Resolve 8 pre-existing non-Stage-48 failures (`test_cli_comprehensive`, `test_db_hardening`, `nmap` host install) | Baseline Maintenance | Out of Stage 48 scope |
