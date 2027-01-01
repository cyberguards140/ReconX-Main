"""Focused regression tests for RX-01 through RX-09 and security triage fixes."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.api_intelligence.validator import SafeEndpointValidator
from reconx.core.certificates.tls import TLSHandshakeCollector
from reconx.core.database.session import get_db, inspect_database_schema_status
from reconx.core.dependency_manager.doctor import Doctor
from reconx.core.execution.models import ExecutionRequest, ExecutionState
from reconx.core.execution.service import execution_service
from reconx.core.plugins.manager import PluginManager
from reconx.core.plugins.registry import PluginRegistry

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_rx01_dnsx_fallback_provenance_preserved(tmp_path: Path):
    """When dnsx binary is missing, ExecutionResult and manifest report fallback, NOT native."""
    with patch("shutil.which", return_value=None):
        res = asyncio.run(
            execution_service.run_tool(
                ExecutionRequest(tool_id="dnsx", target="nonexistent-rx01.invalid", timeout=10.0)
            )
        )
    assert res.execution_mode == "fallback"
    assert res.capability_level == "reduced"
    assert res.fallback_reason and "dnsx" in res.fallback_reason.lower()
    assert res.command_args and res.command_args[0] == "python-dns-resolver"

    manifest = execution_service.evidence.get_manifest(res.execution_id)
    assert manifest is not None
    assert manifest.metadata["execution_mode"] == "fallback"
    assert manifest.metadata["capability_level"] == "reduced"
    assert manifest.metadata["fallback_reason"] == res.fallback_reason
    assert manifest.command_sanitized[0] == "python-dns-resolver"

    client = TestClient(fastapi_app)
    r_status = client.get(f"/api/v1/executions/{res.execution_id}")
    assert r_status.status_code == 200
    body = r_status.json()
    assert body["execution_mode"] == "fallback"
    assert body["capability_level"] == "reduced"
    assert body["fallback_reason"] == res.fallback_reason


def test_rx01_unavailable_tool_reports_unavailable():
    """Tool without binary and without Python fallback reports unavailable and FAILED."""
    with patch("shutil.which", return_value=None):
        res = asyncio.run(
            execution_service.run_tool(
                ExecutionRequest(tool_id="nmap", target="example.com", timeout=5.0)
            )
        )
    assert res.state == ExecutionState.FAILED
    assert res.exit_code != 0
    assert res.execution_mode == "unavailable"
    assert res.capability_level == "none"
    assert res.fallback_reason and "missing" in res.fallback_reason.lower()


def test_rx02_uninitialized_db_detected_by_helper_doctor_and_health(tmp_path: Path):
    """Empty SQLite DB is detected as uninitialized without modifying it."""
    empty_db = tmp_path / "empty.db"
    sync_eng = create_engine(f"sqlite:///{empty_db}")
    with sync_eng.connect() as conn:
        conn.execute(text("SELECT 1"))

    info = inspect_database_schema_status(sync_eng)
    assert info["status"] == "uninitialized"
    assert set(info["missing_tables"]) == {"alembic_version", "users", "projects", "jobs"}
    assert "upgrade head" in info["remediation"]

    # Health endpoints return 503 for uninitialized DB
    async_eng = create_async_engine(f"sqlite+aiosqlite:///{empty_db}")
    maker = async_sessionmaker(async_eng, class_=AsyncSession, expire_on_commit=False)

    async def _ov_empty():
        async with maker() as s:
            yield s

    fastapi_app.dependency_overrides[get_db] = _ov_empty
    try:
        client = TestClient(fastapi_app)
        assert client.get("/api/health").status_code == 503
        assert client.get("/api/health").json()["database"] == "uninitialized"
        assert client.get("/api/health/ready").status_code == 503
        assert client.get("/api/health/live").status_code == 200
    finally:
        fastapi_app.dependency_overrides.pop(get_db, None)
        asyncio.run(async_eng.dispose())

    # Doctor reports schema check failure on uninitialized DB
    with patch("reconx.core.database.session.sync_engine", sync_eng):
        doc = Doctor()
        doc.run_all()
        schema_chk = next(c for c in doc.checks if c["name"] == "Database schema")
        assert schema_chk["status"] is False
        assert "uninitialized" in schema_chk["detail"].lower()
        assert doc.summary()["failed"] >= 1
    sync_eng.dispose()


def test_rx03_executions_run_blocks_restricted_targets():
    """/api/v1/executions/run matches /api/v1/tools/{id}/run SSRF/loopback blocking."""
    client = TestClient(fastapi_app)
    for bad_target in ("127.0.0.1", "localhost", "http://169.254.169.254/latest/meta-data/"):
        r_exec = client.post(
            "/api/v1/executions/run",
            json={"tool_id": "dnsx", "target": bad_target},
        )
        assert r_exec.status_code == 400, f"Expected 400 for {bad_target}, got {r_exec.status_code}: {r_exec.text}"
        assert "restricted" in r_exec.text.lower()


def test_rx04_plugin_registry_distinguishes_catalog_from_plugins():
    """PluginRegistry accurately separates plugin.yaml plugins from tool.yaml catalogue entries."""
    reg = PluginRegistry(str(REPO_ROOT / "src" / "reconx" / "plugins"))
    assert reg.discover_plugins() == []
    assert len(reg.discover_tool_catalog_manifests()) > 2000

    mgr = PluginManager(str(REPO_ROOT / "src" / "reconx" / "plugins"))
    mgr.load_all()
    assert mgr.list_plugins() == []


def test_rx06_certificate_tls_routes_no_500_across_all_four_prefixes():
    """All 4 mounted certificate router prefixes handle timeout and unreachable hosts without HTTP 500."""
    # Direct collector signature check
    collector = TLSHandshakeCollector(timeout=2.0)
    telemetry = asyncio.run(collector.probe_endpoint("nonexistent-rx06.invalid", port=443, timeout=1.0))
    assert telemetry.error_message and "failed" in telemetry.error_message.lower()

    client = TestClient(fastapi_app)
    for prefix in ("/api/v1/certificates", "/api/certificates", "/api/v1/cert", "/api/cert"):
        r = client.get(f"{prefix}/tls/nonexistent-rx06.invalid?timeout=1.0")
        assert r.status_code == 200, f"{prefix} failed: {r.status_code} {r.text}"
        assert r.json().get("is_connected") is False
        assert r.json().get("error_message")


def test_rx08_unknown_workflow_cli_clean_nonzero_exit():
    """Unknown workflow CLI commands return non-zero exit code without tracebacks."""
    runner = CliRunner()
    for args in (
        ["workflow", "show", "nonexistent_rx08"],
        ["workflow", "plan", "nonexistent_rx08", "example.com"],
        ["workflow", "validate", "nonexistent_rx08"],
        ["workflow", "run", "nonexistent_rx08", "example.com"],
    ):
        res = runner.invoke(cli_app, args)
        assert res.exit_code != 0, f"{args} returned 0: {res.output}"
        assert "Traceback" not in (res.output or "")
        assert res.exception is None or isinstance(res.exception, SystemExit)


def test_rx09_installation_md_documents_current_head():
    """INSTALLATION.md matches actual Alembic head revision p400_42."""
    txt = (REPO_ROOT / "INSTALLATION.md").read_text(encoding="utf-8")
    assert "p400_42" in txt
    assert "p400_41" not in txt


def test_security_validator_verifies_tls_by_default():
    """SafeEndpointValidator enables TLS certificate verification by default (Bandit B501)."""
    assert SafeEndpointValidator().verify_tls is True
    assert SafeEndpointValidator(verify_tls=False).verify_tls is False
