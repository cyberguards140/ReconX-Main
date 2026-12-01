# STAGE 43 — Technology, Version, WAF, CDN & Hosting Normalization

**Reused Dependencies:** Stage 38 `normalize_tech_identity`, Stage 39 WAF/CDN vendor rules, Stage 41 `LifecycleVersionEngine`.

- **Technologies, Products, Vendors, WAF, CDN, Hosting, Reverse Proxies:** Resolves aliases through Stage 38 `normalize_tech_identity` (`tech:<vendor_slug>:<product_slug>`) while binding explicit `|ver:<normalized_version>` and `|app:<application>` qualifiers so distinct versions or separate target deployments never collapse silently.
- **`software_version` / `lifecycle_record`:** Parses versions via Stage 41 `LifecycleVersionEngine.parse_version(...)` and keys on `product|normalized_version|version_scheme|application`. Verified in tests that `nginx 5.4` and `nginx 5.4.0` remain strictly separate (`preserves_software_version_distinction=True`).
