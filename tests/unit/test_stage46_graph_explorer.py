"""
ReconX Stage 46 — Attack Surface Relationship Visualization & Interactive Graph Explorer Tests.

Covers:
- Multi-stage unified ingestion (Stage 43 + Stage 44 + Stage 7 + Stage 22) without duplication
- Non-color visual edge indicators, evidence trails & conflict visibility
- All 6 specialized domain projections (Domain Infra, Web App, Network, Technology, Infrastructure, Provenance)
- Bounded neighbor BFS expansion, direct vs multi-hop Path Explorer, controlled Clustering & 6 Layouts
- Stage 45 historical snapshot graph retrieval & before/after comparison overlay
- Personal saved views, non-evidential annotations, GraphML/CSV/JSON/MD/HTML exports
- 60-parameter Registry parity, omitted/OFF/ON semantics, locked guards, CLI, Stage 22 bridge & Dashboard V2 DOM parity
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import subprocess
import tempfile
import uuid
import xml.etree.ElementTree as ET

import pytest
from sqlalchemy import create_engine, text
from typer.testing import CliRunner

from reconx.cli.main import app as cli_app
from reconx.core.evolution import EvolutionRepository, HistoricalEvolutionService
from reconx.core.graph_explorer import (
    ClusterByMode,
    EdgeEvidenceState,
    GRAPH_EXPLORER_PROFILES,
    GraphAnnotation,
    GraphExplorerService,
    GraphFilterSpec,
    GraphLayoutType,
    GraphProjectionType,
    GraphVisualizationRepository,
    MANDATORY_GRAPH_GUARDS,
    SavedGraphView,
    get_stage46_parameter_schema,
    resolve_graph_config,
)
from reconx.core.parameters.registry import parameter_registry

ROOT = Path(__file__).resolve().parent.parent.parent


def _build_seeded_isolated_service(tmp_path: Path) -> tuple[GraphExplorerService, Dict[str, str]]:  # type: ignore[name-defined]
    db_file = tmp_path / f"viz_{uuid.uuid4().hex[:8]}.db"
    engine = create_engine(f"sqlite:///{db_file}")
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from migrations.versions.p400_34_stage43_universal_dedup_identity import upgrade as up43
    from migrations.versions.p400_35_stage44_cross_source_correlation import upgrade as up44
    from migrations.versions.p400_36_stage45_historical_comparison_evolution import upgrade as up45
    from migrations.versions.p400_37_stage46_graph_visualization_explorer import upgrade as up46

    with engine.begin() as conn:
        mc = MigrationContext.configure(conn)
        with Operations.context(mc):
            up43()
            up44()
            up45()
            up46()

        ts = "2026-05-01T10:00:00+00:00"
        # Seed Stage 43 canonical identities across A-E categories
        nodes_seed = [
            ("c_root", "root_domain", "example.org", "default"),
            ("c_sub", "subdomain", "app.example.org", "example.org"),
            ("c_ip", "ipv4", "203.0.113.50", "example.org"),
            ("c_asn", "asn", "AS64512", "example.org"),
            ("c_port", "port", "203.0.113.50:443", "example.org"),
            ("c_origin", "web_origin", "https://app.example.org", "example.org"),
            ("c_js", "js_asset", "https://app.example.org/main.js", "example.org"),
            ("c_api", "api_endpoint", "GET /api/v1/profile", "example.org"),
            ("c_tech", "technology", "React", "example.org"),
            ("c_cdn", "cdn_provider", "Cloudflare", "example.org"),
        ]
        for cid, etype, val, tscope in nodes_seed:
            conn.execute(
                text("""
                    INSERT INTO dedup_canonical_entities (
                        canonical_id, workspace_id, target_scope, entity_type, canonical_key,
                        canonical_value, display_value, normalized_attributes_json,
                        identity_confidence, first_observed_at, last_observed_at, updated_at
                    ) VALUES (:cid, 'ws_g1', :sc, :et, :val, :val, :val, '{}', 0.92, :ts, :ts, :ts)
                """),
                {"cid": cid, "sc": tscope, "et": etype, "val": val, "ts": ts},
            )

        # Seed Stage 44 relationships (direct, derived, inferred, conflicting)
        rels_seed = [
            ("rel_dom_sub", "c_root", "root_domain", "example.org", "c_sub", "subdomain", "app.example.org", "domain_has_subdomain", "directly_observed", 0.95, 0, "subfinder", "Subdomain enumerator"),
            ("rel_sub_ip", "c_sub", "subdomain", "app.example.org", "c_ip", "ipv4", "203.0.113.50", "hostname_resolves_to_ip", "directly_observed", 0.92, 0, "dnsx", "Live DNS A lookup"),
            ("rel_ip_asn", "c_ip", "ipv4", "203.0.113.50", "c_asn", "asn", "AS64512", "ip_belongs_to_asn", "source_reported", 0.88, 0, "rdap", "ASN RDAP record"),
            ("rel_ip_port", "c_ip", "ipv4", "203.0.113.50", "c_port", "port", "203.0.113.50:443", "ip_exposes_observed_service", "directly_observed", 0.90, 0, "nmap", "TCP 443 open"),
            ("rel_sub_ori", "c_sub", "subdomain", "app.example.org", "c_origin", "web_origin", "https://app.example.org", "hostname_serves_web_origin", "directly_observed", 0.94, 0, "httpx", "HTTPX probe 200"),
            ("rel_ori_js", "c_origin", "web_origin", "https://app.example.org", "c_js", "js_asset", "https://app.example.org/main.js", "page_loads_js_asset", "derived", 0.85, 0, "katana", "Crawled script tag"),
            ("rel_js_api", "c_js", "js_asset", "https://app.example.org/main.js", "c_api", "api_endpoint", "GET /api/v1/profile", "asset_references_api_endpoint", "inferred", 0.68, 0, "js_endpoints", "Regex/AST route extraction"),
            ("rel_ori_tech", "c_origin", "web_origin", "https://app.example.org", "c_tech", "technology", "React", "application_uses_technology", "directly_observed", 0.82, 0, "tech_intel", "Runtime global fingerprint"),
            ("rel_sub_cdn", "c_sub", "subdomain", "app.example.org", "c_cdn", "cdn_provider", "Cloudflare", "domain_uses_cdn", "conflicting", 0.55, 1, "infra_intel", "Conflicting CDN vs origin header"),
        ]
        for rid, sc, sety, sval, tc, tety, tval, rt, ep, conf, hconf, stool, expl in rels_seed:
            conn.execute(
                text("""
                    INSERT INTO corr_relationships (
                        relationship_id, workspace_id, target_scope, source_canonical_id, source_entity_type,
                        source_value, target_canonical_id, target_entity_type, target_value,
                        relationship_type, direction, context_key, epistemic_class, confidence_score,
                        confidence_label, relationship_state, historical_status, independent_source_count,
                        observation_count, evidence_count, has_conflicts, ownership_implied, is_tool_ecosystem,
                        rule_id, rule_version, source_tools_json, explanation, first_observed_at,
                        last_observed_at, assessed_at
                    ) VALUES (
                        :rid, 'ws_g1', 'example.org', :sc, :sety, :sval, :tc, :tety, :tval,
                        :rt, 'directed', '', :ep, :conf, 'high', 'active', 'active', 1, 1, 1, :hc,
                        0, 0, 'rule_demo', '44.1', :st, :expl, :ts, :ts, :ts
                    )
                """),
                {
                    "rid": rid, "sc": sc, "sety": sety, "sval": sval, "tc": tc, "tety": tety, "tval": tval,
                    "rt": rt, "ep": ep, "conf": conf, "hc": hconf, "st": json.dumps([stool]), "expl": expl, "ts": ts,
                },
            )
        conn.execute(
            text("""
                INSERT INTO corr_relationship_evidence (
                    rel_ev_id, relationship_id, workspace_id, obs_id, source_stage, source_tool,
                    upstream_origin, directness, reliability, evidence_ref, summary, observed_at, recorded_at
                ) VALUES ('rev_1', 'rel_sub_ip', 'ws_g1', 'obs_1', 'stage13', 'dnsx', 'live_dns', 'directly_observed', 0.92, 'dnsx:1', 'A record 203.0.113.50', :ts, :ts)
            """),
            {"ts": ts},
        )
        conn.execute(
            text("""
                INSERT INTO corr_conflicts (
                    conflict_id, workspace_id, target_scope, relationship_id, conflict_kind, conflicting_field,
                    sources_json, potential_explanations_json, resolution_state, created_at, updated_at
                ) VALUES ('cf_cdn_1', 'ws_g1', 'example.org', 'rel_sub_cdn', 'edge_header_mismatch', 'cdn_provider', '["httpx","dnsx"]', '["Edge proxy or origin leak"]', 'open', :ts, :ts)
            """),
            {"ts": ts},
        )

    # Also create two Stage 45 snapshots + comparison for historical graph visualization tests
    s45 = HistoricalEvolutionService(repository=EvolutionRepository(engine=engine))
    t0 = datetime(2026, 4, 20, tzinfo=timezone.utc)
    t1 = t0 + timedelta(days=2)
    sb = s45.create_snapshot(
        workspace_id="ws_g1",
        target_scope="example.org",
        entities=[
            {"canonical_id": "c_root", "entity_type": "root_domain", "canonical_value": "example.org"},
            {"canonical_id": "c_legacy", "entity_type": "port", "canonical_value": "203.0.113.50:8080", "source_tools": ["nmap"]},
        ],
        relationships=[
            {"relationship_id": "rel_dom_sub", "source_canonical_id": "c_root", "source_value": "example.org", "target_canonical_id": "c_legacy", "target_value": "203.0.113.50:8080", "relationship_type": "ip_exposes_observed_service"},
        ],
        collection_started_at=t0,
        collection_ended_at=t0,
    )
    sc = s45.create_snapshot(
        workspace_id="ws_g1",
        target_scope="example.org",
        entities=[
            {"canonical_id": "c_root", "entity_type": "root_domain", "canonical_value": "example.org"},
            {"canonical_id": "c_sub", "entity_type": "subdomain", "canonical_value": "app.example.org"},
        ],
        relationships=[
            {"relationship_id": "rel_dom_sub", "source_canonical_id": "c_root", "source_value": "example.org", "target_canonical_id": "c_sub", "target_value": "app.example.org", "relationship_type": "domain_has_subdomain"},
        ],
        collection_started_at=t1,
        collection_ended_at=t1,
    )
    cmp_res = s45.compare_snapshots(workspace_id="ws_g1", baseline_snapshot_id=sb.snapshot_id, current_snapshot_id=sc.snapshot_id)

    repo = GraphVisualizationRepository(engine=engine)
    return GraphExplorerService(repository=repo), {
        "sb": sb.snapshot_id,
        "sc": sc.snapshot_id,
        "cmp": cmp_res["comparison"]["comparison_id"],
    }


def test_unified_graph_evidence_trails_non_color_cues_and_projections(tmp_path: Path):
    svc, _ = _build_seeded_isolated_service(tmp_path)
    ov = svc.get_overview(workspace_id="ws_g1")
    assert ov["graph_nodes"] == 10
    assert ov["relationships"] == 9
    assert ov["inferred_relationships"] == 1
    assert ov["conflicting_relationships"] == 1

    # Non-color visual cues distinguish direct, inferred, derived, conflicting edges cleanly
    full = svc.query_graph(workspace_id="ws_g1")
    edges_by_id = {e["relationship_id"]: e for e in full["edges"]}
    assert edges_by_id["rel_sub_ip"]["line_style"] == "solid"
    assert edges_by_id["rel_sub_ip"]["visual_badge"] == "[DIRECT]"
    assert edges_by_id["rel_js_api"]["line_style"] == "dotted"
    assert edges_by_id["rel_js_api"]["visual_badge"] == "[INFERRED]"
    assert edges_by_id["rel_sub_cdn"]["line_style"] == "double_wave"
    assert edges_by_id["rel_sub_cdn"]["visual_badge"] == "[CONFLICT!]"

    # Inspect edge exposes real supporting evidence & conflict trail
    e_ip = svc.inspect_edge("rel_sub_ip", workspace_id="ws_g1")
    assert len(e_ip["evidence_trail"]["supporting_observations"]) == 1
    e_cdn = svc.inspect_edge("rel_sub_cdn", workspace_id="ws_g1")
    assert len(e_cdn["evidence_trail"]["contradictory_observations"]) == 1

    # Specialized domain projections slice unified graph cleanly
    dom = svc.query_graph(workspace_id="ws_g1", explicit_overrides={"projection": "domain_infrastructure"})
    assert any(e["relationship_id"] == "rel_sub_ip" for e in dom["edges"])
    assert all(e["relationship_id"] != "rel_js_api" for e in dom["edges"])

    web = svc.query_graph(workspace_id="ws_g1", explicit_overrides={"projection": "web_application"})
    assert any(e["relationship_id"] == "rel_js_api" for e in web["edges"])

    infra = svc.query_graph(workspace_id="ws_g1", explicit_overrides={"projection": "infrastructure"})
    assert any("do not establish origin host IP or corporate ownership" in w for w in infra["warnings"])

    prov = svc.query_graph(workspace_id="ws_g1", explicit_overrides={"projection": "intelligence_provenance"})
    assert any(n["entity_type"] == "recon_tool" for n in prov["nodes"])

    val = svc.validate_graph_consistency(workspace_id="ws_g1", target_scope="example.org")
    assert val["valid"] is True
    assert val["orphan_edges_count"] == 0


def test_traversal_paths_clustering_layouts_and_historical_integration(tmp_path: Path):
    svc, hist = _build_seeded_isolated_service(tmp_path)

    # Bounded BFS expansion from seed
    n1 = svc.query_graph(
        workspace_id="ws_g1",
        filter_spec=GraphFilterSpec(workspace_id="ws_g1", seed_id="c_root", max_depth=1, max_nodes=25),
    )
    assert {n["graph_id"] for n in n1["nodes"]} == {"c_root", "c_sub"}

    # Truncation honored cleanly
    trunc = svc.query_graph(workspace_id="ws_g1", explicit_overrides={"max_nodes": 3, "max_edges": 3})
    assert trunc["nodes_count"] <= 3
    assert trunc["truncated"] is True

    # Relationship Path Explorer: 1-hop direct vs multi-hop path c_root -> c_sub -> c_origin -> c_js -> c_api
    p_direct = svc.find_paths(source_id="c_root", target_id="c_sub", workspace_id="ws_g1", max_depth=3)
    assert p_direct["paths_found"] >= 1
    assert p_direct["paths"][0]["is_direct"] is True

    p_multi = svc.find_paths(source_id="c_root", target_id="c_api", workspace_id="ws_g1", max_depth=5)
    assert p_multi["paths_found"] >= 1
    assert p_multi["paths"][0]["is_direct"] is False
    assert p_multi["paths"][0]["path_length"] == 4
    assert "does NOT establish ownership" in p_multi["paths"][0]["reachability_note"]

    # Clustering preserves canonical IDs without merging nodes
    cl = svc.query_graph(workspace_id="ws_g1", explicit_overrides={"cluster_by": "root_domain", "enable_clustering": True})
    assert cl["clusters_count"] >= 1
    assert cl["nodes_count"] == 10

    # All 6 layouts yield deterministic non-null presentation coordinates
    for lay in GraphLayoutType:
        lr = svc.query_graph(workspace_id="ws_g1", explicit_overrides={"layout": lay.value})
        assert all(n["x"] is not None and n["y"] is not None for n in lr["nodes"])

    # Stage 45 Historical Snapshot Graph & Delta Overlay
    hg = svc.get_historical_graph(snapshot_id=hist["sb"], workspace_id="ws_g1")
    assert hg["nodes_count"] == 2
    hc = svc.compare_historical_graphs(workspace_id="ws_g1", comparison_id=hist["cmp"])
    assert len(hc["graph_delta"]["added_nodes"]) == 1
    assert len(hc["graph_delta"]["no_longer_observed_nodes"]) == 1
    assert "never marked as deleted" in hc["note"]


def test_saved_views_annotations_exports_registry_cli_bridge_and_dashboard_v2(tmp_path: Path, monkeypatch):
    svc, _ = _build_seeded_isolated_service(tmp_path)

    # Saved views & non-evidential annotations preserve underlying intelligence
    sv = svc.save_view(SavedGraphView(
        workspace_id="ws_g1", target_scope="example.org", view_name="API Drift Focus", projection="web_application", layout="layered"
    ))
    assert len(svc.list_views(workspace_id="ws_g1")) == 1
    assert svc.get_view(sv.view_id, workspace_id="ws_g1").view_name == "API Drift Focus"

    ann = svc.add_annotation(GraphAnnotation(
        workspace_id="ws_g1", target_scope="example.org", target_kind="edge", target_ref_id="rel_js_api", note_text="Verify dynamic JS caller", tag="review"
    ))
    edge_detail = svc.inspect_edge("rel_js_api", workspace_id="ws_g1")
    assert len(edge_detail["annotations"]) == 1
    assert edge_detail["edge"]["confidence_score"] == 0.68  # Immutable!
    assert svc.delete_annotation(ann.ann_id, workspace_id="ws_g1") is True
    assert svc.delete_view(sv.view_id, workspace_id="ws_g1") is True

    # GraphML valid XML structure + CSV/JSON/Markdown/HTML exports
    gml = svc.export_graph(workspace_id="ws_g1", fmt="graphml")
    xml_root = ET.fromstring(gml)
    assert xml_root.tag.endswith("graphml")
    assert len(xml_root.findall(".//{http://graphml.graphdrawing.org/xmlns}node")) == 10
    assert len(xml_root.findall(".//{http://graphml.graphdrawing.org/xmlns}edge")) == 9

    for fmt in ("json", "csv_nodes", "csv_edges", "markdown", "html"):
        blob = svc.export_graph(workspace_id="ws_g1", fmt=fmt)
        assert len(blob) > 50

    # Universal Parameter Registry + Omitted vs Explicit OFF vs ON + Mandatory Guards
    schema = parameter_registry.get_schema("graph_explorer")
    assert schema is not None
    assert schema.total_parameters == 60
    assert schema.boolean_count == 39
    assert schema.non_boolean_count == 21
    assert schema.unsupported_count == 0
    assert len(GRAPH_EXPLORER_PROFILES) == 5
    assert len(MANDATORY_GRAPH_GUARDS) == 5

    cfg_def, flags_def, _ = resolve_graph_config()
    assert cfg_def.show_non_color_indicators is True
    assert flags_def["show_non_color_indicators"].source == "system_default"

    q_no_labels = svc.query_graph(workspace_id="ws_g1", explicit_overrides={"show_node_labels": False, "show_non_color_indicators": False})
    assert all(n["display_label"] == "" for n in q_no_labels["nodes"])
    assert all(e["visual_badge"] == "" for e in q_no_labels["edges"])

    with pytest.raises(ValueError, match="explicitly disabled"):
        svc.export_graph(workspace_id="ws_g1", fmt="graphml", explicit_overrides={"output_graphml": False})
    with pytest.raises(ValueError, match="Mandatory safety guard"):
        resolve_graph_config(explicit_overrides={"forbid_active_network_fetching": False})

    # CLI parity + Stage 22 topology bridge
    monkeypatch.setattr("reconx.cli.graph_explorer.graph_explorer_service", svc)
    monkeypatch.setattr("reconx.core.graph_explorer.graph_explorer_service", svc)
    runner = CliRunner()
    for args in (
        ["graph", "profiles", "--json-out"],
        ["graph", "overview", "-w", "ws_g1", "--json-out"],
        ["graph", "stats", "-w", "ws_g1", "--json-out"],
        ["graph", "query", "-w", "ws_g1", "--projection", "web_application", "--set", "max_nodes=50", "--json-out"],
        ["graph", "search", "app.example.org", "-w", "ws_g1", "--json-out"],
        ["graph", "inspect-node", "c_sub", "-w", "ws_g1", "--json-out"],
        ["graph", "inspect-edge", "rel_sub_ip", "-w", "ws_g1", "--json-out"],
        ["graph", "neighbors", "c_root", "-w", "ws_g1", "--depth", "2", "--json-out"],
        ["graph", "paths", "c_root", "c_api", "-w", "ws_g1", "--depth", "5", "--json-out"],
        ["graph", "history", "-w", "ws_g1", "--json-out"],
        ["graph", "validate", "-w", "ws_g1", "--json-out"],
        ["graph", "export", "-w", "ws_g1", "--fmt", "graphml"],
        ["topology", "explorer-bridge", "example.org", "-w", "ws_g1", "--json"],
    ):
        res = runner.invoke(cli_app, args)
        assert res.exit_code == 0, f"{args} failed: {res.stdout} {res.exception}"

    # Dashboard V2 DOM, 60-param catalog parity, and JS syntax check
    dash = (ROOT / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html").read_text(encoding="utf-8")
    for dom_id in ("view-graph", "attackSurfaceCanvas", "graphNodeInspector", "graphEdgeInspector", "stage46Workbench"):
        assert f'id="{dom_id}"' in dash
    m = re.search(r"const TOOL_PARAMETER_CATALOG = (\{.*?\});\s*$", dash, flags=re.MULTILINE)
    assert m is not None
    cat = json.loads(m.group(1))
    gcat = cat["graph_explorer"]
    assert gcat["total_parameters"] == schema.total_parameters
    assert gcat["boolean_count"] == schema.boolean_count
    assert {p["id"].split(".", 1)[1] for p in gcat["parameters"]} == set(schema.parameters.keys())
    for g in MANDATORY_GRAPH_GUARDS:
        assert f"'graph_explorer.{g}'" in dash

    scripts = re.findall(r"<script(?:\s+[^>]*)?>(.*?)</script>", dash, flags=re.DOTALL | re.IGNORECASE)
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as tf:
        tf.write("\n".join(scripts))
        fname = tf.name
    try:
        nres = subprocess.run(["node", "--check", fname], capture_output=True, text=True)
        assert nres.returncode == 0, nres.stderr
    finally:
        Path(fname).unlink(missing_ok=True)
