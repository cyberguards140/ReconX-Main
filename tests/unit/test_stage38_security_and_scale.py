"""
ReconX Stage 38 — Security Hardening, ReDoS Defense, Redaction, Injection Defense,
SQLite FK Cascade, and Real Measured Scale Benchmarks.
"""

from __future__ import annotations

import json
import time
import tracemalloc
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event, text

from reconx.core.tech_intel.models import TechCategory, TechEvidenceSource, RuleMatchingMethod, TechRule
from reconx.core.tech_intel.persistence import TechIntelRepository
from reconx.core.tech_intel.rules import TechRuleCatalogue
from reconx.core.tech_intel.security import (
    redact_excerpt,
    sanitize_csv_cell,
    sanitize_header_pair,
    sanitize_source_location,
    validate_safe_export_path,
    validate_safe_regex,
)
from reconx.core.tech_intel.service import TechIntelService


def _setup_sqlite_repo(tmp_path: Path, name: str) -> TechIntelRepository:
    eng = create_engine(f"sqlite:///{tmp_path / name}")

    @event.listens_for(eng, "connect")
    def _fk(dbapi_conn, _rec):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    return TechIntelRepository(engine=eng)


def test_stage38_redos_and_code_injection_rule_safety():
    # Nested quantifier ReDoS patterns must be rejected cleanly
    for evil_pat in (
        r"(a+)+$",
        r"([a-zA-Z]+)*",
        r"(foo|bar){2000}",
        r"(?P<back>\w+)(?P=back)",
    ):
        with pytest.raises(ValueError):
            validate_safe_regex(evil_pat, strict=True)

    # Arbitrary code markers rejected regardless of strict flag
    for code_pat in (
        r"__import__('os').system('id')",
        r"eval('1+1')",
        r"<script>alert(1)</script>",
    ):
        with pytest.raises(ValueError):
            validate_safe_regex(code_pat, strict=False)

    cat = TechRuleCatalogue()
    imported, errs = cat.import_rules_json(
        json.dumps([
            {"technology_name": "EvilRule", "category": "web_server", "pattern": "(a+)+"},
            {"technology_name": "SafeCustom", "category": "backend_framework", "pattern": "X-SafeCustom"},
        ])
    )
    assert len(imported) == 1
    assert len(errs) == 1


def test_stage38_secret_cookie_xss_csv_traversal_and_fk_cascade(tmp_path):
    svc = TechIntelService()
    repo = _setup_sqlite_repo(tmp_path, "sec_s38.db")
    svc._repo = repo

    sess = svc.build_technology_inventory(
        "sec38.example.com",
        raw_http_responses=[
            {
                "url": "https://sec38.example.com/<script>alert(1)</script>?session_token=secretTok999",
                "headers": {
                    "Server": "nginx/1.25.0",
                    "Authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.superSecretJwtPayload.sig999",
                    "X-API-Key": "ghp_superSecretGitHub987654",
                },
                "cookies": ["PHPSESSID=superSecretCookieVal123456"],
                "body": '<meta name="generator" content="WordPress 6.5.2 <img src=x onerror=alert(9)>">',
            }
        ],
        raw_js_assets=[
            (
                "https://sec38.example.com/=cmd|'/C calc'!A0/app.js",
                '/*! React v18.2.0 */ fetch("/api?key=sk_live_StripeSecretKey12345");',
            )
        ],
        explicit_overrides={
            "redact_sensitive_headers": False,
            "redact_cookie_values": False,
            "redact_secrets": False,
            "redact_exports": False,
        },
    )
    assert len(sess.warnings) == 4

    for fmt in ("json", "markdown", "html", "csv"):
        out = svc.export_session(sess.session_id, fmt=fmt)
        for secret in (
            "superSecretJwtPayload",
            "ghp_superSecretGitHub987654",
            "superSecretCookieVal123456",
            "sk_live_StripeSecretKey12345",
            "secretTok999",
        ):
            assert secret not in out, f"Secret '{secret}' leaked in {fmt}"

    html_out = svc.export_session(sess.session_id, fmt="html")
    assert "<script>alert(1)</script>" not in html_out
    assert "<img src=x onerror=alert(9)>" not in html_out

    assert sanitize_csv_cell("=cmd|'/C calc'!A0").startswith("'=cmd")
    assert sanitize_header_pair("Authorization", "Bearer topsecret")[1] == "[REDACTED]"

    with pytest.raises((PermissionError, ValueError)):
        validate_safe_export_path("../../etc/passwd", base_dir=str(tmp_path))
    with pytest.raises(ValueError):
        validate_safe_export_path("safe\x00bad.json")
    assert len(redact_excerpt("Z" * 2000, max_len=240)) <= 243
    assert "secQuery" not in sanitize_source_location("https://u:p@host.com/?token=secQuery")

    # PRAGMA foreign_keys=ON CASCADE verification across child tables
    with repo._engine.begin() as conn:
        conn.execute(text("DELETE FROM tech_intel_sessions WHERE session_id = :sid"), {"sid": sess.session_id})
        for tbl in (
            "tech_intel_detections",
            "tech_intel_evidence",
            "tech_intel_versions",
            "tech_intel_associations",
            "tech_intel_snapshots",
        ):
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar()
            assert cnt == 0, f"Orphaned rows remained in {tbl}: {cnt}"


@pytest.mark.parametrize(
    "label,n_pages,n_assets,n_custom_rules",
    [
        ("small", 20, 20, 0),
        ("medium", 100, 100, 200),
        ("large", 300, 300, 1000),
    ],
)
def test_stage38_real_scale_benchmarks(tmp_path, label, n_pages, n_assets, n_custom_rules):
    cat = TechRuleCatalogue()
    t_rules0 = time.perf_counter()
    for idx in range(n_custom_rules):
        cat.add_rule(
            TechRule(
                rule_id=f"bench.rule.{idx}",
                rule_name=f"BenchTech{idx}",
                tech_id=f"benchtech{idx}",
                technology_name=f"BenchTech{idx}",
                category=TechCategory.JS_LIBRARY,
                vendor="BenchVendor",
                evidence_source=TechEvidenceSource.JS_BANNER,
                matching_method=RuleMatchingMethod.JS_BANNER_REGEX,
                pattern=rf"BenchLib{idx}/([\d.]+)",
                is_builtin=False,
            ),
            strict=True,
        )
    rule_compile_ms = (time.perf_counter() - t_rules0) * 1000.0

    svc = TechIntelService(rule_catalogue=cat)
    svc._repo = _setup_sqlite_repo(tmp_path, f"bench_{label}.db")

    html_pages = [
        (f"https://bench.example.com/page{i}", '<meta name="generator" content="WordPress 6.5.2"><div id="__NEXT_DATA__">{}</div>')
        for i in range(n_pages)
    ]
    js_assets = [
        (f"https://bench.example.com/assets/chunk{i}.js", "/*! React v18.2.0 */ /*! jQuery v3.7.1 */ axios.create(); __webpack_require__(0);")
        for i in range(n_assets)
    ]

    tracemalloc.start()
    t0 = time.perf_counter()
    sess = svc.build_technology_inventory(
        "bench.example.com",
        raw_html_pages=html_pages,
        raw_js_assets=js_assets,
        raw_http_responses=[{"url": "https://bench.example.com/", "headers": {"Server": "nginx/1.25.0", "CF-RAY": "99aa-LAX"}}],
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    g0 = time.perf_counter()
    gview = svc.get_graph_view(sess.session_id, max_nodes=250, max_edges=500, max_depth=3)
    graph_ms = (time.perf_counter() - g0) * 1000.0
    peak_mib = peak_bytes / (1024.0 * 1024.0)

    print(
        f"\n[STAGE38_BENCH:{label}] pages={n_pages} assets={n_assets} total_rules={len(cat._rules)} "
        f"rule_compile_ms={rule_compile_ms:.2f} elapsed_ms={elapsed_ms:.2f} graph_ms={graph_ms:.2f} "
        f"peak_mib={peak_mib:.2f} detections={len(sess.detections)} graph_nodes={len(gview['nodes'])}"
    )
    assert len(sess.detections) >= 5
    assert len(gview["nodes"]) <= 250
    assert len(gview["edges"]) <= 500
    assert elapsed_ms < 25000.0
    assert peak_mib < 256.0
