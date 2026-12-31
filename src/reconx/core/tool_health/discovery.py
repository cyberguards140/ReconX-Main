"""
ReconX Stage 42 — Multi-Path Executable Discovery, Metadata Inspection & Safe Resolution Policy.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import stat
import sys
from typing import Dict, List, Optional, Tuple

from reconx.core.paths import BASE_DIR
from reconx.core.tool_health.models import CandidateExecutableRecord, ToolCatalogEntry
from reconx.core.tool_health.security import validate_safe_executable_path

_MAX_HASH_FILE_BYTES = 64 * 1024 * 1024  # 64 MB guard for hashing binary metadata


def _sha256_prefix(path: Path) -> Optional[str]:
    try:
        st = path.stat()
        if st.st_size > _MAX_HASH_FILE_BYTES:
            return None
        h = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()[:16]
    except OSError:
        return None


def _default_search_directories(custom_dirs: Optional[List[str]] = None) -> List[Tuple[str, str]]:
    """Return ordered list of (dir_path, discovery_method) covering Linux, macOS, venv, Go & PATH."""
    dirs: List[Tuple[str, str]] = []
    if custom_dirs:
        for d in custom_dirs:
            if d and d.strip():
                dirs.append((os.path.expanduser(d.strip()), "custom_search_dir"))

    # Current Python virtualenv bin directory (do NOT resolve symlink on sys.executable or venv/bin turns into /usr/bin!)
    sub_dir = "Scripts" if os.name == "nt" else "bin"
    dirs.append((str(Path(sys.prefix) / sub_dir), "virtualenv_bin"))
    dirs.append((os.path.dirname(os.path.abspath(sys.executable)), "virtualenv_bin"))

    # Project-managed executable directories
    for sub in ("bin", "tools", "scripts"):
        p = BASE_DIR / sub
        if p.is_dir():
            dirs.append((str(p), "project_dir"))

    # Standard user & system locations (POSIX + macOS Homebrew)
    user_dirs = [
        (os.path.expanduser("~/go/bin"), "go_bin"),
        (os.path.expanduser("~/.local/bin"), "user_local_bin"),
        (os.path.expanduser("~/.cargo/bin"), "cargo_bin"),
        ("/opt/homebrew/bin", "homebrew_bin"),
        ("/usr/local/bin", "system_usr_local_bin"),
        ("/usr/bin", "system_usr_bin"),
        ("/bin", "system_bin"),
    ]
    dirs.extend(user_dirs)

    # All PATH entries
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        if entry.strip():
            dirs.append((os.path.expanduser(entry.strip()), "system_path"))

    # Preserve order without duplicate directory paths
    seen: set[str] = set()
    unique: List[Tuple[str, str]] = []
    for d, m in dirs:
        norm = os.path.normpath(d)
        if norm not in seen:
            seen.add(norm)
            unique.append((norm, m))
    return unique


class MultiPathExecutableDiscovery:
    """Discovers ALL executable candidates across configured paths, PATH, venv, Go, user & system dirs."""

    @classmethod
    def discover_candidates(
        cls,
        entry: ToolCatalogEntry,
        *,
        session_id: str = "",
        configured_path: Optional[str] = None,
        custom_search_paths: Optional[List[str]] = None,
        find_all: bool = True,
    ) -> Tuple[List[CandidateExecutableRecord], List[str]]:
        """
        Return (candidates, warnings).
        Safely inspects file existence, permissions, symlinks, file metadata without executing untrusted paths.
        """
        warnings: List[str] = []
        candidates: List[CandidateExecutableRecord] = []
        if not entry.executable_name:
            return candidates, warnings

        bin_name = entry.executable_name
        allowed_names = {bin_name, bin_name.lower()}
        if entry.tool_id == "python3":
            allowed_names.update({"python", "python3", "python3.10", "python3.11", "python3.12", "python3.13"})

        seen_paths: set[str] = set()

        def _inspect_candidate(cand_path: Path, method: str) -> Optional[CandidateExecutableRecord]:
            abs_str = str(cand_path)
            if abs_str in seen_paths:
                return None
            seen_paths.add(abs_str)
            try:
                resolved, sym = validate_safe_executable_path(abs_str, expected_binary_names=allowed_names)
                st = resolved.stat()
                perms = oct(stat.S_IMODE(st.st_mode))
                is_exec = os.access(resolved, os.X_OK)
                from datetime import datetime, timezone
                mtime_iso = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat()
                return CandidateExecutableRecord(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    binary_name=bin_name,
                    resolved_path=str(resolved),
                    symlink_target=sym,
                    discovery_method=method,
                    exists_flag=True,
                    is_regular_file=True,
                    permissions_octal=perms,
                    executable_flag=is_exec,
                    file_size_bytes=st.st_size,
                    sha256_prefix=_sha256_prefix(resolved),
                    mtime_iso=mtime_iso,
                    identity_verified=True,
                    rejection_reason=None if is_exec else f"Lacks execute permission ({perms})",
                )
            except ValueError as exc:
                # Preserve non-executable / invalid candidate safely without executing it!
                exists_now = cand_path.exists()
                return CandidateExecutableRecord(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    binary_name=bin_name,
                    resolved_path=abs_str,
                    discovery_method=method,
                    exists_flag=exists_now,
                    is_regular_file=cand_path.is_file() if exists_now else False,
                    executable_flag=os.access(cand_path, os.X_OK) if exists_now else False,
                    identity_verified=False,
                    rejection_reason=str(exc),
                )

        # 1. Explicit user-configured executable path — never silently fall back to PATH
        if configured_path and str(configured_path).strip():
            try:
                p = Path(os.path.expanduser(str(configured_path).strip()))
                rec = _inspect_candidate(p, "explicit_configured_path")
                if rec:
                    candidates.append(rec)
                    if not (rec.exists_flag and rec.is_regular_file and rec.executable_flag):
                        warnings.append(
                            f"Explicit configured path '{configured_path}' for '{entry.tool_id}' is unavailable "
                            f"or non-executable: {rec.rejection_reason or 'not executable'}. "
                            "Automatic PATH fallback is disabled for explicit selections."
                        )
                else:
                    warnings.append(
                        f"Explicit configured path '{configured_path}' for '{entry.tool_id}' could not be inspected."
                    )
            except Exception as exc:
                warnings.append(f"Configured path '{configured_path}' rejected: {exc}")
            return candidates, warnings

        # 2. Ordered search directories + Windows suffixes if applicable
        suffixes = [""] if os.name != "nt" else ["", ".exe", ".cmd", ".bat"]
        for dir_path, method in _default_search_directories(custom_search_paths):
            d = Path(dir_path)
            if not d.is_dir():
                continue
            for suf in suffixes:
                cand = d / f"{bin_name}{suf}"
                if cand.exists() or cand.is_symlink():
                    rec = _inspect_candidate(cand, method)
                    if rec:
                        candidates.append(rec)
                        if not find_all and rec.executable_flag and rec.identity_verified:
                            return candidates, warnings

        # Record explicit notice when multiple distinct resolved executables exist
        valid_paths = {c.resolved_path for c in candidates if c.exists_flag and c.executable_flag}
        if len(valid_paths) > 1:
            warnings.append(
                f"Multiple executables discovered for '{entry.tool_id}': {', '.join(sorted(valid_paths))}. "
                "Apply explicit path selection policy or pin intended executable in configuration."
            )
        return candidates, warnings

    @staticmethod
    def select_candidate(
        candidates: List[CandidateExecutableRecord],
        *,
        policy: str = "configured_then_go_then_path",
    ) -> Optional[CandidateExecutableRecord]:
        """Select primary executable cleanly according to explicit deterministic policy."""
        # If an explicit path was supplied, never silently execute a different binary.
        explicit_cands = [c for c in candidates if c.discovery_method == "explicit_configured_path"]
        if explicit_cands:
            chosen = explicit_cands[0]
            if chosen.exists_flag and chosen.is_regular_file and chosen.executable_flag and chosen.identity_verified:
                chosen.is_selected = True
                return chosen
            chosen.is_selected = False
            return chosen

        usable = [c for c in candidates if c.exists_flag and c.is_regular_file and c.executable_flag]
        if not usable:
            return candidates[0] if candidates else None

        # Priority scores per method depending on policy
        priority = {
            "explicit_configured_path": 0,
            "project_dir": 1,
            "go_bin": 2 if policy == "configured_then_go_then_path" else 5,
            "user_local_bin": 3,
            "homebrew_bin": 4,
            "system_usr_local_bin": 4,
            "system_usr_bin": 4,
            "virtualenv_bin": 6 if policy == "configured_then_go_then_path" else 2,
            "system_path": 7,
            "custom_search_dir": 1,
        }
        if policy == "strict_explicit_only":
            explicit = [c for c in usable if c.discovery_method == "explicit_configured_path"]
            return explicit[0] if explicit else None

        ordered = sorted(
            usable,
            key=lambda c: (
                0 if c.identity_verified else 1,
                priority.get(c.discovery_method, 9),
                c.resolved_path,
            ),
        )
        chosen = ordered[0]
        chosen.is_selected = True
        return chosen
