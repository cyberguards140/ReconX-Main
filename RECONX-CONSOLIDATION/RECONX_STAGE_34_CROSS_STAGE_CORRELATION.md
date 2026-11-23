# ReconX Stage 34 — Cross-Stage Reconnaissance Correlation

## 1. Multi-Stage Ingestion Map
Stage 34 unifies API endpoint references originating across four preceding stages of the ReconX platform:

```
+------------------------------------+---------------------------------------------------+
| Preceding ReconX Stage             | Extracted Intelligence Ingested by Stage 34       |
+------------------------------------+---------------------------------------------------+
| Stage 33: JavaScript Endpoint      | AST-parsed endpoints (JsEndpointReference),       |
| Extraction Intelligence            | fetch/XHR/Axios calls, GraphQL operations, and   |
|                                    | WebSocket endpoints.                              |
+------------------------------------+---------------------------------------------------+
| Stage 25: Web Crawling             | Discovered crawler URLs (CrawlResult), dynamic    |
| & Resource Mapping                 | form action endpoints, and AJAX route targets.    |
+------------------------------------+---------------------------------------------------+
| Stage 27: Historical Archive       | Waybackurls & Common Crawl historical endpoint    |
| Intelligence                       | snapshots used for baseline temporal diffing.     |
+------------------------------------+---------------------------------------------------+
| Stage 24: HTTP Intelligence        | Live HTTP responses, observed status codes,       |
| & Response Analysis                | server banners, and content-type headers.         |
+------------------------------------+---------------------------------------------------+
```

## 2. Synthesis & Correlation Workflow
1. **Deduplication Matrix**: Endpoints extracted statically from JS (Stage 33) and discovered dynamically via crawling (Stage 25) are joined onto their canonical path and primary HTTP method.
2. **Method Reconciliation**: When Stage 33 provides a declared method (`POST`) and Stage 24 provides an observed status code (`200 OK`), Stage 34 reconciles both into a high-confidence entity.
3. **Temporal Drift Detection**: By comparing current endpoints with Stage 27 archives, Stage 34 detects zombie endpoints, deprecated API versions (`/v1` vs `/v2`), and unlinked microservices.
