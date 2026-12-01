# STAGE 43 — Repository Takeover & Dependency Verification Audit

**Repository Canonical Root:** `/data/home/Downloads/ReconX`  
**Python Environment:** `/data/home/.venv/bin/python` (`Python 3.13.5`)  
**Alembic Revision Before Stage 43:** `p400_33 (head)` (`975` tables present in `reconx.db`)

---

## 1. Dependency Verification Matrix (Observed Source Code & Database Audit)

| Dependency | Inspected Modules & DB Tables | Classification | Verified Findings & Gaps Stage 43 Addresses |
|---|---|---|---|
| **Stage 7** | [canonical.py](file:///data/home/Downloads/ReconX/src/reconx/core/intelligence/canonical.py), [deduplicator.py](file:///data/home/Downloads/ReconX/src/reconx/core/intelligence/deduplicator.py), [pipeline.py](file:///data/home/Downloads/ReconX/src/reconx/core/intelligence/pipeline.py), [provenance.py](file:///data/home/Downloads/ReconX/src/reconx/core/intelligence/provenance.py), [query.py](file:///data/home/Downloads/ReconX/src/reconx/core/intelligence/query.py), `unified_observations`, `unified_provenances`, `assets` | **Partially implemented** | Strong `Canonicalizer`, `ProvenanceManager`, `SensitiveDataScrubber`, and 12-step ingestion exist. However `Deduplicator` only performs basic in-memory dict set-dedup, `canonicalize_url` unconditionally strips fragments, and there is no reversible alias/candidate/conflict/reconciliation layer. |
| **Domain / DNS (Stages 9–17)** | [domain/normalizer.py](file:///data/home/Downloads/ReconX/src/reconx/core/domain/normalizer.py), [dns/hostname.py](file:///data/home/Downloads/ReconX/src/reconx/core/dns/hostname.py), `vhost/candidates.py` | **Verified implemented** | PSL-aware `DomainNormalizer`, IDN/Punycode `HostnameNormalizer`, trailing-dot canonicalization verified. Missing unified DNS record canonicalizer (`MX`, `CAA`, `TXT`, `NS`, SAN refs) across heterogeneous sources. |
| **Network (Stages 18–23)** | [infra_intel/security.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/security.py) (`normalize_ip_address`), [intelligence/normalizer.py](file:///data/home/Downloads/ReconX/src/reconx/core/intelligence/normalizer.py) (`normalize_service`), `network_config` | **Verified implemented** | IPv4/IPv6 RFC 5952, CIDR, ASN, and `host:port/proto` normalization exist cleanly. Must integrate into one versioned taxonomy preserving distinct protocols/ports & AS orgs. |
| **Web (Stages 24–31)** | `http_observations`, `crawl_sessions`, `web_origins`, `web_endpoints`, `app_pages`, `app_resources`, `asset_observations`, `AssetNormalizer`, `ReconNormalizer` | **Partially implemented** | Multiple separate `normalize_url` helpers exist (`AssetNormalizer`, `ReconNormalizer`, `CrawlerDiscovery._canonical_url`, `AppStructureInventory`) with differing trailing-slash/fragment policies. Stage 43 unifies identity rules without breaking existing helpers. |
| **JavaScript / API (Stages 32–37)** | [api_intelligence/normalizer.py](file:///data/home/Downloads/ReconX/src/reconx/core/api_intelligence/normalizer.py), [api_parameters/query_string.py](file:///data/home/Downloads/ReconX/src/reconx/core/api_parameters/query_string.py), `js_*`, `api_*`, `app_comm_*` tables | **Verified implemented** | Method-aware endpoints, `:id`/`<id>`->`{id}` templating, query notation parsing (`items[]`, `filter[name]`) and secret key redaction exist cleanly; need cross-stage identity linkage & alias resolution. |
| **Technology / Infra (Stages 38–39)** | [tech_intel/security.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_intel/security.py), `tech_intel_*`, `infra_intel_*` tables | **Verified implemented** | `normalize_tech_identity` & `normalize_version_string` preserve vendor/product slugs and WAF/CDN/hosting providers. Stage 43 bridges versioned software tuples cleanly. |
| **External Providers (Stage 40)** | `ext_intel_records`, `ext_provider_registry`, `ext_intel_correlations`, `cache.py` (`make_cache_key`) | **Verified implemented** | Provider namespace + query cache keys exist cleanly; Stage 43 deduplicates cross-provider results while retaining distinct provider IDs, confidence & provenance. |
| **Lifecycle (Stage 41)** | `tl_vendors_products`, `tl_version_observations`, `tl_lifecycle_evaluations`, `LifecycleVersionEngine` | **Verified implemented** | Version scheme-aware parsing (`5.4` != `5.4.0`) implemented & verified; reused by Stage 43 software/tool version normalizer. |
| **Tool Health (Stage 42)** | `th_*` (`15` tables), `ToolInventoryCatalogue` (`72` items), `ToolVersionDetector`, `MultiPathExecutableDiscovery` | **Verified implemented** | Verified `12/12` Stage 42 tests; tool, executable path, adapter, health-check & dependency records map cleanly into Stage 43 taxonomy. |
| **Graph (Stages 7 & 22)** | `attack_surface_nodes`, `attack_surface_edges`, `attack_surface_evidence_links`, [topology/graph.py](file:///data/home/Downloads/ReconX/src/reconx/core/topology/graph.py), [topology/extraction.py](file:///data/home/Downloads/ReconX/src/reconx/core/topology/extraction.py) | **Partially implemented** | Deterministic node/edge IDs & `merge_and_deduplicate` exist, but no formal canonical-alias edge reconciliation table (`dedup_graph_references`) or cross-stage edge semantics guard. |
| **History & Provenance** | `unified_provenances`, `asset_history`, `th_health_changes`, `tl_historical_changes` | **Partially implemented** | Provenance records exist per ingestion, but reversible dedup association ledger, manual merge recovery & idempotent historical checkpoints are absent. |

---

## 2. Alembic Chain Verification

- `alembic heads` -> **`p400_33 (head)`** (single clean head).
- Stage 43 next valid revision identifier -> **`p400_34`** with `down_revision = "p400_33"`.
