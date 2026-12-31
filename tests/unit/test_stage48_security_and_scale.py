"""
Stage 48 Security, Artifact Integrity, Export Sanitization, RBAC API, CLI,
Parameter Parity & Scale Benchmark Tests.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import time
import tracemalloc

from fastapi.testclient import TestClient
import pytest
from typer.testing import CliRunner

from reconx.api.dependencies import get_current_user, require_operator
from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.database.models import User
from reconx.core.parameters.registry import parameter_registry
from reconx.core.visual_intel import (
    MANDATORY_VISUAL_GUARDS,
    VisualArtifactStore,
    VisualIntelExporter,
    VisualIntelService,
    VisualPathSafetyError,
    resolve_safe_artifact_file,
    resolve_visual_config,
)
from tests.unit.test_stage48_visual_intel import _create_isolated_stage48_db, _png_bytes


def test_artifact_integrity_quota_path_traversal_and_export_sanitization(tmp_path: Path):
    store = VisualArtifactStore(tmp_path / "vis_store")

    # Reject corrupt non-image bytes and oversized payload
    with pytest.raises(ValueError):
        store.store_image_bytes(raw_bytes=b"NOT_A_PNG_CORRUPT", workspace_id="ws_a")
    with pytest.raises(ValueError):
        store.store_image_bytes(raw_bytes=b"X" * 2048, workspace_id="ws_a", max_bytes=1024)

    # Path traversal blocked
    for bad in ("../etc/passwd", "/etc/shadow", "C:\\Windows\\win.ini", "sub/../../escape.png", "bad\x00.png"):
        with pytest.raises(VisualPathSafetyError):
            resolve_safe_artifact_file(tmp_path / "vis_store", bad)

    # Valid save -> deduplication -> tamper detection -> missing detection
    png = _png_bytes((220, 230, 240))
    a1 = store.store_image_bytes(raw_bytes=png, workspace_id="ws_a")
    a2 = store.store_image_bytes(raw_bytes=png, workspace_id="ws_a")
    assert a1.content_sha256 == a2.content_sha256
    assert store.verify_integrity(a1) == "verified"

    full_file = resolve_safe_artifact_file(tmp_path / "vis_store", a1.storage_rel_path)
    full_file.write_bytes(b"TAMPERED_BYTES")
    assert store.verify_integrity(a1) == "hash_mismatch"
    full_file.unlink()
    assert store.verify_integrity(a1) == "missing"

    # CSV formula injection & HTML XSS neutralization
    fake_tok = "AKIA" + "IOSFODNN7888TEST"
    report = {
        "target_scope": "<script>alert(1)</script>",
        "captures": [{"capture_id": "c1", "url": "=CMD|' /C calc'!A0", "capture_status": "captured", "rendering_engine": "chromium", "page_title": f"@SUM(1,1) {fake_tok} <img src=x onerror=alert(1)>"}],
        "classifications": [{"capture_id": "c1", "primary_category": "login_page", "interface_subtype": "login_interface", "confidence_score": 0.9}],
        "brands": [],
    }
    csv_blob = VisualIntelExporter.to_csv(report)
    assert "'=CMD" in csv_blob and "'@SUM" in csv_blob and fake_tok not in csv_blob
    html_blob = VisualIntelExporter.to_html(report)
    assert "<script>alert(1)</script>" not in html_blob and "&lt;script&gt;alert(1)&lt;/script&gt;" in html_blob
    assert fake_tok not in VisualIntelExporter.to_json(report)


def test_parameter_precedence_guards_cli_api_rbac_and_dashboard_parity(tmp_path: Path, monkeypatch):
    engine = _create_isolated_stage48_db(tmp_path)
    monkeypatch.setattr("reconx.core.database.session.sync_engine", engine)
    # Keep temporary artifact directory isolated inside tmp_path
    orig_init = VisualIntelService.__init__

    def _patched_init(self, eng=None, **kw):
        kw.setdefault("artifact_dir", tmp_path / "api_artifacts")
        orig_init(self, eng, **kw)

    monkeypatch.setattr(VisualIntelService, "__init__", _patched_init)

    sch = parameter_registry.get_schema("visual_intel")
    assert sch is not None
    assert sch.total_parameters == 66
    assert sch.boolean_count == 40
    assert sch.non_boolean_count == 26

    # Guard enforcement
    for guard in MANDATORY_VISUAL_GUARDS:
        with pytest.raises(ValueError):
            resolve_visual_config(explicit_overrides={guard: False})
    cfg_p, flg_p, _ = resolve_visual_config(profile="high_res_fullpage_audit")
    assert cfg_p.full_page is True and flg_p["full_page"].source == "profile"
    cfg_off, flg_off, _ = resolve_visual_config(profile="high_res_fullpage_audit", explicit_overrides={"full_page": False})
    assert cfg_off.full_page is False and flg_off["full_page"].source == "explicit_override"

    # CLI checks
    runner = CliRunner()
    r_prof = runner.invoke(cli_app, ["visual", "profiles", "--json-out"])
    assert r_prof.exit_code == 0 and "safe_headless_baseline" in r_prof.output
    r_cap = runner.invoke(cli_app, ["visual", "capture", "--workspace", "ws_cli", "--dry-run", "--json-out"])
    assert r_cap.exit_code == 0

    # Authenticated RBAC FastAPI checks (opt-in token mode: 401/403 -> viewer blocked on POST analyze -> operator allowed + safe artifact PNG fetch)
    monkeypatch.setenv("RECONX_DEV_AUTO_LOGIN", "false")
    with TestClient(fastapi_app) as client:
        assert client.get("/api/v1/visual-intel/profiles").status_code in (401, 403)
        viewer = User(id="u_v", username="viewer", email="v@t.local", password_hash="x", role="viewer", is_active=True)
        operator = User(id="u_o", username="operator", email="o@t.local", password_hash="x", role="operator", is_active=True)

        fastapi_app.dependency_overrides[get_current_user] = lambda: viewer
        try:
            assert client.get("/api/v1/visual-intel/profiles").status_code == 200
            assert client.post("/api/v1/visual-intel/analyze", json={"workspace_id": "ws_api"}).status_code == 403

            fastapi_app.dependency_overrides[require_operator] = lambda: operator
            r_post = client.post(
                "/api/v1/visual-intel/analyze",
                json={
                    "workspace_id": "ws_api",
                    "target_scope": "app.example.com",
                    "offline_fixtures": [
                        {
                            "url": "https://app.example.com/signin",
                            "html_content": "<html><title>Sign In</title><form><input type='password'/></form></html>",
                        }
                    ],
                },
            )
            assert r_post.status_code == 200
            payload = r_post.json()
            assert payload["counts"]["captured_ok"] == 1
            art_id = payload["artifacts"][0]["artifact_id"]
            cls_id = payload["classifications"][0]["cls_id"]

            r_img = client.get(f"/api/v1/visual-intel/artifacts/{art_id}/image?workspace_id=ws_api&thumb=true")
            assert r_img.status_code == 200 and r_img.headers["content-type"] == "image/png"
            # Cross-workspace image isolation
            assert client.get(f"/api/v1/visual-intel/artifacts/{art_id}/image?workspace_id=other_ws").status_code == 404

            assert client.post(f"/api/v1/visual-intel/review/classification/{cls_id}", json={"workspace_id": "ws_api", "review_state": "confirmed"}).status_code == 200
            assert client.get("/api/v1/visual-intel/export?workspace_id=ws_api&fmt=csv").status_code == 200
        finally:
            fastapi_app.dependency_overrides.clear()

    # Dashboard V2 parity verification
    dash_html = (Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html").read_text(encoding="utf-8")
    assert 'id="tab-visual"' in dash_html
    assert 'id="view-visual"' in dash_html
    m = re.search(r"const TOOL_PARAMETER_CATALOG = (\{.*?\});", dash_html)
    assert m is not None
    dash_cat = json.loads(m.group(1))
    assert "visual_intel" in dash_cat
    assert dash_cat["visual_intel"]["total_parameters"] == 66
    assert {p["id"] for p in dash_cat["visual_intel"]["parameters"]} == {p.parameter_id for p in sch.parameters.values()}


def test_visual_scale_and_memory_benchmark_32_pages(tmp_path: Path):
    engine = _create_isolated_stage48_db(tmp_path)
    svc = VisualIntelService(engine, artifact_dir=tmp_path / "bench_artifacts")

    fixtures = [
        {
            "url": f"https://portal-{i % 5}.example.com/page_{i}",
            "image_bytes": _png_bytes((200 + (i % 4) * 10, 220, 240), rect_color=(30 + (i % 4) * 20, 60, 120), accent_x=20 + (i % 4) * 60),
            "html_content": f"<html><title>Portal Dashboard {i}</title><body>Dashboard metrics overview {i}</body></html>",
        }
        for i in range(32)
    ]

    tracemalloc.start()
    t0 = time.perf_counter()
    res = svc.run_visual_analysis(workspace_id="ws_scale", target_scope="example.com", offline_fixtures=fixtures)
    elapsed = time.perf_counter() - t0
    _cur, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    assert res["counts"]["captures"] == 32
    assert res["counts"]["fingerprints"] == 32
    assert res["counts"]["clusters"] >= 1
    assert elapsed < 10.0
    assert peak < 60 * 1024 * 1024
