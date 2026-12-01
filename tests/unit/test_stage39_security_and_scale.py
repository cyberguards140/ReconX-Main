"""
ReconX Stage 39 — Security Hardening, SSRF/Internal Block, CNAME Loop Safety,
ReDoS Defense, Secret/Cookie Redaction, XSS/CSV/Traversal Defense, SQLite FK Cascade,
and Real Measured Scale & Memory Benchmarks.
"""

from __future__ import annotations

import json
import time
import tracemalloc
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event, text

from reconx.core.infra_intel.persistence import InfraIntelRepository
from reconx.core.infra_intel.rules import InfraRuleCatalogue
from reconx.core.infra_intel.security import (
    bounded_cname_trace,
    is_public_safe_host_or_ip,
    sanitize_csv_cell,
    sanitize_header_pair,
    sanitize_source_location,
    validate_safe_export_path,
    validate_safe_regex,
    validate_safe_validation_url,
)
from reconx.core.infra_intel.service import InfraIntelService


def _setup_sqlite_repo(tmp_path: Path, name: str) -> InfraIntelRepository:
    eng = create_engine(f"sqlite:///{tmp_path / name}")

    @event.listens_for(eng, "connect")
    def _fk(dbapi_conn, _rec):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    return InfraIntelRepository(engine=eng)


def test_stage39_redos_and_code_injection_defense():
    for bad_regex in (r"(a+)+$", r"([a-zA-Z0-9]+)*", r"(x|y){2000}", r"(?P<g>\w+)(?P=g)"):
        with pytest.raises(ValueError):
            validate_safe_regex(bad_regex, strict=True)

    for code_pat in (r"__import__('os').system('id')", r"eval('1')", r"<script>alert(1)</script>"):
        with pytest.raises(ValueError):
            validate_safe_regex(code_pat, strict=False)

    cat = InfraRuleCatalogue()
    imported, errs = cat.import_rules_json(
        json.dumps([
            {"provider_name": "BadEdge", "category": "cdn", "pattern": "(a+)+"},
            {"provider_name": "GoodCustomEdge", "category": "cdn", "header_name": "x-custom-edge", "pattern": "^edge-ok"},
        ]),
        strict=True,
    )
    assert len(imported) == 1
    assert len(errs) == 1


def test_stage39_ssrf_private_metadata_and_loop_protection(tmp_path):
    # Internal, loopback, cloud metadata & IPv6 ULA targets MUST be rejected before any validation request runs
    for restricted in (
        "http://127.0.0.1/",
        "http://localhost/admin",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.12/",
        "http://192.168.1.1/",
        "https://metadata.google.internal/",
        "https://backend.local/",
        "http://[::1]/",
        "http://[fc00::1]/",
        "https://public.example.com/\r\nX-Injected: yes",
    ):
        with pytest.raises(ValueError):
            validate_safe_validation_url(restricted)

    assert is_public_safe_host_or_ip("172.16.0.5") is False
    assert is_public_safe_host_or_ip("104.16.132.229") is True

    svc = InfraIntelService()
    svc._repo = _setup_sqlite_repo(tmp_path, "ssrf_guard.db")
    calls = []

    def never_called_fetcher(url: str, method: str, timeout: float, max_bytes: int):
        calls.append(url)
        return {"url": url, "status_code": 200, "headers": {}}

    sess = svc.analyze_infrastructure(
        "127.0.0.1",
        profile="bounded_active_optin",
        validation_fetcher=never_called_fetcher,
    )
    assert calls == []
    assert any("Blocked validation against restricted" in w or "skipped" in w for w in sess.warnings)

    # CNAME cycle depth limit protection
    hops, final_t, has_loop = bounded_cname_trace(
        "a.example.com",
        [
            {"source": "a.example.com", "target": "b.example.com"},
            {"source": "b.example.com", "target": "c.example.com"},
            {"source": "c.example.com", "target": "a.example.com"},
        ],
        max_depth=10,
    )
    assert has_loop is True
    assert len(hops) == 3
    assert final_t == "a.example.com"


def test_stage39_redaction_xss_csv_traversal_and_fk_cascade(tmp_path):
    # Path traversal blocked
    with pytest.raises(ValueError):
        validate_safe_export_path("../outside_report.json")
    with pytest.raises(ValueError):
        validate_safe_export_path("/tmp/bad_ext.exe")

    # Sensitive header & query secrets redacted
    _, hv = sanitize_header_pair("Authorization", "Bearer eyJhbGciOiJIUzI1NiJ9.secretPayload.sig")
    assert hv == "[REDACTED]"
    safe_loc = sanitize_source_location("https://app.example.com/?token=ghp_superSecret12345")
    assert "ghp_superSecret12345" not in safe_loc
    assert sanitize_csv_cell("=cmd|'/C calc'!A0").startswith("'")

    svc = InfraIntelService()
    repo = _setup_sqlite_repo(tmp_path, "sec_s39.db")
    svc._repo = repo

    sess = svc.analyze_infrastructure(
        "sec39.example.com",
        raw_dns_records=[
            {"domain": "sec39.example.com", "cnames": ["sec39.example.com.cdn.cloudflare.net"], "a": ["invalid-ip!!", "104.16.132.229"]}
        ],
        raw_http_responses=[
            {
                "url": "https://sec39.example.com/<script>alert(1)</script>?api_key=sk_live_StripeSecretKey999",
                "headers": {
                    "Server": "cloudflare",
                    "CF-Ray": "8a1-IAD",
                    "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.secretPayload.sig",
                    "Set-Cookie": "__cf_bm=cookieSecretValueXYZ; Path=/; HttpOnly",
                },
                "cookies": ["incap_ses_100=cookieSecretValueABC"],
            }
        ],
    )

    for fmt in ("json", "markdown", "html", "csv"):
        rendered = svc.export_session(sess.session_id, fmt=fmt)
        assert "secretPayload" not in rendered
        assert "sk_live_StripeSecretKey999" not in rendered
        assert "cookieSecretValueXYZ" not in rendered
        assert "cookieSecretValueABC" not in rendered
        if fmt == "html":
            assert "<script>alert(1)</script>" not in rendered

    # SQLite ON DELETE CASCADE under PRAGMA foreign_keys=ON
    with repo._engine.connect() as conn:
        pre_cnt = conn.execute(text("SELECT COUNT(*) FROM infra_intel_classifications")).scalar()
        assert pre_cnt >= 1
        conn.execute(text("DELETE FROM infra_intel_sessions WHERE session_id = :sid"), {"sid": sess.session_id})
        conn.commit()
        post_cls = conn.execute(text("SELECT COUNT(*) FROM infra_intel_classifications")).scalar()
        post_ev = conn.execute(text("SELECT COUNT(*) FROM infra_intel_evidence")).scalar()
        post_dns = conn.execute(text("SELECT COUNT(*) FROM infra_intel_dns_chains")).scalar()
        post_asn = conn.execute(text("SELECT COUNT(*) FROM infra_intel_asn_ip")).scalar()
        assert post_cls == 0
        assert post_ev == 0
        assert post_dns == 0
        assert post_asn == 0


def test_stage39_scale_and_memory_benchmark(tmp_path):
    svc = InfraIntelService()
    svc._repo = _setup_sqlite_repo(tmp_path, "scale_s39.db")

    domains = [f"svc-{i:03d}.scale39.example.com" for i in range(300)]
    raw_dns = [
        {
            "domain": d,
            "cnames": [
                {"source": d, "target": f"edge-{i % 3}.cdn.cloudflare.net", "ttl": 120}
                if i % 2 == 0
                else {"source": d, "target": f"d{i:04d}.cloudfront.net", "ttl": 60}
            ],
            "a": ["104.16.132.229" if i % 2 == 0 else "13.32.10.5"],
        }
        for i, d in enumerate(domains)
    ]
    raw_asn = [
        {
            "domain": d,
            "ip": "104.16.132.229" if i % 2 == 0 else "13.32.10.5",
            "asn": 13335 if i % 2 == 0 else 16509,
            "as_org": "Cloudflare, Inc." if i % 2 == 0 else "Amazon.com, Inc.",
        }
        for i, d in enumerate(domains)
    ]
    raw_http = [
        {
            "url": f"https://{d}/",
            "headers": (
                {"Server": "cloudflare", "CF-Ray": f"8a{i:03d}-IAD"}
                if i % 2 == 0
                else {"Via": "1.1 cloudfront", "X-Cache": "Hit from cloudfront", "Server": "nginx/1.24.0"}
            ),
            "cookies": ["__cf_bm=v"] if i % 2 == 0 else [],
        }
        for i, d in enumerate(domains)
    ]

    tracemalloc.start()
    t0 = time.perf_counter()
    sess = svc.analyze_infrastructure(
        "scale39.example.com",
        raw_dns_records=raw_dns,
        raw_ip_asn_records=raw_asn,
        raw_http_responses=raw_http,
    )
    elapsed = time.perf_counter() - t0
    _cur, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    peak_mb = peak_bytes / (1024 * 1024)
    print(
        f"\n[STAGE39_BENCHMARK] elapsed={elapsed:.3f}s peak_mem={peak_mb:.2f}MB "
        f"classifications={len(sess.classifications)} dns_chains={len(sess.dns_chains)} asn_ips={len(sess.asn_ip_records)}"
    )
    assert sess.status == "completed"
    assert len(sess.classifications) >= 300
    assert elapsed < 15.0
    assert peak_mb < 256.0
