import sys
from unittest.mock import AsyncMock, patch

import pytest


def test_version_module():
    from reconx.version import __version__

    assert isinstance(__version__, str)
    assert len(__version__) > 0


def test_logger_module(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from reconx.logger import setup_logging

    logger = setup_logging()
    assert logger is not None
    assert logger.name == "reconx"


def test_active_auth_jwt_and_permissions():
    """Verify active JWT Bearer authentication, token signing, and role verification."""
    from reconx.core.auth.jwt_manager import create_access_token, verify_token, revoke_token, is_token_blacklisted
    from reconx.core.auth.permissions import Role, Permission, has_permission

    # 1. Access token issuance & verification
    token = create_access_token("user-test-123", role="operator")
    payload = verify_token(token)
    assert payload["sub"] == "user-test-123"
    assert payload["role"] == "operator"

    # 2. Token revocation check
    assert is_token_blacklisted(token) is False
    revoke_token(token)
    assert is_token_blacklisted(token) is True
    with pytest.raises(ValueError, match="Token has been revoked"):
        verify_token(token)

    # 3. Active RBAC permissions evaluation
    assert has_permission("admin", Permission.VIEW_SCANS) is True
    assert has_permission("admin", Permission.MANAGE_SETTINGS) is True
    assert has_permission("operator", Permission.VIEW_SCANS) is True
    assert has_permission("operator", Permission.MANAGE_SETTINGS) is False
    assert has_permission("viewer", Permission.VIEW_SCANS) is True
    assert has_permission("viewer", Permission.RUN_SCAN) is False
    assert has_permission("invalid_role", Permission.VIEW_SCANS) is False


def test_cli_capability_list():
    from typer.testing import CliRunner

    from reconx.cli.main import app

    runner = CliRunner()
    result = runner.invoke(app, ["capability", "list"])
    assert result.exit_code == 0
    assert "ReconX Capabilities" in result.stdout


def test_cli_dashboard_and_report():
    from typer.testing import CliRunner

    from reconx.cli.dashboard import app as dash_app
    from reconx.cli.report import app as rep_app

    runner = CliRunner()
    res_dash = runner.invoke(dash_app, ["status", "--port", "65431"])
    assert res_dash.exit_code == 0

    res_rep = runner.invoke(rep_app, ["formats"])
    assert res_rep.exit_code == 0
    assert "markdown" in res_rep.stdout


def test_audit_logger_core(tmp_path):
    from reconx.core.audit.audit_logger import AuditLogger

    logger = AuditLogger(log_dir=str(tmp_path))
    logger.log("tester", "TEST_ACTION", "example.com", "SUCCESS", "details")
    audit_file = tmp_path / "audit.jsonl"
    assert audit_file.exists()
    assert "TEST_ACTION" in audit_file.read_text()


def test_auth_audit_legacy(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    from reconx.core.auth.audit import AuditLogger as LegacyAuditLogger

    audit = LegacyAuditLogger(workspace="test_ws")
    audit.log("user_1", "LOGIN", "SUCCESS")


def test_auth_rbac():
    from reconx.core.auth.rbac import Permission, Role, User, check_permission

    admin = User("admin_user", Role.ADMIN)
    operator = User("op_user", Role.OPERATOR)
    analyst = User("ana_user", Role.ANALYST)
    viewer = User("view_user", Role.VIEWER)

    assert check_permission(admin, Permission.DELETE) is True
    assert check_permission(operator, Permission.EXECUTE) is True
    assert check_permission(operator, Permission.DELETE) is False
    assert check_permission(analyst, Permission.EXECUTE) is True
    assert check_permission(viewer, Permission.VIEW) is True
    assert check_permission(viewer, Permission.EXECUTE) is False


def test_intelligence_asset_graph():
    from reconx.core.intelligence.asset_graph import AssetGraph

    graph = AssetGraph()
    graph.add_node("example.com", {"type": "domain"})
    graph.add_node("api.example.com", {"type": "subdomain"})
    graph.add_edge("example.com", "api.example.com", "subdomain_of")

    d = graph.to_dict()
    assert len(d["nodes"]) == 2
    assert len(d["edges"]) == 1
    assert d["edges"][0]["type"] == "subdomain_of"


@pytest.mark.asyncio
async def test_intelligence_enrichment():
    from reconx.core.intelligence.enrichment import EnrichmentEngine

    engine = EnrichmentEngine()
    asset = {"value": "example.com", "type": "domain"}
    enriched = await engine.enrich_asset(asset)
    assert enriched == asset


def test_intelligence_and_reporting_exceptions():
    from reconx.core.intelligence.exceptions import (
        CorrelatorError,
        GraphInjectionError,
        IntelligenceError,
        NormalizationError,
    )
    from reconx.reporting.exceptions import ExportError, ReportingError

    assert issubclass(NormalizationError, IntelligenceError)
    assert issubclass(CorrelatorError, IntelligenceError)
    assert issubclass(GraphInjectionError, IntelligenceError)
    assert issubclass(ExportError, ReportingError)


@pytest.mark.asyncio
async def test_workflow_orchestrator():
    from reconx.core.workflow.orchestrator import orchestrator

    with patch(
        "reconx.core.workflow.workflow_engine.workflow_engine.execute_workflow",
        new=AsyncMock(return_value={"status": "completed"}),
    ):
        res = await orchestrator.run("test_wf", "example.com")
        assert res["status"] == "completed"


@pytest.mark.asyncio
async def test_database_init_db():
    from unittest.mock import MagicMock

    from reconx.core.database.init_db import create_tables, init, seed_defaults, verify_connection

    class MockAsyncCtx:
        async def __aenter__(self):
            return AsyncMock()

        async def __aexit__(self, *args):
            pass

    mock_engine = MagicMock()
    mock_engine.begin.return_value = MockAsyncCtx()
    mock_engine.connect.return_value = MockAsyncCtx()

    with patch("reconx.core.database.init_db.engine", new=mock_engine):
        await create_tables()
        await verify_connection()
        await seed_defaults()
        await init()


def test_main_cli_entrypoint(monkeypatch):
    import reconx.main as main_module

    monkeypatch.setattr(sys, "argv", ["main.py", "api", "--host", "127.0.0.1", "--port", "8000"])
    with patch("uvicorn.run") as mock_uvicorn:
        main_module.main()
        mock_uvicorn.assert_called_once()


def test_dunder_main():
    import reconx.__main__ as dunder_main

    with patch("reconx.__main__.run_startup_checks"):
        dunder_main.main()

    with patch("reconx.__main__.run_startup_checks", side_effect=Exception("Crash")):
        with pytest.raises(SystemExit):
            dunder_main.main()
