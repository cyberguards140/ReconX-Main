# STAGE 44 — Conflict Detection & Reversible Resolution

Implemented in [conflicts.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/conflicts.py) and persisted across `corr_conflicts`, `corr_conflict_evidence`, and `corr_conflict_resolutions`:
- Evaluates DNS IP/CNAME/NS/MX divergences (keeping IPv4 vs IPv6 separate), software version divergences, API HTTP method mismatches, hosting provider contradictions, frontend/backend mapping mismatches, and stale external provider vs fresh local scans (`stale_vs_fresh`).
- Separates legitimate CDN/anycast multi-IP rotation (`accepted_legitimate_variation`, non-vulnerability `low_variation`) from real divergences (`high_divergence`, `medium_divergence`).
- Conflict resolution (`POST /api/v1/correlation/conflicts/{id}/resolve`, CLI `resolve-conflict`) records reversible transitions while preserving 100% of underlying conflicting observations.
