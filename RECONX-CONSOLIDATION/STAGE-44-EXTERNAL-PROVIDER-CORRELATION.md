# STAGE 44 — External Intelligence Provider Correlation

Implemented via `rule:exact_identity_provider` and `rule:ext_provider_corroboration` (`_eval_ext_provider_correlation`) in [rules.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/rules.py):
- Compares Stage 40 external provider observations against local ReconX observations and explicitly classifies `exact_agreement`, `partial_agreement`, `contradiction`, `missing_local_observation`, `missing_external_observation`, `unavailable_provider`, and `stale_provider_data`.
- External provider claims never override fresher or stronger direct local observations silently.
- Verified in `test_cross_source_conflicts_external_intel_and_reversible_resolution` (`stale_vs_fresh` conflict recorded while keeping both observations).
