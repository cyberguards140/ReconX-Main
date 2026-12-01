# STAGE 48 — GUI Boolean Toggle & Mandatory Guard Audit (`40` Booleans)

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Complete Boolean Control & Guard Table (40 / 40)

Every boolean option in `visual_intel` maps 1:1 between Python `ParameterDefinition`, CLI `--set KEY=true|false`, REST API `explicit_options`, and Dashboard V2 `TOOL_PARAMETER_CATALOG['visual_intel']` controls:

| Parameter ID | Label | Default | CLI Flag | Control / Lock Policy | Parity Status |
|---|---|---|---|---|---|
| `visual_intel.enable_chromium_capture` | Enable Headless Chromium Capture | `True` | `--chromium` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.full_page` | Full-Page Height Capture | `False` | `--full-page` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.hide_scrollbars` | Hide Browser Scrollbars | `True` | `--hide-scrollbars` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_fingerprint_phash` | Compute Perceptual pHash | `True` | `--phash` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_fingerprint_dhash` | Compute Difference dHash | `True` | `--dhash` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_fingerprint_ahash` | Compute Average aHash | `True` | `--ahash` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_histogram_analysis` | Compute RGB Histogram & Palette | `True` | `--histogram` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_layout_features` | Extract 4x4 Layout Signature | `True` | `--layout-features` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_thumbnail_generation` | Generate 360x240 Thumbnails | `True` | `--thumbnails` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.deduplicate_artifact_blobs` | Deduplicate Identical Binary Blobs | `True` | `--dedup-blobs` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_content_classification` | Classify Page Content Categories | `True` | `--classify` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_login_portal_classifier` | Classify Login, MFA & Remote Portals | `True` | `--login-classifier` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_dashboard_classifier` | Classify Dashboards & Admin Consoles | `True` | `--dashboard-classifier` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_brand_indicators` | Detect Brand & Product Indicators | `True` | `--brands` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_false_positive_filter` | Suppress Weak Brand False Positives | `True` | `--fp-filter` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_ocr` | Enable Optional Local OCR | `False` | `--ocr` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_dom_text_fallback` | Enable Redacted DOM Text Fallback | `True` | `--dom-fallback` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_ocr_redaction` | Redact Credentials/PII in OCR Text | `True` | `--ocr-redact` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_similarity_clustering` | Build Visual Similarity Clusters | `True` | `--cluster` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_historical_comparison` | Compare Against Prior Captures | `True` | `--history-compare` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.generate_diff_overlay` | Generate PNG Diff Overlay Images | `True` | `--diff-overlay` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_technical_correlation` | Correlate With Domains/Apps/Repos | `True` | `--correlate` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_graph_projection` | Expose Stage 46 Graph Projection | `True` | `--graph` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.enable_local_ai` | Enable Optional Local AI Assistant | `False` | `--local-ai` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.ai_deterministic_fallback` | Always Fall Back to Rules on AI Failure | `True` | `--ai-fallback` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.allow_authenticated_capture` | Allow Authorized Authenticated Capture | `False` | `--allow-auth` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.allow_local_harness` | Allow Local Test Harness Captures | `False` | `--allow-local-harness` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.strict_scope_isolation` | Strict Target Scope Enforcement | `True` | `--strict-scope` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.validate_redirects` | Validate Multi-Hop Redirect Destinations | `True` | `--validate-redirects` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.dry_run` | Dry-Run Without Persistence | `False` | `--dry-run` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.output_json` | JSON Report Export | `True` | `--out-json` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.output_markdown` | Markdown Report Export | `True` | `--out-md` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.output_csv` | CSV Formula-Safe Export | `True` | `--out-csv` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.output_html` | Escaped HTML Export | `True` | `--out-html` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.audit_operations` | Record Operations Audit Log | `True` | `--audit` | Interactive Dashboard Toggle + `--set` | `PASS` |
| `visual_intel.forbid_form_submission_or_login` | Guard: Forbid Form Submit & Auth Brute | `True` | `--guard-no-form-submit` | LOCKED ON (`mandatory_guard`) | `PASS` |
| `visual_intel.enforce_ssrf_and_scope_guard` | Guard: Mandatory SSRF & Scope Filter | `True` | `--guard-ssrf` | LOCKED ON (`mandatory_guard`) | `PASS` |
| `visual_intel.forbid_cloud_ai_upload` | Guard: Forbid External Cloud AI Uploads | `True` | `--guard-local-ai-only` | LOCKED ON (`mandatory_guard`) | `PASS` |
| `visual_intel.forbid_ownership_claim_from_visual` | Guard: Forbid Ownership Claims from Logos | `True` | `--guard-no-ownership-claim` | LOCKED ON (`mandatory_guard`) | `PASS` |
| `visual_intel.redact_secrets_and_pii_in_visual_text` | Guard: Mandatory Text Secret & PII Redaction | `True` | `--guard-redact` | LOCKED ON (`mandatory_guard`) | `PASS` |
