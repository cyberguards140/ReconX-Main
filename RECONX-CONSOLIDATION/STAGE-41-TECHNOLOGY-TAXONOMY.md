# STAGE 41 — Technology Taxonomy

**Audit Date:** 2026-11-29  
**Source Module:** [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/models.py), [catalogue.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/catalogue.py), [ingestion.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/ingestion.py)

---

## 1. 18-Category Lifecycle Taxonomy (`TechLifecycleCategory`)

Stage 41 defines an 18-category enum (`TechLifecycleCategory`) so every normalized technology observation is classified consistently across web, runtime, infrastructure, and identity layers without flattening distinct software stacks together:

1. `web_server`
2. `reverse_proxy`
3. `frontend_framework`
4. `js_library`
5. `css_ui_framework`
6. `backend_framework`
7. `programming_language_runtime`
8. `cms_platform`
9. `api_framework_gateway`
10. `auth_identity`
11. `database_storage`
12. `build_system_bundler`
13. `package_manager`
14. `cdn_edge`
15. `hosting_cloud`
16. `monitoring_analytics`
17. `server_side_platform`
18. `other_fingerprintable`

Of these 18 categories, **17** are actively populated across the 37 curated baseline entries in `VendorProductCatalogue` (`other_fingerprintable` serves as the safe non-failing fallback for unrecognized third-party products).

## 2. Category Scope Filtering Controls

Category-level inclusion switches implemented cleanly across Schema (`catalogue.py`), CLI (`cli/tech_lifecycle.py`), API (`api/routes/tech_lifecycle.py`), Dashboard V2 (`#stage41LifecycleSection`), and ingestion (`ingestion.py`):
- `include_web_servers` (`--inc-web-servers`)
- `include_frameworks_runtimes` (`--inc-frameworks`)
- `include_cms_databases` (`--inc-cms-db`)
- `include_edge_cloud` (`--inc-edge-cloud`)
- `include_other_technologies` (`--inc-other`)
- Plus comma-separated `selected_categories` filter.

## 3. Non-Conflation Guarantee

Verified by `test_stage41_taxonomy_and_product_non_conflation` ([test_stage41_tech_lifecycle.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage41_tech_lifecycle.py#L70-L92)):
- `nginx` (`F5 / Nginx`) and `openresty` (`OpenResty Inc.`) remain strictly separate canonical products.
- `mysql` (`Oracle Corporation`) and `mariadb` (`MariaDB Foundation`) remain distinct products with separate vendors and policies.
- `react` and `react-native` remain distinct products under `Meta Open Source`.
- Alias normalization (e.g. `Apache` -> `apache-httpd`, `postgres` -> `postgresql`, `cpython` -> `python`) maps known synonyms cleanly without cross-product contamination.
