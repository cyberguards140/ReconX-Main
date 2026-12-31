"""
Stage 47 Security, Zero-Plaintext-Secret, SSRF/XXE/Traversal, RBAC, CLI, Parity & Scale Tests.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import time
import tracemalloc

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text
from typer.testing import CliRunner

from reconx.api.dependencies import get_current_user, require_operator
from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.database.models import User
from reconx.core.parameters.registry import parameter_registry
from reconx.core.repo_intel import (
    ArchivePathSafetyError,
    ExposureClassification,
    MANDATORY_REPO_GUARDS,
    RepoIntelExporter,
    RepoIntelService,
    SafePathAndArchiveGuard,
    SecretSafeRedactor,
    SsrfBlockedError,
    UrlSsrfGuard,
    get_stage47_parameter_schema,
    parse_manifest_content,
    resolve_repo_config,
)
from tests.unit.test_stage47_repo_intel import _create_isolated_stage47_db


def test_secret_redaction_no_plaintext_storage_and_false_positive_filter(tmp_path: Path):
    engine = _create_isolated_stage47_db(tmp_path)
    # Construct synthetic test credentials dynamically so no static scanner flags raw literals
    fake_ghp = "ghp_" + "Z9y8X7w6V5u4T3s2R1q0P9o8"
    fake_aws = "AKIA" + "IOSFODNN7999TEST"
    fake_env_pw = "FAKE_TEST_PASS_998877"
    sample_placeholder = "ghp_" + "EXAMPLE" + "0000000000000000"
    git_sha = "0123456789abcdef0123456789abcdef01234567"

    svc = RepoIntelService(engine)
    res = svc.run_analysis(
        workspace_id="ws_sec",
        target_scope="sec.example.com",
        texts=[
            {
                "source_url": "https://sec.example.com/.env.bak",
                "content": (
                    f"REPO=https://github.com/acme/app\n"
                    f"GITHUB_TOKEN={fake_ghp}\n"
                    f"AWS_ACCESS_KEY_ID={fake_aws}\n"
                    f"DB_PASSWORD={fake_env_pw}\n"
                    f"DOC_SAMPLE={sample_placeholder}\n"
                    f"GIT_COMMIT={git_sha}\n"
                ),
                "discovery_method": "config_artifact",
            }
        ],
        include_db_passive=False,
    )
    blob_res = json.dumps(res)
    for raw_sec in (fake_ghp, fake_aws, fake_env_pw):
        assert raw_sec not in blob_res

    crit_exps = [e for e in res["exposures"] if e["exposure_classification"] == ExposureClassification.CRITICAL_SECRET_EXPOSURE.value]
    assert len(crit_exps) >= 3
    assert all(e["secret_fingerprint"].startswith("fp_") for e in crit_exps)
    # Placeholder must not trigger critical secret exposure
    assert not any("EXAMPLE" in e["redacted_snippet"] and e["exposure_classification"] == ExposureClassification.CRITICAL_SECRET_EXPOSURE.value for e in res["exposures"])

    # Verify DB rows & all 4 export formats contain ZERO plaintext secrets
    with engine.connect() as conn:
        for tbl in ("repo_records", "repo_references", "repo_exposure_assessments", "repo_audit_logs", "repo_jobs"):
            dump = str(conn.execute(text(f"SELECT * FROM {tbl}")).fetchall())
            for raw_sec in (fake_ghp, fake_aws, fake_env_pw):
                assert raw_sec not in dump, f"Leaked in DB table {tbl}"

    for fmt in ("json", "csv", "markdown", "html"):
        exported = svc.export_workspace_report(workspace_id="ws_sec", fmt=fmt)
        for raw_sec in (fake_ghp, fake_aws, fake_env_pw):
            assert raw_sec not in exported


def test_ssrf_xxe_traversal_and_export_injection_defenses():
    for bad_url in (
        "http://127.0.0.1:8000/secret",
        "http://localhost/admin",
        "http://169.254.169.254/latest/meta-data/",
        "https://10.0.0.5/api",
        "http://[::1]/local",
        "file:///etc/passwd",
        "gopher://127.0.0.1:6379/_INFO",
    ):
        with pytest.raises(SsrfBlockedError):
            UrlSsrfGuard.validate_fetch_url(bad_url)

    for bad_path in ("../../../etc/passwd", "/etc/shadow", "C:\\Windows\\system32", "foo\x00.js"):
        with pytest.raises(ArchivePathSafetyError):
            SafePathAndArchiveGuard.validate_relative_path(bad_path)
    assert SafePathAndArchiveGuard.validate_relative_path("src/utils/../app.ts") == "src/app.ts"

    # XXE inside pom.xml is gracefully caught
    xxe_pom = '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><project></project>'
    p_res = parse_manifest_content(source_url="https://x.test/pom.xml", content=xxe_pom)
    assert p_res is not None and len(p_res.parse_warnings) == 1

    # CSV formula injection & HTML XSS escaping
    mal_report = {
        "target_scope": "<script>alert(1)</script>",
        "repositories": [{"repo_id": "1", "platform": "github", "canonical_url": "=CMD|' /C calc'!A0", "visibility": "public", "description": "@SUM(1+1)"}],
        "dependencies": [],
        "exposures": [{"exp_id": "e1", "artifact_type": "x", "source_location": "+cmd", "exposure_classification": "intentional_public_info", "redacted_snippet": "<img src=x onerror=alert(1)>"}],
    }
    csv_out = RepoIntelExporter.to_csv(mal_report)
    assert "'=CMD" in csv_out and "'@SUM" in csv_out and "'+cmd" in csv_out
    html_out = RepoIntelExporter.to_html(mal_report)
    assert "<script>alert(1)</script>" not in html_out
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_out


def test_parameter_precedence_guards_cli_api_rbac_and_dashboard_parity(tmp_path: Path, monkeypatch):
    engine = _create_isolated_stage47_db(tmp_path)
    monkeypatch.setattr("reconx.core.database.session.sync_engine", engine)

    # Schema & Parameter Registry parity
    sch = parameter_registry.get_schema("repo_intel")
    assert sch is not None
    assert sch.total_parameters == 53
    assert sch.boolean_count == 38
    assert sch.non_boolean_count == 15

    # Precedence & locked guard checks
    for guard in MANDATORY_REPO_GUARDS:
        with pytest.raises(ValueError):
            resolve_repo_config(explicit_overrides={guard: False})
    cfg_def, flags_def, _ = resolve_repo_config(profile="public_repo_enriched")
    assert cfg_def.enable_provider_enrichment is True
    assert flags_def["enable_provider_enrichment"].source == "profile"
    cfg_off, flags_off, _ = resolve_repo_config(profile="public_repo_enriched", explicit_overrides={"enable_provider_enrichment": False})
    assert cfg_off.enable_provider_enrichment is False
    assert flags_off["enable_provider_enrichment"].source == "explicit_override"

    # CLI tests
    runner = CliRunner()
    r_prof = runner.invoke(cli_app, ["repo", "profiles", "--json-out"])
    assert r_prof.exit_code == 0 and "passive_safe_baseline" in r_prof.output
    r_an = runner.invoke(cli_app, ["repo", "analyze", "--workspace", "ws_cli", "--target", "cli.example.com", "--json-out"])
    assert r_an.exit_code == 0

    # FastAPI RBAC & API checks (opt-in token mode: unauth -> 401/403, viewer blocked on POST analyze, operator succeeds)
    monkeypatch.setenv("RECONX_DEV_AUTO_LOGIN", "false")
    with TestClient(fastapi_app) as client:
        assert client.get("/api/v1/repo-intel/profiles").status_code in (401, 403)

        viewer_user = User(id="u-viewer", username="viewer", email="v@test.local", password_hash="x", role="viewer", is_active=True)
        op_user = User(id="u-op", username="operator", email="o@test.local", password_hash="x", role="operator", is_active=True)

        fastapi_app.dependency_overrides[get_current_user] = lambda: viewer_user
        try:
            assert client.get("/api/v1/repo-intel/profiles").status_code == 200
            assert client.post("/api/v1/repo-intel/analyze", json={"workspace_id": "ws_api"}).status_code == 403

            fastapi_app.dependency_overrides[require_operator] = lambda: op_user
            r_post = client.post(
                "/api/v1/repo-intel/analyze",
                json={
                    "workspace_id": "ws_api",
                    "target_scope": "api.example.com",
                    "texts": [{"source_url": "https://api.example.com/app.js", "content": "// https://github.com/acme/api-client"}],
                    "include_db_passive": False,
                },
            )
            assert r_post.status_code == 200
            data_post = r_post.json()
            assert data_post["counts"]["repositories"] == 1
            repo_id = data_post["repositories"][0]["repo_id"]

            assert client.get("/api/v1/repo-intel/overview?workspace_id=ws_api").json()["kpis"]["repositories"] == 1
            assert client.get(f"/api/v1/repo-intel/repositories/{repo_id}?workspace_id=ws_api").status_code == 200
            assert client.get("/api/v1/repo-intel/export?workspace_id=ws_api&fmt=markdown").status_code == 200
        finally:
            fastapi_app.dependency_overrides.clear()

    # Dashboard V2 parity check
    dash_html = (Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html").read_text(encoding="utf-8")
    assert 'id="tab-repo"' in dash_html
    assert 'id="view-repo"' in dash_html
    m = re.search(r"const TOOL_PARAMETER_CATALOG = (\{.*?\});", dash_html)
    assert m is not None
    dash_cat = json.loads(m.group(1))
    assert "repo_intel" in dash_cat
    assert dash_cat["repo_intel"]["total_parameters"] == 53
    assert {p["id"] for p in dash_cat["repo_intel"]["parameters"]} == {p.parameter_id for p in sch.parameters.values()}


def test_scale_and_memory_benchmark_60_repos_large_manifests(tmp_path: Path):
    engine = _create_isolated_stage47_db(tmp_path)
    svc = RepoIntelService(engine)

    texts = [
        {
            "source_url": f"https://cdn.example.com/bundle_{i}.js",
            "content": f"// repo https://github.com/acme/service-{i}\n//# sourceMappingURL=bundle_{i}.js.map\n",
            "discovery_method": "js_bundle",
        }
        for i in range(65)
    ]
    large_pkg_deps = {f"dep-pkg-{k}": f"^{k % 5}.1.0" for k in range(300)}
    manifests = [
        {"source_url": f"https://cdn.example.com/svc-{m}/package.json", "content": json.dumps({"name": f"svc-{m}", "dependencies": large_pkg_deps})}
        for m in range(3)
    ]

    tracemalloc.start()
    t0 = time.perf_counter()
    res = svc.run_analysis(workspace_id="ws_scale", target_scope="scale.example.com", texts=texts, manifests=manifests, include_db_passive=False)
    elapsed = time.perf_counter() - t0
    _cur, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    assert res["counts"]["repositories"] == 65
    assert res["counts"]["deps"] == 900
    assert elapsed < 5.0
    assert peak < 50 * 1024 * 1024
