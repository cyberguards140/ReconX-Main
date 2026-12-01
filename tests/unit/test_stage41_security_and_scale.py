"""
ReconX Stage 41 — Security Hardening (Dataset Injection, SSRF, Secret Redaction, XSS/CSV/Traversal,
SQLite FK Cascades under PRAGMA foreign_keys=ON) & Real Measured Benchmarks (`perf_counter` + `tracemalloc`).
"""

from __future__ import annotations

import json
from pathlib import Path
import time
import tracemalloc

import pytest
from sqlalchemy import create_engine, text

from reconx.core.external_intel.providers.registry import ExternalProviderRegistry
from reconx.core.external_intel.security import register_runtime_secret
from reconx.core.tech_lifecycle import (
    LifecycleVersionEngine,
    TechLifecycleExporter,
    TechLifecycleRepository,
    TechLifecycleService,
    VendorProductCatalogue,
)
from reconx.core.tech_lifecycle.models import LifecycleEvaluation, TechLifecycleCategory, TechLifecycleSession
from reconx.core.tech_lifecycle.security import (
    ScopeBoundaryViolationError,
    sanitize_csv_cell,
    validate_imported_dataset_payload,
    validate_outbound_provider_url,
    validate_safe_export_path,
)


def _isolated_svc(tmp_path: Path, name: str) -> TechLifecycleService:
    eng = create_engine(f"sqlite:///{tmp_path / name}")
    return TechLifecycleService(
        catalogue=VendorProductCatalogue(),
        repository=TechLifecycleRepository(engine=eng),
        ext_registry=ExternalProviderRegistry(),
    )


def test_stage41_dataset_injection_ssrf_xss_csv_traversal_and_redaction(tmp_path):
    # 1. Dataset script/code/oversize defenses
    for bad in ("{\"products\": [], \"x\": \"<script>alert(1)</script>\"}", "{\"eval\": \"__import__('os')\"}"):
        with pytest.raises(ValueError):
            validate_imported_dataset_payload(bad)

    # 2. SSRF allowlist on external lifecycle source URLs
    for bad_url in ("http://endoflife.date/api/v1/products/nginx", "https://169.254.169.254/latest", "https://evil.internal/x"):
        with pytest.raises(ScopeBoundaryViolationError):
            validate_outbound_provider_url(bad_url, ["endoflife.date"])

    # 3. Secret redaction, XSS escaping, CSV formula protection & path traversal
    sec = "GH-PAT-STAGE41-SECRET-7777"
    register_runtime_secret(sec)
    sess = TechLifecycleSession(
        target=f"<script>xss</script> {sec}",
        evaluations=[
            LifecycleEvaluation(
                obs_id="obs1",
                product_name="=CMD|'/C calc'!A0",
                vendor_name="<img src=x onerror=alert(1)>",
                category=TechLifecycleCategory.WEB_SERVER,
                application="+2+2",
                explanation=f"Token {sec} should never leak",
            )
        ],
    )
    for fmt in ("json", "markdown", "html", "csv"):
        out = TechLifecycleExporter.export(sess, fmt)
        assert sec not in out
    assert "&lt;script&gt;xss&lt;/script&gt;" in TechLifecycleExporter.export(sess, "html")
    assert "'=CMD|'/C calc'!A0" in TechLifecycleExporter.export(sess, "csv")
    assert sanitize_csv_cell("@SUM(1+1)") == "'@SUM(1+1)"

    with pytest.raises(ValueError):
        validate_safe_export_path(Path("../../etc/shadow"))


def test_stage41_sqlite_fk_cascade_under_pragma_on(tmp_path):
    svc = _isolated_svc(tmp_path, "tl_fk.db")
    sess = svc.evaluate_target(
        "fk.example.com",
        explicit_overrides={"as_of_date": "2026-11-28", "enable_graph_integration": False},
        raw_detections=[{"technology": "Python", "version": "3.9.18"}],
    )
    sid = sess.session_id
    eng = svc.repository._engine
    with eng.begin() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM tl_lifecycle_evaluations WHERE session_id = :s"), {"s": sid}).scalar() == 1
        assert conn.execute(text("SELECT COUNT(*) FROM tl_source_provenance WHERE session_id = :s"), {"s": sid}).scalar() >= 1

    assert svc.delete_session(sid) is True
    with eng.begin() as conn:
        for tbl in ("tl_version_observations", "tl_lifecycle_evaluations", "tl_source_provenance", "tl_conflicts", "tl_snapshots"):
            assert conn.execute(text(f"SELECT COUNT(*) FROM {tbl} WHERE session_id = :s"), {"s": sid}).scalar() == 0


def test_stage41_real_measured_scale_and_memory_benchmarks(tmp_path):
    svc = _isolated_svc(tmp_path, "tl_bench.db")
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

    # 1. 1,000 version string normalizations
    samples = ["v1.24.0", "5.4", "2024.04", "8.9p1 Ubuntu-3ubuntu0.10", ">=18.0 <19.0", "unknown", "3.14.0-rc1+b2"] * 143
    _run("normalize_1000_versions", lambda: [LifecycleVersionEngine.parse_version(s) for s in samples[:1000]])

    # 2. Large 250-technology inventory lifecycle evaluation & SQLite persistence
    prods = ["Python", "Nginx", "React", "Django", "PostgreSQL", "Redis", "Node.js", "PHP", "WordPress", "Docker-Custom"]
    vers = ["3.9.18", "1.26.2", "18.3.1", "4.2.10", "16.4", "7.4.1", "20.11.0", "8.3.10", "6.7.1", "2024.04"]
    large_dets = [{"technology": prods[i % 10], "version": vers[i % 10], "application": f"app-{i}.example.com"} for i in range(250)]

    s_250 = _run(
        "evaluate_250_tech_inventory",
        lambda: svc.evaluate_target("scale.example.com", explicit_overrides={"as_of_date": "2026-11-28", "enable_graph_integration": False}, raw_detections=large_dets),
    )
    assert len(s_250.evaluations) == 250

    # 3. Multi-provider mock refresh (partial outage isolation)
    def bench_fetcher(pid, req, _t, _m):
        if pid == "npm_registry":
            return 503, {}, "Temporarily Unavailable"
        if pid == "endoflife_date":
            return 200, {}, json.dumps({"result": {"releases": [{"name": "1.26", "isEol": False, "eolFrom": "2027-04-30", "latest": {"name": "1.26.4"}}]}})
        if pid == "github_releases":
            return 200, {}, json.dumps([{"tag_name": "v1.26.4", "published_at": "2026-11-01T00:00:00Z"}])
        return 200, {}, json.dumps([])

    recs = _run(
        "external_refresh_partial_fault",
        lambda: svc.refresh_external_sources(product_ids=["nginx", "react"], confirm_external_disclosure=True, http_fetcher=bench_fetcher),
    )
    assert any(r.status == "completed" for r in recs) and any(r.status == "failed" for r in recs)

    # 4. Cancellation roundtrip
    c_ok = _run("cancel_session_roundtrip", lambda: svc.cancel_session(s_250.session_id))
    assert c_ok is True

    print("S41_BENCH_JSON:" + json.dumps(bench))
    assert bench["evaluate_250_tech_inventory"]["elapsed_ms"] < 6000.0
    assert bench["normalize_1000_versions"]["elapsed_ms"] < 2000.0
