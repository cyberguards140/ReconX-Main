# STAGE 45 — Attribute-Level Change Detection

**Stage:** Stage 45 — Historical Asset Comparison, Change Detection & Attack Surface Evolution Intelligence  
**Date:** 2026-11-29  
**Engine Version:** `45.1.0`  
**Alembic Head:** `p400_36` (`15` `hist_*` tables)  

---

## 8 Registered Comparison Rules

| Rule ID | Entity Category | Attribute | Mode | Normalizer |
|---|---|---|---|---|
| `attr:dns.record_value` | `dns_record` | `record_value` | `semantic_set` | `dns_rdata_norm` |
| `attr:dns.ttl` | `dns_record` | `ttl` | `numeric_threshold` | `int_seconds` |
| `attr:net.ip_port_proto` | `network_service` | `service_tuple` | `semantic_tuple` | `rfc5952_port_proto` |
| `attr:web.http_metadata` | `web_page` | `http_status` | `semantic_http` | `http_meta_norm` |
| `attr:content.sha256_hash` | `js_asset` | `content_hash` | `content_hash` | `sha256_hex` |
| `attr:api.endpoint_schema` | `api_endpoint` | `schema_hash` | `semantic_json` | `canonical_param_set` |
| `attr:tech.version_lifecycle` | `technology` | `version` | `version_semantic` | `pep440_semver_preserve` |
| `attr:infra.edge_cert` | `infrastructure` | `cert_fingerprint` | `semantic_infra` | `infra_provider_norm` |
