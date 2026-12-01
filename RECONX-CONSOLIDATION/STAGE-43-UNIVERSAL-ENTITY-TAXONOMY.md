# STAGE 43 — Universal Intelligence Entity Taxonomy (`71` Entity Types)

**Definition Authority:** `DedupEntityType` Enum in [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/deduplication/models.py)

Stage 43 covers **all 71 reconnaissance, infrastructure, web, JavaScript/API, technology, provider, tool-health, and evidence/history entity types** across ReconX:

| Domain Family | Entity Types (`71` Total) |
|---|---|
| **Domain & DNS (`11`)** | `root_domain`, `subdomain`, `hostname`, `fqdn`, `dns_record`, `nameserver`, `mx_record`, `txt_record`, `caa_record`, `cert_domain_ref`, `dns_observation` |
| **Network & Service (`10`)** | `ipv4`, `ipv6`, `cidr`, `asn`, `as_org`, `port`, `network_service`, `service_banner`, `protocol`, `network_observation` |
| **Web & Origin (`12`)** | `url`, `web_origin`, `web_host`, `web_port`, `web_path`, `query_param`, `http_resource`, `web_page`, `redirect_observation`, `static_asset`, `historical_url`, `vhost` |
| **JS & API Intelligence (`14`)** | `js_asset`, `source_map`, `script_bundle`, `frontend_app`, `app_page`, `api_endpoint`, `api_group`, `api_schema`, `api_operation`, `parameter_def`, `graphql_ref`, `websocket_endpoint`, `eventsource_ref`, `frontend_call_site` |
| **Technology & Infra (`10`)** | `technology`, `product`, `vendor`, `software_version`, `lifecycle_record`, `waf_product`, `cdn_provider`, `hosting_provider`, `reverse_proxy`, `infra_observation` |
| **External Providers & Tools (`9`)** | `provider_identity`, `provider_observation`, `external_source_record`, `tool_identity`, `executable_identity`, `tool_version`, `adapter_identity`, `health_check_record`, `dependency_identity` |
| **Evidence & History (`5`)** | `evidence_artifact`, `source_reference`, `scan_observation`, `historical_record`, `relationship_record` |

Aliases resolve common legacy Stage 7 strings (`domain -> hostname`, `ip -> ipv4`, `endpoint -> api_endpoint`, `js -> js_asset`, `tech -> technology`) cleanly via `_norm_entity_type(...)` without creating duplicate entity classes.
