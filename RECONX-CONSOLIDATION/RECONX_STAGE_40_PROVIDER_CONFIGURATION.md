# ReconX Stage 40 — Provider Configuration Management Report

**Source:** [registry.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/registry.py) (`configure_provider`, `export_config_without_secrets`), [persistence.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/persistence.py), [routes/external_intel.py](file:///data/home/Downloads/ReconX/src/reconx/api/routes/external_intel.py#L142-L157)

---

## 1. Non-Secret Provider Configuration Lifecycle
- Every provider stores non-secret configuration cleanly in memory (`ProviderProfile.config_overrides`), SQLite (`ext_provider_registry.config_json`), and REST/Dashboard V2 endpoints:
  - Supported non-secret settings: `enabled`, `api_version`, `default_cache_ttl_seconds`, region/endpoint overrides (`region_hint`, etc.).
  - Every non-secret update increments `config_version` (`1.0.0 -> 1.0.1`).
  - Secret fields (`api_key`, `secret`, `token`, `password`, `auth_key`) submitted via `configure_provider` or `POST /providers/{id}/configure` are **explicitly rejected** (`ValueError` / HTTP `400`).
- **Safe Config Export (`export_config_without_secrets`):** Exports all 28 provider configurations cleanly with `"has_secrets_exported": False`.

## 2. Limitations
- Changing `default_cache_ttl_seconds` applies to newly stored cache entries going forward; pre-existing cached entries honor the expiration written when cached unless explicitly invalidated via `cache-invalidate`.
