"""
ReconX Stage 46 — Security, Scope Isolation, RBAC, Export Safety & Large-Graph Benchmarks.
"""

from __future__ import annotations

import json
from pathlib import Path
import time
import tracemalloc
import uuid
import xml.etree.ElementTree as ET

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, text

from reconx.api.main import app as fastapi_app
from reconx.core.database.models import User
from reconx.core.graph_explorer import (
    GraphAnnotation,
    GraphExplorerService,
    GraphFilterSpec,
    GraphProjectionType,
    GraphVisualizationRepository,
    SavedGraphView,
)
from reconx.core.graph_explorer.security import validate_safe_export_path


def _iso_viz_service(tmp_path: Path) -> GraphExplorerService:
    db_file = tmp_path / f"viz_sec_{uuid.uuid4().hex[:8]}.db"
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
    return GraphExplorerService(repository=GraphVisualizationRepository(engine=engine))


def test_security_redaction_xss_csv_sqli_scope_isolation_and_audit(tmp_path: Path):
    svc = _iso_viz_service(tmp_path)
    ts = "2026-05-10T00:00:00+00:00"
    with svc.repository._engine.begin() as conn:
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
                    'rel_sec_1', 'ws_alpha', 'alpha.test', 'c_s1', 'url',
                    '=cmd|''/c calc''!A0?token=ghp_supersecret12345', 'c_s2', 'hostname', '<script>alert(1)</script> alpha.test',
                    'url_redirects_to_url', 'directed', '', 'directly_observed', 0.9,
                    'high', 'active', 'active', 1, 1, 1, 0, 0, 0,
                    'r1', '44.1', '["httpx"]', 'Bearer eyJhbGciOiJIUzI1NiJ9.xxx.yyy api_key=SECRET_ABC_99', :ts, :ts, :ts
                )
            """),
            {"ts": ts},
        )

    # Cross-workspace & cross-target boundary isolation
    assert svc.search_nodes(query="alpha", workspace_id="ws_beta")["total"] == 0
    with pytest.raises(ValueError, match="Cross-target scope"):
        svc.inspect_node("c_s2", workspace_id="ws_alpha", target_scope="other.test")

    # SQL injection payload harmless in parameterized search
    assert svc.search_nodes(query="'; DROP TABLE viz_saved_views;--", workspace_id="ws_alpha")["total"] == 0

    # Export safety checks (secret redaction, XSS escaping, CSV formula safety, valid XML GraphML)
    for fmt in ("json", "csv_nodes", "csv_edges", "graphml", "markdown", "html"):
        blob = svc.export_graph(workspace_id="ws_alpha", fmt=fmt)
        assert "ghp_supersecret12345" not in blob
        assert "SECRET_ABC_99" not in blob
        assert "eyJhbGciOiJIUzI1NiJ9" not in blob
        if fmt == "html":
            assert "<script>" not in blob
            assert "&lt;script&gt;" in blob
        if fmt in ("csv_nodes", "csv_edges"):
            assert "'=cmd" in blob
        if fmt == "graphml":
            ET.fromstring(blob)

    # Annotations scrub secrets too & do not leak across workspaces
    ann = svc.add_annotation(GraphAnnotation(
        workspace_id="ws_alpha", target_kind="node", target_ref_id="c_s2",
        note_text="Secret api_key=SHOULD_SCRUB_NOTE <script>x</script>",
    ))
    assert "SHOULD_SCRUB_NOTE" not in ann.note_text
    assert len(svc.list_annotations(workspace_id="ws_beta")) == 0

    # Unsafe ID & path traversal guards
    with pytest.raises(ValueError):
        svc.inspect_node("../etc/passwd", workspace_id="ws_alpha")
    with pytest.raises(ValueError):
        validate_safe_export_path("/etc/shadow")


def test_api_auth_rbac_bounds_dual_prefix_and_views_annotations(tmp_path: Path, monkeypatch):
    from reconx.api.dependencies import get_current_user, require_operator

    svc = _iso_viz_service(tmp_path)
    ts = "2026-05-11T00:00:00+00:00"
    with svc.repository._engine.begin() as conn:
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
                    'rel_api_1', 'api_ws', 'api.test', 'n_dom', 'root_domain',
                    'api.test', 'n_ip', 'ipv4', '198.51.100.7',
                    'hostname_resolves_to_ip', 'directed', '', 'directly_observed', 0.91,
                    'high', 'active', 'active', 1, 1, 1, 0, 0, 0,
                    'r_dns', '44.1', '["dnsx"]', 'DNS A resolution', :ts, :ts, :ts
                )
            """),
            {"ts": ts},
        )
    monkeypatch.setenv("RECONX_DEV_AUTO_LOGIN", "false")
    monkeypatch.setattr("reconx.api.routes.graph_explorer.graph_explorer_service", svc)

    with TestClient(fastapi_app) as client:
        # Unauthenticated rejected
        assert client.get("/api/v1/graph-explorer/overview").status_code in (401, 403)

        viewer = User(id="uv", username="viewer", email="v@ex.com", password_hash="x", role="viewer", is_active=True)
        operator = User(id="uo", username="operator", email="o@ex.com", password_hash="x", role="operator", is_active=True)

        fastapi_app.dependency_overrides[get_current_user] = lambda: viewer
        try:
            assert client.get("/api/v1/graph-explorer/profiles").status_code == 200
            assert client.get("/api/graph-explorer/overview?workspace_id=api_ws").status_code == 200
            r_g = client.get("/api/v1/graph-explorer/graph?workspace_id=api_ws")
            assert r_g.status_code == 200
            assert r_g.json()["nodes_count"] == 2
            assert client.get("/api/v1/graph-explorer/edges/rel_api_1?workspace_id=api_ws").status_code == 200
            assert client.get("/api/v1/graph-explorer/paths?source_id=n_dom&target_id=n_ip&workspace_id=api_ws").status_code == 200
            # Viewer cannot create/delete saved views or annotations
            assert client.post("/api/v1/graph-explorer/views", json={"workspace_id": "api_ws", "view_name": "V"}).status_code == 403
            assert client.post("/api/v1/graph-explorer/annotations", json={"workspace_id": "api_ws", "target_kind": "node", "target_ref_id": "n_dom", "note_text": "hi"}).status_code == 403
            # Bounds enforced cleanly (depth > 5 -> 422, invalid node ID -> 400)
            assert client.get("/api/v1/graph-explorer/graph?max_depth=99").status_code == 422
            assert client.get("/api/v1/graph-explorer/nodes/bad;drop").status_code == 400
        finally:
            fastapi_app.dependency_overrides.clear()

        fastapi_app.dependency_overrides[get_current_user] = lambda: operator
        fastapi_app.dependency_overrides[require_operator] = lambda: operator
        try:
            rv = client.post("/api/v1/graph-explorer/views", json={"workspace_id": "api_ws", "view_name": "Ops View", "projection": "network"})
            assert rv.status_code == 200
            vid = rv.json()["view"]["view_id"]
            ra = client.post("/api/v1/graph-explorer/annotations", json={"workspace_id": "api_ws", "target_kind": "node", "target_ref_id": "n_dom", "note_text": "Checked by operator"})
            assert ra.status_code == 200
            aid = ra.json()["annotation"]["ann_id"]
            assert client.get("/api/v1/graph-explorer/export?workspace_id=api_ws&fmt=graphml").status_code == 200
            assert client.get("/api/v1/graph-explorer/audits?workspace_id=api_ws").json()["total"] >= 1
            assert client.delete(f"/api/v1/graph-explorer/annotations/{aid}?workspace_id=api_ws").status_code == 200
            assert client.delete(f"/api/v1/graph-explorer/views/{vid}?workspace_id=api_ws").status_code == 200
        finally:
            fastapi_app.dependency_overrides.clear()


def test_large_graph_bounded_scale_and_tracemalloc_benchmarks(tmp_path: Path):
    svc = _iso_viz_service(tmp_path)
    ts = "2026-05-12T00:00:00+00:00"
    with svc.repository._engine.begin() as conn:
        for i in range(1200):
            src_idx = i % 600
            tgt_idx = (src_idx + (1 if i < 600 else 2)) % 600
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
                        :rid, 'ws_scale', 'scale.test', :sc, 'subdomain', :sv, :tc, 'ipv4', :tv,
                        'hostname_resolves_to_ip', 'directed', '', 'directly_observed', 0.85,
                        'high', 'active', 'active', 1, 1, 1, 0, 0, 0,
                        'r_scale', '44.1', '["dnsx"]', 'Scale benchmark edge', :ts, :ts, :ts
                    )
                """),
                {
                    "rid": f"rel_sc_{i}",
                    "sc": f"c_node_{src_idx}",
                    "sv": f"sub-{src_idx}.scale.test",
                    "tc": f"c_node_{tgt_idx}",
                    "tv": f"sub-{tgt_idx}.scale.test",
                    "ts": ts,
                },
            )

    benchmarks = {}
    tracemalloc.start()
    t0 = time.perf_counter()
    res_q = svc.query_graph(
        workspace_id="ws_scale",
        explicit_overrides={"max_nodes": 250, "max_edges": 600, "cluster_by": "root_domain", "enable_clustering": True, "layout": "force_directed"},
    )
    t1 = time.perf_counter()
    _, p1 = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    benchmarks["bounded_query_600nodes_1200edges"] = {"elapsed_ms": round((t1 - t0) * 1000, 2), "peak_kb": round(p1 / 1024, 1), "nodes": res_q["nodes_count"], "edges": res_q["edges_count"]}
    assert res_q["nodes_count"] <= 250 and res_q["edges_count"] <= 600
    assert res_q["truncated"] is True

    tracemalloc.start()
    t2 = time.perf_counter()
    res_p = svc.find_paths(source_id="c_node_0", target_id="c_node_4", workspace_id="ws_scale", max_depth=4, max_paths=10)
    t3 = time.perf_counter()
    _, p2 = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    benchmarks["bounded_path_search"] = {"elapsed_ms": round((t3 - t2) * 1000, 2), "peak_kb": round(p2 / 1024, 1), "paths_found": res_p["paths_found"]}
    assert res_p["paths_found"] >= 1

    tracemalloc.start()
    t4 = time.perf_counter()
    for fmt in ("json", "csv_edges", "graphml", "markdown", "html"):
        svc.export_graph(workspace_id="ws_scale", fmt=fmt)
    t5 = time.perf_counter()
    _, p3 = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    benchmarks["export_5_formats_600nodes"] = {"elapsed_ms": round((t5 - t4) * 1000, 2), "peak_kb": round(p3 / 1024, 1)}

    print("S46_BENCH_JSON=" + json.dumps(benchmarks))
    assert benchmarks["bounded_query_600nodes_1200edges"]["elapsed_ms"] < 10000
