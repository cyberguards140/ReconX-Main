# ReconX Stage 40 — Provider Registry Report

**Source:** [registry.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/registry.py) (`ExternalProviderRegistry`, singleton `external_provider_registry`) & [persistence.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/persistence.py) (`ext_provider_registry`)

---

## 1. Registry Capabilities & Security Controls
- **28 Registered Providers:** `23` backed by operational adapters (`build_operational_adapters()`) + `5` reference-only non-default profiles (`build_reference_only_profiles()`).
- **Filtering:** Supports filtering by primary/secondary `category`, `query_type`, `enabled_only`, and `operational_only`.
- **Enable/Disable Lifecycle (`set_enabled`):** Toggling `enabled=False` sets `ProviderHealthState.DISABLED` and excludes future planning/execution while preserving all historical `ext_intel_records`, `ext_provider_evidence`, and sessions in SQLite.
- **Secret Rejection Guard (`configure_provider`):** Rejects any override containing `"api_key"`, `"secret"`, `"token"`, `"password"`, or `"auth_key"` with `ValueError`, enforcing strict secret isolation inside `LocalSecretVault`. Config version increments cleanly (`1.0.x`).
- **Safe Export (`export_config_without_secrets`):** Explicitly emits `"has_secrets_exported": False` and excludes credential material.

## 2. Test Evidence
- `test_stage40_provider_registry_taxonomy_and_security` (`PASSED`): confirmed 28 total, 23 operational spanning all 8 categories, secret rejection on configure, version bump, disable/re-enable health transitions, and secret-free export.

## 3. Limitations
- Custom runtime third-party plugins loaded dynamically at runtime via YAML are bridged through existing ReconX tool adapters rather than auto-synthesizing arbitrary unvalidated HTTP endpoints (SSRF safety boundary).
