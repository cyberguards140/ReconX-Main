"""
ReconX Stage 44 — Security, Integrity, Isolation & Scale/Memory Benchmark Tests.
"""

from __future__ import annotations

import json
import time
import tracemalloc
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from reconx.api.main import app as fastapi_app
from reconx.core.correlation import (
    CorrelationFactInput,
    CorrelationRelationshipType as RT,
    CorrelationRepository,
    CorrelationRuleRegistry,
    CorrelationService,
    GraphQueryParams,
)
from reconx.core.database.models import User


def _iso_service(tmp_path: Path) -> CorrelationService:
    db_file = tmp_path / f"corr_sec_{uuid.uuid4().hex[:8]}.db"
    engine = create_engine(f"sqlite:///{db_file}")
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from migrations.versions.p400_34_stage43_universal_dedup_identity import upgrade as up43
    from migrations.versions.p400_35_stage44_cross_source_correlation import upgrade as up44

    with engine.begin() as conn:
        mc = MigrationContext.configure(conn)
        with Operations.context(mc):
            up43()
            up44()
    return CorrelationService(repository=CorrelationRepository(engine=engine), rule_registry=CorrelationRuleRegistry())


def test_security_secret_redaction_csv_xss_sqli_and_workspace_isolation(tmp_path: Path):
    svc = _iso_service(tmp_path)
    facts = [
        CorrelationFactInput(
            obs_id="sec_obs_1", workspace_id="ws_alpha", source_tool="httpx",
            source_entity_type="hostname", source_value="=cmd|'/c calc'!A0",
            target_entity_type="web_origin", target_value="https://alpha.example.com",
            fact_kind=RT.HOSTNAME_SERVES_WEB_ORIGIN.value,
            attributes={
                "relationship_type": RT.HOSTNAME_SERVES_WEB_ORIGIN.value,
                "explanation": "Leak test token=ghp_supersecret123456 <script>alert(1)</script>",
                "api_key": "SECRET_SHOULD_REDACT",
            },
        ),
        CorrelationFactInput(
            obs_id="tool_obs_1", workspace_id="ws_alpha", source_tool="tool_health",
            source_entity_type="tool_identity", source_value="httpx",
            target_entity_type="health_check_record", target_value="httpx:healthy",
            fact_kind=RT.TOOL_HAS_HEALTH_OBSERVATION.value,
            attributes={"relationship_type": RT.TOOL_HAS_HEALTH_OBSERVATION.value},
        ),
    ]
    svc.run_correlation(facts=facts, workspace_id="ws_alpha")

    # Workspace isolation & SQLi safety
    assert svc.search(workspace_id="ws_beta", query="alpha")["total"] == 0
    assert svc.search(workspace_id="ws_alpha", query="'; DROP TABLE corr_relationships;--")["total"] == 0

    # Tool-health excluded by default from target topology graph
    g_no_tools = svc.query_graph(GraphQueryParams(workspace_id="ws_alpha", include_tool_ecosystem=False))
    assert all(e["relationship_type"] != "tool_has_health_observation" for e in g_no_tools["edges"])
    g_with_tools = svc.query_graph(GraphQueryParams(workspace_id="ws_alpha", include_tool_ecosystem=True))
    assert any(e["relationship_type"] == "tool_has_health_observation" for e in g_with_tools["edges"])

    # Exports redact secrets, escape HTML XSS & prefix CSV formulas
    csv_out = svc.export_report(workspace_id="ws_alpha", fmt="csv")
    html_out = svc.export_report(workspace_id="ws_alpha", fmt="html")
    json_out = svc.export_report(workspace_id="ws_alpha", fmt="json")
    for text_blob in (csv_out, html_out, json_out):
        assert "ghp_supersecret123456" not in text_blob
        assert "SECRET_SHOULD_REDACT" not in text_blob
    assert "<script>alert(1)</script>" not in html_out
    assert "&lt;script&gt;" in html_out
    assert "'=cmd" in csv_out

    # FK CASCADE integrity check under PRAGMA foreign_keys=ON
    with svc.repository._engine.begin() as conn:
        before_ev = conn.execute(text("SELECT COUNT(*) FROM corr_relationship_evidence")).scalar()
        assert before_ev >= 1
        conn.execute(text("DELETE FROM corr_relationships WHERE workspace_id='ws_alpha'"))
        after_ev = conn.execute(text("SELECT COUNT(*) FROM corr_relationship_evidence")).scalar()
        assert after_ev == 0


def test_api_authentication_role_guards_and_bounds(tmp_path: Path, monkeypatch):
    from reconx.api.dependencies import get_current_user, require_operator

    monkeypatch.setenv("RECONX_DEV_AUTO_LOGIN", "false")

    with TestClient(fastapi_app) as client:
        # Unauthenticated must fail with 401/403
        unauth = client.get("/api/v1/correlation/overview")
        assert unauth.status_code in (401, 403)

        viewer = User(id="u_v", username="viewer", email="v@ex.com", password_hash="x", role="viewer", is_active=True)
        op = User(id="u_o", username="operator", email="o@ex.com", password_hash="x", role="operator", is_active=True)

        fastapi_app.dependency_overrides[get_current_user] = lambda: viewer
        try:
            assert client.get("/api/v1/correlation/profiles").status_code == 200
            assert client.get("/api/v1/correlation/overview?workspace_id=default").status_code == 200
            # Viewer cannot run correlation or resolve conflicts when require_operator enforces operator role
            assert client.post("/api/v1/correlation/run", json={"workspace_id": "default"}).status_code == 403
            # Graph endpoint enforces bounds (max_depth > 5 -> 422 validation error)
            assert client.get("/api/v1/correlation/graph?max_depth=99").status_code == 422
        finally:
            fastapi_app.dependency_overrides.clear()

        fastapi_app.dependency_overrides[get_current_user] = lambda: op
        fastapi_app.dependency_overrides[require_operator] = lambda: op
        try:
            r_dry = client.post("/api/v1/correlation/run", json={"workspace_id": "api_ws", "dry_run": True})
            assert r_dry.status_code == 200
            assert r_dry.json()["dry_run"] is True
            r_404 = client.post("/api/v1/correlation/conflicts/nonexistent/resolve", json={"workspace_id": "api_ws", "new_state": "resolved"})
            assert r_404.status_code == 404
        finally:
            fastapi_app.dependency_overrides.clear()


def test_scale_latency_and_tracemalloc_benchmarks(tmp_path: Path):
    svc = _iso_service(tmp_path)
    facts = [
        CorrelationFactInput(
            obs_id=f"bench_{i}",
            workspace_id="ws_bench",
            source_stage="stage13",
            source_tool="dnsx" if i % 2 == 0 else "httpx",
            source_entity_type="hostname",
            source_value=f"svc-{i % 100}.bench.internal",
            target_entity_type="ipv4" if i < 200 else "web_origin",
            target_value=f"203.0.113.{(i % 20) + 1}" if i < 200 else f"https://svc-{i % 100}.bench.internal",
            fact_kind=RT.HOSTNAME_RESOLVES_TO_IP.value if i < 200 else RT.HOSTNAME_SERVES_WEB_ORIGIN.value,
            attributes={"relationship_type": RT.HOSTNAME_RESOLVES_TO_IP.value if i < 200 else RT.HOSTNAME_SERVES_WEB_ORIGIN.value},
        )
        for i in range(300)
    ]

    benchmarks = {}
    tracemalloc.start()
    t0 = time.perf_counter()
    job1 = svc.run_correlation(facts=facts, workspace_id="ws_bench", explicit_overrides={"max_backfill_records": 3000})
    t1 = time.perf_counter()
    _, p1 = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    benchmarks["correlate_300_mixed_facts"] = {"elapsed_ms": round((t1 - t0) * 1000, 2), "peak_kb": round(p1 / 1024, 1)}

    tracemalloc.start()
    t2 = time.perf_counter()
    job2 = svc.run_correlation(facts=facts, workspace_id="ws_bench")
    t3 = time.perf_counter()
    _, p2 = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    benchmarks["idempotent_recorrelate_300"] = {"elapsed_ms": round((t3 - t2) * 1000, 2), "peak_kb": round(p2 / 1024, 1)}
    assert job2.relationships_created == 0

    tracemalloc.start()
    t4 = time.perf_counter()
    g = svc.query_graph(GraphQueryParams(workspace_id="ws_bench", max_depth=2, max_nodes=80, max_edges=150))
    t5 = time.perf_counter()
    _, p3 = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    benchmarks["bounded_graph_traversal"] = {"elapsed_ms": round((t5 - t4) * 1000, 2), "peak_kb": round(p3 / 1024, 1)}
    assert g["nodes_count"] <= 80 and g["edges_count"] <= 150

    tracemalloc.start()
    t6 = time.perf_counter()
    for fmt in ("json", "csv", "markdown", "html"):
        svc.export_report(workspace_id="ws_bench", fmt=fmt)
    t7 = time.perf_counter()
    _, p4 = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    benchmarks["export_all_4_formats"] = {"elapsed_ms": round((t7 - t6) * 1000, 2), "peak_kb": round(p4 / 1024, 1)}

    print("S44_BENCH_JSON=" + json.dumps(benchmarks))
    assert job1.relationships_created >= 100
