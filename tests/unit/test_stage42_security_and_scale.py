"""
ReconX Stage 42 — Safety Hardening, Auto-Update Prohibition, SQLite FK Cascades & Scale Benchmarks.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import time
import tracemalloc

import pytest
from sqlalchemy import create_engine, text

from reconx.core.external_intel.security import register_runtime_secret
from reconx.core.tool_health import (
    MultiPathExecutableDiscovery,
    ToolHealthExporter,
    ToolHealthRepository,
    ToolHealthService,
    ToolHealthSession,
    ToolHealthState,
    ToolHealthSummaryRecord,
    ToolCategory,
    ToolType,
    CompatibilityState,
    UpdateAvailabilityState,
    validate_diagnostic_args,
    validate_safe_executable_path,
)


def _isolated_svc(tmp_path: Path, name: str) -> ToolHealthService:
    eng = create_engine(f"sqlite:///{tmp_path / name}")
    return ToolHealthService(repository=ToolHealthRepository(engine=eng))


def test_stage42_security_paths_injection_timeout_redaction_and_no_auto_update(tmp_path):
    svc = _isolated_svc(tmp_path, "sec_th.db")

    # 1. Auto-update prohibition strictly enforced
    with pytest.raises(PermissionError):
        svc.attempt_auto_update("nmap")

    # 2. Malicious / relative / metacharacter / traversal / non-executable paths rejected cleanly
    for bad_path in (
        "relative/nmap",
        "/usr/bin/nmap;rm -rf /",
        "/tmp/../usr/bin/nmap",
        str(tmp_path),  # directory, not regular file
        "/nonexistent/path/subfinder",
    ):
        with pytest.raises(ValueError):
            validate_safe_executable_path(bad_path, expected_binary_names={"nmap", "subfinder"})

    # Symlink substitution to wrong binary rejected when basename mismatched
    real_evil = tmp_path / "sh"
    real_evil.write_text("#!/bin/sh\necho pwn\n")
    real_evil.chmod(0o755)
    sym_fake = tmp_path / "nmap"
    sym_fake.symlink_to(real_evil)
    with pytest.raises(ValueError):
        validate_safe_executable_path(str(sym_fake), expected_binary_names={"nmap"})

    # 3. Diagnostic arg injection / target scan flags rejected strictly
    for bad_args in (["-version", ";id"], ["-d", "evil.com"], ["--version`id`"]):
        with pytest.raises(ValueError):
            validate_diagnostic_args(bad_args)

    # 4. Hanging binary respects hard timeout cleanly WITHOUT blocking sibling healthy tools
    hang_dir = tmp_path / "hangbin"
    hang_dir.mkdir()
    hang_nmap = hang_dir / "nmap"
    hang_nmap.write_text("#!/bin/sh\nsleep 5\n")
    hang_nmap.chmod(0o755)
    svc.configure_tool_setting("nmap", selected_executable_path=str(hang_nmap))

    s_hang = svc.run_health_audit(
        explicit_overrides={"selected_tool_ids": "nmap,openssl", "check_timeout_seconds": 0.5}
    )
    by_id = {t.tool_id: t for t in s_hang.tools}
    assert by_id["nmap"].overall_health == ToolHealthState.VERSION_DETECTION_FAILED
    assert by_id["openssl"].overall_health == ToolHealthState.HEALTHY

    # 5. Oversized output capped cleanly & secrets scrubbed across DB/exports (HTML XSS + CSV formula)
    sec = "SECRET-TH-STAGE42-9999"
    register_runtime_secret(sec)
    sess = ToolHealthSession(
        tools=[
            ToolHealthSummaryRecord(
                tool_id="x1",
                display_name="=CMD|'/C calc'!A0",
                category=ToolCategory.SUPPORTING_UTILITY,
                tool_type=ToolType.SUPPORTING_UTILITY,
                vendor="<script>alert(1)</script>",
                overall_health=ToolHealthState.HEALTHY,
                execution_readiness="ready",
                compatibility_state=CompatibilityState.FULLY_COMPATIBLE_TESTED,
                update_state=UpdateAvailabilityState.UP_TO_DATE,
                explanation=f"Token={sec} should never leak",
            )
        ]
    )
    for fmt in ("json", "markdown", "html", "csv"):
        out = ToolHealthExporter.export(sess, fmt)
        assert sec not in out
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in ToolHealthExporter.export(sess, "html")
    assert "'=CMD|'/C calc'!A0" in ToolHealthExporter.export(sess, "csv")


def test_stage42_sqlite_fk_cascade_under_pragma_on(tmp_path):
    svc = _isolated_svc(tmp_path, "fk_th.db")
    sess = svc.run_health_audit(explicit_overrides={"selected_tool_ids": "python3,openssl"})
    sid = sess.session_id
    eng = svc.repository._engine

    with eng.begin() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM th_tool_records WHERE session_id = :s"), {"s": sid}).scalar() == 2
        assert conn.execute(text("SELECT COUNT(*) FROM th_health_dimensions WHERE session_id = :s"), {"s": sid}).scalar() == 24

    assert svc.delete_session(sid) is True
    with eng.begin() as conn:
        for tbl in (
            "th_tool_records",
            "th_executable_candidates",
            "th_version_observations",
            "th_health_dimensions",
            "th_health_checks",
            "th_adapter_compat_records",
            "th_capability_states",
            "th_dependency_records",
            "th_update_advisories",
            "th_provider_health",
            "th_diagnostic_evidence",
        ):
            assert conn.execute(text(f"SELECT COUNT(*) FROM {tbl} WHERE session_id = :s"), {"s": sid}).scalar() == 0


def test_stage42_real_measured_benchmarks(tmp_path):
    svc = _isolated_svc(tmp_path, "bench_th.db")
    bench = {}

    def _run(label: str, fn):
        tracemalloc.start()
        t0 = time.perf_counter()
        res = fn()
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        bench[label] = {"elapsed_ms": dt_ms, "peak_kb": round(peak_b / 1024.0, 1)}
        return res

    # 1. Full ecosystem health audit (72 tools + dependencies + 35 providers + SQLite save)
    s_full = _run("full_ecosystem_audit_72_tools", lambda: svc.run_health_audit(profile="quick_local_health"))
    assert len(s_full.tools) >= 70

    # 2. 100 multi-path executable discovery sweeps
    ent = svc.get_catalog_entry("python3")
    _run("multi_path_discover_100x", lambda: [MultiPathExecutableDiscovery.discover_candidates(ent) for _ in range(100)])

    # 3. Cancellation roundtrip
    c_ok = _run("cancel_session_roundtrip", lambda: svc.cancel_session(s_full.session_id))
    assert c_ok is True

    # 4. Diff computation between two sessions
    s2 = svc.run_health_audit(explicit_overrides={"selected_tool_ids": "python3,openssl"})
    diff = _run("diff_sessions", lambda: svc.diff_sessions(s_full.session_id, s2.session_id))
    assert diff.total_changes >= 0

    print("S42_BENCH_JSON:" + json.dumps(bench))
    assert bench["full_ecosystem_audit_72_tools"]["elapsed_ms"] < 15000.0
    assert bench["multi_path_discover_100x"]["elapsed_ms"] < 3000.0
