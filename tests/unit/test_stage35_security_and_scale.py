"""
ReconX Stage 35 — Adversarial Security, SSRF, YAML Bomb, Path Traversal,
Secret Redaction, XSS & Scale Performance Benchmark Suite.
"""

from __future__ import annotations

import json
from pathlib import Path
import time
from unittest.mock import patch

import pytest

from reconx.core.api_schema.discovery import SafeSpecRetriever
from reconx.core.api_schema.exporter import SchemaExporter
from reconx.core.api_schema.models import ApiSchemaConfig, RetrievalStatus, SourceKind
from reconx.core.api_schema.security import (
    BoundedParseError,
    safe_load_yaml_bounded,
    validate_local_import_path,
    validate_retrieval_url,
)
from reconx.core.api_schema.service import ApiSchemaService


def test_ssrf_and_dns_rebinding_blocks():
    # Loopback, RFC1918, cloud metadata, bad schemes, userinfo
    for bad_url in (
        "http://127.0.0.1/openapi.json",
        "http://localhost:8080/swagger.json",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/openapi.json",
        "http://192.168.1.10/openapi.json",
        "file:///etc/passwd",
        "ftp://example.com/openapi.json",
        "https://admin:hunter2@example.com/openapi.json",
    ):
        ok, reason, _, _ = validate_retrieval_url(bad_url, allow_private_network=False)
        assert ok is False, f"Expected SSRF/URL rejection for {bad_url}"

    # DNS rebinding simulation: benign hostname resolves to metadata or loopback IP
    with patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("169.254.169.254", 443))]):
        ok, reason, _, _ = validate_retrieval_url("https://api.example.com/openapi.json", allow_private_network=False)
        assert ok is False
        assert "link-local" in reason.lower() or "metadata" in reason.lower()

    with patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("127.0.0.1", 443))]):
        ok, reason, _, _ = validate_retrieval_url("https://api.example.com/openapi.json", allow_private_network=False)
        assert ok is False
        assert "rebinding" in reason.lower() or "private" in reason.lower()

    # Even with allow_private_network=True, cloud metadata stays strictly blocked
    with patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("169.254.169.254", 80))]):
        ok, _, _, _ = validate_retrieval_url("http://meta-alias.internal/openapi.json", allow_private_network=True)
        assert ok is False


@pytest.mark.asyncio
async def test_redirect_to_internal_ssrf_blocked():
    cfg = ApiSchemaConfig(
        profile="authorized_url_fetch",
        enable_retrieval=True,
        follow_redirects=True,
        max_redirects=3,
        allow_private_network=False,
    )
    retriever = SafeSpecRetriever()

    class FakeResp:
        def __init__(self, status, headers):
            self.status_code = status
            self.headers = headers

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def aiter_bytes(self):
            yield b""

    with patch("reconx.core.api_schema.discovery.validate_retrieval_url") as mock_val, patch(
        "httpx.AsyncClient.stream", return_value=FakeResp(302, {"location": "http://169.254.169.254/latest"})
    ):
        mock_val.side_effect = [
            (True, "https://public.example.com/openapi.json", "public.example.com", ["93.184.216.34"]),
            (False, "Blocked link-local metadata redirect", "169.254.169.254", []),
        ]
        src, body = await retriever.fetch_url("https://public.example.com/openapi.json", cfg)
        assert src.status == RetrievalStatus.BLOCKED_REDIRECT
        assert body is None


def test_malicious_yaml_bombs_custom_tags_and_depth_bounds():
    # 1. Billion laughs YAML alias amplification
    bomb = "a: &a [lol, lol, lol, lol, lol, lol, lol, lol, lol]\n"
    bomb += "\n".join(f"x{i}: &x{i} [*a, *a, *a, *a, *a, *a, *a, *a, *a, *a]" for i in range(25))
    with pytest.raises(BoundedParseError):
        safe_load_yaml_bounded(bomb, max_depth=32, max_nodes=50000, max_alias_expansions=50)

    # 2. Unsafe Python execution tag
    evil_tag = "openapi: 3.0.0\ninfo:\n  title: !!python/object/apply:os.system ['id']\n"
    with pytest.raises(BoundedParseError):
        safe_load_yaml_bounded(evil_tag)

    # 3. Excessive nesting depth
    deep = ("a: " * 40) + "leaf"
    deep_yaml = "\n".join(("  " * i) + "a:" for i in range(40)) + ("\n" + ("  " * 40) + "leaf: 1")
    with pytest.raises(BoundedParseError):
        safe_load_yaml_bounded(deep_yaml, max_depth=16)


def test_path_traversal_and_oversized_import_blocked(tmp_path: Path):
    allowed = tmp_path / "specs"
    allowed.mkdir()
    outside = tmp_path / "secret.yaml"
    outside.write_text("secret: value", encoding="utf-8")

    # Direct traversal outside base_import_dir
    with pytest.raises(PermissionError):
        validate_local_import_path(str(allowed / ".." / "secret.yaml"), base_import_dir=str(allowed))

    # Symlink escape outside base_import_dir
    escape_link = allowed / "link.yaml"
    escape_link.symlink_to(outside)
    with pytest.raises(PermissionError):
        validate_local_import_path(str(escape_link), base_import_dir=str(allowed))

    # Oversized local file rejection
    big = allowed / "huge.json"
    big.write_bytes(b"{}" + b" " * 4096)
    with pytest.raises(BoundedParseError):
        validate_local_import_path(str(big), base_import_dir=str(allowed), max_bytes=1024)


def test_secret_redaction_and_html_xss_escaping(tmp_path: Path):
    svc = ApiSchemaService(db_url=f"sqlite:///{tmp_path}/s35_sec.db")
    malicious_and_secret_spec = json.dumps({
        "openapi": "3.0.3",
        "info": {"title": "<script>alert('xss')</script> API", "version": "1.0"},
        "servers": [{"url": "https://deploy_user:SuperSecretPass99@api.example.com/v1"}],
        "paths": {
            "/login": {
                "post": {
                    "operationId": "<img src=x onerror=alert(1)>",
                    "parameters": [
                        {
                            "name": "api_key",
                            "in": "header",
                            "schema": {"type": "string", "default": "sk_live_REALKEY1234567890ABCD"},
                        },
                        {
                            "name": "Authorization",
                            "in": "header",
                            "example": "Bearer eyJhbGciOiJIUzI1NiJ9.payloadpayload.sig",
                        },
                    ],
                    "responses": {"200": {"description": "AWS token AKIA1234567890ABCDEF"}},
                }
            }
        },
    })

    sess = svc.import_raw_specs(target="sec.example.com", raw_specs=[("xss.json", malicious_and_secret_spec, SourceKind.INLINE)])
    doc = sess.specs[0]
    assert doc.redacted_secrets_count >= 3
    assert "SuperSecretPass99" not in doc.raw_redacted_text
    assert "sk_live_REALKEY" not in doc.raw_redacted_text
    assert "eyJhbGciOiJIUzI1NiJ9" not in doc.raw_redacted_text
    assert "AKIA1234567890ABCDEF" not in doc.raw_redacted_text

    html_out = SchemaExporter.to_html(sess)
    assert "<script>" not in html_out
    assert "<img src=x" not in html_out
    assert "&lt;script&gt;" in html_out
    assert "SuperSecretPass99" not in html_out


def test_performance_scale_benchmark(tmp_path: Path):
    """Benchmark small (10 ops), medium (150 ops), and large (600 ops) OpenAPI specs."""
    svc = ApiSchemaService(db_url=f"sqlite:///{tmp_path}/s35_bench.db")

    def _build_spec(n_paths: int) -> str:
        paths = {}
        for i in range(n_paths):
            paths[f"/v1/resource_{i}/{{id}}"] = {
                "get": {
                    "operationId": f"getRes{i}",
                    "parameters": [
                        {"name": "id", "in": "path", "required": True, "schema": {"type": "string"}},
                        {"name": "filter", "in": "query", "schema": {"type": "string"}},
                    ],
                    "responses": {"200": {"description": "OK", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Item"}}}}},
                },
                "post": {
                    "operationId": f"createRes{i}",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Item"}}}},
                    "responses": {"201": {"description": "Created"}},
                },
            }
        return json.dumps({
            "openapi": "3.0.3",
            "info": {"title": f"Bench-{n_paths}", "version": "1.0"},
            "components": {"schemas": {"Item": {"type": "object", "required": ["id"], "properties": {"id": {"type": "string"}, "name": {"type": "string"}}}}},
            "paths": paths,
        })

    timings = {}
    for label, n_paths in (("small", 5), ("medium", 75), ("large", 300)):
        payload = _build_spec(n_paths)
        t0 = time.perf_counter()
        sess = svc.import_raw_specs(target=f"bench-{label}.example.com", raw_specs=[(f"{label}.json", payload, SourceKind.INLINE)])
        elapsed = time.perf_counter() - t0
        timings[label] = elapsed
        assert sess.specs[0].operation_count == n_paths * 2
        assert elapsed < 10.0, f"{label} benchmark took unexpectedly long: {elapsed:.3f}s"

    assert timings["small"] < 2.0
