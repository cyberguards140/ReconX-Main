# STAGE 43 — Explainable Match Confidence & Ambiguity Handling

Every comparison writes an explainable `MatchEvaluationRecord` into SQLite `dedup_match_evaluations` capturing:
- `candidate_canonical_id`, `match_strategy`, `match_category`
- `compared_fields`, `matching_fields`, `differing_fields`, `missing_fields`
- `rules_applied`, `normalizer_version`, `confidence_score`, `reason`, `evaluated_at`

**Safety Rules Enforced:**
1. Missing attributes are tracked explicitly in `missing_fields` and **never** counted as matching proof.
2. When `enable_exact_matching=True` encounters an `AMBIGUOUS` normalization, confidence caps cleanly and holds for review rather than silent auto-merge.
3. Setting `auto_associate_exact=False` routes exact hits cleanly into `provisional` (`HELD_PROVISIONAL_CANDIDATE`), verified live in `test_stage43_parameter_registry_52_booleans_precedence_and_execution`.
