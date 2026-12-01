# ReconX Stage 37 — Application Identity & API Grouping

## 1. Origin & Boundary Isolation
`StageCommunicationIngestor.ensure_app` normalizes every application identity using `(scheme, punycode_idn_host, port)`:
- `https://app.example.com` vs `https://app.example.com:8443` remain **distinct** `ApplicationIdentity` records (`origin` difference preserved in `app_comm_applications` and `_add_rel_dedup`).
- Subdomains (`admin.example.com`, `app.example.com`, `portal.example.com`) maintain strict origin isolation.
- Internationalized domain names (`münchen.example`) normalize deterministically via `encode("idna").decode("ascii").lower()` -> `xn--mnchen-3ya.example`.

## 2. Application -> API Group Aggregation
When `enable_application_grouping=True`, `CommunicationRelationshipMatcher` builds `ApplicationApiGroupAssociation` records per `(app_id, api_group_name, backend_host)`:
- Reuses Stage 34 `ApiEndpointGroup.resource_noun` when correlated (`grp_users -> "users"`).
- Falls back cleanly to `ServiceCategory` (for third-party targets) or `endpoint_host`.
- Computes per-group distinct `endpoint_count`, `relationship_count`, average `confidence`, and `is_third_party` scope flag.
- Persists to `app_comm_group_associations` and exposes via `reconx app-comm groups` and `/sessions/{id}/groups`.
