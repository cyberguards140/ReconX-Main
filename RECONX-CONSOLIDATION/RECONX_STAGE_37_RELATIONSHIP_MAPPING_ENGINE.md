# ReconX Stage 37 — Relationship Mapping Engine

**Module:** `src/reconx/core/app_communication/matcher.py` (`CommunicationRelationshipMatcher`)

## 1. Matching Policies (`EndpointMatchingPolicy`)
- `strict_origin_method_path`: Enforces exact `scheme://host[:port]` origin match, exact cleaned path equality, and exact HTTP method match (when method matching is enabled).
- `normalized_path_template` (Default): Supports normalized paths, segment-level path parameters (`{id}`, `:id`, `<id>`, `${id}`), and records method conflicts cleanly in `conflicting_evidence`.
- `flexible_suffix`: Allows suffix fallback when prefix path information is stripped by frontend build configs or proxy mounts.

## 2. O(1) Indexed Correlation Optimization
During development, benchmarking revealed that naive `O(N*M)` iteration over parameterized endpoints (`/v1/resource{i}/{id}`) caused `1,200 x 500` matching to spend `5.59s` (`29.8s` under `tracemalloc`).  
`CommunicationRelationshipMatcher` now pre-computes ONCE per endpoint:
- `(ep, ep_orig, ep_host, ep_port, ep_clean_path, ep_segs)`
- `ep_by_path[ep_clean]` for exact lookups
- `tmpl_by_sig[(len(segs), seg0_or_wildcard, seg1_or_wildcard)]` for template lookups
- `spec_by_path` / `spec_tmpl_by_len` for Stage 35 OpenAPI correlation

This reduced `1,200 x 500` end-to-end mapping from `29,810 ms` down to **`875.79 ms`** (even with `tracemalloc` active!).

## 3. Deduplication Safety
`_add_rel_dedup` keys on `(rel.app_id, rel.asset_id, rel_origin, rel.endpoint_id, clean_path, http_method, classification)` so relationships across distinct ports (`:443` vs `:8443`) or endpoints (`/users` vs `/users/profile`) never merge accidentally while identical references accumulate `supporting_evidence`.
