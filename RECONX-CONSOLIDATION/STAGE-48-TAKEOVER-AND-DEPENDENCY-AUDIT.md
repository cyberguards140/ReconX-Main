# STAGE 48 — Takeover Baseline, Host Capability & Dependency Audit

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Pre-Implementation Baseline

- **Prerequisite Stage:** Stage 47 (`p400_38`, Repository Intelligence) verified certified and intact before Stage 48 work began.
- **Database State:** Verified zero `vis_*` namespace collisions prior to Stage 48; migration `p400_39` cleanly extends `p400_38`.
- **Order-Dependent Test Root-Cause Fix:** Full regression bisect identified that `tests/unit/test_dns_pin_concurrency.py::test_50_concurrent_requests_dns_pin_isolation` ran `with patch("socket.getaddrinfo", ...)` across `await asyncio.sleep(...)` in 50 concurrent coroutines, leaving a stale mock (`93.184.216.48`) permanently installed on stdlib `socket.getaddrinfo`. Scoping the synchronous patch outside `await` and hardening the Stage 48 test harness (`ThreadingHTTPServer` + explicit `Content-Length`/`Connection: close`) resolved the timeout cleanly (`10 passed` combined, `1,133 passed` full suite).

## 2. Host Runtime & Library Audit

| Capability / Package | Status | Observed Details | Stage 48 Handling |
|---|---|---|---|
| `/usr/bin/chromium` | Installed | `Chromium 154.0.8037.57 built on Debian GNU/Linux 13 (trixie)` | Primary headless capture subprocess |
| `/usr/bin/google-chrome` | Installed | `Google Chrome 158.0.8127.36` | Fallback headless browser candidate |
| `Pillow` | Installed | `13.0.0` (replaced deprecated `getdata()` with `.tobytes()`) | pHash, dHash, aHash, 48-bin histogram, 4x4 grid, PNG diff overlay, thumbnails |
| `beautifulsoup4` / `lxml` | Installed | `4.15.0` / `6.1.3` | Safe passive structural DOM feature extraction |
| `httpx` | Installed | `0.28.1` | Manual pre-flight redirect hop validation (`follow_redirects=False`) |
| `tesseract` / `pytesseract` / `easyocr` | Absent | `which tesseract` returned non-zero | Degrades cleanly to `dom_text_fallback` / `unavailable`; pluggable `ocr_runner` tested |
| `ollama` / local VLM weights | Absent | `which ollama` returned non-zero | Core pipeline 100% deterministic; cloud AI forbidden (`forbid_cloud_ai_upload=True`) |
