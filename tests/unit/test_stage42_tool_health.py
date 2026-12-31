"""
ReconX Stage 42 — Comprehensive Functional, Compatibility, Provider, History, Parity, CLI, API & UI Tests.
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from typer.testing import CliRunner

from reconx.api.dependencies import get_current_user, require_operator
from reconx.api.main import app as fastapi_app
from reconx.cli.main import app as cli_app
from reconx.core.execution.models import ExecutionRequest, ExecutionState
from reconx.core.execution.service import execution_service
from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterType,
    ToolParameterSchema,
)
from reconx.core.parameters.registry import parameter_registry
from reconx.core.parameters.validator import ParameterValidator
from reconx.core.tools.registry import tool_registry
from reconx.core.tool_health import (
    CompatibilityEvaluator,
    CompatibilityState,
    ConfigValueSource,
    MANDATORY_TOOL_HEALTH_GUARDS,
    MultiPathExecutableDiscovery,
    ProviderHealthInspector,
    STAGE42_PROFILES,
    ToolHealthHistoryTracker,
    ToolHealthRepository,
    ToolHealthService,
    ToolHealthState,
    ToolVersionDetector,
    UpdateAvailabilityState,
    get_stage42_parameter_schema,
    resolve_stage42_config,
)


def _make_svc(tmp_path: Path, name: str = "th_test.db") -> ToolHealthService:
    eng = create_engine(f"sqlite:///{tmp_path / name}")
    return ToolHealthService(repository=ToolHealthRepository(engine=eng))


def test_stage42_unified_inventory_no_competing_registry(tmp_path):
    svc = _make_svc(tmp_path, "inv.db")
    # Existing Stage 4 contract MUST stay exact 23 binary tools
    assert len(tool_registry.list_tools(include_previews=True)) == 23
    # Stage 42 unifies Stage 4 + Stage 23 + support utils + Stage 40/41 providers without overwriting Stage 4
    unified = svc.list_catalog()
    assert len(unified) >= 70
    ids = {e.tool_id for e in unified}
    for req in ("subfinder", "nmap", "httpx", "openssl", "rustscan", "native_socket", "python3", "git", "curl", "endoflife_date"):
        assert req in ids
    # Registered preview tools are never reported installed merely by registration
    sess = svc.run_health_audit(explicit_overrides={"selected_tool_ids": "zgrab2,amass"})
    by_id = {t.tool_id: t for t in sess.tools}
    assert by_id["amass"].overall_health == ToolHealthState.MISSING
    assert by_id["zgrab2"].overall_health == ToolHealthState.MISSING


def test_stage42_multi_version_discovery_identity_and_httpx_mismatch(tmp_path):
    svc = _make_svc(tmp_path, "disc.db")
    dir_a = tmp_path / "dir_a"
    dir_b = tmp_path / "dir_b"
    dir_a.mkdir()
    dir_b.mkdir()
    b1 = dir_a / "subfinder"
    b2 = dir_b / "subfinder"
    b1.write_text("#!/bin/sh\necho 'Current Version: v2.10.0'\n")
    b2.write_text("#!/bin/sh\necho 'Current Version: v2.16.0'\n")
    b1.chmod(0o755)
    b2.chmod(0o755)

    entry = svc.get_catalog_entry("subfinder")
    cands, warns = MultiPathExecutableDiscovery.discover_candidates(
        entry, custom_search_paths=[str(dir_a), str(dir_b)], find_all=True
    )
    resolved = {c.resolved_path for c in cands}
    assert str(b1.resolve()) in resolved and str(b2.resolve()) in resolved
    assert any("Multiple executables discovered" in w for w in warns)

    # Explicit user configuration selects intended path persistently across checks!
    svc.configure_tool_setting("subfinder", selected_executable_path=str(b2), user_enabled=True)
    sess = svc.run_health_audit(explicit_overrides={"selected_tool_ids": "subfinder"})
    assert sess.tools[0].selected_executable_path == str(b2.resolve())
    assert sess.tools[0].detected_version == "2.16.0"
    assert sess.tools[0].overall_health == ToolHealthState.HEALTHY

    # Verify host Python httpx vs ProjectDiscovery httpx identity check!
    fake_py_httpx = tmp_path / "httpx_dir" / "httpx"
    fake_py_httpx.parent.mkdir()
    fake_py_httpx.write_text("#!/bin/sh\necho 'Usage: httpx [OPTIONS] URL\nError: No such option'\n")
    fake_py_httpx.chmod(0o755)
    svc.configure_tool_setting("httpx", selected_executable_path=str(fake_py_httpx))
    s_hx = svc.run_health_audit(explicit_overrides={"selected_tool_ids": "httpx"})
    assert s_hx.tools[0].overall_health == ToolHealthState.INCOMPATIBLE_VERSION
    assert s_hx.tools[0].compatibility_state == CompatibilityState.INCOMPATIBLE


def test_stage42_version_detection_and_unparseable_handling(tmp_path):
    bin_dir = tmp_path / "bins"
    bin_dir.mkdir()
    odd = bin_dir / "nmap"
    odd.write_text("#!/bin/sh\necho 'Nmap version custom-unparseable-banner-xyz'\n")
    odd.chmod(0o755)

    svc = _make_svc(tmp_path, "ver.db")
    svc.configure_tool_setting("nmap", selected_executable_path=str(odd))
    sess = svc.run_health_audit(explicit_overrides={"selected_tool_ids": "nmap"})
    assert sess.tools[0].overall_health == ToolHealthState.VERSION_DETECTION_FAILED
    assert sess.tools[0].detected_version is None
    assert len(sess.evidence) >= 1 and "custom-unparseable-banner-xyz" in sess.evidence[0].content_excerpt


def test_stage42_compatibility_version_specific_parameters_and_execution_gate(tmp_path):
    svc = _make_svc(tmp_path, "compat.db")
    # Direct ParameterValidator version-gated parameter enforcement
    schema = ToolParameterSchema(
        tool_id="subfinder",
        tool_name="Subfinder",
        version="2.16.0",
        total_parameters=1,
        boolean_count=1,
        non_boolean_count=0,
        supported_count=1,
        parameters={
            "active_new": ParameterDefinition(
                parameter_id="subfinder.active_new",
                tool_id="subfinder",
                name="Active Flag",
                description="Enable active subdomain discovery probes.",
                long_flag="-nW",
                param_type=ParameterType.BOOLEAN,
                control=ParameterControl.TOGGLE,
                group=ParameterGroup.PROBE,
                default=False,
                min_tool_version="2.14.0",
                is_supported=True,
            )
        },
    )
    res_old = ParameterValidator.validate(schema, {"active_new": True}, installed_tool_version="2.6.0")
    assert res_old.is_valid is False and any("requires version >= 2.14.0" in e for e in res_old.errors)
    res_ok = ParameterValidator.validate(schema, {"active_new": True}, installed_tool_version="2.16.0")
    assert res_ok.is_valid is True

    # Compatibility evaluator detects old unsupported binary cleanly
    b_old = tmp_path / "subfinder"
    b_old.write_text("#!/bin/sh\necho 'Current Version: v2.4.0'\n")
    b_old.chmod(0o755)
    svc.configure_tool_setting("subfinder", selected_executable_path=str(b_old))
    s_old = svc.run_health_audit(explicit_overrides={"selected_tool_ids": "subfinder"})
    assert s_old.tools[0].compatibility_state == CompatibilityState.INCOMPATIBLE
    assert s_old.tools[0].overall_health == ToolHealthState.INCOMPATIBLE_VERSION

    # Execution service blocks user-disabled tools BEFORE subprocess launch
    with patch("reconx.core.tool_health.service.tool_health_service", svc):
        svc.configure_tool_setting("subfinder", user_enabled=False)
        exec_res = asyncio.run(
            execution_service.run_tool(ExecutionRequest(tool_id="subfinder", target="example.com"))
        )
        assert exec_res.state == ExecutionState.FAILED
        assert "disabled by user" in (exec_res.error_message or "")


def test_stage42_capabilities_dependencies_and_provider_health(tmp_path):
    svc = _make_svc(tmp_path, "prov.db")
    sess = svc.run_health_audit(explicit_overrides={"selected_tool_ids": "subfinder,openssl,python3"})
    assert len(sess.dependencies) >= 12
    assert any(d.dep_id == "runtime:python3" and d.compatibility_state == "compatible" for d in sess.dependencies)
    assert any(c.capability_id for c in sess.capabilities)

    # Provider health with mock ping (401 -> auth_failed, 429 -> rate_limited, 200 -> reachable, missing cred -> auth_required NOT broken)
    def mock_ping(pid: str, url: str):
        if pid == "endoflife_date":
            return 200, {"x-api-version": "v1"}, "{}"
        if pid == "github_releases":
            return 429, {}, "rate limited"
        return 401, {}, "unauthorized"

    provs = ProviderHealthInspector.inspect_all(probe_live=True, http_pinger=mock_ping)
    pmap = {p.provider_id: p for p in provs}
    assert pmap["endoflife_date"].connectivity_state == "reachable"
    assert pmap["github_releases"].rate_limit_state == "rate_limited"
    assert pmap["shodan"].auth_state == "auth_required"
    assert pmap["shodan"].connectivity_state == "unprobed_auth_required"


def test_stage42_update_intelligence_consent_gate_and_lifecycle_separation(tmp_path):
    svc = _make_svc(tmp_path, "upd.db")
    b_sf = tmp_path / "subfinder"
    b_sf.write_text("#!/bin/sh\necho 'Current Version: v2.10.0'\n")
    b_sf.chmod(0o755)
    svc.configure_tool_setting("subfinder", selected_executable_path=str(b_sf))

    called = []
    def mock_fetch(pid, req, _t, _m):
        called.append(pid)
        return 200, {}, json.dumps([{"tag_name": "v2.16.0", "published_at": "2026-10-01T00:00:00Z", "html_url": "https://github.com/projectdiscovery/subfinder/releases/tag/v2.16.0", "body": "Breaking: none"}])

    # Without explicit confirmation, remote update lookup is blocked cleanly!
    s_blocked = svc.run_health_audit(
        explicit_overrides={"selected_tool_ids": "subfinder", "enable_update_intelligence": True, "confirm_external_release_lookup": False},
        http_fetcher=mock_fetch,
    )
    assert called == []
    assert s_blocked.updates[0].update_state == UpdateAvailabilityState.LATEST_UNAVAILABLE

    # With explicit consent confirmation, manual update guidance is produced cleanly (zero auto-update!)
    s_ok = svc.run_health_audit(
        explicit_overrides={"selected_tool_ids": "subfinder", "enable_update_intelligence": True, "confirm_external_release_lookup": True},
        http_fetcher=mock_fetch,
    )
    assert len(called) == 1
    assert s_ok.updates[0].latest_known_version == "2.16.0"
    assert s_ok.updates[0].update_state == UpdateAvailabilityState.UPDATE_AVAILABLE
    assert s_ok.updates[0].target_vuln_assessed is False
    assert "Manual update guidance" in (s_ok.updates[0].manual_guidance or "")


def test_stage42_history_diff_distinguishes_missing_vs_disabled_vs_permission(tmp_path):
    svc = _make_svc(tmp_path, "hist.db")
    b_curl = tmp_path / "gobuster"
    b_curl.write_text("#!/bin/sh\necho '3.6.0'\n")
    b_curl.chmod(0o755)
    svc.configure_tool_setting("gobuster", selected_executable_path=str(b_curl), user_enabled=True)
    s1 = svc.run_health_audit(explicit_overrides={"selected_tool_ids": "gobuster", "enable_history_tracking": False})

    # Disable intentionally -> NEVER falsely marked uninstalled
    svc.configure_tool_setting("gobuster", selected_executable_path=str(b_curl), user_enabled=False)
    s2 = svc.run_health_audit(explicit_overrides={"selected_tool_ids": "gobuster"})
    d12 = svc.diff_sessions(s1.session_id, s2.session_id)
    assert any("disabled_by_user" in (c.after_summary or "") and "NOT necessarily missing" not in (c.distinction_note or "") or "intentionally disabled" in (c.distinction_note or "") for c in d12.changes)

    # Re-enable with removed binary -> permission vs missing tracked distinctly
    b_curl.chmod(0o644)
    svc.configure_tool_setting("gobuster", selected_executable_path=str(b_curl), user_enabled=True)
    s3 = svc.run_health_audit(explicit_overrides={"selected_tool_ids": "gobuster"})
    assert s3.tools[0].overall_health == ToolHealthState.PERMISSION_DENIED
    b_curl.chmod(0o755)


def test_stage42_complete_52_parameter_parity_booleans_and_guards():
    schema = get_stage42_parameter_schema()
    assert "tool_health" in parameter_registry.list_subsystem_schemas()
    assert schema.total_parameters == 52
    assert schema.boolean_count == 38
    assert schema.non_boolean_count == 14

    for pid, pdef in schema.parameters.items():
        if pdef.param_type != ParameterType.BOOLEAN:
            continue
        _, fl_on, _ = resolve_stage42_config(explicit_overrides={pid: True})
        assert fl_on[pid].value is True and fl_on[pid].source == ConfigValueSource.EXPLICITLY_ON

        _, fl_off, warns = resolve_stage42_config(explicit_overrides={pid: False})
        if pid in MANDATORY_TOOL_HEALTH_GUARDS:
            assert fl_off[pid].value is True and len(warns) >= 1
        else:
            assert fl_off[pid].value is False and fl_off[pid].source == ConfigValueSource.EXPLICITLY_OFF

    dash = (Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html").read_text(encoding="utf-8")
    m = re.search(r"const TOOL_PARAMETER_CATALOG = (\{.*?\});\s*$", dash, flags=re.MULTILINE)
    cat = json.loads(m.group(1))
    assert "tool_health" in cat
    assert {p["id"] for p in cat["tool_health"]["parameters"]} == {f"tool_health.{k}" for k in schema.parameters}


def test_stage42_cli_api_and_dashboard_v2_integration(tmp_path, monkeypatch):
    monkeypatch.setenv("RECONX_DEV_AUTO_LOGIN", "false")
    svc = _make_svc(tmp_path, "cli_api.db")
    runner = CliRunner()
    with patch("reconx.cli.tool_health.tool_health_service", svc):
        r1 = runner.invoke(cli_app, ["tool-health", "profiles", "--json-out"])
        assert r1.exit_code == 0 and len(json.loads(r1.output)["profiles"]) == len(STAGE42_PROFILES)

        r2 = runner.invoke(cli_app, ["tool-health", "check", "openssl", "--json-out"])
        assert r2.exit_code == 0
        out = json.loads(r2.output)
        assert out["metrics"]["total_tools"] == 1
        sid = out["session_id"]

        out_md = tmp_path / "th.md"
        r3 = runner.invoke(cli_app, ["tool-health", "export", sid, "--fmt", "markdown", "--out", str(out_md)])
        assert r3.exit_code == 0 and "OpenSSL" in out_md.read_text(encoding="utf-8")

    # REST API auth + routes
    client = TestClient(fastapi_app)
    assert client.get("/api/v1/tool-health/profiles").status_code == 401
    assert client.post("/api/v1/tool-health/check", json={}).status_code == 401

    user = SimpleNamespace(id=1, username="th_op", role="admin", is_active=True)
    fastapi_app.dependency_overrides[get_current_user] = lambda: user
    fastapi_app.dependency_overrides[require_operator] = lambda: user
    try:
        with patch("reconx.api.routes.tool_health.tool_health_service", svc):
            assert client.get("/api/v1/tool-health/profiles").json()["schema_summary"]["total_parameters"] == 52
            assert client.get("/api/v1/tool-health/inventory").json()["total"] >= 70

            chk = client.post("/api/v1/tool-health/check", json={"explicit_options": {"selected_tool_ids": "python3,openssl"}})
            assert chk.status_code == 200
            asid = chk.json()["session_id"]

            exp = client.get(f"/api/v1/tool-health/sessions/{asid}/export?fmt=html")
            assert exp.status_code == 200 and exp.headers.get("X-Content-Type-Options") == "nosniff"

            blk = client.post("/api/v1/tool-health/auto-update?tool_id=nmap")
            assert blk.status_code == 403
    finally:
        fastapi_app.dependency_overrides.clear()

    dash = (Path(__file__).resolve().parents[2] / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html").read_text(encoding="utf-8")
    for marker in (
        "view-toolhealth",
        "stage42ToolHealthSection",
        "Tool Health & Compat (Stage 42)",
        "tool_health.forbid_auto_update_or_install",
        "runStage42Audit",
        "loadStage42ActiveView",
    ):
        assert marker in dash

    scripts = "\n".join(re.findall(r"<script[^>]*>(.*?)</script>", dash, flags=re.DOTALL | re.IGNORECASE))
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as tf:
        tf.write(scripts)
        tmp_js = tf.name
    try:
        proc = subprocess.run(["node", "--check", tmp_js], capture_output=True, text=True)
        assert proc.returncode == 0, proc.stderr
    finally:
        Path(tmp_js).unlink(missing_ok=True)
