# ReconX Stage 34 — REST API Integration & Endpoint Specification

## 1. Overview
The Stage 34 FastAPI router is mounted in `src/reconx/api/main.py` under prefixes `/api/v1/api-intel/`, `/api/api-intel/`, `/api/v1/api-endpoints/`, and `/api/api-endpoints/`.

## 2. API Route Specifications

### `GET /api/v1/api-intel/profiles`
Returns metadata and parameters for all 5 operational configuration profiles.

### `POST /api/v1/api-intel/discover`
Initiates an API endpoint intelligence session.
- Request Body (`DiscoverApiEndpointsRequest`): `target`, `profile`, `max_endpoints`, `enable_method_inference`, `enable_grouping`, `enable_validation`, `validation_timeout`, `include_js_endpoints`, `include_crawl_urls`, `include_historical_urls`, `include_http_intel`, `allow_private_ips`, `stage33_session_id`, `raw_urls`.
- Response: `ApiIntelligenceSession` model.

### `GET /api/v1/api-intel/sessions`
Returns a list of recorded session summaries.

### `GET /api/v1/api-intel/sessions/{session_id}`
Returns complete details and statistics for a given session.

### `GET /api/v1/api-intel/sessions/{session_id}/endpoints`
Queries discovered endpoints with query parameters:
- `method`: Filter by HTTP method (GET, POST, PUT, DELETE).
- `category`: Filter by category (rest_api, graphql, auth_route, etc.).
- `version`: Filter by version prefix (v1, v2).
- `group_id`: Filter by parent group ID.
- `auth_only`: Boolean filter for auth-required routes.
- `limit`: Integer (1..2000, default: 200).

### `GET /api/v1/api-intel/sessions/{session_id}/groups`
Returns list of `ApiEndpointGroup` instances for the session.

### `GET /api/v1/api-intel/sessions/{session_id}/diff?compare_to={other_session_id}`
Computes differential changes between two sessions. Returns `ApiEndpointDiff`.

### `GET /api/v1/api-intel/sessions/{session_id}/export?fmt={json|jsonl|csv|markdown|html|openapi}`
Exports session dossier in requested media type (`application/json`, `text/csv`, `text/markdown`, `text/html`, `application/x-ndjson`).
