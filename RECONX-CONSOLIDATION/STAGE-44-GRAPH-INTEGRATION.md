# STAGE 44 — Relationship Graph Integration

Implemented in [graph_bridge.py](file:///data/home/Downloads/ReconX/src/reconx/core/correlation/graph_bridge.py) and [topology/service.py](file:///data/home/Downloads/ReconX/src/reconx/core/topology/service.py):
- Reuses Stage 43 canonical entity IDs and extends Stage 22 (`TopologyNode`, `TopologyEdge`, `correlate_stage22_topology`) & Stage 7 (`AttackSurfaceGraph.sync_to_stage7_attack_surface`) without introducing a competing graph DB.
- Prevents equivalent edge duplication while keeping semantically distinct relationship types separate.
- Enforces hard graph traversal bounds (`max_depth` clamped `1..5`, `max_nodes <= 500`, `max_edges <= 1500`) and keeps tool-ecosystem edges (`is_tool_ecosystem = True`) segregated unless explicitly requested (`include_tool_ecosystem = True`).
