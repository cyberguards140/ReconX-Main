# ReconX Stage 34 — Method Inference and Detection Engine

## 1. Overview
In modern web applications, client-side code and API specifications do not always explicitly declare HTTP methods alongside endpoint paths. `MethodInferenceEngine` implements heuristic classification rules to infer likely HTTP methods while preserving strict provenance distinction between declared, observed, and inferred methods.

## 2. Provenance Taxonomy
1. **Declared (`DECLARED`)**: Explicitly defined in an AST HTTP client call (e.g. `axios.post()`, `fetch(url, {method: 'DELETE'})`) or OpenAPI specification.
2. **Observed (`OBSERVED`)**: Directly captured from live HTTP traffic or web crawler responses during active reconnaissance stages.
3. **Inferred (`INFERRED`)**: Heuristically deduced from RESTful URI patterns, path action verbs, and API architectural conventions.
4. **Default Safe (`DEFAULT_SAFE`)**: Safe read-only default (`GET`/`HEAD`) assigned when no other indicator exists.

## 3. Heuristic Inference Rules
- **GraphQL Endpoints (`/graphql`)**: Inferred as `POST`, `GET`.
- **Destructive Verbs (`/delete`, `/remove`, `/destroy`, `/cancel`)**: Inferred as `DELETE`, `POST`.
- **Creation Verbs (`/create`, `/add`, `/insert`, `/register`, `/upload`)**: Inferred as `POST`.
- **Mutation Verbs (`/update`, `/edit`, `/modify`, `/patch`, `/save`)**: Inferred as `PUT`, `PATCH`, `POST`.
- **Query / Retrieval Verbs (`/search`, `/query`, `/find`, `/list`, `/get`, `/export`)**: Inferred as `GET`.
- **RESTful Parameterized Member (`/items/{id}`)**: Inferred as `GET` (read), `PUT` (replace), `PATCH` (update), `DELETE` (remove).
- **RESTful Collection (`/items`)**: Inferred as `GET` (list), `POST` (create).

## 4. Pure Reconnaissance Boundary Enforcement
Under the pure reconnaissance operating model, active network probing must NEVER execute state-changing or destructive methods (`POST`, `PUT`, `DELETE`, `PATCH`). The engine provides `is_safe_for_validation(method)` which returns `True` strictly for `GET` and `HEAD`. Any endpoint configured for network validation is restricted to safe read-only methods.
