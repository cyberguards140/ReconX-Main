# ReconX Stage 38 — Application, Page, Asset & Endpoint Associations

## 1. Multi-Scope Association Model (`TechScopeAssociation`, `TechScopeLevel`)

Implemented in `ingestion.py`, `correlator.py`, and persisted in SQLite `tech_intel_associations`:

| Scope Level | Meaning & Origin |
|---|---|
| `infrastructure_global` | Stage 17 TLS certificates, Stage 19 host/port service banners, host-level servers |
| `application` | Distinct `scheme://host[:port]` origin (`ApplicationIdentity` / parsed URL origin) |
| `page` | Specific HTML document / Stage 30 page URL (`page_associations`) |
| `asset` | Specific JS/CSS/manifest bundle (`asset_associations`) |
| `api_endpoint` | OpenAPI spec, GraphQL, gRPC, WebSocket, or SSE endpoint (`endpoint_associations`) |
| `third_party_integration` | External analytics, monitoring, or SaaS auth SDK |
| `hosting_cdn` | CDN or PaaS edge attribution |

- **Origin Isolation Guarantee:** Distinct subdomains (`auth.stack.example.com`, `api.stack.example.com`, `stack.example.com`) and non-default ports are tracked as independent `application` buckets in `(app_origin, tech_id)` correlation so edge stacks never leak silently across sub-applications.
- **Query Filters:** Users can filter detections independently by `application`, `page`, `asset`, and `endpoint` across `TechIntelService.query_detections`, CLI `--application/--page/--asset/--endpoint`, REST API query params, and Dashboard V2 `#stage38FilterBar`.
