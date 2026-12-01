"""
ReconX Stage 42 — Executable Path Security, Command Allowlisting, No-Auto-Update & Redaction.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
from typing import Any, List, Optional, Set, Tuple

from reconx.core.external_intel.security import (
    ScopeBoundaryViolationError,
    redact_secrets_from_text,
    sanitize_csv_cell,
    validate_outbound_provider_url,
    validate_safe_export_path,
)

NO_AUTO_UPDATE_POLICY = "guidance_only_no_auto_update"
MAX_DIAGNOSTIC_CAPTURE_BYTES = 16_384

_SHELL_META_RE = re.compile(r"[;|&`$\n\r\x00'\"><]")
_ENV_SECRET_RE = re.compile(
    r"(?i)((?:api[_-]?key|token|secret|password|auth(?:orization)?|bearer|pat)\s*[=:]\s*)([^\s,;'\"]+)"
)
_SAFE_SUBPROC_ARGS_ALLOW = {
    "--version", "-version", "-v", "-V", "version", "--help", "-h", "-help",
    "help", "status", "check", "verify", "--json", "-json", "-s", "--silent",
}

__all__ = [
    "MAX_DIAGNOSTIC_CAPTURE_BYTES",
    "NO_AUTO_UPDATE_POLICY",
    "ScopeBoundaryViolationError",
    "capture_redacted_excerpt",
    "redact_secrets_from_text",
    "reject_auto_update_attempt",
    "sanitize_csv_cell",
    "validate_diagnostic_args",
    "validate_outbound_provider_url",
    "validate_safe_executable_path",
    "validate_safe_export_path",
]


def reject_auto_update_attempt(operation: str) -> None:
    """Block any attempt to auto-install, auto-upgrade, or mutate binaries/PATH."""
    raise PermissionError(
        f"Blocked '{operation}': Stage 42 enforces manual-only update guidance and prohibits "
        "automatic tool installation, binary replacement, package upgrades, or PATH modification."
    )


def validate_safe_executable_path(
    raw_path: str,
    *,
    expected_binary_names: Optional[Set[str]] = None,
) -> Tuple[Path, Optional[str]]:
    """
    Validate an executable path rigorously against injection, traversal, symlink tricks & non-executables.
    Returns (resolved_path, symlink_target_or_none). Raises ValueError on unsafe paths.
    """
    if not raw_path or not isinstance(raw_path, str):
        raise ValueError("Executable path must be a non-empty string.")
    if "\0" in raw_path or _SHELL_META_RE.search(raw_path):
        raise ValueError("Executable path rejected: illegal shell or null character detected.")

    expanded = os.path.expanduser(raw_path.strip())
    p = Path(expanded)
    if not p.is_absolute():
        raise ValueError(f"Executable path '{raw_path}' must be an absolute path.")
    if ".." in p.parts:
        raise ValueError(f"Executable path '{raw_path}' contains parent traversal.")

    symlink_target: Optional[str] = None
    if p.is_symlink():
        symlink_target = str(Path(os.path.realpath(str(p))))
        target_p = Path(symlink_target)
    else:
        target_p = p.resolve()

    if not target_p.exists():
        raise ValueError(f"Executable '{raw_path}' does not exist on filesystem.")
    if not target_p.is_file():
        raise ValueError(f"Executable '{raw_path}' is not a regular file.")

    if expected_binary_names:
        base_orig = p.name.lower().removesuffix(".exe").removesuffix(".cmd").removesuffix(".sh")
        base_real = target_p.name.lower().removesuffix(".exe").removesuffix(".cmd").removesuffix(".sh")
        allowed = {x.lower().removesuffix(".exe").removesuffix(".cmd").removesuffix(".sh") for x in expected_binary_names}

        def _name_matches(b: str) -> bool:
            if b in allowed or any(b.startswith(a) for a in allowed):
                return True
            if "python3" in allowed or "python" in allowed:
                return b.startswith("python")
            if "node" in allowed:
                return b in ("node", "nodejs")
            return False

        if not _name_matches(base_orig):
            raise ValueError(
                f"Executable basename mismatch ('{p.name}'); expected one of {sorted(allowed)}."
            )
        if symlink_target and not _name_matches(base_real):
            raise ValueError(
                f"Executable symlink target mismatch ('{p.name}' -> '{target_p.name}'); expected one of {sorted(allowed)}."
            )

    return target_p, symlink_target


def validate_diagnostic_args(args: List[str]) -> List[str]:
    """Ensure harmless diagnostic subprocess arguments never execute scans or inject commands."""
    clean_args: List[str] = []
    for a in args:
        s = str(a).strip()
        if not s:
            continue
        if _SHELL_META_RE.search(s):
            raise ValueError(f"Unsafe diagnostic argument rejected: {s}")
        if s not in _SAFE_SUBPROC_ARGS_ALLOW:
            raise ValueError(f"Diagnostic argument '{s}' is not in the harmless diagnostic allowlist.")
        clean_args.append(s)
    return clean_args


def capture_redacted_excerpt(
    raw_text: str,
    *,
    max_bytes: int = MAX_DIAGNOSTIC_CAPTURE_BYTES,
) -> Tuple[str, bool, int, str]:
    """Redact credentials/tokens and truncate raw subprocess output safely with SHA-256 digest."""
    txt = redact_secrets_from_text(raw_text or "")
    txt = _ENV_SECRET_RE.sub(r"\1[REDACTED]", txt)
    raw_bytes = txt.encode("utf-8", errors="replace")
    byte_len = len(raw_bytes)
    truncated = byte_len > max_bytes
    if truncated:
        txt = raw_bytes[:max_bytes].decode("utf-8", errors="ignore") + "\n...[TRUNCATED]"
    digest = hashlib.sha256(txt.encode("utf-8", errors="replace")).hexdigest()
    return txt, truncated, byte_len, digest
