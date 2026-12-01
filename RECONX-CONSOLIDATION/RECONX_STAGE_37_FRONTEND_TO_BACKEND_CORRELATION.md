# ReconX Stage 37 — Frontend to Backend Correlation Report

## 1. End-to-End Traceability Chain
Stage 37 reconstructs explicit communication chains without skipping provenance links:
```
Application (origin)
  ──▶ Page (URL + path)
       ──▶ Frontend JS Asset (URL + SHA-256 + framework + chunk type)
            ──▶ API Client Instance (library + configured baseURL + header names)
                 ──▶ Static API Call Site (method + expression excerpt + source line)
                      ──▶ Backend API Endpoint (Stage 34 ID + method + path + group)
                           ├──▶ Stage 35 OpenAPI Operation (`spec_operation_id`)
                           ├──▶ Stage 24 HTTP Observation (`supporting_evidence`)
                           └──▶ Stage 36 Parameter Flow (`FrontendParameterFlowRecord`)
```

## 2. Supported Protocol & Direction Matrix
- `ProtocolType`: `http`, `https`, `websocket`, `secure_websocket`, `server_sent_events`, `graphql_over_http`, `unknown`.
- `CommunicationDirection`: `frontend_to_http_api`, `frontend_to_graphql`, `frontend_to_websocket`, `frontend_to_eventsource`, `frontend_to_third_party`, `frontend_to_internal_service`, `unknown`.

## 3. Reverse Lookup & Faceted Queries
`app_comm_service.get_relationships_for_endpoint(session_id, endpoint_key)` answers "which applications, pages, assets, and call sites invoke backend endpoint X?", backed by CLI `reconx app-comm endpoint-apps` and API `GET /api/v1/app-communication/sessions/{id}/endpoints/{endpoint_key}/applications`.
