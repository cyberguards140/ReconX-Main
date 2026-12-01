# STAGE 44 — Rule Registry Inventory

Default rule catalogue (`13` registered, versioned `44.1.0` rules persisted in `corr_rules` & `corr_rule_versions`):

| Rule ID | Category | Primary Output Relationship | Cost | Base Conf |
|---|---|---|---|---:|
| `rule:exact_identity_provider` | `exact_identity_relationship` | `entity_reported_by_provider` | low | 0.80 |
| `rule:direct_tool_evidence` | `direct_observation_relationship` | `obs_produced_by_tool` | low | 0.95 |
| `rule:dns_subdomain_hierarchy` | `dns_derived_relationship` | `domain_has_subdomain` (+ DNS/CT edges) | low | 0.92 |
| `rule:dns_shared_infrastructure` | `cross_source_corroboration` | `hostname_shares_ip` / `hostname_shares_nameserver` | low | 0.72 |
| `rule:net_ip_asn_cidr_service` | `network_derived_relationship` | `ip_belongs_to_cidr` (+ ASN/service/TLS) | low | 0.90 |
| `rule:web_origin_app_redirect` | `http_derived_relationship` | `hostname_serves_web_origin` (+ app/page/redirect) | low | 0.88 |
| `rule:js_asset_callsite_correlator` | `javascript_derived_relationship` | `asset_references_api_endpoint` (+ client/call site) | low | 0.87 |
| `rule:api_inventory_schema_params` | `api_derived_relationship` | `endpoint_documented_by_schema` (+ param/group/comm) | low | 0.90 |
| `rule:tech_product_vendor_lifecycle` | `technology_derived_relationship` | `application_uses_technology` (+ vendor/ver/lifecycle) | low | 0.84 |
| `rule:infra_cdn_waf_proxy_hosting` | `infrastructure_derived_relationship` | `domain_uses_cdn` (+ WAF/proxy/hosting) | low | 0.86 |
| `rule:ext_provider_corroboration` | `external_provider_correlation` | `provider_obs_corroborates_obs` / `conflicts_with_obs` | low | 0.78 |
| `rule:historical_temporal_evaluator` | `historical_relationship` | `evidence_supports_relationship` | low | 0.90 |
| `rule:conflict_and_inconsistency_guard` | `conflict_detection` | `provider_obs_conflicts_with_obs` | low | 0.85 |

Rule enablement toggles persist across restarts in SQLite (`POST /api/v1/correlation/rules/{rule_id}/configure`, CLI `reconx correlation rules`).
