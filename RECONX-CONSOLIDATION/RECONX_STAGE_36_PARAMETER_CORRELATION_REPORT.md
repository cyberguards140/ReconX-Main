# ReconX Stage 36 — Cross-Source Parameter Correlation Report

## 1. Correlation Rules (`src/reconx/core/api_parameters/correlator.py`)

`ParameterCorrelator.correlate` operates in two disciplined phases:

1. **Exact Identity Consolidation**: Merges observations ONLY when all 6 boundary components match:
   - `host.lower()` (never merges across applications/hosts)
   - `_normalize_endpoint_path(endpoint_path)`
   - `http_method.upper()` (unless `enable_method_matching=False`)
   - `location.value`
   - Case-policy key (`normalized_name` vs `original_name`)
   - `structural_path` (exact vs lower depending on case policy)
2. **Cross-Source Comparison & Ambiguity Preservation**: Groups consolidated records by `(host, endpoint_path, key_name)` and emits `ParameterCorrelationRecord` (`api_param_correlations`):
   - Multi-source agreement with nested path -> `structural_path_match` (`0.96`)
   - Multi-source flat agreement -> `exact_match` (`0.96`)
   - Divergent locations across sources -> `location_conflict` (`0.65`) + `ParameterConflictRecord`
   - Divergent HTTP methods -> `method_conflict` (`0.62`)
   - Divergent structural types -> `type_conflict` (`0.70`) + `ParameterConflictRecord`
   - Multiple distinct candidates when `enable_ambiguity_preservation=True` -> `ambiguous_match` (`0.55`) preserving all `candidate_ids` without forced auto-merging
   - Single-stage documented only / observed only / historical only -> `endpoint_level_match` / `strong_normalized_match` / `no_match` (`historical_only`)
