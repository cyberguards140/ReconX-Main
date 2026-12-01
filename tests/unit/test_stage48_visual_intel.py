"""
Stage 48 Functional, Headless Chromium, Fingerprinting, Classification, OCR,
Brand, Similarity, Historical Diff, Local AI & Stage 46 Graph Tests.
"""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import json
from pathlib import Path
import threading

from alembic.migration import MigrationContext
from alembic.operations import Operations
from PIL import Image, ImageDraw
import pytest
from sqlalchemy import create_engine

from reconx.core.graph_explorer.models import GraphProjectionType
from reconx.core.graph_explorer.persistence import GraphVisualizationRepository
from reconx.core.graph_explorer.service import GraphExplorerService
from reconx.core.visual_intel import (
    CaptureStatus,
    LocalVisionAiAssistant,
    PageCategory,
    PageContentAndInterfaceClassifier,
    SimilarityLevel,
    VisualChangeType,
    VisualIntelConfig,
    VisualIntelService,
    VisualSimilarityAndHistoryEngine,
    classify_similarity_level,
    compare_visual_captures,
    detect_chromium_binary,
)


def _create_isolated_stage48_db(tmp_path: Path):
    db_file = tmp_path / "stage48_isolated.db"
    engine = create_engine(f"sqlite:///{db_file}")
    migs_dir = Path(__file__).resolve().parents[2] / "migrations" / "versions"
    for fname in (
        "p400_38_stage47_repository_metadata_intelligence.py",
        "p400_39_stage48_visual_content_intelligence.py",
    ):
        spec = importlib.util.spec_from_file_location(fname.replace(".py", ""), migs_dir / fname)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with engine.begin() as conn:
            ctx = MigrationContext.configure(conn)
            op = Operations(ctx)
            orig = mod.op
            mod.op = op
            try:
                mod.upgrade()
            finally:
                mod.op = orig
    return engine


def _png_bytes(bg: tuple[int, int, int], rect_color: tuple[int, int, int] = (20, 40, 80), size=(640, 480), accent_x: int = 30) -> bytes:
    im = Image.new("RGB", size, bg)
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, size[0], 70], fill=rect_color)
    dr.rectangle([accent_x, 120, accent_x + 220, 320], fill=(rect_color[2], rect_color[0], rect_color[1]))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_real_chromium_capture_redirects_ssrf_and_budgets(tmp_path: Path):
    c_bin, _ = detect_chromium_binary()
    assert c_bin is not None, "Expected local headless Chromium binary for real browser capture test"

    engine = _create_isolated_stage48_db(tmp_path)
    svc = VisualIntelService(engine, artifact_dir=tmp_path / "artifacts")

    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/login":
                body = b"<html><head><title>Acme Portal Sign In</title></head><body><h1>Sign in</h1><form><input type='text'/><input type='password'/><button>Log in</button></form></body></html>"
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/loop1":
                self.send_response(302)
                self.send_header("Location", "/loop2")
                self.send_header("Connection", "close")
                self.end_headers()
            elif self.path == "/loop2":
                self.send_response(302)
                self.send_header("Location", "/loop1")
                self.send_header("Connection", "close")
                self.end_headers()
            elif self.path == "/ssrf-redir":
                self.send_response(302)
                self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
                self.send_header("Connection", "close")
                self.end_headers()
            else:
                body = b"<html><title>404 Not Found</title><body>Page not found</body></html>"
                self.send_response(404)
                self.send_header("Content-Type", "text/html")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)

        def log_message(self, format, *args):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        # 1. Authorized local harness capture + login interface classification + Stage 46 graph integration
        res = svc.run_visual_analysis(
            workspace_id="ws_chrome",
            target_scope="127.0.0.1",
            urls=[
                f"http://127.0.0.1:{port}/login",
                f"http://127.0.0.1:{port}/loop1",
                f"http://127.0.0.1:{port}/ssrf-redir",
            ],
            overrides={"allow_local_harness": True, "viewport_width": 640, "viewport_height": 480, "virtual_time_budget_ms": 600, "page_load_timeout_seconds": 30},
        )
        caps = {c["url"]: c for c in res["captures"]}
        login_cap = caps[f"http://127.0.0.1:{port}/login"]
        assert login_cap["capture_status"] == CaptureStatus.CAPTURED.value, f"error_message={login_cap.get('error_message')}"
        assert caps[f"http://127.0.0.1:{port}/loop1"]["capture_status"] == CaptureStatus.RENDER_ERROR.value
        assert caps[f"http://127.0.0.1:{port}/ssrf-redir"]["capture_status"] == CaptureStatus.REDIRECT_BLOCKED.value
        assert res["counts"]["login_portals"] == 1
        assert res["classifications"][0]["primary_category"] == PageCategory.LOGIN_PAGE.value

        # 2. Verify SSRF & scope rejection without allow_local_harness & budget/cancellation
        res_block = svc.run_visual_analysis(
            workspace_id="ws_chrome",
            target_scope="allowed.example.com",
            urls=[
                "http://127.0.0.1/admin",
                "http://169.254.169.254/latest",
                "file:///etc/passwd",
                "https://evil.other.com/login",
            ],
        )
        statuses = [c["capture_status"] for c in res_block["captures"]]
        assert statuses[:3] == [CaptureStatus.BLOCKED_SSRF.value] * 3
        assert statuses[3] == CaptureStatus.BLOCKED_SCOPE.value

        res_budget = svc.run_visual_analysis(
            workspace_id="ws_chrome",
            target_scope="127.0.0.1",
            urls=[f"http://127.0.0.1:{port}/login", f"http://127.0.0.1:{port}/admin"],
            overrides={"allow_local_harness": True, "per_execution_budget": 1, "page_load_timeout_seconds": 30},
        )
        assert res_budget["counts"]["captured_ok"] == 1
        assert res_budget["captures"][1]["capture_status"] == CaptureStatus.BUDGET_EXCEEDED.value

        res_cancel = svc.run_visual_analysis(
            workspace_id="ws_chrome",
            target_scope="127.0.0.1",
            urls=[f"http://127.0.0.1:{port}/login"],
            overrides={"allow_local_harness": True},
            cancel_check=lambda: True,
        )
        assert res_cancel["captures"][0]["capture_status"] == CaptureStatus.CANCELLED.value

        # Stage 46 Graph Explorer visual_intelligence projection
        graph_svc = GraphExplorerService(GraphVisualizationRepository(engine))
        g_res = graph_svc.query_graph(
            workspace_id="ws_chrome",
            explicit_overrides={"projection": GraphProjectionType.VISUAL_INTELLIGENCE.value},
        )
        assert any(n["entity_type"] == "screenshot" for n in g_res["nodes"])
        assert any(e["category"] == "visual" for e in g_res["edges"])
    finally:
        srv.shutdown()
        srv.server_close()


def test_fingerprinting_classifier_brands_ocr_clustering_history_and_local_ai(tmp_path: Path):
    engine = _create_isolated_stage48_db(tmp_path)

    # Custom synthetic OCR & local AI callbacks
    fake_tok = "ghp_" + "A1B2C3D4E5F6G7H8I9J0K1L2"

    def mock_ocr(img_bytes: bytes, lang: str, max_chars: int):
        return f"Welcome to Grafana Dashboard\nContact ops@corp.test\nToken: {fake_tok}", [{"text": "Grafana", "x": 10, "y": 10}], 0.91

    def mock_ai(payload: dict, max_tok: int):
        return {"suggested_category": "dashboard", "confidence": 0.95, "summary": "Monitoring dashboard observed.", "model_name": "qwen2.5-vl-local", "model_version": "7b"}

    svc = VisualIntelService(engine, artifact_dir=tmp_path / "artifacts", ocr_runner=mock_ocr, ai_runner=mock_ai)

    img_dash_1 = _png_bytes((240, 245, 255), rect_color=(30, 60, 120), accent_x=40)
    img_dash_2 = _png_bytes((240, 245, 255), rect_color=(32, 62, 122), accent_x=42)  # visually similar twin
    img_nginx = _png_bytes((255, 255, 255), rect_color=(180, 30, 30), accent_x=300)

    res = svc.run_visual_analysis(
        workspace_id="ws_vis",
        target_scope="example.com",
        overrides={"enable_ocr": True, "enable_local_ai": True, "local_ai_model": "qwen2.5-vl-local", "similarity_threshold": 0.78},
        offline_fixtures=[
            {
                "url": "https://metrics-a.example.com/d/home",
                "image_bytes": img_dash_1,
                "html_content": "<html><head><title>Grafana - Overview</title></head><body><h1>Dashboards Metrics Telemetry</h1><img src='/public/img/grafana_icon.svg' alt='Grafana Logo'/></body></html>",
                "canonical_page_id": "page_a",
                "application_id": "app_metrics_a",
                "snapshot_id": "snap_1",
            },
            {
                "url": "https://metrics-b.example.com/d/home",
                "image_bytes": img_dash_2,
                "html_content": "<html><head><title>Grafana - System Overview</title></head><body><h1>Dashboards Overview Analytics</h1></body></html>",
                "canonical_page_id": "page_b",
                "application_id": "app_metrics_b",
                "snapshot_id": "snap_1",
            },
            {
                "url": "https://edge.example.com/admin",
                "image_bytes": img_nginx,
                "http_status": 404,
                "html_content": "<html><head><title>404 Not Found</title></head><body><h1>404 Not Found</h1><p>Welcome to nginx!</p></body></html>",
                "snapshot_id": "snap_1",
            },
        ],
    )

    assert res["counts"]["captures"] == 3
    assert res["counts"]["clusters"] >= 1
    assert res["clusters"][0]["similarity_level"] in (SimilarityLevel.EXACT_MATCH.value, SimilarityLevel.VERY_HIGH_SIMILARITY.value, SimilarityLevel.HIGH_SIMILARITY.value)
    # Distinct canonical IDs preserved inside cluster
    assert len(res["clusters"][0]["member_capture_ids"]) == 2

    # OCR redaction of secrets + PII
    ocr_texts = [o["extracted_text_redacted"] for o in res["ocr_results"]]
    assert all(fake_tok not in t and "ops@corp.test" not in t for t in ocr_texts)
    assert any("[REDACTED_EMAIL]" in t for t in ocr_texts)

    # Conservative brand indicator -> ownership_claimed ALWAYS False
    assert len(res["brands"]) >= 1
    assert all(b["ownership_claimed"] is False for b in res["brands"])

    # Local AI record flagged properly & confidence capped <= 0.85
    ai_recs = [x for x in res["correlations_ai"] if x["record_kind"] == "ai_assessment" and x["ai_generated"]]
    assert len(ai_recs) == 3
    assert all(x["confidence_score"] <= 0.85 and x["reviewed_state"] == "unreviewed" for x in ai_recs)

    # Anti-FP: `/admin` returning 404 Welcome to nginx MUST NOT become administrative_interface!
    cls_by_url = {res["captures"][i]["url"]: res["classifications"][i] for i in range(3)}
    assert cls_by_url["https://edge.example.com/admin"]["primary_category"] in (PageCategory.DEFAULT_SERVER_PAGE.value, PageCategory.ERROR_PAGE.value)
    assert any("Path contains '/admin'" in s for s in cls_by_url["https://edge.example.com/admin"]["contradictory_signals"])

    # Stage 45 Historical Comparison: re-run URL with significantly altered image & check diff overlay PNG created
    img_changed = _png_bytes((20, 20, 30), rect_color=(230, 190, 20), accent_x=350)
    res2 = svc.run_visual_analysis(
        workspace_id="ws_vis",
        target_scope="example.com",
        overrides={"enable_local_ai": False},
        offline_fixtures=[
            {
                "url": "https://metrics-a.example.com/d/home",
                "image_bytes": img_changed,
                "html_content": "<html><head><title>Maintenance Window</title></head><body>Scheduled maintenance in progress</body></html>",
                "snapshot_id": "snap_2",
            }
        ],
    )
    assert res2["counts"]["comparisons"] == 1
    cmp_row = res2["comparisons"][0]
    assert cmp_row["change_classification"] in (VisualChangeType.SIGNIFICANT_VISUAL_CHANGE.value, VisualChangeType.LAYOUT_CHANGE.value)
    assert cmp_row["diff_rel_path"] is not None

    # Viewport / Engine difference marked cleanly, and missing capture -> no_longer_observed
    missing_cmp = VisualSimilarityAndHistoryEngine.compare_snapshots(
        baseline_cap=svc.store.list_table("vis_captures", workspace_id="ws_vis") and None or None,
        baseline_fp=None, baseline_bytes=None, current_cap=None, current_fp=None, current_bytes=None,
    )
    assert missing_cmp.change_classification == VisualChangeType.NOT_COMPARABLE

    # Local AI cloud block + error fallback tests
    ai_err_assistant = LocalVisionAiAssistant(local_runner=lambda p, m: (_ for _ in ()).throw(RuntimeError("model crash")))
    fallback_rec = ai_err_assistant.assess_capture(
        capture=res["captures"][0] and __import__("reconx.core.visual_intel.models", fromlist=["VisualCaptureRecord"]).VisualCaptureRecord(**{**res["captures"][0], "provenance": {}}),
        deterministic_cls=__import__("reconx.core.visual_intel.models", fromlist=["PageClassificationResult"]).PageClassificationResult(**res["classifications"][0]),
        ocr_text_redacted="text",
        config=VisualIntelConfig(enable_local_ai=True, local_ai_model="local-qwen"),
    )
    assert fallback_rec.ai_generated is False and "retained deterministic category" in fallback_rec.explanation

    with pytest.raises(ValueError):
        ai_err_assistant.assess_capture(
            capture=__import__("reconx.core.visual_intel.models", fromlist=["VisualCaptureRecord"]).VisualCaptureRecord(**{**res["captures"][0], "provenance": {}}),
            deterministic_cls=__import__("reconx.core.visual_intel.models", fromlist=["PageClassificationResult"]).PageClassificationResult(**res["classifications"][0]),
            ocr_text_redacted="text",
            config=VisualIntelConfig(enable_local_ai=True, local_ai_model="https://api.openai.com/v1"),
        )


def test_classifier_page_categories_multi_signal():
    matrix = [
        ("https://a.test/", 200, {"title": "Swagger UI", "visible_text": "OpenAPI specification Endpoints BearerAuth"}, PageCategory.API_DOCUMENTATION),
        ("https://a.test/", 200, {"title": "2FA Verification", "visible_text": "Enter one-time code from authenticator app", "has_text_input": True}, PageCategory.AUTHENTICATION_PORTAL),
        ("https://a.test/", 200, {"title": "GlobalProtect", "visible_text": "SSL VPN Portal Sign in"}, PageCategory.VPN_PORTAL),
        ("https://a.test/", 200, {"title": "Roundcube Webmail", "visible_text": "Inbox Roundcube Webmail login"}, PageCategory.WEBMAIL_INTERFACE),
        ("https://a.test/", 200, {"title": "Help Center", "visible_text": "Knowledge base Contact support Submit a request"}, PageCategory.SUPPORT_PORTAL),
        ("https://a.test/", 200, {"title": "System Status", "visible_text": "All systems operational Incident history Uptime"}, PageCategory.STATUS_PAGE),
        ("https://a.test/admin", 200, {"title": "Admin Console", "visible_text": "System Settings Manage Users Administration Console"}, PageCategory.ADMINISTRATIVE_INTERFACE),
        ("https://a.test/", 503, {"title": "Maintenance", "visible_text": "Scheduled maintenance we will be right back"}, PageCategory.MAINTENANCE_PAGE),
    ]
    for url, code, dom, expected in matrix:
        r = PageContentAndInterfaceClassifier.classify(capture_id="c1", url=url, http_status=code, dom_features=dom)
        assert r.primary_category == expected, f"Expected {expected}, got {r.primary_category} for {dom}"
