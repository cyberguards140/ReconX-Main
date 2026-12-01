# STAGE 44 — Security & Integrity Assessment

Audited in [security.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/security.py), [api/routes/correlation.py](file:///data/home/Downloads/ReconX/src/reconx/api/routes/correlation.py), and verified in [test_stage44_security_and_scale.py](file:///data/home/Downloads/ReconX/tests/unit/test_stage44_security_and_scale.py):

1. **Workspace & Target Isolation:** `sanitize_workspace_id` / `sanitize_scope` isolate queries cleanly (`ws_alpha` vs `ws_beta` returns `0` cross-tenant records).
2. **Authentication & RBAC Enforcement:** Unauthenticated requests return `401`/`403`; read-only endpoints use `get_current_user`; state-changing actions (`/run`, `/rules/{id}/configure`, `/jobs/{id}/cancel`, `/conflicts/{id}/resolve`) require `require_operator` (viewer role rejected with `403`).
3. **Bounded Graph Traversal & Backfill Caps:** `MAX_GRAPH_DEPTH = 5`, `MAX_GRAPH_NODES = 500`, `MAX_GRAPH_EDGES = 1500`, `MAX_BACKFILL_RECORDS = 5000` enforced in both FastAPI validators (`max_depth=99` -> `422`) and service clamping.
4. **No Active Target Probing / Non-Ownership Integrity:** Correlation operates strictly offline over persisted intelligence; `block_cdn_origin_inference` and `forbid_auto_ownership_inference` prevent fabricating administrative ownership or backend origins from shared IPs, redirects, or CDN edges.
5. **Secret Scrubbing, XSS & CSV Formula Safety:** Tokens/keys/JWTs scrubbed from explanations, payloads, and all 4 export formats; HTML output escapes `<script>`; CSV cells prefix leading `=`, `+`, `-`, `@`, `\t`, `\r` with `'`.
6. **Immutable Evidence & FK Integrity:** `PRAGMA foreign_keys=ON` verified (`DELETE` on `corr_relationships` cascades cleanly); conflict resolution never deletes underlying conflicting observations.
