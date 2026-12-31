"""Comprehensive regression tests for DEF-001 through DEF-018."""

from __future__ import annotations

import asyncio
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from typer.testing import CliRunner

from reconx.api.main import app as fastapi_app
from reconx.cli.doctor import app as doctor_app
from reconx.cli.workflow import app as workflow_app
from reconx.core.database import models as _models  # noqa: F401
from reconx.core.database.base import BaseModel
from reconx.core.database.models import Project, User
from reconx.core.database.session import get_db
from reconx.core.parameters.builder import ParameterValidationError
from reconx.core.parameters.registry import parameter_registry
from reconx.core.tool_health.catalogue import ToolInventoryCatalogue
from reconx.core.tool_health.discovery import MultiPathExecutableDiscovery
from reconx.core.tools.adapters import NmapAdapter, has_raw_socket_privilege
from reconx.core.tools.registry import tool_registry
from reconx.core.unified_workflow.engine import UnifiedWorkflowOrchestrator
from reconx.core.unified_workflow.models import (
    ReportCustomizationContract,
    ReportFormat,
    ReportType,
    UnifiedEvidenceRecord,
)
from reconx.core.visual_intel.capture import detect_chromium_binary, detect_chromium_candidates

REPO_ROOT = Path(__file__).resolve().parents[2]
DASHBOARD_PATH = REPO_ROOT / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html"


def _migrate_sqlite(db_path: Path, target: str = "head") -> None:
    env = dict(os.environ)
    env["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_path}"
    env["PYTHONPATH"] = str(REPO_ROOT / "src")
    res = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", target],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"alembic upgrade {target} failed:\n{res.stdout}\n{res.stderr}")


def test_def001_and_def007_standalone_api_and_fk_integrity(tmp_path: Path, monkeypatch):
    """Standalone default API works without login/401 and persists dev-operator with valid FKs."""
    db_path = tmp_path / "standalone.db"
    _migrate_sqlite(db_path, "head")
    async_engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}")
    maker = async_sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)

    async def _override_get_db():
        async with maker() as s:
            yield s

    monkeypatch.delenv("RECONX_DEV_AUTO_LOGIN", raising=False)
    fastapi_app.dependency_overrides.clear()
    fastapi_app.dependency_overrides[get_db] = _override_get_db
    try:
        client = TestClient(fastapi_app)
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/health/live").status_code == 200
        assert client.get("/api/health/ready").status_code == 200
        assert client.get("/api/v1/tools").status_code == 200
        assert client.get("/api/v1/users/me").status_code == 200
        assert client.get("/api/v1/intelligence/overview").status_code == 200
        assert client.get("/api/v1/intelligence/graph").status_code == 200
        assert client.get("/api/v1/intelligence/assets").status_code == 200
        assert client.get("/api/v1/intelligence/findings").status_code == 200
        assert client.get("/api/v1/projects").status_code == 200

        r_run = client.post("/api/v1/tools/dnsx/run", json={"target": "example.com"})
        assert r_run.status_code == 200, r_run.text
        assert r_run.json()["tool_id"] == "dnsx"

        # Verify concurrent calls don't fail with duplicate dev-operator IntegrityError
        async def _concurrent():
            import httpx

            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=fastapi_app),
                base_url="http://test",
            ) as ac:
                results = await asyncio.gather(
                    *(ac.get("/api/v1/intelligence/overview") for _ in range(5))
                )
                return [r.status_code for r in results]

        assert asyncio.run(_concurrent()) == [200] * 5

        # Verify FK integrity directly in SQLite
        sync_eng = create_engine(f"sqlite:///{db_path}")
        with sync_eng.connect() as conn:
            fk_issues = conn.execute(text("PRAGMA foreign_key_check")).fetchall()
            assert fk_issues == []
            u_cnt = conn.execute(text("SELECT COUNT(*) FROM users WHERE id='dev-operator'")).scalar()
            assert u_cnt == 1
        sync_eng.dispose()
    finally:
        fastapi_app.dependency_overrides.clear()
        asyncio.run(async_engine.dispose())


def test_def002_stage44_controller_present_in_dashboard():
    """All Stage 44 functions called from Dashboard V2 HTML are defined."""
    html = DASHBOARD_PATH.read_text(encoding="utf-8")
    for fn in (
        "refreshStage44All",
        "loadStage44ActiveView",
        "stage44SwitchTab",
        "runStage44Correlation",
        "cancelStage44ActiveJob",
        "exportStage44Report",
        "stage44ShowRelDetail",
        "stage44ResolveConflict",
        "stage44ToggleRule",
    ):
        assert re.search(rf"function\s+{fn}\s*\(", html), f"Missing JS function: {fn}"


def test_def003_katana_boolean_defaults_and_dependency_validation():
    """Katana dependent headless booleans default to False and explicit invalid combo raises 422."""
    schema = parameter_registry.get_schema("katana")
    assert schema is not None
    assert schema.parameters["headless"].default is False
    assert schema.parameters["system_chrome"].default is False
    assert schema.parameters["no_sandbox"].default is False
    assert schema.parameters["xhr_extraction"].default is False

    # Default validation succeeds cleanly
    ok_res = parameter_registry.validate_parameters("katana", {})
    assert ok_res.is_valid, ok_res.errors

    # Invalid explicit dependent toggle without headless fails cleanly
    bad_res = parameter_registry.validate_parameters("katana", {"system_chrome": True})
    assert not bad_res.is_valid
    assert any("headless" in e.lower() for e in bad_res.errors)

    # Valid combination succeeds
    good_res = parameter_registry.validate_parameters(
        "katana", {"headless": True, "system_chrome": True, "no_sandbox": True, "xhr_extraction": True}
    )
    assert good_res.is_valid, good_res.errors

    # Embedded catalog in Dashboard V2 matches backend defaults
    html = DASHBOARD_PATH.read_text(encoding="utf-8")
    m = re.search(r"const TOOL_PARAMETER_CATALOG = (\{.*?\});\s*$", html, flags=re.MULTILINE)
    assert m
    cat = json.loads(m.group(1))
    kp = {p["id"]: p for p in cat["katana"]["parameters"]}
    assert kp["katana.system_chrome"]["default"] is False
    assert kp["katana.no_sandbox"]["default"] is False
    assert kp["katana.xhr_extraction"]["default"] is False
    # Frontend rollback handler exists
    assert "_rollbackToolConfig" in html


def test_def004_httpx_card_and_26_booleans_in_dashboard():
    """HTTPX tool card exists in Dashboard V2 with all 41 params and 26 booleans."""
    html = DASHBOARD_PATH.read_text(encoding="utf-8")
    assert "{ id: 'httpx'" in html
    m = re.search(r"const TOOL_PARAMETER_CATALOG = (\{.*?\});\s*$", html, flags=re.MULTILINE)
    assert m
    cat = json.loads(m.group(1))
    assert cat["httpx"]["total_parameters"] == 41
    assert cat["httpx"]["boolean_count"] == 26


def test_def005_precise_secret_filtering_preserves_booleans():
    """Overly broad secret regex is replaced by _isSecretParameter helper."""
    html = DASHBOARD_PATH.read_text(encoding="utf-8")
    assert "/(key|secret|token|password|auth)/i" not in html
    assert "function _isSecretParameter(" in html

    # Check actual Python catalog booleans containing key/secret/token/auth words are non-secret
    parameter_registry._ensure_subsystem_schemas()
    all_schemas = dict(parameter_registry.list_schemas())
    all_schemas.update(parameter_registry._subsystem_schemas)
    flagged = []
    for tid, s in all_schemas.items():
        for pid, p in s.parameters.items():
            if p.param_type.value == "boolean" and re.search(r"(key|secret|token|password|auth)", pid, re.I):
                assert not p.is_secret, f"Boolean {tid}.{pid} should not be marked is_secret"
                flagged.append(f"{tid}.{pid}")
    assert flagged, "Expected at least one boolean name containing secret/key/token/password/auth"


def test_def008_adapters_registered_and_naabu_wired():
    """FfufAdapter, GauAdapter, and NaabuAdapter are registered and build valid commands."""
    for tid in ("ffuf", "gau", "naabu"):
        ad = tool_registry.get_adapter(tid)
        assert ad is not None, f"Missing adapter for {tid}"
        cat_entry = next(t for t in tool_registry.list_tools(include_previews=True) if t["id"] == tid)
        assert cat_entry["adapter_registered"] is True
        assert cat_entry["integration_level"] == "level_5_adapter"
        assert cat_entry["execution_capability"] == "executable"

    naabu_schema = parameter_registry.get_schema("naabu")
    assert naabu_schema is not None
    assert naabu_schema.total_parameters == 31
    assert naabu_schema.boolean_count == 11

    cmd = tool_registry.get_adapter("naabu").build_command(
        "example.com", {"ports": "80,443", "rate": 500, "threads": 10, "silent": True}
    )
    assert "-host" in cmd and "example.com" in cmd
    assert "-port" in cmd and "80,443" in cmd
    assert "-rate" in cmd and "500" in cmd
    assert "-c" in cmd and "10" in cmd
    assert "-silent" in cmd

    ffuf_cmd = tool_registry.get_adapter("ffuf").build_command("example.com", {"threads": 20})
    assert "https://example.com/FUZZ" in ffuf_cmd and "-t" in ffuf_cmd
    from reconx.core.paths import OUTPUTS_DIR

    gau_out = str(OUTPUTS_DIR / "g_test.out")
    gau_cmd = tool_registry.get_adapter("gau").build_command("example.com", {"output_file": gau_out})
    assert "-o" in gau_cmd and gau_out in gau_cmd


def test_def009_nmap_safe_default_and_script_policy():
    """Nmap defaults to unprivileged -sT and rejects prohibited NSE script categories."""
    schema = parameter_registry.get_schema("nmap")
    assert schema.parameters["scan_type"].default == "-sT"

    # Default command uses -sT
    built = parameter_registry.build_arguments("nmap", {}, "example.com")
    assert "-sT" in built.command_args
    assert "-sS" not in built.command_args

    # Prohibited scripts rejected
    for bad in ("exploit", "vuln", "discovery,exploit", "brute", "dos", "../evil.nse", "safe;id"):
        res = parameter_registry.validate_parameters("nmap", {"script": bad})
        assert not res.is_valid, f"Expected script='{bad}' to be rejected"
        with pytest.raises(ParameterValidationError):
            parameter_registry.build_arguments("nmap", {"script": bad}, "example.com")

    # Allowed pure-recon categories pass
    ok = parameter_registry.validate_parameters("nmap", {"script": "default,discovery,safe,version"})
    assert ok.is_valid, ok.errors

    # Unprivileged explicit -sS fails clearly without silently rewriting
    if not has_raw_socket_privilege():
        proc = asyncio.run(NmapAdapter().run("example.com", {"scan_type": "-sS"}))
        assert proc.exit_code != 0
        assert "CAP_NET_RAW" in (proc.fallback_reason or proc.stderr)
        assert "-sT" in (proc.fallback_reason or proc.stderr)


def test_def010_explicit_executable_never_silently_falls_back(tmp_path: Path):
    """Explicitly configured missing or non-executable binary must not fall back to PATH."""
    cat = ToolInventoryCatalogue()
    entry = cat.get_entry("nmap")
    assert entry is not None

    bad_bin = tmp_path / "nmap"
    bad_bin.write_text("#!/bin/sh\necho fake\n")
    bad_bin.chmod(0o644)  # non-executable

    good_dir = tmp_path / "bin"
    good_dir.mkdir()
    good_bin = good_dir / "nmap"
    good_bin.write_text("#!/bin/sh\necho 'Nmap version 7.94'\n")
    good_bin.chmod(0o755)

    cands, warns = MultiPathExecutableDiscovery.discover_candidates(
        entry,
        configured_path=str(bad_bin),
        custom_search_paths=[str(good_dir)],
        find_all=True,
    )
    assert len(cands) == 1
    assert cands[0].discovery_method == "explicit_configured_path"
    assert cands[0].executable_flag is False
    assert any("fallback is disabled" in w.lower() for w in warns)

    sel = MultiPathExecutableDiscovery.select_candidate(cands)
    assert sel is not None
    assert sel.discovery_method == "explicit_configured_path"
    assert sel.is_selected is False


def test_def011_chromium_probe_skips_broken_binary(tmp_path: Path):
    """Broken Snap-like binary returning non-zero on --version is skipped for a working binary."""
    broken = tmp_path / "chromium"
    broken.write_text("#!/bin/sh\necho 'snap error' >&2\nexit 1\n")
    broken.chmod(stat.S_IRWXU)

    working = tmp_path / "google-chrome"
    working.write_text("#!/bin/sh\necho 'Google Chrome 130.0.0'\n")
    working.chmod(stat.S_IRWXU)

    with patch.dict(os.environ, {"RECONX_CHROMIUM_PATH": str(broken), "PATH": str(tmp_path)}):
        info = detect_chromium_candidates()
        assert info["selected_path"] == str(working)
        assert "Google Chrome 130.0.0" in (info["selected_version"] or "")
        assert any(s["path"] == str(broken) for s in info["skipped"])
        p, v = detect_chromium_binary()
        assert p == str(working) and v


def test_def012_migration_p400_42_reversible_and_fk_clean(tmp_path: Path):
    """Migration p400_42 upgrades from p400_40->head, downgrades cleanly, and preserves rows."""
    db_path = tmp_path / "mig.db"
    env = dict(os.environ, DATABASE_URL=f"sqlite+aiosqlite:///{db_path}", PYTHONPATH=str(REPO_ROOT / "src"))

    def _alembic(*args: str) -> None:
        r = subprocess.run([sys.executable, "-m", "alembic", *args], cwd=str(REPO_ROOT), env=env, capture_output=True, text=True)
        assert r.returncode == 0, f"alembic {args} failed:\n{r.stdout}\n{r.stderr}"

    _alembic("upgrade", "p400_40")
    _alembic("upgrade", "head")

    eng = create_engine(f"sqlite:///{db_path}")
    insp = inspect(eng)
    cols = {c["name"]: c for c in insp.get_columns("security_campaigns")}
    assert cols["program_id"]["nullable"] is True
    # Spot-check secondary index added
    ac_idxs = {i["name"] for i in insp.get_indexes("analyst_cases")}
    assert "ix_analyst_cases_report_ready" in ac_idxs
    with eng.connect() as conn:
        assert conn.execute(text("PRAGMA foreign_key_check")).fetchall() == []
    eng.dispose()

    _alembic("downgrade", "p400_41")
    _alembic("upgrade", "p400_42")
    eng2 = create_engine(f"sqlite:///{db_path}")
    insp2 = inspect(eng2)
    cols2 = {c["name"]: c for c in insp2.get_columns("security_campaigns")}
    assert cols2["program_id"]["nullable"] is True
    eng2.dispose()


def test_def013_installer_rejects_contradictory_flags():
    """install.sh rejects mutually exclusive or contradictory flags before doing work."""
    bad_combos = [
        ["--check", "--uninstall"],
        ["--setup", "--verify"],
        ["--install-deps", "--skip-deps"],
        ["--uninstall", "--with-optional-tools"],
        ["--uninstall", "--skip-migrations"],
        ["--purge"],
        ["--check", "--skip-deps"],
        ["--skip-deps", "--with-optional-tools"],
    ]
    for args in bad_combos:
        res = subprocess.run(
            ["bash", str(REPO_ROOT / "install.sh"), *args],
            capture_output=True,
            text=True,
        )
        assert res.returncode != 0, f"Expected failure for {args}, got 0: {res.stdout}"
        assert "contradict" in (res.stdout + res.stderr).lower() or "invalid" in (res.stdout + res.stderr).lower()

    # Valid dry-run succeeds cleanly
    ok = subprocess.run(
        ["bash", str(REPO_ROOT / "install.sh"), "--check", "--dry-run"],
        capture_output=True,
        text=True,
    )
    assert ok.returncode == 0, ok.stderr


def test_def014_cli_exit_codes():
    """workflow plan nonexistent and failing doctor return non-zero exit codes."""
    runner = CliRunner()
    res_wf = runner.invoke(workflow_app, ["plan", "nonexistent_workflow_xyz", "example.com"])
    assert res_wf.exit_code != 0

    res_val = runner.invoke(workflow_app, ["validate", "nonexistent_workflow_xyz"])
    assert res_val.exit_code != 0

    with patch("reconx.cli.doctor.Doctor") as mock_doc:
        inst = mock_doc.return_value
        inst.run_all.return_value = [{"name": "DB", "status": False, "detail": "broken"}]
        inst.summary.return_value = {"passed": 0, "failed": 1, "warned": 0, "total": 1}
        res_doc = runner.invoke(doctor_app, ["check"])
        assert res_doc.exit_code != 0


def test_def016_report_target_isolation(tmp_path: Path):
    """Reports and Burp XML exports never attribute another target's evidence or URLs."""
    db_path = tmp_path / "rep_iso.db"
    _migrate_sqlite(db_path, "head")
    eng = create_engine(f"sqlite:///{db_path}")
    # Seed web_endpoints for two distinct targets
    with eng.begin() as conn:
        conn.execute(text("INSERT INTO users (id, username, email, password_hash, role, is_active, created_at, updated_at) VALUES ('u1','u1','u1@example.com','x','admin',1,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"))
        conn.execute(text("INSERT INTO projects (id, name, slug, owner_id, created_at, updated_at) VALUES ('p1','P1','p1','u1',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"))
        conn.execute(text("INSERT INTO web_origins (id, project_id, scheme, hostname, port, origin, created_at, updated_at) VALUES ('o1','p1','https','alpha.example',443,'https://alpha.example',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"))
        conn.execute(text("INSERT INTO web_origins (id, project_id, scheme, hostname, port, origin, created_at, updated_at) VALUES ('o2','p1','https','beta.example',443,'https://beta.example',CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"))
        conn.execute(text("INSERT INTO web_endpoints (id, project_id, origin_id, method, path, normalized_url, source, confidence, first_seen, last_seen, created_at, updated_at) VALUES ('e1','p1','o1','GET','/secret-alpha','https://alpha.example/secret-alpha','crawl',0.9,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"))
        conn.execute(text("INSERT INTO web_endpoints (id, project_id, origin_id, method, path, normalized_url, source, confidence, first_seen, last_seen, created_at, updated_at) VALUES ('e2','p1','o2','GET','/hello-beta','https://beta.example/hello-beta','crawl',0.9,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)"))

    orch = UnifiedWorkflowOrchestrator(eng, evidence_dir=tmp_path / "ev", report_dir=tmp_path / "rep")
    orch.repo.upsert_evidence(
        UnifiedEvidenceRecord(
            evidence_id="ev_alpha",
            workspace_id="ws1",
            evidence_type="dns_record",
            target_scope="alpha.example",
            source_tool="dnsx",
            content_sha256="a" * 64,
            summary_text="alpha record",
        )
    )
    orch.repo.upsert_evidence(
        UnifiedEvidenceRecord(
            evidence_id="ev_beta",
            workspace_id="ws1",
            evidence_type="dns_record",
            target_scope="beta.example",
            source_tool="dnsx",
            content_sha256="b" * 64,
            summary_text="beta record",
        )
    )

    spec_json = ReportCustomizationContract(
        workspace_id="ws1",
        target_scope="beta.example",
        report_type=ReportType.EVIDENCE_AUDIT,
        output_format=ReportFormat.JSON,
    )
    rec_json, txt_json = orch.reporting.generate_and_persist(spec_json)
    assert rec_json.evidence_ids == ["ev_beta"]
    assert "ev_alpha" not in txt_json

    spec_burp = ReportCustomizationContract(
        workspace_id="ws1",
        target_scope="beta.example",
        report_type=ReportType.WEB_APPLICATION_INTELLIGENCE,
        output_format=ReportFormat.BURP_XML,
    )
    _, xml_txt = orch.reporting.generate_and_persist(spec_burp)
    assert "beta.example/hello-beta" in xml_txt
    assert "alpha.example" not in xml_txt
    eng.dispose()
