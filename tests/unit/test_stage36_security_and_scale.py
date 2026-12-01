"""
ReconX Stage 36 — Adversarial Security, Non-Overridable Redaction, XSS/CSV Injection,
Bounded DoS, Path Traversal & Performance Scale Benchmark Suite.
"""

from __future__ import annotations

import json
from pathlib import Path
import time
import tracemalloc

import pytest

from reconx.core.api_parameters.body_extractor import BodyPropertyExtractor
from reconx.core.api_parameters.exporter import ParameterExporter
from reconx.core.api_parameters.models import ParameterConfig
from reconx.core.api_parameters.security import (
    sanitize_csv_cell,
    sanitize_param_name,
    validate_safe_export_path,
)
from reconx.core.api_parameters.service import ApiParameterService


def test_mandatory_redaction_cannot_be_overridden_and_blocks_all_secrets(tmp_path: Path):
    svc = ApiParameterService(db_url=f"sqlite:///{tmp_path}/s36_sec.db")
    sess = svc.build_inventory(
        "sec.example.com",
        raw_urls=[
            "https://admin:hunter2@sec.example.com/auth/callback?access_token=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3OCJ9.sig&api_key=sk_live_SECRET999"
        ],
        raw_json_bodies=[
            ("/auth/login", "POST", json.dumps({"password": "MyUltraSecretPassword1!", "nested": {"secret_key": "AKIA1234567890ABCDEF"}}))
        ],
        explicit_overrides={
            "redact_query_values": False,
            "redact_header_values": False,
            "redact_cookie_values": False,
            "redact_example_values": False,
            "redact_body_examples": False,
        },
    )

    assert len(sess.warnings) == 5
    for flag in (
        "redact_query_values",
        "redact_header_values",
        "redact_cookie_values",
        "redact_example_values",
        "redact_body_examples",
    ):
        assert getattr(sess.config, flag) is True
        assert sess.config.resolved_flags[flag].value is True

    forbidden_secrets = [
        "hunter2",
        "eyJhbGciOiJIUzI1NiJ9",
        "sk_live_SECRET999",
        "MyUltraSecretPassword1!",
        "AKIA1234567890ABCDEF",
    ]
    for fmt in ("json", "markdown", "html", "csv"):
        rendered = ParameterExporter.export(sess, fmt=fmt)
        for sec in forbidden_secrets:
            assert sec not in rendered, f"Secret '{sec}' leaked in {fmt} export"


def test_xss_html_escaping_csv_injection_and_path_traversal_guards(tmp_path: Path):
    svc = ApiParameterService()
    sess = svc.build_inventory(
        "<script>alert(1)</script>.example.com",
        raw_urls=[
            "https://app.example.com/v1/<img src=x onerror=alert(1)>?=cmd|'/C calc'!A0=1&+SUM(1,2)=x&@import=y"
        ],
    )

    html_doc = ParameterExporter.to_html(sess)
    assert "<script>alert(1)</script>" not in html_doc
    assert "<img src=x" not in html_doc
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_doc

    csv_doc = ParameterExporter.to_csv(sess)
    for danger_cell in ("=cmd|'/C calc'!A0", "+SUM(1,2)", "@import"):
        assert f"\n{danger_cell}" not in csv_doc
    assert sanitize_csv_cell("=HYPERLINK(\"http://evil\")").startswith("'=")

    with pytest.raises(PermissionError):
        validate_safe_export_path(str(tmp_path / ".." / "escape.csv"), base_dir=str(tmp_path))

    safe_ok = validate_safe_export_path(str(tmp_path / "report.csv"), base_dir=str(tmp_path))
    assert safe_ok.parent == tmp_path.resolve()


def test_bounded_dos_circular_ref_xxe_and_malformed_inputs():
    ext = BodyPropertyExtractor()

    # XXE attack payload neutralized safely
    xxe = '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><root>&xxe;</root>'
    assert ext.extract_from_safe_xml(xxe, application="x", host="x", endpoint_path="/xml") == []

    # Circular $ref inside requestBody terminates cleanly
    circ_root = {
        "components": {
            "schemas": {
                "Node": {
                    "type": "object",
                    "properties": {"next": {"$ref": "#/components/schemas/Node"}, "val": {"type": "string"}},
                }
            }
        }
    }
    params, props = ext.extract_from_schema_node(
        schema_obj={"$ref": "#/components/schemas/Node"},
        root_doc=circ_root,
        application="x",
        host="x",
        endpoint_path="/node",
        http_method="POST",
        content_type="application/json",
        config=ParameterConfig(max_structural_path_depth=6),
    )
    assert any(p.original_name == "val" for p in params)
    assert len(props) < 100

    # Deeply nested JSON capped by max_structural_path_depth
    deep_obj = {"leaf": "ok"}
    for _ in range(40):
        deep_obj = {"nested": deep_obj}
    deep_params, _ = ext.extract_from_json_payload(
        json.dumps(deep_obj),
        application="x",
        host="x",
        endpoint_path="/deep",
        config=ParameterConfig(max_structural_path_depth=8),
    )
    assert len(deep_params) <= 9

    # Overlong parameter name with control chars is sanitized cleanly
    cleaned, was_trunc = sanitize_param_name("abc\x00\x07" + ("x" * 1000))
    assert was_trunc is True
    assert len(cleaned) == 512
    assert "\x00" not in cleaned


def test_stage36_performance_and_memory_benchmarks(tmp_path: Path):
    svc = ApiParameterService(db_url=f"sqlite:///{tmp_path}/s36_bench.db")

    def _run_case(n_endpoints: int, params_per_url: int):
        urls = [
            f"https://bench.example.com/api/v1/res_{i}?"
            + "&".join(f"param_{j}=val_{i}_{j}" for j in range(params_per_url))
            for i in range(n_endpoints)
        ]
        js_snippets = [
            (f"https://bench.example.com/chunk_{i}.js", f"fetch('/api/v1/res_{i}?filter=active&sort=asc');")
            for i in range(min(n_endpoints, 50))
        ]
        tracemalloc.start()
        t0 = time.perf_counter()
        sess = svc.build_inventory(
            "bench.example.com",
            raw_urls=urls,
            raw_js_sources=js_snippets,
        )
        elapsed = time.perf_counter() - t0
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        return sess, elapsed, peak_bytes / (1024 * 1024)

    # Small (5 endpoints x 5 params = 25 occurrences)
    s_sess, t_small, m_small = _run_case(5, 5)
    assert s_sess.status == "completed"
    assert t_small < 2.0

    # Medium (50 endpoints x 10 params = 500 occurrences)
    m_sess, t_med, m_med = _run_case(50, 10)
    assert m_sess.status == "completed"
    assert t_med < 5.0

    # Large (200 endpoints x 15 params = 3000 query occurrences)
    l_sess, t_large, m_large = _run_case(200, 15)
    assert l_sess.status == "completed"
    assert l_sess.summary_counts["query_string_count"] == 3000
    assert t_large < 15.0

    print(
        f"BENCHMARK small={t_small:.4f}s/{m_small:.2f}MiB | "
        f"medium={t_med:.4f}s/{m_med:.2f}MiB | "
        f"large={t_large:.4f}s/{m_large:.2f}MiB"
    )
