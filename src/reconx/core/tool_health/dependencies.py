"""
ReconX Stage 42 — Dependency Health Intelligence (Python Packages, CA Bundles, Wordlists & Runtimes).
"""

from __future__ import annotations

import importlib.metadata
import os
import ssl
import sys
from typing import List

from reconx.core.tech_lifecycle.version_engine import LifecycleVersionEngine
from reconx.core.tool_health.models import DependencyHealthRecord

_CORE_PYTHON_DEPS = [
    ("pydantic", ">=2.0.0", True, ["subfinder", "httpx", "tool_health"], "https://docs.pydantic.dev/"),
    ("fastapi", ">=0.100.0", True, ["api"], "https://fastapi.tiangolo.com/"),
    ("sqlalchemy", ">=2.0.0", True, ["alembic", "persistence"], "https://docs.sqlalchemy.org/"),
    ("aiosqlite", ">=0.19.0", True, ["database"], "https://aiosqlite.omnilib.dev/"),
    ("httpx", ">=0.24.0", True, ["httpx", "katana", "providers"], "https://www.python-httpx.org/"),
    ("dnspython", ">=2.3.0", True, ["subfinder", "dnsx"], "https://www.dnspython.org/"),
    ("cryptography", ">=41.0.0", True, ["stage40_vault", "providers"], "https://cryptography.io/"),
    ("typer", ">=0.9.0", True, ["cli"], "https://typer.tiangolo.com/"),
    ("rich", ">=13.0.0", False, ["cli"], "https://rich.readthedocs.io/"),
    ("pyyaml", ">=6.0", True, ["config", "workflows"], "https://pyyaml.org/"),
    ("alembic", ">=1.12.0", True, ["alembic", "database"], "https://alembic.sqlalchemy.org/"),
]


def _tuple(v: str) -> tuple[int, ...]:
    det = LifecycleVersionEngine.parse_version(v)
    return (det.major or 0, det.minor or 0, det.patch or 0)


class DependencyHealthAuditor:
    """Audits required & optional runtime dependencies with safe manual remediation (zero auto-install)."""

    @staticmethod
    def audit_all(*, session_id: str = "") -> List[DependencyHealthRecord]:
        records: List[DependencyHealthRecord] = []

        # 1. Python Interpreter Version
        pv = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        py_ok = (sys.version_info.major, sys.version_info.minor) >= (3, 10)
        records.append(
            DependencyHealthRecord(
                session_id=session_id,
                dep_id="runtime:python3",
                name="Python Interpreter",
                dep_type="runtime",
                required_flag=True,
                expected_version=">=3.10.0",
                detected_version=pv,
                compatibility_state="compatible" if py_ok else "incompatible",
                detection_method="sys.version_info",
                related_tools=["reconx", "alembic"],
                remediation_guidance=None if py_ok else "Install Python 3.10+ manually using OS package manager.",
                docs_url="https://docs.python.org/3/",
            )
        )

        # 2. Core Python Packages via importlib.metadata
        for pkg, expected_spec, req, tools, docs in _CORE_PYTHON_DEPS:
            try:
                det = importlib.metadata.version(pkg)
                min_ver = expected_spec.lstrip(">=").strip()
                ok = _tuple(det) >= _tuple(min_ver)
                state = "compatible" if ok else "outdated"
                rem = None if ok else f"Upgrade manually inside venv: pip install '{pkg}{expected_spec}'"
            except importlib.metadata.PackageNotFoundError:
                det = None
                state = "missing"
                rem = f"Install manually inside venv: pip install '{pkg}{expected_spec}'"
            records.append(
                DependencyHealthRecord(
                    session_id=session_id,
                    dep_id=f"pkg:{pkg}",
                    name=pkg,
                    dep_type="python_package",
                    required_flag=req,
                    expected_version=expected_spec,
                    detected_version=det,
                    compatibility_state=state,
                    detection_method="importlib.metadata",
                    related_tools=tools,
                    remediation_guidance=rem,
                    docs_url=docs,
                )
            )

        # 3. TLS / CA Certificate Trust Bundle
        ca_paths = ssl.get_default_verify_paths()
        ca_file = ca_paths.cafile or ca_paths.openssl_cafile
        ca_ok = bool(ca_file and os.path.exists(ca_file))
        records.append(
            DependencyHealthRecord(
                session_id=session_id,
                dep_id="system:ca_bundle",
                name="TLS CA Certificate Bundle",
                dep_type="certificate_bundle",
                required_flag=True,
                expected_version="present",
                detected_version=ca_file if ca_ok else None,
                compatibility_state="compatible" if ca_ok else "missing",
                detection_method="ssl.get_default_verify_paths",
                related_tools=["httpx", "curl", "external_providers"],
                remediation_guidance=None if ca_ok else "Install OS ca-certificates bundle or set SSL_CERT_FILE.",
                docs_url="https://docs.python.org/3/library/ssl.html",
            )
        )

        # 4. Gobuster Wordlist Dependency
        try:
            from reconx.core.tools.wordlist_manager import wordlist_manager
            wl_path, wl_meta = wordlist_manager.resolve_wordlist()
            wl_ok = bool(wl_meta.is_valid)
        except Exception:
            wl_path, wl_ok = None, False
        records.append(
            DependencyHealthRecord(
                session_id=session_id,
                dep_id="data:gobuster_wordlist",
                name="Default Discovery Wordlist",
                dep_type="configuration_asset",
                required_flag=False,
                expected_version="valid_nonempty_wordlist",
                detected_version=wl_path if wl_ok else None,
                compatibility_state="compatible" if wl_ok else "missing",
                detection_method="wordlist_manager.resolve_wordlist",
                related_tools=["gobuster", "ffuf"],
                remediation_guidance=None if wl_ok else "Install SecLists or configure custom wordlist path.",
                docs_url="https://github.com/danielmiessler/SecLists",
            )
        )

        return records
