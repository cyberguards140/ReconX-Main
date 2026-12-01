# ReconX Stage 38 — Stage 22 Relationship Graph Integration

## 1. Reusing Stage 22 Without Modifying Fixed Schema Constraints

Implemented in `src/reconx/core/tech_intel/graph.py` (`TechnologyGraphAdapter`):

- **Fixed Enum Invariance:** `TopologyRelationshipType` retains all **37** pre-existing members unchanged (verified via `assert len(list(TopologyRelationshipType)) == 37` in `test_stage38_multistage_integration_stages_17_to_37`).
- **Node Types Projected (prefixed `tech_*` for clean isolation):**
  - `APPLICATION` (`tech_app:<sha>`)
  - `TECHNOLOGY` (`tech_node:<tech_id>`, labeled `"<name> (<version>)"`, `scope="OUT_OF_SCOPE"` if third-party else `"IN_SCOPE"`)
  - `VENDOR` (`tech_vendor:<sha>`)
  - `TECH_VERSION` (`tech_ver:<tech_id>@<ver>`)
  - `PAGE` (`tech_page:<sha>`)
  - `ASSET` (`tech_asset:<sha>`)
  - `TECH_EVIDENCE` (`tech_ev:<ev_id>`)
- **Edge Mapping Onto Stage 22 Relationships (`edge_s38_*`, metadata `relation` tag):**
  - App -> CDN/Hosting: `HOSTNAME_USES_CDN` (`APP_TO_HOSTING_CDN`)
  - App / Page / Asset -> Tech: `SERVICE_USES_PRODUCT` (`APP_TO_TECHNOLOGY` / `APP_TO_THIRD_PARTY_INTEGRATION` / `PAGE_TO_TECH` / `ASSET_TO_TECH`)
  - Tech -> Vendor: `HOST_RUNS_SERVICE` (`TECH_TO_VENDOR`)
  - Tech -> Version: `SERVICE_HAS_VERSION` (`TECH_TO_VERSION`)
  - Tech -> Evidence: `SUBDOMAIN_TO_HOSTNAME` (`TECH_TO_EVIDENCE`)
- **Bounded Traversal & UI Bridge:** Enforces `max_graph_nodes` (default `400`, API cap `1,000`), `max_graph_edges` (default `1,000`, API cap `2,500`), and `max_traversal_depth` (`1..8`, default `4`). Integrated with existing Dashboard V2 `#tab-graph` (`openStage38InGraphTab()`).
