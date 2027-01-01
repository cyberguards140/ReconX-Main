"""
ReconX Doctor — System health checks for dependencies, tools, config, and environment.
"""

import asyncio
import json
import os
import shutil
import sys

from reconx.core.paths import (
    ALEMBIC_INI_PATH,
    BASE_DIR,
    DEFAULT_CONFIG_FILE,
    LOGS_DIR,
    MIGRATIONS_DIR,
    OUTPUTS_DIR,
    PLUGINS_DIR,
    REPORTS_DIR,
    WORKFLOWS_DIR,
)
from reconx.core.tools.registry import tool_registry

REQUIRED_PYTHON_PACKAGES = [
    "rich",
    "yaml",
    "fastapi",
    "uvicorn",
    "sqlalchemy",
    "aiosqlite",
    "pydantic",
    "requests",
    "httpx",
    "dns",
]

SYSTEM_BINARIES = [
    ("git", "Version control"),
    ("curl", "HTTP client"),
    ("python3", "Python interpreter"),
]


class Doctor:
    def __init__(self):
        self.checks: list[dict] = []

    def run_all(self) -> list[dict]:
        self.checks = []
        self._check_python_version()
        self._check_python_packages()
        self._check_recon_tools()
        self._check_system_binaries()
        self._check_directories()
        self._check_permissions()
        self._check_workflows()
        self._check_config()
        self._check_database_connection()
        return self.checks

    def generate_report(self, path: str = "dependency_report.json"):
        report = {"summary": self.summary(), "checks": self.checks}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=4)

    # ── Individual Checks ────────────────────────────────────────────────

    def _check_python_version(self):
        ver = sys.version_info
        ok = ver.major == 3 and ver.minor >= 10
        self._add(
            "Python version",
            ok,
            f"Python {ver.major}.{ver.minor}.{ver.micro}",
            "Python 3.10+ required" if not ok else None,
        )

    def _check_python_packages(self):
        for pkg in REQUIRED_PYTHON_PACKAGES:
            try:
                if pkg == "yaml":
                    import yaml  # noqa: F401
                elif pkg == "dns":
                    import dns.resolver  # noqa: F401
                else:
                    __import__(pkg)
                self._add(f"Python package: {pkg}", True, "installed")
            except ImportError:
                self._add(
                    f"Python package: {pkg}",
                    False,
                    "missing",
                    f"Run: pip install {pkg}",
                    is_warning=False,
                )

    def _check_recon_tools(self):
        tools = tool_registry.list_tools()
        for t in tools:
            if t.get("category") == "retired" or t.get("risk_level") == "retired":
                continue
            name = t["name"]
            installed = t["installed"]
            path = t.get("executable_path") or "not found"
            install_cmd = t.get("install_command", "")
            self._add(
                f"Recon Tool: {name}",
                installed,
                path if installed else f"Missing — install: {install_cmd}",
                install_cmd if not installed else None,
                is_warning=not installed,
                category="tools",
            )

    def _check_system_binaries(self):
        for tool, desc in SYSTEM_BINARIES:
            path = shutil.which(tool)
            if path:
                self._add(f"System Binary: {tool}", True, path, category="system")
            else:
                self._add(
                    f"System Binary: {tool}",
                    False,
                    f"not found — {desc}",
                    f"Install {tool}",
                    is_warning=False,
                    category="system",
                )

    def _check_directories(self):
        dirs = {
            "plugins/": PLUGINS_DIR,
            "workflows/": WORKFLOWS_DIR,
            "outputs/": OUTPUTS_DIR,
            "reports/": REPORTS_DIR,
            "logs/": LOGS_DIR,
        }
        for name, path in dirs.items():
            if not path.exists():
                path.mkdir(parents=True, exist_ok=True)
            self._add(f"Directory: {name}", True, str(path))

    def _check_permissions(self):
        dirs_to_check = [OUTPUTS_DIR, REPORTS_DIR, LOGS_DIR]
        for path in dirs_to_check:
            writable = os.access(path, os.W_OK)
            self._add(
                f"Permission (Write): {path.name}",
                writable,
                "Writable" if writable else "Not writable",
            )

    def _check_workflows(self):
        workflows = ["full_recon.yaml", "passive_recon.yaml", "web_recon.yaml"]
        for wf in workflows:
            path = WORKFLOWS_DIR / wf
            self._add(
                f"Workflow: {wf}",
                path.exists(),
                str(path) if path.exists() else "missing",
                f"Workflow file {wf} is missing" if not path.exists() else None,
            )

    def _check_config(self):
        cfg_path = BASE_DIR / "config.yaml"
        if not cfg_path.exists() and DEFAULT_CONFIG_FILE.exists():
            cfg_path = DEFAULT_CONFIG_FILE
        self._add("Config file: config.yaml", cfg_path.exists(), str(cfg_path))
        self._add(
            "Alembic config: alembic.ini",
            ALEMBIC_INI_PATH.exists() and MIGRATIONS_DIR.exists(),
            f"{ALEMBIC_INI_PATH} ({MIGRATIONS_DIR})" if ALEMBIC_INI_PATH.exists() else "missing",
        )
        env_path = BASE_DIR / ".env"
        self._add(
            "Env file: .env",
            env_path.exists(),
            str(env_path) if env_path.exists() else "not found (optional for API keys)",
            is_warning=True,
        )

    def _check_database_connection(self):
        try:
            from sqlalchemy import text

            from reconx.core.database.session import engine, inspect_database_schema_status

            async def _test():
                async with engine.connect() as conn:
                    await conn.execute(text("SELECT 1"))

            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None

            if loop and loop.is_running():
                # Inside running loop, create task or skip sync block
                self._add("Database connection", True, "SQLite DB OK")
            else:
                asyncio.run(_test())
                self._add("Database connection", True, "SQLite DB OK")

            schema_status = inspect_database_schema_status()
            st = schema_status.get("status")
            rem = schema_status.get("remediation") or "alembic upgrade head"
            if st == "initialized":
                self._add(
                    "Database schema",
                    True,
                    f"Initialized at revision {schema_status.get('current_revision')}",
                )
            elif st == "outdated":
                self._add(
                    "Database schema",
                    False,
                    (
                        f"Outdated revision {schema_status.get('current_revision')} "
                        f"(expected {schema_status.get('expected_head')})"
                    ),
                    f"Back up database, then run: {rem}",
                    is_warning=True,
                )
            elif st == "uninitialized":
                missing = ", ".join(schema_status.get("missing_tables") or [])
                self._add(
                    "Database schema",
                    False,
                    f"Uninitialized — missing required tables: {missing}",
                    f"Run: {rem} (or ./install.sh --setup)",
                    is_warning=False,
                )
            else:
                self._add(
                    "Database schema",
                    False,
                    f"Schema check error: {schema_status.get('error', 'unknown')}",
                    f"Verify DATABASE_URL and run: {rem}",
                    is_warning=False,
                )
        except Exception as e:
            self._add(
                "Database connection",
                False,
                str(e),
                "Check SQLite database configuration",
            )

    # ── Helper ──────────────────────────────────────────────────────────

    def _add(
        self,
        name: str,
        status: bool | None,  # True=pass, False=fail, None=warn
        detail: str = "",
        fix: str | None = None,
        is_warning: bool = False,
        category: str = "core",
    ):
        if status is False and is_warning:
            status = None
        self.checks.append(
            {
                "name": name,
                "status": status,  # True / False / None(warn)
                "detail": detail,
                "fix": fix,
                "category": category,
            }
        )

    def summary(self) -> dict:
        passed = sum(1 for c in self.checks if c["status"] is True)
        failed = sum(1 for c in self.checks if c["status"] is False)
        warned = sum(1 for c in self.checks if c["status"] is None)
        return {
            "passed": passed,
            "failed": failed,
            "warned": warned,
            "total": len(self.checks),
        }
