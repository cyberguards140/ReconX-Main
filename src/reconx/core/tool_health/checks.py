"""
ReconX Stage 42 — Harmless Tool-Specific Functional Health Checks (Zero Target Scans).
"""

from __future__ import annotations

import os
import subprocess  # nosec B404
import time
from typing import List, Optional, Tuple

from reconx.core.parameters.registry import parameter_registry
from reconx.core.tool_health.models import (
    DiagnosticEvidenceRecord,
    FunctionalHealthCheckRecord,
    ToolCatalogEntry,
    ToolType,
    ToolVersionObservation,
)
from reconx.core.tool_health.security import (
    capture_redacted_excerpt,
    validate_diagnostic_args,
    validate_safe_executable_path,
)


class FunctionalHealthChecker:
    """Runs non-intrusive, bounded, allowlisted diagnostic checks per tool."""

    @classmethod
    def run_checks(
        cls,
        entry: ToolCatalogEntry,
        *,
        session_id: str = "",
        executable_path: Optional[str] = None,
        ver_obs: Optional[ToolVersionObservation] = None,
        timeout_seconds: float = 3.0,
        max_output_bytes: int = 16384,
        run_cli_probe: bool = True,
        dry_run: bool = False,
    ) -> Tuple[List[FunctionalHealthCheckRecord], List[DiagnosticEvidenceRecord]]:
        checks: List[FunctionalHealthCheckRecord] = []
        evidence: List[DiagnosticEvidenceRecord] = []

        # 1. Registry & Parameter Definition Check
        has_param = (
            entry.parameter_registry_id is None
            or parameter_registry.get_schema(entry.tool_id) is not None
            or parameter_registry.get_schema(entry.parameter_registry_id) is not None
        )
        checks.append(
            FunctionalHealthCheckRecord(
                session_id=session_id,
                tool_id=entry.tool_id,
                check_category="parameter_registry",
                command_or_op="parameter_registry.get_schema",
                args=[entry.parameter_registry_id or entry.tool_id],
                passed=has_param,
                status="pass" if has_param else "warn",
                error_details=None if has_param else "No parameter schema registered",
            )
        )

        # 2. Adapter Contract Check
        checks.append(
            FunctionalHealthCheckRecord(
                session_id=session_id,
                tool_id=entry.tool_id,
                check_category="adapter_registration",
                command_or_op="adapter_registry.lookup",
                args=[entry.tool_id],
                passed=entry.adapter_implemented,
                status="pass" if entry.adapter_implemented else "warn",
                error_details=None if entry.adapter_implemented else "Level 1 preview (no execution adapter implemented)",
            )
        )

        if entry.tool_type in (ToolType.NATIVE_BUILTIN, ToolType.EXTERNAL_PROVIDER):
            return checks, evidence

        # 3. Executable Presence & Permissions Check
        exists_ok = bool(executable_path and os.path.exists(executable_path))
        perm_ok = bool(executable_path and os.access(executable_path, os.X_OK)) if exists_ok else False
        checks.append(
            FunctionalHealthCheckRecord(
                session_id=session_id,
                tool_id=entry.tool_id,
                check_category="executable_access",
                command_or_op="os.access(X_OK)",
                args=[executable_path or (entry.executable_name or entry.tool_id)],
                passed=(exists_ok and perm_ok),
                status="pass" if (exists_ok and perm_ok) else "fail",
                error_details=None if (exists_ok and perm_ok) else (
                    "Executable not discovered on host" if not exists_ok else "Executable lacks X_OK permission"
                ),
            )
        )

        if dry_run or not run_cli_probe or not (exists_ok and perm_ok) or not executable_path:
            return checks, evidence

        # 4. Harmless CLI Help / Diagnostic Self-Check (no target argument!)
        diag_args = list(entry.diagnostic_args or ["--help"])
        try:
            safe_args = validate_diagnostic_args(diag_args)
            allowed = {entry.executable_name} if entry.executable_name else None
            if entry.tool_id == "python3" and allowed:
                allowed = {"python", "python3", "python3.10", "python3.11", "python3.12", "python3.13"}
            safe_bin, _ = validate_safe_executable_path(executable_path, expected_binary_names=allowed)
        except ValueError as exc:
            checks.append(
                FunctionalHealthCheckRecord(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    check_category="harmless_cli_diagnostic",
                    command_or_op=str(executable_path),
                    args=diag_args,
                    passed=False,
                    status="fail",
                    error_details=f"Blocked unsafe diagnostic invocation: {exc}",
                )
            )
            return checks, evidence

        t0 = time.perf_counter()
        try:
            proc = subprocess.run(  # nosec B603
                [str(safe_bin)] + safe_args,
                capture_output=True,
                text=True,
                timeout=max(0.5, min(timeout_seconds, 30.0)),
                shell=False,
            )
            dur_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            raw = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
            excerpt, trunc, blen, digest = capture_redacted_excerpt(raw, max_bytes=max_output_bytes)
            ev = DiagnosticEvidenceRecord(
                session_id=session_id,
                tool_id=entry.tool_id,
                evidence_kind="diagnostic_check",
                truncated_flag=trunc,
                redacted_flag=True,
                byte_length=blen,
                content_excerpt=excerpt,
                sha256_hex=digest,
            )
            evidence.append(ev)

            id_ok = ver_obs.identity_verified if ver_obs is not None else True
            passed = (proc.returncode == 0) and id_ok
            checks.append(
                FunctionalHealthCheckRecord(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    check_category="harmless_cli_diagnostic",
                    command_or_op=str(safe_bin),
                    args=safe_args,
                    timeout_seconds=timeout_seconds,
                    expected_exit_code=0,
                    actual_exit_code=proc.returncode,
                    passed=passed,
                    status="pass" if passed else ("fail" if not id_ok else "warn"),
                    duration_ms=dur_ms,
                    error_details=(
                        ver_obs.error_output
                        if not id_ok and ver_obs
                        else (None if proc.returncode == 0 else f"Diagnostic exited code {proc.returncode}")
                    ),
                    evidence_ref=ev.ev_id,
                )
            )
        except subprocess.TimeoutExpired:
            checks.append(
                FunctionalHealthCheckRecord(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    check_category="harmless_cli_diagnostic",
                    command_or_op=str(safe_bin),
                    args=safe_args,
                    timeout_seconds=timeout_seconds,
                    passed=False,
                    status="fail",
                    duration_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    error_details=f"Diagnostic command timed out after {timeout_seconds}s",
                )
            )
        except Exception as exc:
            checks.append(
                FunctionalHealthCheckRecord(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    check_category="harmless_cli_diagnostic",
                    command_or_op=str(safe_bin),
                    args=safe_args,
                    passed=False,
                    status="fail",
                    error_details=capture_redacted_excerpt(str(exc), max_bytes=1024)[0],
                )
            )

        return checks, evidence
