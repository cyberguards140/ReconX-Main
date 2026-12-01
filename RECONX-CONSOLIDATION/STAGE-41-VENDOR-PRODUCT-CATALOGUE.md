# STAGE 41 — Vendor & Product Catalogue

**Audit Date:** 2026-11-29  
**Source Module:** [catalogue.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/catalogue.py) (`586` lines)

---

## 1. Curated Local Baseline Inventory

Verified via runtime introspection on `VendorProductCatalogue`:
- **Canonical Products:** **37**
- **Curated Branch Lifecycle Policies:** **31**
- **Curated Reference Release Records:** **31**
- **Registered Product Aliases:** **27** (e.g. `apache` / `httpd` -> `apache-httpd`, `postgres` -> `postgresql`, `cpython` / `python3` -> `python`, `node` / `node.js` -> `nodejs`, `@angular/core` -> `angular`)
- **Provider Cross-Reference IDs (`provider_identifiers`):** Maps canonical products cleanly to `endoflife_date`, `github_releases`, `nodejs_dist`, `pypi_json`, `npm_registry`, `python_devguide`, and `php_releases`.

## 2. Complete Curated Product Roster (37 Products)

| # | `product_id` | Canonical Name | Vendor | Category | External Provider Bindings |
|---|---|---|---|---|---|
| 1 | `angular` | Angular | Google | `frontend_framework` | `endoflife_date`, `npm_registry` |
| 2 | `apache-httpd` | Apache HTTP Server | Apache Software Foundation | `web_server` | `endoflife_date` |
| 3 | `aws-cloudfront` | AWS CloudFront | Amazon Web Services | `hosting_cloud` | `—` |
| 4 | `bootstrap` | Bootstrap | Bootstrap Team | `css_ui_framework` | `endoflife_date`, `npm_registry` |
| 5 | `caddy` | Caddy | ZeroSSL / Caddy | `web_server` | `github_releases` |
| 6 | `cloudflare` | Cloudflare Edge | Cloudflare, Inc. | `cdn_edge` | `—` |
| 7 | `django` | Django | Django Software Foundation | `backend_framework` | `endoflife_date`, `pypi_json` |
| 8 | `dotnet` | .NET | Microsoft | `programming_language_runtime` | `endoflife_date` |
| 9 | `envoy` | Envoy Proxy | CNCF / Envoy | `reverse_proxy` | `github_releases` |
| 10 | `express` | Express.js | OpenJS Foundation | `backend_framework` | `npm_registry` |
| 11 | `fastapi` | FastAPI | Sebastián Ramírez | `api_framework_gateway` | `pypi_json` |
| 12 | `grafana` | Grafana | Grafana Labs | `monitoring_analytics` | `endoflife_date` |
| 13 | `haproxy` | HAProxy | HAProxy Technologies | `reverse_proxy` | `—` |
| 14 | `java` | Java (OpenJDK) | Oracle / OpenJDK Community | `programming_language_runtime` | `endoflife_date` |
| 15 | `jquery` | jQuery | OpenJS Foundation | `js_library` | `endoflife_date`, `npm_registry` |
| 16 | `keycloak` | Keycloak | CNCF / Red Hat | `auth_identity` | `endoflife_date` |
| 17 | `laravel` | Laravel | Taylor Otwell / Laravel | `backend_framework` | `endoflife_date` |
| 18 | `mariadb` | MariaDB | MariaDB Foundation | `database_storage` | `endoflife_date` |
| 19 | `microsoft-iis` | Microsoft IIS | Microsoft | `web_server` | `—` |
| 20 | `mysql` | MySQL | Oracle Corporation | `database_storage` | `endoflife_date` |
| 21 | `nextjs` | Next.js | Vercel | `frontend_framework` | `endoflife_date`, `npm_registry` |
| 22 | `nginx` | Nginx | F5 / Nginx | `web_server` | `endoflife_date`, `github_releases` |
| 23 | `nodejs` | Node.js | OpenJS Foundation | `programming_language_runtime` | `endoflife_date`, `nodejs_dist` |
| 24 | `npm` | npm CLI | npm / GitHub | `package_manager` | `npm_registry` |
| 25 | `openresty` | OpenResty | OpenResty Inc. | `web_server` | `github_releases` |
| 26 | `openssh` | OpenSSH | OpenBSD Project | `server_side_platform` | `—` |
| 27 | `php` | PHP | The PHP Group | `programming_language_runtime` | `endoflife_date`, `php_releases` |
| 28 | `postgresql` | PostgreSQL | PostgreSQL Global Development Group | `database_storage` | `endoflife_date` |
| 29 | `python` | Python | Python Software Foundation | `programming_language_runtime` | `endoflife_date`, `python_devguide` |
| 30 | `react` | React | Meta Open Source | `frontend_framework` | `endoflife_date`, `npm_registry` |
| 31 | `react-native` | React Native | Meta Open Source | `frontend_framework` | `npm_registry` |
| 32 | `redis` | Redis | Redis Ltd. | `database_storage` | `endoflife_date` |
| 33 | `tailwindcss` | Tailwind CSS | Tailwind Labs | `css_ui_framework` | `npm_registry` |
| 34 | `traefik` | Traefik | Traefik Labs | `reverse_proxy` | `github_releases` |
| 35 | `vue` | Vue.js | Evan You / Vue Team | `frontend_framework` | `endoflife_date`, `npm_registry` |
| 36 | `webpack` | Webpack | OpenJS Foundation | `build_system_bundler` | `npm_registry` |
| 37 | `wordpress` | WordPress | WordPress Foundation | `cms_platform` | `endoflife_date` |

## 3. Safe Extensibility (`import-dataset`)

New or updated vendor products, branches, policies, and releases can be imported locally via JSON (`import_local_dataset`, CLI `import-dataset`, API `POST /api/v1/tech-lifecycle/import-dataset`) guarded by `validate_imported_dataset_payload()`, recorded with SHA-256 digest in `tl_dataset_imports`, and synced into `tl_vendors_products`, `tl_lifecycle_policies`, and `tl_release_records`.
