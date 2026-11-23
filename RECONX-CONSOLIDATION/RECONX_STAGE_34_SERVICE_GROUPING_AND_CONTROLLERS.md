# ReconX Stage 34 — Logical Service Grouping & Resource Controllers

## 1. Overview
Large-scale web applications and microservices often expose hundreds or thousands of individual API endpoints. Presenting these endpoints as a flat list obscures the application architecture. `EndpointGroupManager` clusters endpoints into logical service groups based on origin, versioning prefixes, resource controller nouns, and architectural style.

## 2. Grouping Dimensions
Each `ApiEndpointGroup` is partitioned along four orthogonal dimensions:
1. **Base URL / Origin**: Distinct scheme, host, and port (e.g. `https://api.target.com`, `https://auth.target.com`).
2. **API Version Prefix**: Detected versioning markers (e.g. `v1`, `v2.1`, `2024-01-01`, or `unversioned`).
3. **Resource Controller Noun**: The primary entity noun extracted from the URI path (e.g. `users`, `products`, `orders`, `billing`, `auth`).
4. **Architectural Style**: RESTful, GraphQL, RPC (JSON/XML), WebSocket, or OpenAPI Spec.

## 3. Deterministic Group Identification
Group IDs are computed deterministically using SHA-256 over `{session_id}:{base_url}:{version_prefix}:{resource_noun}:{style}` formatted as `grp_<hash12>`.

## 4. Aggregate Metrics Computed per Group
- `total_endpoints`: Total unique endpoints assigned to the group.
- `methods_present`: Sorted list of all HTTP methods declared or observed in the group.
- `parameters_count`: Count of distinct parameter names identified across all endpoints in the group.
- `auth_percentage`: Proportion of endpoints in the group requiring authentication credentials.
- `endpoint_ids`: Direct foreign key references to member `ApiEndpoint` entities.
