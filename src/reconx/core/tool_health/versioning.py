"""
ReconX Stage 42 — Reusable Safe Version Detection & Identity Verification Engine.
"""

from __future__ import annotations

import importlib.metadata
import re
import subprocess  # nosec B404
import sys
from typing import List, Optional, Tuple

import reconx
from reconx.core.tech_lifecycle.version_engine import LifecycleVersionEngine
from reconx.core.tool_health.models import (
    DiagnosticEvidenceRecord,
    ToolCatalogEntry,
    ToolType,
    ToolVersionObservation,
)
from reconx.core.tool_health.security import (
    capture_redacted_excerpt,
    validate_diagnostic_args,
    validate_safe_executable_path,
)

_PYTHON_PKG_NAME_MAP = {
    "alembic": "alembic",
    "theharvester": "theHarvester",
    "shodan": "shodan",
}


class ToolVersionDetector:
    """Safely detects versions and validates executable identity across tools, runtimes & providers."""

    @classmethod
    def detect(
        cls,
        entry: ToolCatalogEntry,
        *,
        session_id: str = "",
        executable_path: Optional[str] = None,
        timeout_seconds: float = 3.0,
        max_output_bytes: int = 16384,
        dry_run: bool = False,
    ) -> Tuple[ToolVersionObservation, Optional[DiagnosticEvidenceRecord]]:
        # 1. Native built-in ReconX capabilities
        if entry.tool_type == ToolType.NATIVE_BUILTIN:
            ver = getattr(reconx, "__version__", "3.0.0")
            parsed = LifecycleVersionEngine.parse_version(ver, source_confidence_kind="explicit_disclosed")
            return (
                ToolVersionObservation(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    executable_path="python:internal",
                    detection_method="builtin_module_version",
                    raw_output=f"ReconX builtin v{ver}",
                    normalized_version=parsed.normalized_version or ver,
                    version_scheme=parsed.version_format.value,
                    major=parsed.major,
                    minor=parsed.minor,
                    patch=parsed.patch,
                    release_channel=parsed.release_channel.value,
                    confidence=1.0,
                    identity_verified=True,
                ),
                None,
            )

        # 2. Stage 40/41 External Provider API metadata
        if entry.tool_type == ToolType.EXTERNAL_PROVIDER:
            return (
                ToolVersionObservation(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    detection_method="provider_registry_metadata",
                    normalized_version="v1",
                    version_scheme="api_contract",
                    confidence=0.85,
                    identity_verified=True,
                ),
                None,
            )

        if dry_run:
            return (
                ToolVersionObservation(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    executable_path=executable_path,
                    detection_method="dry_run_planned",
                    confidence=0.0,
                    identity_verified=True,
                ),
                None,
            )

        if not executable_path:
            # Check Python package metadata fallback if it's a Python CLI with installed library
            pkg_name = _PYTHON_PKG_NAME_MAP.get(entry.tool_id)
            if pkg_name:
                try:
                    ver = importlib.metadata.version(pkg_name)
                    parsed = LifecycleVersionEngine.parse_version(ver)
                    return (
                        ToolVersionObservation(
                            session_id=session_id,
                            tool_id=entry.tool_id,
                            detection_method="importlib_metadata",
                            raw_output=f"{pkg_name}=={ver}",
                            normalized_version=parsed.normalized_version or ver,
                            version_scheme=parsed.version_format.value,
                            major=parsed.major,
                            minor=parsed.minor,
                            patch=parsed.patch,
                            confidence=0.85,
                            identity_verified=True,
                        ),
                        None,
                    )
                except importlib.metadata.PackageNotFoundError:
                    pass

            return (
                ToolVersionObservation(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    detection_method=entry.version_detection_method,
                    error_output="No verified executable path available.",
                    identity_verified=False,
                ),
                None,
            )

        # Validate executable safely before spawning
        allowed = {entry.executable_name} if entry.executable_name else None
        if entry.tool_id == "python3" and allowed:
            allowed = {"python", "python3", "python3.10", "python3.11", "python3.12", "python3.13"}
        try:
            safe_path, _ = validate_safe_executable_path(executable_path, expected_binary_names=allowed)
        except ValueError as exc:
            return (
                ToolVersionObservation(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    executable_path=executable_path,
                    detection_method=entry.version_detection_method,
                    error_output=str(exc),
                    identity_verified=False,
                ),
                None,
            )

        # Try tool's documented flags (plus standard safe fallbacks if primary emits usage/identity mismatch)
        flags_to_try = list(entry.version_flags or ["--version"])
        cmd_args = validate_diagnostic_args(flags_to_try)
        cmd = [str(safe_path)] + cmd_args

        try:
            proc = subprocess.run(  # nosec B603
                cmd,
                capture_output=True,
                text=True,
                timeout=max(0.5, min(timeout_seconds, 30.0)),
                shell=False,
            )
            combined = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
            excerpt, truncated, byte_len, digest = capture_redacted_excerpt(combined, max_bytes=max_output_bytes)
            ev = DiagnosticEvidenceRecord(
                session_id=session_id,
                tool_id=entry.tool_id,
                evidence_kind="version_output",
                truncated_flag=truncated,
                redacted_flag=True,
                byte_length=byte_len,
                content_excerpt=excerpt,
                sha256_hex=digest,
            )

            # Check identity mismatch marker FIRST (e.g. Python python-httpx vs ProjectDiscovery httpx!)
            if entry.not_identity_marker and re.search(entry.not_identity_marker, excerpt, re.IGNORECASE):
                return (
                    ToolVersionObservation(
                        session_id=session_id,
                        tool_id=entry.tool_id,
                        executable_path=str(safe_path),
                        detection_method="cli_version_flag",
                        raw_output=excerpt,
                        normalized_version=None,
                        version_scheme="identity_mismatch",
                        confidence=0.95,
                        identity_verified=False,
                        error_output=f"Executable at '{safe_path}' failed identity check (matches foreign CLI signature).",
                    ),
                    ev,
                )

            id_ok = True
            if entry.identity_marker and excerpt:
                id_ok = bool(re.search(entry.identity_marker, excerpt, re.IGNORECASE))

            ver_raw: Optional[str] = None
            m = re.search(entry.version_regex, excerpt, re.IGNORECASE)
            if m:
                ver_raw = m.group(1).strip()
            elif id_ok:
                m_fb = re.search(r"(\d+\.\d+(?:\.\d+)?)", excerpt)
                if m_fb:
                    ver_raw = m_fb.group(1).strip()

            if ver_raw and id_ok:
                parsed = LifecycleVersionEngine.parse_version(ver_raw, source_confidence_kind="explicit_disclosed")
                return (
                    ToolVersionObservation(
                        session_id=session_id,
                        tool_id=entry.tool_id,
                        executable_path=str(safe_path),
                        detection_method="cli_version_flag",
                        raw_output=excerpt,
                        normalized_version=parsed.normalized_version or ver_raw,
                        version_scheme=parsed.version_format.value,
                        major=parsed.major,
                        minor=parsed.minor,
                        patch=parsed.patch,
                        build_id=parsed.build_or_revision,
                        release_channel=parsed.release_channel.value,
                        confidence=0.96,
                        identity_verified=True,
                        error_output=None if proc.returncode == 0 else f"Exited with code {proc.returncode}",
                    ),
                    ev,
                )

            # Version output unparseable or identity failed
            return (
                ToolVersionObservation(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    executable_path=str(safe_path),
                    detection_method="cli_version_flag",
                    raw_output=excerpt,
                    normalized_version=None,
                    version_scheme="unparseable" if id_ok else "identity_mismatch",
                    confidence=0.2 if id_ok else 0.9,
                    identity_verified=id_ok,
                    error_output=(
                        f"Identity marker '{entry.identity_marker}' not confirmed in output."
                        if not id_ok
                        else f"Could not extract version token (exit code {proc.returncode})."
                    ),
                ),
                ev,
            )

        except subprocess.TimeoutExpired:
            return (
                ToolVersionObservation(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    executable_path=str(safe_path),
                    detection_method="cli_version_flag",
                    version_scheme="timeout",
                    error_output=f"Version command timed out after {timeout_seconds}s.",
                    identity_verified=True,
                ),
                None,
            )
        except PermissionError:
            return (
                ToolVersionObservation(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    executable_path=str(safe_path),
                    detection_method="cli_version_flag",
                    version_scheme="permission_denied",
                    error_output=f"Permission denied executing '{safe_path}'.",
                    identity_verified=True,
                ),
                None,
            )
        except Exception as exc:
            excerpt, _, _, _ = capture_redacted_excerpt(str(exc), max_bytes=1024)
            return (
                ToolVersionObservation(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    executable_path=str(safe_path),
                    detection_method="cli_version_flag",
                    version_scheme="error",
                    error_output=excerpt,
                    identity_verified=True,
                ),
                None,
            )
