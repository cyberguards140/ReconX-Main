# STAGE 48 — Complete 66-Parameter & Chromium Flag Inventory

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Verified Chromium CLI Flags (`SUPPORTED_CHROMIUM_FLAGS`)

`--headless=new, --disable-gpu, --no-sandbox, --disable-dev-shm-usage, --hide-scrollbars, --no-first-run, --disable-background-networking, --disable-extensions, --disable-default-apps, --window-size, --force-device-scale-factor, --virtual-time-budget, --user-agent, --proxy-server, --user-data-dir, --screenshot, --dump-dom`

## 2. Execution Profiles (`VISUAL_INTEL_PROFILES`)

- **`safe_headless_baseline`**: Balanced bounded Chromium screenshot capture + perceptual hashing + deterministic content/login/brand classification.
- **`high_res_fullpage_audit`**: Higher DPR full-page bounded captures with diff overlay generation and cross-page similarity clustering.
- **`login_portal_discovery`**: Focused identification of authentication, MFA, VPN, webmail & admin interfaces with strict non-interaction.
- **`historical_visual_diff`**: Compares captures against Stage 45 baselines detecting pixel, layout & visible text changes cleanly.
- **`offline_fixture_dry_run`**: Zero-persistence dry-run analysis over offline images or local HTML fixtures.

## 3. Complete `66`-Parameter Inventory

| Parameter ID | Type | Control | Group | CLI Flag | Default | Locked Guard |
|---|---|---|---|---|---|---|
| `visual_intel.profile` | enum | dropdown | general | `--profile` | `safe_headless_baseline` | No |
| `visual_intel.target_scope` | string | text | target | `--target` | `default` | No |
| `visual_intel.workspace_id` | string | text | target | `--workspace` | `default` | No |
| `visual_intel.enable_chromium_capture` | boolean | toggle | discovery | `--chromium` | `True` | No |
| `visual_intel.full_page` | boolean | toggle | discovery | `--full-page` | `False` | No |
| `visual_intel.hide_scrollbars` | boolean | toggle | general | `--hide-scrollbars` | `True` | No |
| `visual_intel.enable_fingerprint_phash` | boolean | toggle | discovery | `--phash` | `True` | No |
| `visual_intel.enable_fingerprint_dhash` | boolean | toggle | discovery | `--dhash` | `True` | No |
| `visual_intel.enable_fingerprint_ahash` | boolean | toggle | discovery | `--ahash` | `True` | No |
| `visual_intel.enable_histogram_analysis` | boolean | toggle | discovery | `--histogram` | `True` | No |
| `visual_intel.enable_layout_features` | boolean | toggle | discovery | `--layout-features` | `True` | No |
| `visual_intel.enable_thumbnail_generation` | boolean | toggle | output | `--thumbnails` | `True` | No |
| `visual_intel.deduplicate_artifact_blobs` | boolean | toggle | timing | `--dedup-blobs` | `True` | No |
| `visual_intel.enable_content_classification` | boolean | toggle | discovery | `--classify` | `True` | No |
| `visual_intel.enable_login_portal_classifier` | boolean | toggle | discovery | `--login-classifier` | `True` | No |
| `visual_intel.enable_dashboard_classifier` | boolean | toggle | discovery | `--dashboard-classifier` | `True` | No |
| `visual_intel.enable_brand_indicators` | boolean | toggle | discovery | `--brands` | `True` | No |
| `visual_intel.enable_false_positive_filter` | boolean | toggle | filter | `--fp-filter` | `True` | No |
| `visual_intel.enable_ocr` | boolean | toggle | discovery | `--ocr` | `False` | No |
| `visual_intel.enable_dom_text_fallback` | boolean | toggle | discovery | `--dom-fallback` | `True` | No |
| `visual_intel.enable_ocr_redaction` | boolean | toggle | general | `--ocr-redact` | `True` | No |
| `visual_intel.enable_similarity_clustering` | boolean | toggle | discovery | `--cluster` | `True` | No |
| `visual_intel.enable_historical_comparison` | boolean | toggle | output | `--history-compare` | `True` | No |
| `visual_intel.generate_diff_overlay` | boolean | toggle | output | `--diff-overlay` | `True` | No |
| `visual_intel.enable_technical_correlation` | boolean | toggle | output | `--correlate` | `True` | No |
| `visual_intel.enable_graph_projection` | boolean | toggle | output | `--graph` | `True` | No |
| `visual_intel.enable_local_ai` | boolean | toggle | advanced | `--local-ai` | `False` | No |
| `visual_intel.ai_deterministic_fallback` | boolean | toggle | advanced | `--ai-fallback` | `True` | No |
| `visual_intel.allow_authenticated_capture` | boolean | toggle | authentication | `--allow-auth` | `False` | No |
| `visual_intel.allow_local_harness` | boolean | toggle | advanced | `--allow-local-harness` | `False` | No |
| `visual_intel.strict_scope_isolation` | boolean | toggle | target | `--strict-scope` | `True` | No |
| `visual_intel.validate_redirects` | boolean | toggle | target | `--validate-redirects` | `True` | No |
| `visual_intel.dry_run` | boolean | toggle | general | `--dry-run` | `False` | No |
| `visual_intel.output_json` | boolean | toggle | output | `--out-json` | `True` | No |
| `visual_intel.output_markdown` | boolean | toggle | output | `--out-md` | `True` | No |
| `visual_intel.output_csv` | boolean | toggle | output | `--out-csv` | `True` | No |
| `visual_intel.output_html` | boolean | toggle | output | `--out-html` | `True` | No |
| `visual_intel.audit_operations` | boolean | toggle | advanced | `--audit` | `True` | No |
| `visual_intel.forbid_form_submission_or_login` | boolean | toggle | advanced | `--guard-no-form-submit` | `True` | Yes (Locked ON) |
| `visual_intel.enforce_ssrf_and_scope_guard` | boolean | toggle | advanced | `--guard-ssrf` | `True` | Yes (Locked ON) |
| `visual_intel.forbid_cloud_ai_upload` | boolean | toggle | advanced | `--guard-local-ai-only` | `True` | Yes (Locked ON) |
| `visual_intel.forbid_ownership_claim_from_visual` | boolean | toggle | advanced | `--guard-no-ownership-claim` | `True` | Yes (Locked ON) |
| `visual_intel.redact_secrets_and_pii_in_visual_text` | boolean | toggle | advanced | `--guard-redact` | `True` | Yes (Locked ON) |
| `visual_intel.viewport_width` | integer | number | probe | `--width` | `1280` | No |
| `visual_intel.viewport_height` | integer | number | probe | `--height` | `720` | No |
| `visual_intel.device_scale_factor` | decimal | number | probe | `--dpr` | `1.0` | No |
| `visual_intel.wait_strategy` | enum | dropdown | timing | `--wait-strategy` | `networkidle` | No |
| `visual_intel.screenshot_format` | enum | dropdown | output | `--format` | `png` | No |
| `visual_intel.image_quality` | integer | number | output | `--quality` | `85` | No |
| `visual_intel.page_load_timeout_seconds` | integer | number | timing | `--timeout` | `15` | No |
| `visual_intel.navigation_timeout_seconds` | integer | number | timing | `--nav-timeout` | `10` | No |
| `visual_intel.virtual_time_budget_ms` | integer | number | timing | `--virtual-time` | `2500` | No |
| `visual_intel.max_redirects` | integer | number | network | `--max-redirects` | `3` | No |
| `visual_intel.max_screenshot_bytes` | integer | number | timing | `--max-bytes` | `5242880` | No |
| `visual_intel.max_full_page_height` | integer | number | probe | `--max-height` | `4096` | No |
| `visual_intel.per_target_budget` | integer | number | timing | `--target-budget` | `20` | No |
| `visual_intel.per_execution_budget` | integer | number | timing | `--exec-budget` | `50` | No |
| `visual_intel.storage_quota_mb` | integer | number | timing | `--quota-mb` | `250` | No |
| `visual_intel.retention_days` | integer | number | general | `--retention-days` | `90` | No |
| `visual_intel.similarity_threshold` | decimal | number | filter | `--sim-threshold` | `0.8` | No |
| `visual_intel.ocr_language` | string | text | discovery | `--ocr-lang` | `eng` | No |
| `visual_intel.ocr_max_chars` | integer | number | timing | `--ocr-max-chars` | `20000` | No |
| `visual_intel.ai_max_tokens` | integer | number | advanced | `--ai-max-tokens` | `512` | No |
| `visual_intel.local_ai_model` | string | text | advanced | `--ai-model` | `none` | No |
| `visual_intel.user_agent` | string | text | network | `--user-agent` | `ReconX-VisualIntel/48.1` | No |
| `visual_intel.proxy_url` | string | text | network | `--proxy` | `` | No |
