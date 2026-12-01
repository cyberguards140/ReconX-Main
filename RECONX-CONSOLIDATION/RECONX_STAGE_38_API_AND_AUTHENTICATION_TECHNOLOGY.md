# ReconX Stage 38 — API and Authentication Technology

## 1. API Protocol & Schema Signals (`6` Built-In Rules + Stages 33–37)
Controlled via `tech_intel.enable_api_tech_detection` (`--detect-api-tech / --no-detect-api-tech`):
- **OpenAPI / Swagger UI**: Correlated directly from Stage 35 `NormalizedSpecDocument` (`declared_version` -> `EXPLICIT_DISCLOSED`) and spec metadata rules.
- **GraphQL**: Identified via Stage 33 `JsGraphQLReference`, Stage 34 `ApiStyle.GRAPHQL`, and `"__schema"` / `/graphql` structural signatures (`api.graphql.sig`, `api.graphql.body`).
- **gRPC**: Identified from Stage 34 `ApiStyle.GRPC_WEB` / `"grpc"` (`ingestion.py`) and `Content-Type: application/grpc` (`api.grpc.sig`).
- **WebSocket & Server-Sent Events (SSE)**: Correlated from Stage 33 `JsWebSocketReference`, Stage 37 `ProtocolType.WEBSOCKET` / `SECURE_WEBSOCKET` / `SERVER_SENT_EVENTS`, and `text/event-stream`.

## 2. Authentication & Identity Signals (`8` Built-In Rules + Stage 35 Security Schemes)
Controlled via `tech_intel.enable_auth_tech_detection` (`--detect-auth / --no-detect-auth`):
- Correlates Stage 35 `NormalizedSecurityScheme` (`oauth2` -> `OAuth 2.0`, `openIdConnect` -> `OpenID Connect`) plus Keycloak (`/realms/.../protocol/openid-connect`), Auth0 (`.auth0.com`, `@auth0/auth0-spa-js`), Okta (`.okta.com/oauth2`), and Firebase Authentication references passively without attempting login or token extraction.
