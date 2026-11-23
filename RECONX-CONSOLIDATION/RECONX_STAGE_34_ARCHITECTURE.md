# ReconX Stage 34 — Subsystem Architecture
### API Endpoint Intelligence & Service Grouping

## 1. Architectural Overview
The API Endpoint Intelligence subsystem resides under `reconx.core.api_intelligence` and operates as a unified intelligence aggregation and analysis layer.

```
+-----------------------------------------------------------------------------------+
|                            Reconnaissance Data Sources                            |
|  [Stage 33 JS AST]  [Stage 25 Crawl]  [Stage 27 Archives]  [Stage 24 HTTP Intel]  |
+-----------------------------------------+-----------------------------------------+
                                          |
                                          v
+-----------------------------------------------------------------------------------+
|                        Stage 34 API Intelligence Pipeline                         |
|                                                                                   |
|  1. Ingestion & Raw URL Parsing                                                   |
|  2. Canonical Normalization (CanonicalEndpointNormalizer)                         |
|     - Protocol & host lowercase, Punycode/IDN, default port stripping            |
|     - Slash collapsing, dot resolution, placeholder formatting ({id})            |
|     - Query sorting and sensitive token redaction ([REDACTED])                    |
|  3. Classification & Entity Extraction                                            |
|     - Architectural Style (REST, GraphQL, RPC, WS, SSE, OpenAPI)                  |
|     - Functional Category (REST API, Auth Route, Health Check, File, etc.)        |
|     - Version Prefix (/v1, /v2, /2024-01-01) & Resource Controller Noun          |
|  4. Method Inference Engine (MethodInferenceEngine)                               |
|     - Declared, Observed, and Heuristically Inferred HTTP methods                 |
|  5. Logical Service Grouping (EndpointGroupManager)                               |
|     - Cluster by Origin, Version Prefix, Resource Noun, and Style                 |
|     - Compute Aggregate Statistics & Auth Percentages                             |
|  6. Safe Read-Only Validator with Anti-SSRF Gates (SafeEndpointValidator)         |
|     - Strictly Optional (disabled by default)                                     |
|     - Pre-request DNS resolution verification                                     |
|     - Blocks RFC1918 private IPs, loopback, link-local, cloud metadata           |
|     - Strictly read-only GET / HEAD probing; zero unsafe write methods            |
|  7. Temporal Diff Tracker (ApiTemporalDiffTracker)                                |
|     - Delta detection against prior sessions and archive baselines                |
+-----------------------------------------+-----------------------------------------+
                                          |
          +-------------------------------+-------------------------------+
          |                               |                               |
          v                               v                               v
+-------------------+           +-------------------+           +-------------------+
| SQLite (p400_25)  |           | Typer CLI         |           | FastAPI REST API  |
| 5 Tables Indexed  |           | reconx api-intel  |           | /api/v1/api-intel |
+-------------------+           +-------------------+           +-------------------+
```

## 2. Component Structure
- `models.py`: Strongly-typed Pydantic V2 domain models and status enums.
- `normalizer.py`: URL, path, placeholder, and query string canonicalization.
- `methods.py`: Method inference rules, REST idioms, and safe method enforcement.
- `grouping.py`: Logical clustering by service origin, version, and noun.
- `validator.py`: Safe read-only GET/HEAD validation with Anti-SSRF gates.
- `history.py`: Temporal diffing and change tracking between sessions.
- `catalogue.py`: Operational execution profiles and universal parameter schemas.
- `service.py`: Central singleton orchestrator and multi-format exporters.
