# STAGE 45 — JavaScript & API History

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## JS Bundles, Source Maps, API Parameters & Schemas

Monitors `new_js_asset`, `modified_js_content`, `new_source_map_ref`, `removed_source_map_ref`, `new_api_endpoint`, sorted `changed_parameter_names`, HTTP method drift, auth-indicator changes, and OpenAPI `changed_api_schema` digests (`schema_hash`). Verified explicitly in `test_multidomain_semantic_diff_noise_suppression_relationships_and_non_vuln_priority`.
