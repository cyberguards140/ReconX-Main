# STAGE 48 — Known Limitations & Environmental Constraints

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

1. **Tesseract OCR Binary Absent on Host:** `tesseract` / `pytesseract` / `easyocr` are not installed (`which tesseract` failed); Stage 48 executes clean `dom_text_fallback` and marks `source_mode='dom_text_fallback'` or `unavailable` without fabricating OCR results.
2. **Local Ollama / VLM Runtime Absent on Host:** `ollama` and GPU ML weights are absent; Stage 48 runs 100% deterministically and enforces `forbid_cloud_ai_upload=True`, leaving live local VLM model execution `PARTIAL`.
3. **Dashboard V2 Live Browser Interaction:** JS syntax (`node --check` exit `0`) and exact `66`-parameter catalog parity are verified via pytest, whereas interactive click tests inside a rendered Chromium session against a live FastAPI server were not run (`PARTIAL`).
4. **JavaScript Heavy SPAs:** Headless Chromium uses bounded `--virtual-time-budget` without credentialed login or form clicks; SPAs gated behind login flows or heavy delayed XHR settle only up to `virtual_time_budget_ms` and remain safely passive.
5. **Pre-Existing Baseline Suite Failures:** 8 pre-existing unrelated tests remain failing across CLI crawl/JS legacy commands, missing host `nmap`, and legacy migration downgrade assertions (`test_stage48` introduces `0` failures).
