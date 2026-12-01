# STAGE 41 — Privacy & External Data Flow

**Audit Date:** 2026-11-29  
**Architecture Principle:** Local-first, personal authorized reconnaissance with strict opt-in external disclosure boundaries.

---

## 1. Offline-First Default Behavior

By default (`profile = "passive_local_only"`):
- `enable_external_lifecycle_lookup = False`
- `confirm_external_tech_disclosure = False`
- All Stage 41 evaluations execute **100% locally** over SQLite (`tl_*` tables + curated `VendorProductCatalogue` + Stages 20/37/38/39 local records), generating **zero outbound network requests**.

## 2. Explicit Opt-In External Data Flow & Minimal Query Footprint

When an operator explicitly enables external enrichment (`enable_external_lifecycle_lookup=True` AND `confirm_external_tech_disclosure=True`):
- **Disclosed externally:** ONLY canonical vendor/product identifiers or package slugs (e.g., `nginx`, `django`, `@angular/core`, `requests`) queried strictly against allowlisted vendor/documentation API endpoints (`endoflife.date`, `api.github.com`, `nodejs.org`, `pypi.org`, `registry.npmjs.org`, `peps.python.org`, `www.php.net`).
- **Never disclosed externally:** Target domain names, internal hostnames, IP addresses, HTTP headers, cookies, HTML/JS excerpts, target endpoint paths, or Stage 40 API credentials (GitHub PAT transmitted only via HTTPS Bearer header to `api.github.com`).
- **Non-Secret Browser Storage:** Dashboard V2 persists non-secret tool configuration to `localStorage` (`reconx_tool_config_v1`) only, never persisting API keys or PATs in browser storage.
