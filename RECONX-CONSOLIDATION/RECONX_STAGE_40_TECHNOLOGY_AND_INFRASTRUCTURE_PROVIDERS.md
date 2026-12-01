# ReconX Stage 40 — Technology & Infrastructure External Providers Report

**Category:** `ProviderCategory.TECHNOLOGY_INFRA` (`technology_infra`)  
**Source:** [adapters.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/adapters.py) & [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/correlator.py#L196-L233)

---

## 1. Cross-Category Provider Mapping for Tech & Infra Enrichment
Rather than creating redundant standalone wrappers, Stage 40 maps `ProviderCategory.TECHNOLOGY_INFRA` cleanly across verified operational providers storing server headers, indexed software stacks, AS/ISP holders, and hosting tags:
- **`shodan`** (`QueryType.TECH_LOOKUP`, `HOST_ASSETS`): Normalizes `product`, `version`, `ports`, `asn`, `org`, `isp`.
- **`urlscan`** (`QueryType.TECH_LOOKUP`): Normalizes observed `page.server`, `page.ip`, `page.asn`.
- **`ipinfo`** (`secondary_categories=[TECHNOLOGY_INFRA]`): Correlates ASN org strings and hosting indicators.
- **`ripestat`** (`secondary_categories=[TECHNOLOGY_INFRA]`): Correlates announced prefixes and network holders.
- **`securitytrails`** (`secondary_categories=[TECHNOLOGY_INFRA]`): Historic server/SOA/MX provider attribution.

## 2. Integration with Stage 38 (Tech Intel) & Stage 39 (Infra Intel)
- [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/correlator.py#L325-L354) inspects active `tech_intel_service` & `infra_intel_service` sessions and compares external indexed `product`/`version` strings:
  - Matching products produce `corroborated` links (`native_stage="stage38_39"`).
  - Conflicting indexed software versions (e.g., native Stage 38 `nginx 1.24.0` vs external indexed `1.25.3`) emit `ConflictKind.VERSION_DISAGREEMENT` transparently without overwriting Stage 38 detections.
- **Limitation:** External passive indexes reflect historical crawl/banner capture timestamps (`observed_at`), which may lag live upgrades until Stage 41 (Technology Lifecycle & Version Intelligence).
