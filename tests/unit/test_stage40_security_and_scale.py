"""
ReconX Stage 40 — Security Hardening (SSRF/Allowlist, Secret Leakage/Redaction,
XSS/CSV/Path-Traversal, SQLite FK Cascades under PRAGMA foreign_keys=ON) &
Real Measured Performance & Memory Benchmarks (`perf_counter` + `tracemalloc`).
"""

from __future__ import annotations

import json
from pathlib import Path
import time
import tracemalloc

import pytest
from sqlalchemy import create_engine, text

from reconx.core.external_intel import (
    ExternalIntelCache,
    ExternalIntelExporter,
    ExternalIntelRepository,
    ExternalIntelService,
    LocalSecretVault,
    ProviderCategory,
    QueryType,
    QuotaRateLimitManager,
    ScopeBoundaryViolationError,
)
from reconx.core.external_intel.models import ExternalIntelResult, ExternalIntelSession
from reconx.core.external_intel.providers.registry import ExternalProviderRegistry
from reconx.core.external_intel.security import (
    redact_secrets_from_text,
    register_runtime_secret,
    sanitize_csv_cell,
    validate_outbound_provider_url,
    validate_safe_export_path,
)


def _isolated_svc(tmp_path: Path, name: str) -> ExternalIntelService:
    eng = create_engine(f"sqlite:///{tmp_path / name}")
    return ExternalIntelService(
        registry=ExternalProviderRegistry(),
        vault=LocalSecretVault(key_file=tmp_path / f"{name}.key"),
        cache=ExternalIntelCache(),
        quota_mgr=QuotaRateLimitManager(),
        repository=ExternalIntelRepository(engine=eng),
    )


def test_stage40_ssrf_and_allowlist_enforcement():
    # Reject non-HTTPS, loopback, metadata, non-allowlisted redirect hosts
    for bad in (
        "http://dns.google/resolve",
        "https://127.0.0.1/resolve",
        "https://169.254.169.254/latest/meta-data/",
        "https://evil-ssrf.example.net/steal",
        "https://dns.google/resolve\r\nX-Injected: true",
    ):
        with pytest.raises(ScopeBoundaryViolationError):
            validate_outbound_provider_url(bad, ["dns.google"])

    assert validate_outbound_provider_url("https://dns.google/resolve?name=example.com", ["dns.google"]).startswith("https://dns.google/")


def test_stage40_secret_redaction_xss_csv_and_traversal(tmp_path):
    secret = "SUPER-SECRET-TOKEN-DO-NOT-EXPORT-98765"
    register_runtime_secret(secret)

    leaked_msg = f"GET https://api.shodan.io/host?key=QUERYKEY123 Authorization: Bearer MYBEARERTOKEN999 {secret}"
    masked = redact_secrets_from_text(leaked_msg)
    assert secret not in masked
    assert "QUERYKEY123" not in masked
    assert "MYBEARERTOKEN999" not in masked
    assert "[REDACTED]" in masked

    # Export sanitization across JSON, Markdown, HTML, CSV
    sess = ExternalIntelSession(
        target="<script>alert(1)</script>",
        results=[
            ExternalIntelResult(
                provider_id="shodan",
                provider_name="Shodan",
                api_version="v1",
                query_type=QueryType.HOST_ASSETS,
                query_identifier="example.com",
                data_category=ProviderCategory.INTERNET_ASSET,
                normalized_entity="=cmd|'/C calc'!A0",
                attributes={"banner": f"<img src=x onerror=alert(1)> {secret}", "formula": "+1+1"},
                limitations="No secret expected",
            )
        ],
    )
    for fmt in ("json", "markdown", "html", "csv"):
        out = ExternalIntelExporter.export(sess, fmt)
        assert secret not in out
    html_out = ExternalIntelExporter.export(sess, "html")
    assert "<script>alert(1)</script>" not in html_out
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_out
    assert "<img src=x onerror=alert(1)>" not in html_out

    csv_out = ExternalIntelExporter.export(sess, "csv")
    assert "'=cmd|'/C calc'!A0" in csv_out
    assert sanitize_csv_cell("@SUM(1+1)") == "'@SUM(1+1)"

    with pytest.raises(ValueError):
        validate_safe_export_path(Path("../../etc/passwd"))


def test_stage40_sqlite_fk_cascade_under_pragma_on(tmp_path):
    svc = _isolated_svc(tmp_path, "fk_cascade.db")
    svc.set_credential("google_dns", {"api_key": "OPTIONAL-TEST-KEY"})
    sess = svc.enrich_target(
        "example.com",
        query_type=QueryType.DNS_LIVE,
        explicit_overrides={"selected_providers": "google_dns", "enable_graph_integration": False},
        http_fetcher=lambda pid, req, t, m: (200, {}, json.dumps({"Status": 0, "Answer": [{"name": "example.com", "type": 1, "data": "93.184.216.34"}]})),
    )
    sid = sess.session_id

    eng = svc.repository._engine
    with eng.begin() as conn:
        res_cnt = conn.execute(text("SELECT COUNT(*) FROM ext_intel_records WHERE session_id = :s"), {"s": sid}).scalar()
        ev_cnt = conn.execute(text("SELECT COUNT(*) FROM ext_provider_evidence WHERE session_id = :s"), {"s": sid}).scalar()
        assert res_cnt >= 1 and ev_cnt >= 1

    # Delete session and verify SQLite ON DELETE CASCADE cleans all 9 session tables automatically!
    assert svc.delete_session(sid) is True
    with eng.begin() as conn:
        for tbl in (
            "ext_query_plans",
            "ext_query_executions",
            "ext_intel_records",
            "ext_provider_evidence",
            "ext_intel_correlations",
            "ext_intel_conflicts",
            "ext_privacy_disclosures",
            "ext_intel_snapshots",
        ):
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {tbl} WHERE session_id = :s"), {"s": sid}).scalar()
            assert cnt == 0, f"Orphaned rows left in {tbl}: {cnt}"


def test_stage40_real_measured_scale_and_memory_benchmarks(tmp_path):
    svc = _isolated_svc(tmp_path, "bench.db")
    for p in svc.list_providers(operational_only=True):
        if p.requires_credentials:
            svc.set_credential(p.provider_id, {"api_key": f"BENCH-KEY-{p.provider_id}"})

    # Large 250-record CT log payload
    large_crt = [
        {"name_value": f"svc-{i}.example.com", "issuer_name": "DigiCert Inc", "not_after": "2027-01-01T00:00:00"}
        for i in range(250)
    ]

    def bench_fetcher(pid, req, _t, _m):
        if pid == "crtsh":
            return 200, {}, json.dumps(large_crt)
        if pid == "wayback_cdx":
            rows = [["original", "timestamp", "statuscode", "mimetype"]] + [
                [f"https://example.com/api/v1/item-{i}", "20260101000000", "200", "application/json"] for i in range(100)
            ]
            return 200, {}, json.dumps(rows)
        if pid == "google_dns":
            return 200, {}, json.dumps({"Status": 0, "Answer": [{"name": "example.com", "type": 1, "TTL": 60, "data": "93.184.216.34"}]})
        if pid == "cloudflare_dns":
            return 200, {}, json.dumps({"Status": 0, "Answer": [{"name": "example.com", "type": 1, "TTL": 60, "data": "93.184.216.34"}]})
        return 200, {}, json.dumps({"status": "ok", "results": ["a.example.com"], "data": {"asns": [15133], "holder": "Edgecast"}})

    benchmarks = {}

    def _run_bench(label: str, fn):
        tracemalloc.start()
        t0 = time.perf_counter()
        out = fn()
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        benchmarks[label] = {"elapsed_ms": dt_ms, "peak_kb": round(peak_b / 1024.0, 1)}
        return out

    # 1. Single provider lookup
    _run_bench(
        "single_provider_dns",
        lambda: svc.enrich_target(
            "example.com",
            query_type=QueryType.DNS_LIVE,
            explicit_overrides={"selected_providers": "google_dns", "enable_graph_integration": False},
            http_fetcher=bench_fetcher,
        ),
    )

    # 2. Cache hit vs miss
    _run_bench(
        "cache_hit_repeat",
        lambda: svc.enrich_target(
            "example.com",
            query_type=QueryType.DNS_LIVE,
            explicit_overrides={"selected_providers": "google_dns", "enable_graph_integration": False},
            http_fetcher=bench_fetcher,
        ),
    )

    # 3. Large paginated/multi-entity normalization (250 crtsh records)
    s_large = _run_bench(
        "large_250_ct_normalization",
        lambda: svc.enrich_target(
            "example.com",
            query_type=QueryType.CT_LOGS,
            explicit_overrides={"selected_providers": "crtsh", "max_results_per_provider": 300, "enable_graph_integration": False},
            http_fetcher=bench_fetcher,
        ),
    )
    assert len(s_large.results) >= 250

    # 4. Multi-provider parallel enrichment
    _run_bench(
        "multi_provider_subdomain_fanout",
        lambda: svc.enrich_target(
            "example.com",
            query_type=QueryType.SUBDOMAIN_ENUM,
            explicit_overrides={"selected_providers": "crtsh,hackertarget,threatminer,alienvault_otx,urlscan,securitytrails", "force_refresh": True, "enable_graph_integration": False},
            http_fetcher=bench_fetcher,
        ),
    )

    # 5. Auth 401 fail-fast overhead
    _run_bench(
        "auth_401_fail_fast",
        lambda: svc.enrich_target(
            "example.com",
            query_type=QueryType.SUBDOMAIN_ENUM,
            explicit_overrides={"selected_providers": "securitytrails", "force_refresh": True, "enable_graph_integration": False},
            http_fetcher=lambda pid, req, t, m: (401, {}, "Unauthorized"),
        ),
    )

    # 6. Timeout / partial failure isolation
    def partial_timeout_fetcher(pid, req, t, m):
        if pid == "cloudflare_doh":
            raise TimeoutError("Simulated upstream timeout")
        return 200, {}, json.dumps({"Status": 0, "Answer": [{"name": "example.com", "type": 1, "TTL": 60, "data": "93.184.216.34"}]})

    _run_bench(
        "timeout_partial_isolation",
        lambda: svc.enrich_target(
            "example.com",
            query_type=QueryType.DNS_LIVE,
            explicit_overrides={"selected_providers": "google_dns,cloudflare_doh", "force_refresh": True, "enable_retries": False, "enable_graph_integration": False},
            http_fetcher=partial_timeout_fetcher,
        ),
    )

    # 7. Quota exhausted skip latency
    svc.quota_mgr.ensure_provider("hackertarget", daily_limit=1)
    q_ht = svc.quota_mgr.get_status("hackertarget")
    q_ht.requests_made_day = 1
    _run_bench(
        "quota_exhausted_skip",
        lambda: svc.plan_query("example.com", query_type=QueryType.SUBDOMAIN_ENUM, explicit_overrides={"selected_providers": "hackertarget"}),
    )

    # 8. Dry-run query cancellation responsiveness
    s_cancel = _run_bench(
        "cancel_session_roundtrip",
        lambda: svc.cancel_session(s_large.session_id),
    )
    assert s_cancel is True

    print("S40_BENCH_JSON:" + json.dumps(benchmarks))
    assert benchmarks["large_250_ct_normalization"]["elapsed_ms"] < 5000.0
    assert benchmarks["cache_hit_repeat"]["elapsed_ms"] < 500.0
