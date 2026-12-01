# ReconX Stage 38 — Configuration Profile Report

## 1. Preset Profiles (`STAGE38_PROFILES` in `catalogue.py`)

| Profile | Description & Behavioral Delta |
|---|---|
| `passive_standard` | Default balanced profile (`min_confidence_threshold=0.25`, `conservative_exact_first`, all 14 categories & Stage 22 graph enabled) |
| `strict_explicit_only` | High-precision profile (`min_confidence_threshold=0.70`, `version_matching_policy="strict_disclosed_only"`, `enable_database_signal_detection=False`, `enable_unknown_retention=False`) |
| `frontend_and_js_stack` | Focuses on frontend frameworks, JS libraries, CSS frameworks, bundlers & third-party tags (`enable_backend_framework_detection=False`, `enable_database_signal_detection=False`, `enable_language_runtime_detection=False`) |
| `infrastructure_and_api_stack` | Focuses on web servers, proxies, API gateways/protocols, auth systems & conservative CDN evidence (`enable_css_framework_detection=False`, `enable_analytics_integration_detection=False`) |
| `historical_version_audit` | Enables historical snapshot comparisons & includes asset version hints flagged (`version_matching_policy="include_asset_hints_flagged"`) |

Explicit overrides ALWAYS take precedence over profile defaults while preserving inherited defaults for untouched options (`resolve_stage38_config`).
