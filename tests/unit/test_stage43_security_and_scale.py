"""
ReconX Stage 43 — Workspace Isolation, Immutability, SQLite FK Cascades & Scale Benchmarks.
"""

from __future__ import annotations

import json
from pathlib import Path
import time
import tracemalloc

import pytest
from sqlalchemy import create_engine, text

from reconx.core.deduplication import DedupRepository, DeduplicationService
from reconx.core.deduplication.security import sanitize_workspace_id


def _iso_svc(tmp_path: Path, name: str) -> DeduplicationService:
    eng = create_engine(f"sqlite:///{tmp_path / name}")
    return DeduplicationService(repository=DedupRepository(engine=eng))


def test_stage43_workspace_isolation_no_cross_tenant_merge_or_injection(tmp_path):
    svc = _iso_svc(tmp_path, "iso_s43.db")
    a = svc.ingest_observation({"workspace_id": "ws_alpha", "source_tool": "subfinder", "entity_type": "hostname", "raw_value": "secret-internal.corp"})
    b = svc.ingest_observation({"workspace_id": "ws_beta", "source_tool": "subfinder", "entity_type": "hostname", "raw_value": "secret-internal.corp"})
    assert a["canonical_id"] != b["canonical_id"]
    assert svc.search(workspace_id="ws_beta", query="secret-internal")["total"] == 1
    assert svc.get_entity(a["canonical_id"], workspace_id="ws_beta") is None

    # Attempting cross-workspace merge rejected safely
    with pytest.raises(KeyError):
        svc.confirm_manual_merge(a["canonical_id"], b["canonical_id"], workspace_id="ws_alpha", confirm=True, actor="admin")

    # SQL injection payload in search query cannot break parameterized SQL
    sqli = svc.search(workspace_id="ws_alpha", query="'; DROP TABLE dedup_canonical_entities; --")
    assert sqli["total"] == 0
    assert svc.get_overview("ws_alpha")["canonical_entities"] == 1

    # Invalid workspace rejected
    with pytest.raises(ValueError):
        sanitize_workspace_id("   ")


def test_stage43_sqlite_fk_cascade_under_pragma_on(tmp_path):
    svc = _iso_svc(tmp_path, "fk_s43.db")
    r1 = svc.ingest_observation({"source_tool": "subfinder", "entity_type": "hostname", "raw_value": "API-CASCADE.EXAMPLE.COM."})
    cid = r1["canonical_id"]
    job = svc.run_reconciliation(
        observations=[{"source_stage": "s10", "source_tool": "amass", "source_record_id": "c1", "entity_type": "hostname", "raw_value": "api-cascade.example.com"}],
        explicit_overrides={"batch_size": 1},
    )
    eng = svc.repository._engine

    assert svc.repository.delete_canonical_entity(cid) is True
    assert svc.repository.delete_job(job.job_id) is True

    with eng.begin() as conn:
        for tbl in ("dedup_identity_aliases", "dedup_duplicate_candidates", "dedup_graph_references"):
            assert conn.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar() == 0
        for jtbl in ("dedup_reconciliation_checkpoints", "dedup_reconciliation_errors"):
            assert conn.execute(text(f"SELECT COUNT(*) FROM {jtbl} WHERE job_id = :j"), {"j": job.job_id}).scalar() == 0


def test_stage43_real_measured_benchmarks(tmp_path):
    svc = _iso_svc(tmp_path, "bench_s43.db")
    bench = {}

    def _run(label: str, fn):
        tracemalloc.start()
        t0 = time.perf_counter()
        res = fn()
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        bench[label] = {"elapsed_ms": dt_ms, "peak_kb": round(peak_b / 1024.0, 1)}
        return res

    # Generate 250 heterogeneous mixed records (50 unique groups x 5 variant forms/sources each)
    obs_batch = []
    for i in range(50):
        obs_batch.extend([
            {"source_stage": "stage10", "source_tool": "subfinder", "source_record_id": f"sf-{i}", "entity_type": "hostname", "raw_value": f"svc-{i}.bench.example.com."},
            {"source_stage": "stage10", "source_tool": "amass", "source_record_id": f"am-{i}", "entity_type": "hostname", "raw_value": f"SVC-{i}.BENCH.EXAMPLE.COM"},
            {"source_stage": "stage18", "source_tool": "naabu", "source_record_id": f"nb-{i}", "entity_type": "network_service", "raw_value": f"svc-{i}.bench.example.com:443/tcp"},
            {"source_stage": "stage34", "source_tool": "api_intel", "source_record_id": f"ap-{i}", "entity_type": "api_endpoint", "raw_value": f"GET https://svc-{i}.bench.example.com/v1/items/{i}"},
            {"source_stage": "stage34", "source_tool": "openapi", "source_record_id": f"oa-{i}", "entity_type": "api_endpoint", "raw_value": f"POST https://svc-{i}.bench.example.com/v1/items/{i}"},
        ])

    # 1. Batch reconciliation across 250 records
    job = _run(
        "reconcile_250_mixed_records",
        lambda: svc.run_reconciliation(
            observations=obs_batch,
            profile="full_ecosystem_reconcile",
            explicit_overrides={"batch_size": 50},
        ),
    )
    assert job.total_scanned == 250 and job.exact_merged == 50

    # 2. Idempotent re-run across same 250 source records
    _run("idempotent_repeat_250_records", lambda: svc.run_reconciliation(observations=obs_batch, explicit_overrides={"batch_size": 50}))

    # 3. 100 multi-form searches (canonical + original raw uppercase + source_record_id)
    _run(
        "search_100x_multiform",
        lambda: [svc.search(query=f"am-{i % 50}" if i % 2 else f"SVC-{i % 50}") for i in range(100)],
    )

    # 4. Sanitized JSON + CSV export over 200 canonical entities
    _run(
        "export_json_csv_200_entities",
        lambda: (svc.export_report(fmt="json"), svc.export_report(fmt="csv")),
    )

    print("S43_BENCH_JSON:" + json.dumps(bench))
    assert bench["reconcile_250_mixed_records"]["elapsed_ms"] < 15000.0
    assert bench["search_100x_multiform"]["elapsed_ms"] < 3000.0
