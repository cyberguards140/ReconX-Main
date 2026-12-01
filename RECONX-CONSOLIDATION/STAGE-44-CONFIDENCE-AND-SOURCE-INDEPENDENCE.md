# STAGE 44 — Confidence Model & Source Independence

Implemented in [confidence.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/confidence.py) (`score_relationship`, `resolve_upstream_origin`, and `SOURCE_LINEAGE_CATALOG`).

## Documented Mathematical Model
1. **Directness Prior (`_DIRECTNESS_BASE`):** `directly_observed = 0.86`, `derived = 0.78`, `source_reported = 0.68`, `inferred = 0.58`, `probable = 0.50`, `conflicting = 0.40`, `unverified = 0.35`, `hypothetical = 0.32`.
2. **Upstream Lineage Independence:** Observations are grouped by resolved `upstream_origin` (persisted in `corr_source_independence`). For example, `crtsh` and `certspotter` map to `ct_public_logs`; `waybackurls`, `gau`, and `wayback` map to `internet_archive_cdx`; repeated scans from one tool resolve to the same origin. Repeated or republished items add **zero** independent corroboration bonus (`same_source_repeats_collapsed` explicitly logged in `confidence_breakdown`).
3. **Corroboration Bonus:** `min(0.14, 0.08 * log1p(max(0, independent_count - 1)))` — only genuinely distinct origins boost confidence.
4. **Reliability, Recency, Weak-Header Cap & Conflict Penalty:** Reliability adjustment weighted by source reliability and rule confidence; recency penalty (`-0.07` >90d, `-0.15` >180d); ambiguous single-header technology clues capped at `0.48` unless corroborated (`weak_header_cap = 0.48`); open unresolved contradictions apply `-0.22`.
5. **Verified by Test:** `test_source_independence_prevents_repeat_and_republish_inflation` verified 3 CT-log observations across `crtsh` + `certspotter` produced `observation_count = 3, independent_source_count = 1`, increasing to `2` (`confidence_score` jump) only after adding independent live `httpx` observation.
