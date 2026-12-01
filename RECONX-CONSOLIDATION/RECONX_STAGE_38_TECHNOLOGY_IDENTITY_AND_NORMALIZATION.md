# ReconX Stage 38 — Technology Identity & Alias Normalization

## 1. Canonical Identity Resolution (`normalize_tech_identity`)

Implemented in `src/reconx/core/tech_intel/security.py` using `CANONICAL_TECH_ALIASES`:

- Maps heterogeneous signal spellings into deterministic `TechIdentity` objects containing:
  - Stable slug `tech_id` (e.g., `react`, `next_js`, `apache_http_server`)
  - `canonical_name` (e.g., `React`, `Next.js`, `Apache HTTP Server`)
  - Authoritative `vendor` (e.g., `Meta`, `Vercel`, `Apache Software Foundation`)
  - Normalized `TechCategory` and `is_third_party_integration` flag.

### Verified Alias Mappings
| Raw Signal Variants | Normalized Canonical Name | Vendor | Category |
|---|---|---|---|
| `react`, `reactjs`, `react.js` | `React` | `Meta` | `frontend_framework` |
| `next`, `nextjs`, `next.js` | `Next.js` | `Vercel` | `frontend_framework` |
| `vue`, `vuejs`, `vue.js` | `Vue.js` | `Vue.js Core` | `frontend_framework` |
| `apache`, `httpd`, `apache httpd` | `Apache HTTP Server` | `Apache Software Foundation` | `web_server` |
| `nginx`, `nginx web server` | `Nginx` | `F5 / Nginx` | `web_server` |
| `tailwind`, `tailwindcss` | `Tailwind CSS` | `Tailwind Labs` | `css_ui_framework` |
| `postgres`, `postgresql`, `psycopg2` | `PostgreSQL` | `PostgreSQL Global Development Group` | `database_storage` |

## 2. Toggleable Behavior
- Controlled by boolean parameter `tech_intel.enable_alias_normalization` (`--normalize-aliases / --no-normalize-aliases`, default `True`).
- Verified in `test_stage38_master_disable_switch_and_taxonomy_coverage` and `test_stage38_multistage_integration_stages_17_to_37`.
