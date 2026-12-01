# STAGE 48 — Phased Implementation Plan & MVCC Matrix

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Stage 48 Substage Breakdown (`48.A`–`48.F`)

1. **Substage 48.A — Schema, Security & Artifact Repository (`PASS`):** Alembic migration `p400_39` (`10` `vis_*` tables), SSRF/scope guard (`VisualScopeAndSsrfGuard`), path safety (`resolve_safe_artifact_file`), secret/PII redactor (`redact_visual_text`), and content-addressed `VisualArtifactStore`.
2. **Substage 48.B — Headless Browser Screenshot Capture & DOM Extraction (`PASS`):** `ScreenshotCaptureEngine` using real Chromium (`--headless=new`), isolated ephemeral `--user-data-dir`, manual hop-by-hop redirect validation, isolated `--dump-dom`, per-target/per-execution budgets, cancellation, and offline fixture ingestion.
3. **Substage 48.C — Visual Fingerprinting, OCR Fallback, Classification & Brand Indicators (`PASS`):** `fingerprints.py` (64-bit pHash/dHash/aHash, 48-bin RGB histogram, top-5 dominant palette, 4x4 luminance layout), `OptionalOcrEngine`, `PageContentAndInterfaceClassifier` (25 categories, multi-signal anti-FP), and conservative `BrandAndProductIndicatorEngine` (`ownership_claimed=False`).
4. **Substage 48.D — Cross-Page Similarity Clustering & Stage 45 Historical Visual Diff (`PASS`):** `VisualSimilarityAndHistoryEngine` connected-component clustering preserving distinct canonical IDs, pixel + hash comparison, environment-change classification, and highlighted PNG diff overlays.
5. **Substage 48.E — Technical Correlation, Optional Local AI & Multi-Format Export (`PASS`):** `VisualCorrelationEngine` (Stage 43/44/47 linkage), `LocalVisionAiAssistant` (loopback-only local endpoint rule, deterministic fallback, unreviewed AI separation), and `VisualIntelExporter` (JSON, formula-safe CSV, Markdown, XSS-escaped HTML).
6. **Substage 48.F — Parameter Registry, Stage 46 Graph, CLI, API & Dashboard V2 (`PASS` / `PARTIAL` UI Click Session):** `66`-parameter schema registered (`23` Python registry schemas, `37` Dashboard V2 cataloged tools), `GraphProjectionType.VISUAL_INTELLIGENCE`, `reconx visual`, `/api/v1/visual-intel` with RBAC, and Dashboard V2 `#tab-visual` / `#view-visual`.

## 2. Minimum Viable Core Capabilities (MVCC) vs Optional Capabilities

| Tier | Capability | Verification Status |
|---|---|---|
| **MVCC Core (Mandatory)** | Safe headless Chromium screenshot capture + redirect SSRF/scope guards | `PASS` (`Chromium 154.0.8037.57`) |
| **MVCC Core (Mandatory)** | Content-addressed artifact storage, SHA-256 verification & quotas | `PASS` |
| **MVCC Core (Mandatory)** | Deterministic pHash/dHash/aHash, histogram, layout grid & thumbnails | `PASS` |
| **MVCC Core (Mandatory)** | Multi-signal page & login/dashboard/error classification without `/admin` FP | `PASS` |
| **MVCC Core (Mandatory)** | Similarity clustering (without collapsing canonical IDs) & Stage 45 diff | `PASS` |
| **MVCC Core (Mandatory)** | Conservative brand indicators (`ownership_claimed=False`) & secret/PII redaction | `PASS` |
| **MVCC Core (Mandatory)** | `p400_39` DB persistence, Stage 46 Graph overlay, `66`-param CLI/API/Dashboard parity | `PASS` (`PARTIAL` on live browser UI click replay) |
| **Optional Host Add-On** | Native Tesseract OCR extraction | `PARTIAL` (binary absent on host -> verified via `dom_text_fallback` & `ocr_runner`) |
| **Optional Host Add-On** | Local Ollama / VLM visual reasoning | `PARTIAL` (binary absent on host -> verified deterministic fallback & `ai_runner`) |
