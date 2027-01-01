"""Session-wide isolated temporary database bootstrap for ReconX tests (RX-07).

Ensures tests never depend on a pre-existing or pre-migrated persistent reconx.db,
and cleans up the temporary directory when pytest exits.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_TEMP_TEST_DIR: str | None = None


def pytest_configure(config) -> None:
    """Provision an isolated migrated SQLite DB, config dir, and home before test imports."""
    global _TEMP_TEST_DIR
    if os.environ.get("RECONX_TEST_USE_EXISTING_DB"):
        return

    _TEMP_TEST_DIR = tempfile.mkdtemp(prefix="reconx_pytest_")
    db_path = Path(_TEMP_TEST_DIR) / "pytest_isolated.db"
    params_dir = Path(_TEMP_TEST_DIR) / "params"
    home_dir = Path(_TEMP_TEST_DIR) / "home"
    params_dir.mkdir(parents=True, exist_ok=True)
    home_dir.mkdir(parents=True, exist_ok=True)

    db_url = f"sqlite+aiosqlite:///{db_path}"
    os.environ["DATABASE_URL"] = db_url
    os.environ.setdefault("RECONX_CONFIG_DIR", str(params_dir))
    os.environ.setdefault("RECONX_HOME", str(home_dir))

    env = dict(os.environ)
    env["DATABASE_URL"] = db_url
    env["PYTHONPATH"] = str(_REPO_ROOT / "src")
    res = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(_REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(
            f"Failed to migrate isolated test DB at {db_path}:\n{res.stdout}\n{res.stderr}"
        )


def pytest_sessionfinish(session, exitstatus) -> None:
    """Dispose temporary SQLite DB directory created for this pytest session."""
    global _TEMP_TEST_DIR
    if _TEMP_TEST_DIR:
        shutil.rmtree(_TEMP_TEST_DIR, ignore_errors=True)
        _TEMP_TEST_DIR = None
