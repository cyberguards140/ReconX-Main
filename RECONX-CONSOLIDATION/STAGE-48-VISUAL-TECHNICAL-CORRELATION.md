# STAGE 48 — Cross-Stage Visual-to-Technical Correlation Engine

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Correlated Entities (`src/reconx/core/visual_intel/correlator.py`)

`VisualCorrelationEngine.build_correlations` links visual captures to:
- `host:<hostname>` (`screenshot_captured_host`, `directly_observed`)
- `canonical_page_id` (`screenshot_represents_page`, `directly_observed`)
- `application_id` (`page_belongs_to_application`, `derived`)
- Interface exposure categories (`interface_category_<cat>`, `derived`)
- Conservative brand hints (`visual_brand_indicator:<brand>`, `inferred`, explicitly non-assertive)
- Pre-existing Stage 47 repository metadata records when DB `repo_references` / `web_endpoints` matches exist.

Repeated identical SHA-256 screenshots do not multiply independent evidence weight.
