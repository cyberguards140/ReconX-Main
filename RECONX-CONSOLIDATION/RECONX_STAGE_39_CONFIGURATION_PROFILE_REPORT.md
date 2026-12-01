# ReconX Stage 39 — Configuration Profile Report

**Source:** [catalogue.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/catalogue.py#L98-L168)

## 1. Built-In Profiles (`6`)
1. `passive_standard` — Balanced passive-first correlation across DNS, ASN/CIDR, HTTP headers, TLS & Stage 38 (`enable_optional_validation=False`, `min_confidence_threshold=0.25`).
2. `cdn_and_edge_audit` — Focused CDN, reverse proxy, CNAME chain & TLS shared-edge analysis (`enable_hosting_identification=False`, `enable_waf_identification=False`).
3. `waf_posture_passive` — Passive WAF product vs CDN-without-WAF differentiation from authorized HTTP/cookie evidence.
4. `hosting_and_origin_boundary` — Conservative origin-vs-edge boundary classification (`enable_origin_edge_classification=True`, `enable_cloud_dataset_matching=True`).
5. `strict_multi_source_only` — Strict policy (`classification_policy="multi_source_required_high_conf"`, `min_confidence_threshold=0.70`).
6. `bounded_active_optin` — Explicitly opts in to bounded, SSRF-guarded, GET/HEAD-only validation on public approved scope (`enable_optional_validation=True`, `validation_scope_approved=True`).

## 2. Verification & Limitations
- Verified via `./reconx infra-intel profiles --json-out`, `GET /api/v1/infra-intel/profiles`, `#stage39ProfileSelect`, and pytest (`test_stage39_parameter_schema_profiles_tristate_and_mandatory_guards`, `test_stage39_conflicts_overrides_optin_validation_and_history_diff`).
- Explicit overrides always win cleanly over profile defaults, except the `6` mandatory safety/privacy guards which remain locked ON.
