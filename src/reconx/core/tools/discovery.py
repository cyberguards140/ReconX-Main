"""
Safe executable discovery service for ReconX external tools.
"""

import os
import shutil
import subprocess  # nosec B404
from pathlib import Path

from reconx.core.tools.definitions import InstallationStatus

_HTTPX_CHECK_CACHE: dict[tuple[str, float], bool] = {}


def is_projectdiscovery_httpx(path: str) -> bool:
    """Return True only when executable at path identifies as ProjectDiscovery httpx."""
    cache_key: tuple[str, float] | None = None
    try:
        cache_key = (path, os.path.getmtime(path))
        if cache_key in _HTTPX_CHECK_CACHE:
            return _HTTPX_CHECK_CACHE[cache_key]
    except OSError:
        cache_key = None

    try:
        res = subprocess.run([path, "-version"], capture_output=True, text=True, timeout=2)  # nosec B603
        comb = ((res.stdout or "") + (res.stderr or "")).lower()
        is_pd = "projectdiscovery" in comb or "httpx v" in comb
    except Exception:
        is_pd = False

    if cache_key is not None:
        _HTTPX_CHECK_CACHE[cache_key] = is_pd
    return is_pd


class ExecutableDiscoveryService:
    """Discovers external binary executables safely without shell expansion."""

    DEFAULT_SEARCH_PATHS = [
        os.path.expanduser("~/.local/bin"),
        os.path.expanduser("~/go/bin"),
        "/usr/local/bin",
        "/usr/bin",
        "/bin",
    ]

    @classmethod
    def _is_valid_binary_identity(cls, binary_name: str, resolved_path: str) -> bool:
        if binary_name == "httpx":
            return is_projectdiscovery_httpx(resolved_path)
        return True

    @classmethod
    def discover(
        cls,
        binary_name: str,
        custom_path: str | None = None,
        search_paths: list[str] | None = None,
    ) -> tuple[InstallationStatus, str | None, str | None]:
        """Safely locate an executable binary.

        Returns:
            (InstallationStatus, resolved_path, error_message)
        """
        # 1. Custom path check (if specified)
        if custom_path:
            p = Path(os.path.expanduser(custom_path)).resolve()
            if not p.exists():
                return (
                    InstallationStatus.MISSING,
                    None,
                    f"Custom executable path '{custom_path}' does not exist",
                )
            if not p.is_file():
                return (
                    InstallationStatus.INACCESSIBLE,
                    None,
                    f"Custom path '{custom_path}' is not a regular file",
                )
            if not os.access(p, os.X_OK):
                return (
                    InstallationStatus.INACCESSIBLE,
                    str(p),
                    f"Custom path '{custom_path}' lacks execute permission",
                )
            if not cls._is_valid_binary_identity(binary_name, str(p)):
                return (
                    InstallationStatus.MISSING,
                    None,
                    f"Custom path '{custom_path}' is not ProjectDiscovery httpx",
                )
            return InstallationStatus.INSTALLED, str(p), None

        # 2. Iterate priority search paths
        saw_incompatible_httpx = False
        first_inaccessible: tuple[InstallationStatus, str, str] | None = None
        paths_to_check = search_paths or cls.DEFAULT_SEARCH_PATHS
        for sp in paths_to_check:
            expanded_dir = Path(os.path.expanduser(sp))
            if not expanded_dir.is_dir():
                continue

            candidate = expanded_dir / binary_name
            if candidate.exists() and candidate.is_file():
                resolved = candidate.resolve()
                if os.access(resolved, os.X_OK):
                    if cls._is_valid_binary_identity(binary_name, str(resolved)):
                        return InstallationStatus.INSTALLED, str(resolved), None
                    saw_incompatible_httpx = True
                elif first_inaccessible is None:
                    first_inaccessible = (
                        InstallationStatus.INACCESSIBLE,
                        str(resolved),
                        f"Binary '{resolved}' found but lacks execute permission",
                    )

        # 3. System PATH fallback
        which_path = shutil.which(binary_name)
        if which_path:
            p = Path(which_path).resolve()
            if os.access(p, os.X_OK):
                if cls._is_valid_binary_identity(binary_name, str(p)):
                    return InstallationStatus.INSTALLED, str(p), None
                saw_incompatible_httpx = True
            elif first_inaccessible is None:
                first_inaccessible = (
                    InstallationStatus.INACCESSIBLE,
                    str(p),
                    f"Binary '{p}' found in PATH but lacks execute permission",
                )

        if first_inaccessible is not None:
            return first_inaccessible

        if saw_incompatible_httpx:
            return (
                InstallationStatus.MISSING,
                None,
                "Found 'httpx' binary is not ProjectDiscovery httpx (Python httpx CLI collision rejected)",
            )

        return (
            InstallationStatus.MISSING,
            None,
            f"Executable '{binary_name}' was not found in search paths or system PATH",
        )
