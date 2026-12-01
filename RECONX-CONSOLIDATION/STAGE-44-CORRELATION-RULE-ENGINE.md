# STAGE 44 — Modular Correlation Rule Engine & Registry Reports (`Rule Engine`)

Implemented in [rules.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/rules.py) (`CorrelationRuleRegistry`).

## Design Properties
- **All 13 Required Rule Categories Supported:** Exact identity, direct observation, DNS-derived, network-derived, HTTP-derived, JS-derived, API-derived, technology-derived, infrastructure-derived, external provider, historical comparison, cross-source corroboration, and conflict detection.
- **Pluggable & Extensible:** New rules register via `CorrelationService.register_custom_rule(rule_def, evaluator)` and persist cleanly into `corr_rules` & `corr_rule_versions` without editing unrelated engine code.
- **Per-Rule Error Isolation:** Each rule executes inside its own fault boundary under `isolate_failing_rules = True`. Verified in `test_temporal_history_and_per_rule_error_isolation`: an induced `RuntimeError` inside a custom rule recorded a `corr_errors` row (`errors_count = 1`) while allowing all healthy rules to complete cleanly.
- **Indexed Deterministic Evaluators:** Avoids $O(N^2)$ all-to-all comparisons using hash indices over canonical hostnames, shared IPs, shared nameservers, CIDRs, and external vs local entity keys.
