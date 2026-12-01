# STAGE 48 — Optional Local OCR & Redacted DOM-Text Intelligence

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PARTIAL`  

---

## 1. Execution Modes (`src/reconx/core/visual_intel/ocr.py`)

`OptionalOcrEngine` explicitly separates three provenance modes in `vis_ocr_results.source_mode`:
1. **`ocr`:** Executes local `tesseract` binary (when installed + `enable_ocr=True`) or pluggable `custom_runner`, bounded by `ocr_language`, `ocr_max_chars`, and `page_load_timeout_seconds`.
2. **`dom_text_fallback`:** Safely extracts visible DOM title/headings/buttons/text when `enable_dom_text_fallback=True` and OCR is disabled or unavailable.
3. **`unavailable`:** Emitted cleanly when neither OCR nor DOM fallback yields text.

## 2. Mandatory Secret & PII Redaction

Before DB persistence or API response emission, `redact_visual_text` applies `SecretSafeRedactor.scan_and_redact` (Stage 47) plus email (`[REDACTED_EMAIL]`) and phone (`[REDACTED_PHONE]`) regex scrubbing and records exact `redactions_applied` counts.

## 3. Host Status (`PARTIAL`)

Native `tesseract` is not installed on the current host environment (`which tesseract` failed); `dom_text_fallback` and pluggable `custom_runner` secret/PII redaction are fully verified (`PASS`), while live Tesseract binary invocation awaits host package availability (`PARTIAL`).
