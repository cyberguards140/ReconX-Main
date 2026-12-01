# ReconX Stage 37 — Confidence Scoring & Ambiguity Report

## 1. Confidence Banding (`0.00` to `0.99`)
- Exact static / `baseURL` origin + path + method match: `0.96` (`+0.02` if Stage 24 HTTP corroborated -> `0.98`, capped `0.99`)
- Path template match (`/v1/orders/{id}` with same origin): `0.88` (method matched) or `0.72` (method mismatch)
- Documented OpenAPI spec correlation without Stage 34 endpoint: `0.85`
- Direct Stage 24 HTTP observation without JS static call: `0.88` (`0.92` unlinked HTTP obs)
- Dynamic reference (`dynamic_known_prefix` / `partially_resolved`): capped `<= 0.68` (`0.45` if unmatched)
- Ambiguous multi-baseURL resolution: `0.72` flagged explicitly

## 2. Ambiguity & Conflict Preservation
- Multiple competing candidate endpoints or baseURLs trigger `RelationshipClassification.AMBIGUOUS_RELATIONSHIP` and `RelationshipState.AMBIGUOUS` under `AmbiguousHandlingPolicy.PRESERVE_SEPARATE_AMBIGUOUS`.
- Method discrepancies (`POST /users` vs backend `GET /users`) and host mismatches are explicitly recorded in `conflicting_evidence` rather than discarded silently (unless `strict_origin_and_method` filters mismatches).
