# ReconX Stage 34 — Configuration Profile Report

## 1. Executive Summary
Stage 34 provides five operational execution profiles tailored to distinct engagement requirements, ranging from passive research to targeted verification.

## 2. Profiles Specification

### 1. `comprehensive_api_intelligence`
- **Objective**: Maximum visibility across all reconnaissance sources with heuristic method inference, parameter discovery, and service grouping.
- **Validation**: Disabled (`enable_validation=False`).
- **Sources Ingested**: Stage 33 JS, Stage 25 Crawl, Stage 27 Archives, Stage 24 HTTP Intel.
- **Max Endpoints**: 2,500.

### 2. `passive_api_discovery`
- **Objective**: Purely passive OSINT and client-side extraction without touching production servers.
- **Validation**: Disabled (`enable_validation=False`).
- **Sources Ingested**: Stage 33 JS, Stage 25 Crawl, Stage 27 Archives.
- **Max Endpoints**: 1,000.

### 3. `active_read_only_validation`
- **Objective**: API discovery combined with safe read-only (GET/HEAD) network reachability probing guarded by Anti-SSRF gates.
- **Validation**: Enabled (`enable_validation=True`).
- **Sources Ingested**: Stage 33 JS, Stage 25 Crawl, Stage 27 Archives, Stage 24 HTTP Intel.
- **Max Endpoints**: 500.

### 4. `rest_graphql_focused`
- **Objective**: Focused intelligence targeting modern single-page application backends (REST APIs and GraphQL schemas).
- **Validation**: Disabled (`enable_validation=False`).
- **Sources Ingested**: Stage 33 JS, Stage 25 Crawl, Stage 24 HTTP Intel.
- **Max Endpoints**: 1,500.

### 5. `minimal_api_audit`
- **Objective**: Rapid assessment of immediate application endpoints.
- **Validation**: Disabled (`enable_validation=False`).
- **Sources Ingested**: Stage 33 JS only.
- **Max Endpoints**: 200.
