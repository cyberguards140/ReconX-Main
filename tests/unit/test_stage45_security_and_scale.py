"""
ReconX Stage 45 — Security, Isolation, FK Integrity, RBAC & Scale/Memory Benchmark Tests.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import time
import tracemalloc
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, text

from reconx.api.main import app as fastapi_app
from reconx.core.database.models import User
from reconx.core.evolution import EvolutionRepository, HistoricalEvolutionService
from reconx.core.evolution.security import validate_safe_export_path

ROOT = Path(__file__).resolve().parent.parent.parent


def _iso_service(tmp_path: Path) -> HistoricalEvolutionService:
    db_file = tmp_path / f"hist_sec_{uuid.uuid4().hex[:8]}.db"
    engine = create_engine(f"sqlite:///{db_file}")
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from migrations.versions.p400_36_stage45_historical_comparison_evolution import upgrade as up45

    with engine.begin() as conn:
        mc = MigrationContext.configure(conn)
        with Operations.context(mc):
            up45()
    return HistoricalEvolutionService(repository=EvolutionRepository(engine=engine))


def test_security_redaction_xss_csv_sqli_workspace_isolation_and_fk_cascade(tmp_path: Path):
    svc = _iso_service(tmp_path)
    t0 = datetime(2026, 3, 1, tzinfo=timezone.utc)
    t1 = t0 + timedelta(days=1)

    svc.create_snapshot(
        workspace_id="ws_sec_a",
        target_scope="sec.example",
        entities=[{
            "canonical_id": "c_sec1",
            "entity_type": "url",
            "canonical_value": "=cmd|'/c calc'!A0?token=ghp_supersecret9999999",
            "attributes": {"note": "<script>alert(1)</script> api_key=SECRET_ABC_123"},
        }],
        collection_started_at=t0,
        collection_ended_at=t0,
    )
    svc.create_snapshot(
        workspace_id="ws_sec_a",
        target_scope="sec.example",
        entities=[
            {
                "canonical_id": "c_sec1",
                "entity_type": "url",
                "canonical_value": "=cmd|'/c calc'!A0?token=ghp_supersecret9999999",
                "attributes": {"note": "<script>alert(2)</script> api_key=SECRET_NEW_456"},
            },
            {
                "canonical_id": "c_sec2",
                "entity_type": "url",
                "canonical_value": "+HYPERLINK(\"http://evil\") <img onerror=alert(1)> Bearer eyJhbGciOiJIUzI1NiJ9.aaa.bbb",
            },
        ],
        collection_started_at=t1,
        collection_ended_at=t1,
    )
    svc.compare_snapshots(workspace_id="ws_sec_a")

    # Workspace boundary isolation & parameterized SQLi safety
    assert svc.query_changes(workspace_id="ws_sec_b")["total"] == 0
    assert svc.query_changes(workspace_id="ws_sec_a", query="'; DROP TABLE hist_change_events;--")["total"] == 0

    # Export safety checks (secret redaction, HTML escaping, CSV formula prefix)
    for fmt in ("json", "markdown", "html", "csv"):
        blob = svc.export_report(workspace_id="ws_sec_a", fmt=fmt)
        assert "ghp_supersecret9999999" not in blob
        assert "SECRET_ABC_123" not in blob
        assert "SECRET_NEW_456" not in blob
        assert "eyJhbGciOiJIUzI1NiJ9" not in blob
        if fmt == "html":
            assert "<script>" not in blob
            assert "&lt;script&gt;" in blob
        if fmt == "csv":
            assert "'=cmd" in blob or "'+HYPERLINK" in blob

    # Safe export path traversal guard
    with pytest.raises(ValueError):
        validate_safe_export_path("/etc/passwd")

    # Foreign-key cascade verification with PRAGMA foreign_keys=ON
    with svc.repository._engine.begin() as conn:
        before_deltas = conn.execute(text("SELECT COUNT(*) FROM hist_attribute_deltas")).scalar()
        assert before_deltas >= 1
        conn.execute(text("DELETE FROM hist_change_events WHERE workspace_id='ws_sec_a'"))
        after_deltas = conn.execute(text("SELECT COUNT(*) FROM hist_attribute_deltas")).scalar()
        assert after_deltas == 0


def test_api_authentication_rbac_scope_rejection_and_pagination_bounds(tmp_path: Path, monkeypatch):
    from reconx.api.dependencies import get_current_user, require_operator

    svc = _iso_service(tmp_path)
    monkeypatch.setenv("RECONX_DEV_AUTO_LOGIN", "false")
    monkeypatch.setattr("reconx.api.routes.evolution.evolution_service", svc)

    with TestClient(fastapi_app) as client:
        # Unauthenticated must fail
        assert client.get("/api/v1/evolution/overview").status_code in (401, 403)

        viewer = User(id="uv", username="viewer", email="v@ex.com", password_hash="x", role="viewer", is_active=True)
        operator = User(id="uo", username="operator", email="o@ex.com", password_hash="x", role="operator", is_active=True)

        fastapi_app.dependency_overrides[get_current_user] = lambda: viewer
        try:
            assert client.get("/api/v1/evolution/profiles").status_code == 200
            assert client.get("/api/evolution/overview?workspace_id=default").status_code == 200
            assert client.post("/api/v1/evolution/snapshots", json={"workspace_id": "default", "entities": []}).status_code == 403
            assert client.post("/api/v1/evolution/compare", json={"workspace_id": "default"}).status_code == 403
            assert client.get("/api/v1/evolution/changes?limit=9999").status_code == 422
            assert client.get("/api/v1/evolution/snapshots/invalid$$id").status_code == 400
        finally:
            fastapi_app.dependency_overrides.clear()

        fastapi_app.dependency_overrides[get_current_user] = lambda: operator
        fastapi_app.dependency_overrides[require_operator] = lambda: operator
        try:
            s1 = client.post("/api/v1/evolution/snapshots", json={
                "workspace_id": "api_ws", "target_scope": "api.example",
                "entities": [{"canonical_id": "c_api1", "entity_type": "api_endpoint", "canonical_value": "GET /v1/users"}],
            })
            assert s1.status_code == 200
            sid1 = s1.json()["snapshot"]["snapshot_id"]

            s2 = client.post("/api/v1/evolution/snapshots", json={
                "workspace_id": "api_ws", "target_scope": "other.example",
                "entities": [{"canonical_id": "c_api2", "entity_type": "api_endpoint", "canonical_value": "GET /v1/other"}],
            })
            sid2 = s2.json()["snapshot"]["snapshot_id"]
            # Cross-target comparison rejected with 400
            r_bad = client.post("/api/v1/evolution/compare", json={
                "workspace_id": "api_ws", "baseline_snapshot_id": sid1, "current_snapshot_id": sid2,
            })
            assert r_bad.status_code == 400

            s3 = client.post("/api/v1/evolution/snapshots", json={
                "workspace_id": "api_ws", "target_scope": "api.example",
                "entities": [
                    {"canonical_id": "c_api1", "entity_type": "api_endpoint", "canonical_value": "GET /v1/users"},
                    {"canonical_id": "c_api_new", "entity_type": "api_endpoint", "canonical_value": "POST /v1/tokens"},
                ],
            })
            sid3 = s3.json()["snapshot"]["snapshot_id"]
            r_ok = client.post("/api/v1/evolution/compare", json={
                "workspace_id": "api_ws", "baseline_snapshot_id": sid1, "current_snapshot_id": sid3,
            })
            assert r_ok.status_code == 200
            cmp_id = r_ok.json()["comparison"]["comparison_id"]
            chg_id = r_ok.json()["changes"][0]["change_id"]

            assert client.get(f"/api/v1/evolution/comparisons/{cmp_id}/graph-delta?workspace_id=api_ws").status_code == 200
            assert client.post(f"/api/v1/evolution/changes/{chg_id}/reverse", json={
                "workspace_id": "api_ws", "new_status": "superseded", "rationale": "Operator test",
            }).status_code == 200
            assert client.get("/api/v1/evolution/export?workspace_id=api_ws&fmt=csv").status_code == 200
        finally:
            fastapi_app.dependency_overrides.clear()


def test_scale_latency_and_tracemalloc_benchmarks(tmp_path: Path):
    svc = _iso_service(tmp_path)
    t0 = datetime(2026, 4, 1, tzinfo=timezone.utc)
    t1 = t0 + timedelta(days=1)

    b_ents = [
        {
            "canonical_id": f"c_bench_{i}",
            "entity_type": "hostname" if i % 3 == 0 else ("api_endpoint" if i % 3 == 1 else "port"),
            "canonical_value": f"host-{i}.bench.test",
            "attributes": {"ttl": 3600, "http_status": 200},
            "content_hash": f"h0_{i}",
        }
        for i in range(400)
    ]
    c_ents = [
        {
            "canonical_id": f"c_bench_{i}",
            "entity_type": "hostname" if i % 3 == 0 else ("api_endpoint" if i % 3 == 1 else "port"),
            "canonical_value": f"host-{i}.bench.test",
            "attributes": {"ttl": 3600 if i % 5 != 0 else 120, "http_status": 200},
            "content_hash": f"h0_{i}" if i % 7 != 0 else f"h1_{i}",
        }
        for i in range(50, 480)
    ]

    benchmarks = {}
    tracemalloc.start()
    ts0 = time.perf_counter()
    sb = svc.create_snapshot(workspace_id="ws_bench", target_scope="bench.test", entities=b_ents, collection_started_at=t0, collection_ended_at=t0)
    sc = svc.create_snapshot(workspace_id="ws_bench", target_scope="bench.test", entities=c_ents, collection_started_at=t1, collection_ended_at=t1)
    ts1 = time.perf_counter()
    _, p1 = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    benchmarks["snapshot_capture_830_entities"] = {"elapsed_ms": round((ts1 - ts0) * 1000, 2), "peak_kb": round(p1 / 1024, 1)}

    tracemalloc.start()
    tc0 = time.perf_counter()
    cmp_res = svc.compare_snapshots(workspace_id="ws_bench", baseline_snapshot_id=sb.snapshot_id, current_snapshot_id=sc.snapshot_id)
    tc1 = time.perf_counter()
    _, p2 = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    benchmarks["compare_400_vs_430_entities"] = {"elapsed_ms": round((tc1 - tc0) * 1000, 2), "peak_kb": round(p2 / 1024, 1), "total_changes": cmp_res["comparison"]["total_changes"]}

    tracemalloc.start()
    te0 = time.perf_counter()
    for fmt in ("json", "csv", "markdown", "html"):
        svc.export_report(workspace_id="ws_bench", fmt=fmt)
    te1 = time.perf_counter()
    _, p3 = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    benchmarks["export_4_formats"] = {"elapsed_ms": round((te1 - te0) * 1000, 2), "peak_kb": round(p3 / 1024, 1)}

    print("S45_BENCH_JSON=" + json.dumps(benchmarks))
    assert cmp_res["comparison"]["new_assets_count"] == 80
    assert cmp_res["comparison"]["no_longer_observed_count"] == 50
    assert benchmarks["compare_400_vs_430_entities"]["elapsed_ms"] < 15000
