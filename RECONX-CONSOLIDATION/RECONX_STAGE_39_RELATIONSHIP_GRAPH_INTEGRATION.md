# ReconX Stage 39 — Relationship Graph Integration Report

**Source:** [graph.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/graph.py), [service.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/service.py#L353-L403)

## 1. Stage 22 `topology_service` Projections (Zero Enum Modification)
`InfraGraphAdapter.project(session)` projects deduplicated, resource-capped nodes (`max_graph_nodes=400`, `max_graph_edges=1200`) and edges (`edge_s39_*`) onto the canonical Stage 22 graph using ONLY existing members of the `37`-value `TopologyRelationshipType` enum:
- `DOMAIN -> CDN` (`HOSTNAME_USES_CDN`)
- `DOMAIN -> DNS_PROVIDER` (`DEPENDS_ON_DNS_PROVIDER`)
- `DOMAIN -> HOSTING/CLOUD` (`IP_USES_CLOUD_PROVIDER`)
- `APPLICATION -> INFRA` (`DEPENDS_ON_CDN` / `SERVICE_USES_PRODUCT`)
- `DOMAIN -> CNAME` (`HOSTNAME_ALIASES_CNAME`)
- `DOMAIN -> IP` (`HOSTNAME_RESOLVES_TO_IPV4` / `IPV6`) and `IP -> ASN` (`IP_IN_ASN`)
- `DOMAIN -> CERTIFICATE` (`SERVICE_PRESENTS_CERT`)

## 2. Verification & Limitations
- Verified in `test_stage39_multi_stage_reuse_and_conservative_origin_edge` (`assert len(list(TopologyRelationshipType)) == 37`, nodes >= 3, edges >= 2) and `test_stage39_cli_authenticated_api_and_dashboard_v2` (`/graph` & CLI `graph`).
- Dashboard V2 `Open Graph View` links cleanly to `#tab-graph` (`loadAttackSurfaceGraph()`).
- Bounded neighborhood queries (`seed_id`, `max_depth<=8`) avoid graph explosion on large scopes.
