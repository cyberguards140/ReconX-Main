"""
ReconX Stage 37 — Security Hardening, Secret Redaction, Injection Defense & Real Scale Benchmarks.
"""

from __future__ import annotations

import time
import tracemalloc
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event

from reconx.core.api_intelligence.models import (
    ApiEndpoint,
    ApiIntelligenceSession,
)
from reconx.core.api_intelligence.service import api_intel_service
from reconx.core.app_communication.persistence import AppCommunicationRepository
from reconx.core.app_communication.security import (
    redact_excerpt,
    sanitize_csv_cell,
    sanitize_source_location,
    validate_safe_export_path,
)
from reconx.core.app_communication.service import AppCommunicationService


def _setup_sqlite_repo(tmp_path: Path, name: str) -> AppCommunicationRepository:
    eng = create_engine(f"sqlite:///{tmp_path / name}")

    @event.listens_for(eng, "connect")
    def _fk(dbapi_conn, _rec):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    return AppCommunicationRepository(engine=eng)


def test_stage37_secret_redaction_xss_csv_and_traversal(tmp_path):
    svc = AppCommunicationService()
    svc._repo = _setup_sqlite_repo(tmp_path, "sec.db")

    malicious_js = """
    const api = axios.create({
      baseURL: "https://api.sec.example.com/v1",
      headers: {
        "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.topsecretjwtpayload.sig12345",
        "X-API-Key": "ghp_superSecretGitHubToken99887766"
      }
    });
    api.get("/users?api_key=sk_live_LivePaymentSecret12345&admin_pin=994422");
    fetch("https://evil.invalid/+cmd|'/C calc'!A0");
    """
    sess = svc.build_communication_map(
        "sec.example.com",
        raw_js_sources=[("https://sec.example.com/<script>alert(1)</script>.js", malicious_js)],
        raw_pages=[{"url": "https://sec.example.com/login?sid=sessionSecret999", "title": "<img src=x onerror=alert(9)>"}],
        explicit_overrides={
            "sensitive_parameter_names": ["admin_pin"],
            "redact_secrets": False,
            "redact_exports": False,
            "redact_dashboard_previews": False,
            "safe_source_excerpts": False,
        },
    )
    assert len(sess.warnings) >= 4

    for fmt in ("json", "markdown", "html", "csv"):
        rendered = svc.export_session(sess.session_id, fmt=fmt)
        for leak in (
            "topsecretjwtpayload",
            "ghp_superSecretGitHubToken99887766",
            "sk_live_LivePaymentSecret12345",
            "sessionSecret999",
            "AKIAIOSFODNN7EXAMPLE",
        ):
            assert leak not in rendered, f"Sensitive secret '{leak}' leaked in {fmt}"

    html_out = svc.export_session(sess.session_id, fmt="html")
    assert "<script>alert(1)</script>" not in html_out
    assert "<img src=x onerror=alert(9)>" not in html_out

    csv_out = svc.export_session(sess.session_id, fmt="csv")
    assert "\n=cmd" not in csv_out and "\n+cmd" not in csv_out
    assert sanitize_csv_cell("=cmd|'/C calc'!A0").startswith("'=cmd")

    with pytest.raises((PermissionError, ValueError)):
        validate_safe_export_path("../../etc/passwd", base_dir=str(tmp_path))
    with pytest.raises(ValueError):
        validate_safe_export_path("safe\x00evil.json")

    assert len(redact_excerpt("A" * 5000, max_len=240)) <= 243
    assert "tok_val" not in sanitize_source_location("https://u:p@host.com/x?token=tok_val")


@pytest.mark.parametrize(
    "label,n_calls,n_endpoints",
    [
        ("small", 50, 50),
        ("medium", 300, 300),
        ("large", 1200, 500),
    ],
)
def test_stage37_real_scale_benchmarks(tmp_path, label, n_calls, n_endpoints):
    svc = AppCommunicationService()
    svc._repo = _setup_sqlite_repo(tmp_path, f"bench_{label}.db")

    s34_id = f"s34-scale-{label}"
    s34 = ApiIntelligenceSession(target="scale.example.com", session_id=s34_id, profile="comprehensive_api_intelligence")
    s34.endpoints = [
        ApiEndpoint(
            endpoint_id=f"ep-scale-{label}-{i}",
            session_id=s34.session_id,
            raw_reference=f"https://api.scale.example.com/v1/resource{i}/{{id}}",
            canonical_url=f"https://api.scale.example.com/v1/resource{i}/{{id}}",
            canonical_path=f"/v1/resource{i}/{{id}}",
            base_url="https://api.scale.example.com",
            http_method="GET",
            host="api.scale.example.com",
            resource_noun=f"resource{i}",
        )
        for i in range(n_endpoints)
    ]
    api_intel_service._sessions[s34.session_id] = s34

    js_lines = ['const api = axios.create({ baseURL: "https://api.scale.example.com" });']
    for i in range(n_calls):
        js_lines.append(f'api.get("/v1/resource{i % n_endpoints}/{i}");')
    js_blob = "\n".join(js_lines)

    try:
        tracemalloc.start()
        t0 = time.perf_counter()
        sess = svc.build_communication_map(
            "scale.example.com",
            stage34_session_id=s34.session_id,
            raw_js_sources=[("https://scale.example.com/bundle.js", js_blob)],
            explicit_overrides={"max_call_sites_per_asset": max(500, n_calls + 50)},
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        g_t0 = time.perf_counter()
        gview = svc.get_graph_view(sess.session_id, max_nodes=250, max_edges=500, max_depth=3)
        graph_ms = (time.perf_counter() - g_t0) * 1000.0
        peak_mib = peak_bytes / (1024.0 * 1024.0)

        print(
            f"\n[STAGE37_BENCH:{label}] calls={n_calls} endpoints={n_endpoints} "
            f"rels={len(sess.relationships)} time_ms={elapsed_ms:.2f} "
            f"graph_ms={graph_ms:.2f} peak_mib={peak_mib:.2f} "
            f"graph_nodes={len(gview['nodes'])} graph_edges={len(gview['edges'])}"
        )
        assert len(sess.relationships) >= min(n_calls, 500)
        assert len(gview["nodes"]) <= 250
        assert len(gview["edges"]) <= 500
        assert elapsed_ms < 15000.0
        assert peak_mib < 256.0
    finally:
        api_intel_service._sessions.pop(s34.session_id, None)
