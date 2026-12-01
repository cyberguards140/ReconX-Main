# ReconX Stage 40 — Internet Asset Intelligence Providers Report

**Primary Category:** `ProviderCategory.INTERNET_ASSET` (`internet_asset`)  
**Source:** [adapters.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/adapters.py#L1017-L1153) & reference profiles `#L1419-1454`

---

## 1. Integrated vs Reference Providers
1. **`shodan`** (`ShodanAdapter`, *Requires Credentials*): Uses `Shodan REST API` (`/shodan/host/{ip}`, `/dns/domain/{domain}`, paginated `/shodan/host/search`, `/api-info` health check). Auth uses `query_param` (`key`), marked `requires_subscription=True` for advanced filter searches. Tested for both single lookup and 3-page pagination (`TECH_LOOKUP`, `has_more` cursor) plus `401` fail-fast zero retry!
2. **`censys`** (`CensysAdapter`, *Requires Credentials*): Uses Basic Auth (`api_id` + `api_secret` stored in AES-256-GCM vault or `CENSYS_API_ID` + `CENSYS_API_SECRET`) against Censys v2 hosts/certificates endpoints.
3. **`zoomeye`** & **`fofa`** *(Reference Profiles Only)*: Explicitly classified `ProviderSuitability.REQUIRES_SUBSCRIPTION`; documented cleanly without claiming live execution until subscription keys are configured and adapters enabled.

## 2. Safeguards & Limitations
- Cost-bearing queries enforce `no_cost_retries_only=True` (`max_attempts=1`) by default so failed queries do not burn paid query/scan credits.
- Indexed asset banners (Shodan/Censys) reflect scan-time snapshots and are strictly separated from live Stage 19/20 service observations.
