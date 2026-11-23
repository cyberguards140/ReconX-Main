# ReconX Stage 34 — Automated OpenAPI 3.0.3 Specification Generation

## 1. Overview
A core deliverable of Stage 34 is the automatic synthesis of an OpenAPI 3.0.3 draft specification from observed and inferred reconnaissance data. This bridges the gap between passive reconnaissance and structured API asset inventories.

## 2. Specification Construction Pipeline
1. **Server Object Construction**:
   Synthesizes the server origin from the session target (e.g. `https://api.target.com`).
2. **Path Item Objects**:
   Groups all discovered endpoints under their canonical path (e.g. `/api/v1/users/{id}`).
3. **Operation Objects**:
   - HTTP method key (`get`, `post`, `put`, `delete`).
   - `summary`: Method and path label.
   - `operationId`: Generated from `{method}_{endpoint_id}`.
   - `tags`: Tagged by `resource_noun` controller.
4. **Parameter Objects**:
   Synthesizes `name`, `in` (`path` or `query`), `required` boolean flag, `schema: {"type": "string"}`.
5. **Responses Object**:
   Supplies standard default `200` response object.

## 3. Export Formats & Usage
Exported via:
- CLI: `reconx api-intel export <session_id> --format openapi --output openapi.json`
- REST API: `GET /api/v1/api-intel/sessions/{id}/export?fmt=openapi`
The resulting JSON document can be directly imported into Postman, Swagger UI, Insomnia, or security testing harnesses for authorized research.
