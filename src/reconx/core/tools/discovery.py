"""
Safe executable discovery service for ReconX external tools.
"""

import os
import shutil
from pathlib import Path

from reconx.core.tools.definitions import InstallationStatus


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
            return InstallationStatus.INSTALLED, str(p), None

        # 2. Iterate priority search paths
        paths_to_check = search_paths or cls.DEFAULT_SEARCH_PATHS
        for sp in paths_to_check:
            expanded_dir = Path(os.path.expanduser(sp))
            if not expanded_dir.is_dir():
                continue

            candidate = expanded_dir / binary_name
            if candidate.exists() and candidate.is_file():
                resolved = candidate.resolve()
                if os.access(resolved, os.X_OK):
                    return InstallationStatus.INSTALLED, str(resolved), None
                else:
                    return (
                        InstallationStatus.INACCESSIBLE,
                        str(resolved),
                        f"Binary '{resolved}' found but lacks execute permission",
                    )

        # 3. System PATH fallback
        which_path = shutil.which(binary_name)
        if which_path:
            p = Path(which_path).resolve()
            if os.access(p, os.X_OK):
                return InstallationStatus.INSTALLED, str(p), None
            else:
                return (
                    InstallationStatus.INACCESSIBLE,
                    str(p),
                    f"Binary '{p}' found in PATH but lacks execute permission",
                )

        return (
            InstallationStatus.MISSING,
            None,
            f"Executable '{binary_name}' was not found in search paths or system PATH",
        )
