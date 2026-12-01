# STAGE 48 — Multi-Signal Page Content Classification

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Taxonomy (`PageCategory` — 25 Categories)

`PageContentAndInterfaceClassifier` (`src/reconx/core/visual_intel/classifier.py`) classifies captures across 25 categories (`landing_page`, `corporate_website`, `product_website`, `login_page`, `registration_page`, `authentication_portal`, `administrative_interface`, `dashboard`, `documentation`, `api_documentation`, `developer_portal`, `support_portal`, `blog`, `ecommerce_page`, `search_page`, `status_page`, `error_page`, `maintenance_page`, `default_server_page`, `webmail_interface`, `vpn_portal`, `remote_access_portal`, `network_appliance_interface`, `cloud_management_interface`, `unknown`).

## 2. Anti-False-Positive Design

- Evaluates error (`HTTP >= 400` / error banners), maintenance banners, and default server signatures (`Welcome to nginx`, `Apache2 Ubuntu Default Page`) before portal heuristics.
- Explicitly forbids inferring `administrative_interface` from URL `/admin` path segments alone: when `/admin` appears without administrative DOM/visible confirmation, the engine logs a contradictory signal and withholds admin classification (verified in `test_classifier_page_categories_multi_signal` and `test_fingerprinting_classifier_brands_ocr_clustering_history_and_local_ai`).
- Preserves ranked `alternatives`, `supporting_signals`, `contradictory_signals`, `rules_matched`, calibrated `confidence_score`, and human `review_state`.
