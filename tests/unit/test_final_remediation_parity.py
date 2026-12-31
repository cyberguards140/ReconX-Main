"""
Final Consolidation Regression Tests (Phase 8 Remediation Verification).
Covers:
1. Thread-safe SQLite listener attachment under 24-worker burst concurrency
   (prevents SQLAlchemy `RuntimeError: deque mutated during iteration` on `/api/v1/dedup/*`,
   `/evolution/*`, `/graph-explorer/*`, `/tool-health/*`).
2. Retired tool consistency across `/api/v1/parameters/{tool}/build` and `/api/v1/parameters/build` (HTTP 400).
3. Dashboard V2 (`reconx-dashboard-v2.html`) normalized prefixed key previews, unsupported control locks,
   and tri-state explicit/default parameter tracking.
4. Root `./reconx` launcher `.venv`-aware Python resolution.
"""

from __future__ import annotations

import concurrent.futures
import os
from pathlib import Path
import re
import subprocess
import sys

from sqlalchemy import create_engine

from fastapi.testclient import TestClient

from reconx.api.dependencies import get_current_user, require_operator
from reconx.api.main import app as fastapi_app
from reconx.config.settings import BASE_DIR
from reconx.core.database.models import User


def test_launcher_uses_venv_python_when_present():
    launcher = BASE_DIR / "reconx"
    content = launcher.read_text(encoding="utf-8")
    assert ".venv/bin/python" in content
    assert os.access(launcher, os.X_OK)


def test_retired_tools_blocked_on_parameter_build_endpoints():
    admin = User(
        id="u_ret_admin",
        username="ret_admin",
        email="ret_admin@reconx.local",
        password_hash="h",
        role="admin",
        is_active=True,
    )
    fastapi_app.dependency_overrides[get_current_user] = lambda: admin
    fastapi_app.dependency_overrides[require_operator] = lambda: admin
    try:
        with TestClient(fastapi_app) as client:
            for tid in ("nuclei", "nikto", "searchsploit", "vulners", "wpscan"):
                r1 = client.post(f"/api/v1/parameters/{tid}/build", json={"target": "example.com", "options": {}})
                assert r1.status_code == 400, f"{tid}/build returned {r1.status_code}"
                assert "retired" in r1.json()["detail"].lower()

                r2 = client.post("/api/v1/parameters/build", json={"tool_id": tid, "target": "example.com", "options": {}})
                assert r2.status_code == 400, f"/build {tid} returned {r2.status_code}"
                assert "retired" in r2.json()["detail"].lower()
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user, None)
        fastapi_app.dependency_overrides.pop(require_operator, None)


def test_concurrent_dashboard_startup_endpoints_no_listener_race(tmp_path: Path):
    db_file = tmp_path / "race_test.db"
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_file}"
    env["RECONX_DATA_DIR"] = str(tmp_path / "data")
    env["RECONX_CONFIG_DIR"] = str(tmp_path / "config")
    res = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(BASE_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, res.stderr

    # Exercise concurrent ensure_sqlite_listeners on an isolated engine + concurrent TestClient burst
    from reconx.core.database.session import ensure_sqlite_listeners
    from reconx.core.deduplication import DedupRepository, DeduplicationService

    iso_engine = create_engine(f"sqlite:///{db_file}")
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        futs = [pool.submit(ensure_sqlite_listeners, iso_engine, iso_datetimes=True) for _ in range(24)]
        for f in futs:
            f.result()
    iso_svc = DeduplicationService(DedupRepository(iso_engine))
    assert iso_svc.get_overview("default")["canonical_entities"] == 0

    admin = User(
        id="u_conc",
        username="conc_admin",
        email="conc@reconx.local",
        password_hash="h",
        role="admin",
        is_active=True,
    )
    fastapi_app.dependency_overrides[get_current_user] = lambda: admin
    fastapi_app.dependency_overrides[require_operator] = lambda: admin
    try:
        endpoints = [
            "/api/v1/dedup/overview?workspace_id=default",
            "/api/v1/dedup/entities?workspace_id=default&limit=200",
            "/api/v1/dedup/candidates?workspace_id=default&status=pending&limit=200",
            "/api/v1/dedup/conflicts?workspace_id=default&limit=200",
            "/api/v1/dedup/unresolved?workspace_id=default&limit=200",
            "/api/v1/dedup/jobs?workspace_id=default&limit=50",
            "/api/v1/evolution/overview?workspace_id=default",
            "/api/v1/graph-explorer/overview?workspace_id=default",
            "/api/v1/tool-health/overview",
        ] * 3
        with TestClient(fastapi_app, raise_server_exceptions=False) as client:
            def _fetch(url: str):
                return client.get(url).status_code

            with concurrent.futures.ThreadPoolExecutor(max_workers=18) as pool:
                statuses = list(pool.map(_fetch, endpoints))
        assert all(code == 200 for code in statuses), f"Concurrent status errors: {statuses}"
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user, None)
        fastapi_app.dependency_overrides.pop(require_operator, None)


def test_dashboard_v2_preview_normalization_tristate_and_unsupported_locks():
    html = (BASE_DIR / "src/reconx/dashboard/reconx-dashboard-v2.html").read_text(encoding="utf-8")
    assert "function _getNormalizedToolCfg(toolId)" in html
    assert "function resetSingleToolParam(toolId, paramId)" in html
    assert "function showToast(" in html
    assert "UNSUPPORTED" in html
    assert "DEFAULT (" in html and "EXPLICIT ON" in html and "EXPLICIT OFF" in html
    assert re.search(r"toggleToolParam[\s\S]*?is_supported === false", html)
    assert re.search(r"setToolParam[\s\S]*?is_supported === false", html)
