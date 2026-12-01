# STAGE 43 — JavaScript & API Entity Normalization

**Reused Dependencies:** Stage 34 [CanonicalEndpointNormalizer](file:///data/home/Downloads/ReconX/src/reconx/core/api_intelligence/normalizer.py) & Stage 36 query-string secret redaction.

## Entity Identity Contracts

- **`api_endpoint` / `api_operation` / `graphql_ref`:**
  - Standardizes `:id` and `<id>` path parameters to `{id}` (`GET .../v1/users/:id` == `GET .../v1/users/{id}`).
  - Extracts `api_version` (`/v1`, `/v2.1`, `/2024-01-01`), `origin`, `path_template`, sorted query parameter *names*, and `application` context.
  - Strictly preserves `http_method` (`GET` != `POST` != `PUT` != `DELETE`) and API versions (`v1` != `v2`).
- **`js_asset` / `script_bundle` / `source_map`:**
  - Separates asset identity by `canonical_url + application + optional content_hash` (`sha256`).
  - **Content Hash Safety:** When two different JS asset URLs (`/v1/app.js` and `/v2/app.js`) serve the same `content_hash`, Stage 43 keeps them as **two distinct canonical URL assets** linked by a non-destructive `probable_match` review candidate!
- **`parameter_def` / `query_param`:** Keyed on `(name, location, http_method, endpoint_context)` so `id` in path != `id` in JSON body.
