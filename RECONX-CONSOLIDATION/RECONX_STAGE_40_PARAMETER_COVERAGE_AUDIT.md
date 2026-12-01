# ReconX Stage 40 — Parameter Coverage Audit

**Verification Command:** `pytest tests/unit/test_stage40_external_intel.py -k "parameter_parity" -v`  
**Status:** **PASS (`75/75` parameters registered across Backend Schema, Registry, CLI & Dashboard V2)**

---

## 1. Cross-Layer Parity Verification
1. **Core Schema ([catalogue.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/catalogue.py)):** Exports exact `75` definitions (`53` boolean + `22` non-boolean).
2. **Universal Parameter Registry ([registry.py](file:///data/home/Downloads/ReconX/src/reconx/core/parameters/registry.py)):** `parameter_registry.get_schema("external_intel")` and `parameter_registry.list_subsystem_schemas()["external_intel"]` verified live.
3. **CLI ([cli/external_intel.py](file:///data/home/Downloads/ReconX/src/reconx/cli/external_intel.py)):** `enrich` exposes every single one of the `75` parameter flags with tri-state `Optional[bool]` (`--flag/--no-flag`, defaulting `None` to preserve inherited profile defaults).
4. **REST API ([routes/external_intel.py](file:///data/home/Downloads/ReconX/src/reconx/api/routes/external_intel.py)):** `GET /api/v1/external-intel/profiles` serves all `75` parameter schemas cleanly; `POST /enrich` and `POST /plan` pass `explicit_options` directly into `resolve_stage40_config()`.
5. **Dashboard V2 ([reconx-dashboard-v2.html](file:///data/home/Downloads/ReconX/src/reconx/dashboard/reconx-dashboard-v2.html)):** `TOOL_PARAMETER_CATALOG["external_intel"].parameters` contains exact `75/75` parameter IDs verified programmatically via `test_stage40_complete_75_parameter_parity_and_mandatory_guards` (`PASSED`).
