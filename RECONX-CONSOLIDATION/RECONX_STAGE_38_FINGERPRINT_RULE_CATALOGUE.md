# ReconX Stage 38 — Fingerprint Rule Catalogue

**Catalogue Version:** `3.8.0` (`TechRuleCatalogue.version`)  
**Total Built-In Rules:** `117` (`RULES_BY_CATEGORY` below)  
**Canonical Catalogue Entries:** `122`  
**Source Module:** `src/reconx/core/tech_intel/rules.py`

---

## 1. Verified Distribution by Category

| Category | Built-In Rules | Catalogue Entries |
|---|---:|---:|
| `frontend_framework` | 17 | 12 |
| `backend_framework` | 16 | 16 |
| `js_library` | 9 | 10 |
| `web_server` | 8 | 6 |
| `cms_platform` | 8 | 8 |
| `auth_identity` | 8 | 8 |
| `css_ui_framework` | 7 | 8 |
| `cdn_hosting_edge` | 7 | 8 |
| `analytics_monitoring` | 7 | 7 |
| `language_runtime` | 7 | 12 |
| `api_technology` | 6 | 6 |
| `build_tool_bundler` | 6 | 8 |
| `database_storage` | 6 | 9 |
| `reverse_proxy` | 5 | 4 |
| **Total** | **117** | **122** |

## 2. Verified Distribution by Matching Method
- `header_regex`: 38 | `html_structural_regex`: 16 | `asset_path_regex`: 13 | `js_library/other`: `js_banner_regex`: 5, `js_global_regex`: 5, `js_module_regex`: 5, `bundle_chunk_regex`: 6, `css_pattern_regex`: 7, `cookie_name`: 6, `html_meta_regex`: 5, `response_metadata_match`: 5, `spec_metadata_match`: 3, `stage_signal_map`: 3.

Every built-in rule is pre-compiled under `strict=True` ReDoS validation (`MAX_REGEX_PATTERN_LEN = 400`).
