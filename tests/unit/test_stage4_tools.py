"""
Unit tests for Stage 4: Universal Tool Registry, Version Detection & Health Management.
Validates:
1. ToolRegistry catalog integrity and definitions.
2. ExecutableDiscoveryService (discovery, missing, inaccessible, custom path).
3. VersionDetectionService (SemVer parsing, SVN/dev handling, min/max constraints, caching, timeouts).
4. ToolHealthManager (8-point health checks, non-intrusive execution, readiness computation).
5. Parameter Registry References.
6. API routes (inventory export, health checks, parameter summaries, 404 handling).
7. CLI capability commands (list, show, health, export).
"""

import json
import os
import subprocess
import sys
import tempfile
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from reconx.api.dependencies import get_current_user, require_operator
from reconx.api.main import app
from reconx.cli.main import app as cli_app
from reconx.core.database.models import User
from reconx.core.tools.definitions import (
    ExecutionReadinessStatus,
    HealthStatus,
    InstallationStatus,
    ToolDefinition,
    VersionConfig,
    VersionStatus,
)
from reconx.core.tools.discovery import ExecutableDiscoveryService
from reconx.core.tools.health import ToolHealthManager
from reconx.core.tools.registry import ToolRegistry, tool_registry
from reconx.core.tools.versioning import VersionDetectionService

runner = CliRunner()
client = TestClient(app)


# ==============================================================================
# Fixtures
# ==============================================================================

@pytest.fixture
def mock_operator_user():
    user = MagicMock(spec=User)
    user.id = "test-user-id"
    user.email = "operator@reconx.local"
    user.role = "operator"
    user.is_active = True
    return user


@pytest.fixture
def auth_client(mock_operator_user):
    app.dependency_overrides[get_current_user] = lambda: mock_operator_user
    app.dependency_overrides[require_operator] = lambda: mock_operator_user
    yield client
    app.dependency_overrides.pop(get_current_user, None)
    app.dependency_overrides.pop(require_operator, None)


# ==============================================================================
# 1. Tool Registry & Catalog Tests
# ==============================================================================

def test_registry_has_exact_23_tools():
    """Verify tool registry contains exactly 23 tools in definitions and catalog."""
    assert len(tool_registry.tool_definitions) == 23
    catalog = tool_registry.list_tools(include_previews=True)
    assert len(catalog) == 23


def test_registry_tool_definitions_integrity():
    """Verify all tool definitions have valid required fields and parameter refs."""
    for tool_id, defn in tool_registry.tool_definitions.items():
        assert defn.id == tool_id
        assert defn.name
        assert defn.category
        assert defn.description
        assert defn.executable.name
        assert defn.parameter_ref is not None
        assert defn.parameter_ref.registry_id
        assert isinstance(defn.capabilities, list)


def test_registry_no_duplicate_registration():
    """Verify that registering a duplicate tool definition raises ValueError."""
    reg = ToolRegistry()
    existing_tool = next(iter(reg.tool_definitions.values()))
    with pytest.raises(ValueError, match="already registered"):
        reg.register_definition(existing_tool)


def test_registry_get_tool_definition():
    """Verify retrieval of tool definition by ID and None for invalid ID."""
    subfinder = tool_registry.get_tool_definition("subfinder")
    assert subfinder is not None
    assert subfinder.id == "subfinder"
    assert subfinder.name == "Subfinder"

    unknown = tool_registry.get_tool_definition("nonexistent_tool_xyz")
    assert unknown is None


def test_registry_export_inventory():
    """Verify export_inventory outputs complete structured catalog."""
    inventory = tool_registry.export_inventory()
    assert inventory["schema_version"] == "3.0.0"
    assert inventory["total_tools"] == 23
    assert len(inventory["tools"]) == 23
    tool_ids = {t["id"] for t in inventory["tools"]}
    assert "subfinder" in tool_ids
    assert "nmap" in tool_ids


# ==============================================================================
# 2. Executable Discovery Tests
# ==============================================================================

def test_discovery_installed_binary():
    """Verify discovery finds existing system binary like 'sh'."""
    status, path, err = ExecutableDiscoveryService.discover("sh")
    assert status == InstallationStatus.INSTALLED
    assert path is not None
    assert os.path.exists(path)
    assert os.access(path, os.X_OK)
    assert err is None


def test_discovery_missing_binary():
    """Verify discovery accurately flags missing binaries."""
    status, path, err = ExecutableDiscoveryService.discover("non_existent_binary_reconx_12345")
    assert status == InstallationStatus.MISSING
    assert path is None
    assert "not found" in err.lower()


def test_discovery_custom_path_override():
    """Verify custom path takes absolute priority if valid and executable."""
    with tempfile.NamedTemporaryFile(suffix=".sh", delete=False) as f:
        f.write(b"#!/bin/sh\necho test\n")
        temp_path = f.name
    try:
        os.chmod(temp_path, 0o755)
        status, path, err = ExecutableDiscoveryService.discover("arbitrary_tool", custom_path=temp_path)
        assert status == InstallationStatus.INSTALLED
        assert path == temp_path
        assert err is None
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def test_discovery_inaccessible_binary():
    """Verify non-executable file at target path is flagged as INACCESSIBLE."""
    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
        f.write(b"non-executable")
        temp_path = f.name
    try:
        os.chmod(temp_path, 0o644)  # No execute permission
        status, path, err = ExecutableDiscoveryService.discover("dummy", custom_path=temp_path)
        assert status == InstallationStatus.INACCESSIBLE
        assert path == temp_path
        assert "execute" in err.lower()
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


# ==============================================================================
# 3. Version Detection & Compatibility Tests
# ==============================================================================

def test_version_detection_standard_semver():
    """Verify SemVer parsing from version string."""
    service = VersionDetectionService()
    config = VersionConfig(detection_command=["-version"], min_version="2.0.0", max_version="3.0.0")

    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout="Tool v2.16.0 (release)", stderr="")
        status, ver, raw = service.detect("/usr/bin/tool", config, use_cache=False)
        assert status == VersionStatus.COMPATIBLE
        assert ver == "2.16.0"
        assert "compatible" in raw.lower()


def test_version_detection_outdated():
    """Verify detection marks version below min_version as OUTDATED."""
    service = VersionDetectionService()
    config = VersionConfig(detection_command=["-v"], min_version="3.0.0")

    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout="MyTool 2.5.0\n", stderr="")
        status, ver, _ = service.detect("/usr/bin/tool", config, use_cache=False)
        assert status == VersionStatus.OUTDATED
        assert ver == "2.5.0"


def test_version_detection_nmap_svn_dev_suffix():
    """Verify extraction handles SVN, dev, and non-standard suffixes gracefully."""
    service = VersionDetectionService()
    config = VersionConfig(detection_command=["-V"], min_version="7.80")

    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout="Nmap version 7.94SVN ( https://nmap.org )\n", stderr="")
        status, ver, _ = service.detect("/usr/bin/nmap", config, use_cache=False)
        assert status == VersionStatus.COMPATIBLE
        assert ver == "7.94"


def test_version_detection_timeout_handling():
    """Verify timeout in version command returns FAILED."""
    service = VersionDetectionService()
    config = VersionConfig(detection_command=["--version"], timeout_seconds=0.1)

    with patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="tool --version", timeout=0.1)):
        status, ver, raw = service.detect("/usr/bin/tool", config, use_cache=False)
        assert status == VersionStatus.FAILED
        assert "timed out" in raw.lower()


def test_version_detection_cache():
    """Verify version caching avoids redundant subprocess execution."""
    service = VersionDetectionService()
    service.clear_cache()
    config = VersionConfig(detection_command=["--version"])

    with patch("subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout="v1.0.0\n", stderr="")
        s1, v1, _ = service.detect("/usr/bin/tool", config, use_cache=True)
        assert mock_run.call_count == 1

        s2, v2, _ = service.detect("/usr/bin/tool", config, use_cache=True)
        assert mock_run.call_count == 1  # From cache
        assert s1 == s2 and v1 == v2

        service.clear_cache()
        s3, v3, _ = service.detect("/usr/bin/tool", config, use_cache=True)
        assert mock_run.call_count == 2  # Re-executed after cache clear


# ==============================================================================
# 4. Tool Health Evaluation Tests
# ==============================================================================

def test_health_evaluation_healthy_tool():
    """Verify 8-point health check returns HEALTHY and READY for installed valid tool."""
    defn = tool_registry.get_tool_definition("subfinder")
    adapter = tool_registry.get_adapter("subfinder")

    with patch.object(ExecutableDiscoveryService, "discover", return_value=(InstallationStatus.INSTALLED, sys.executable, None)):
        with patch.object(VersionDetectionService, "detect", return_value=(VersionStatus.COMPATIBLE, "2.16.0", "v2.16.0")):
            report = ToolHealthManager.evaluate_tool_health(defn, adapter)
            assert report.overall_health == HealthStatus.HEALTHY
            assert report.execution_readiness == ExecutionReadinessStatus.READY
            assert len(report.checks) == 8
            assert all(c.passed for c in report.checks)


def test_health_evaluation_missing_tool():
    """Verify health check returns UNHEALTHY and BLOCKED for missing tool."""
    defn = tool_registry.get_tool_definition("nuclei")
    adapter = tool_registry.get_adapter("nuclei")

    with patch.object(ExecutableDiscoveryService, "discover", return_value=(InstallationStatus.MISSING, None, "Binary missing")):
        report = ToolHealthManager.evaluate_tool_health(defn, adapter)
        assert report.overall_health == HealthStatus.UNHEALTHY
        assert report.execution_readiness == ExecutionReadinessStatus.BLOCKED
        exec_check = next(c for c in report.checks if c.check_name == "executable_available")
        assert not exec_check.passed


def test_health_check_non_intrusive():
    """Verify health check executes zero network operations or target scans."""
    defn = tool_registry.get_tool_definition("nmap")
    adapter = tool_registry.get_adapter("nmap")

    with patch("socket.socket") as mock_socket:
        with patch("urllib.request.urlopen") as mock_urlopen:
            report = ToolHealthManager.evaluate_tool_health(defn, adapter)
            assert mock_socket.call_count == 0
            assert mock_urlopen.call_count == 0
            assert report.tool_id == "nmap"


# ==============================================================================
# 5. API Endpoint Tests
# ==============================================================================

def test_api_list_tools(auth_client):
    """Verify GET /api/v1/tools returns 23 tools with Stage 4 fields."""
    response = auth_client.get("/api/v1/tools")
    assert response.status_code == 200
    tools = response.json()
    assert len(tools) == 23

    first = tools[0]
    assert "id" in first
    assert "name" in first
    assert "category" in first
    assert "installed" in first
    assert "health_status" in first
    assert "execution_readiness" in first


def test_api_get_tool_health(auth_client):
    """Verify GET /api/v1/tools/{id}/health returns structured 8-point report."""
    response = auth_client.get("/api/v1/tools/nmap/health")
    assert response.status_code == 200
    data = response.json()
    assert data["tool_id"] == "nmap"
    assert "overall_health" in data
    assert "execution_readiness" in data
    assert len(data["checks"]) == 8


def test_api_post_tool_health_check(auth_client):
    """Verify POST /api/v1/tools/{id}/health/check triggers on-demand health check."""
    response = auth_client.post("/api/v1/tools/subfinder/health/check")
    assert response.status_code == 200
    data = response.json()
    assert data["tool_id"] == "subfinder"
    assert data["overall_health"] in ("healthy", "warning", "unhealthy")


def test_api_get_tool_parameter_summary(auth_client):
    """Verify GET /api/v1/tools/{id}/parameters/summary returns parameter metadata."""
    response = auth_client.get("/api/v1/tools/subfinder/parameters/summary")
    assert response.status_code == 200
    data = response.json()
    assert data["tool_id"] == "subfinder"
    assert "parameter_registry_id" in data
    assert data["parameter_registry_id"] == "subfinder_parameters"


def test_api_export_inventory(auth_client):
    """Verify GET /api/v1/tools/inventory/export returns complete inventory."""
    response = auth_client.get("/api/v1/tools/inventory/export")
    assert response.status_code == 200
    data = response.json()
    assert data["total_tools"] == 23
    tool_ids = {t["id"] for t in data["tools"]}
    assert "subfinder" in tool_ids


def test_api_tool_not_found(auth_client):
    """Verify 404 for nonexistent tool ID."""
    response = auth_client.get("/api/v1/tools/unknown_tool_xyz/health")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


# ==============================================================================
# 6. CLI Capability Subcommands Tests
# ==============================================================================

def test_cli_capability_list():
    """Verify 'reconx capability list' prints table of all tools."""
    result = runner.invoke(cli_app, ["capability", "list"])
    assert result.exit_code == 0
    assert "subfinder" in result.stdout.lower()
    assert "nmap" in result.stdout.lower()
    assert "katana" in result.stdout.lower()


def test_cli_capability_show():
    """Verify 'reconx capability show subfinder' prints details and health."""
    result = runner.invoke(cli_app, ["capability", "show", "subfinder"])
    assert result.exit_code == 0
    assert "subfinder" in result.stdout.lower()
    assert "health" in result.stdout.lower() or "readiness" in result.stdout.lower()


def test_cli_capability_show_unknown():
    """Verify 'reconx capability show invalid' returns nonzero or error message."""
    result = runner.invoke(cli_app, ["capability", "show", "invalid_tool_xyz"])
    assert "not found" in result.stdout.lower() or result.exit_code != 0


def test_cli_capability_health():
    """Verify 'reconx capability health' outputs health matrix for all tools."""
    result = runner.invoke(cli_app, ["capability", "health"])
    assert result.exit_code == 0
    assert "tool" in result.stdout.lower()
    assert "health" in result.stdout.lower()


def test_cli_capability_export():
    """Verify 'reconx capability export' outputs valid JSON inventory."""
    result = runner.invoke(cli_app, ["capability", "export"])
    assert result.exit_code == 0
    data = json.loads(result.stdout)
    assert data["total_tools"] == 23
    tool_ids = {t["id"] for t in data["tools"]}
    assert "subfinder" in tool_ids


def test_httpx_discovery_and_health_rejects_python_httpx(tmp_path):
    """Verify Python httpx CLI is rejected by discovery and ToolHealthManager while PD httpx passes."""
    py_dir = tmp_path / "py_bin"
    pd_dir = tmp_path / "pd_bin"
    py_dir.mkdir()
    pd_dir.mkdir()

    fake_py = py_dir / "httpx"
    fake_py.write_text("#!/bin/sh\necho 'Usage: httpx [OPTIONS] URL'\n")
    fake_py.chmod(0o755)

    fake_pd = pd_dir / "httpx"
    fake_pd.write_text("#!/bin/sh\necho '[INF] Current httpx version v1.6.10 (latest) projectdiscovery'\n")
    fake_pd.chmod(0o755)

    # Custom path pointing to Python httpx is rejected
    status, resolved, err = ExecutableDiscoveryService.discover("httpx", custom_path=str(fake_py))
    assert status == InstallationStatus.MISSING
    assert resolved is None
    assert "projectdiscovery" in (err or "").lower()

    # Search path scan skips Python httpx and locates ProjectDiscovery httpx later in list
    status2, resolved2, err2 = ExecutableDiscoveryService.discover(
        "httpx", search_paths=[str(py_dir), str(pd_dir)]
    )
    assert status2 == InstallationStatus.INSTALLED
    assert resolved2 == str(fake_pd.resolve())
    assert err2 is None

    # ToolHealthManager rejects Python httpx even when custom_path points directly to it
    defn = tool_registry.get_tool_definition("httpx")
    adapter = tool_registry.get_adapter("httpx")
    report = ToolHealthManager.evaluate_tool_health(defn, adapter, custom_path=str(fake_py))
    assert report.installation_status == InstallationStatus.MISSING
    assert report.resolved_path is None
    assert report.overall_health == HealthStatus.UNHEALTHY
    assert report.execution_readiness == ExecutionReadinessStatus.BLOCKED
    assert adapter.metadata.installed is False


def test_tool_catalog_parameter_count_parity_and_nuclei_policy(auth_client):
    """Verify ToolRegistry and UniversalParameterRegistry agree on total_parameters and Nuclei retirement."""
    from reconx.core.parameters.registry import parameter_registry

    tools = tool_registry.list_tools(include_previews=True)
    assert len(tools) == 23
    for entry in tools:
        schema = parameter_registry.get_schema(entry["id"])
        assert schema is not None
        assert entry["total_parameters"] == schema.total_parameters, (
            f"{entry['id']} catalog total_parameters={entry['total_parameters']} != schema={schema.total_parameters}"
        )

    nuclei = next(t for t in tools if t["id"] == "nuclei")
    assert nuclei["is_retired"] is True
    assert nuclei["integration_status"] == "retired"
    assert nuclei["policy_status"] == "retired"
    assert nuclei["total_parameters"] == 0

    api_tools = auth_client.get("/api/v1/tools").json()
    for api_entry in api_tools:
        schema = parameter_registry.get_schema(api_entry["id"])
        assert schema is not None
        assert api_entry["total_parameters"] == schema.total_parameters

    inv = tool_registry.export_inventory()
    assert inv["registered_adapters"] == 10
    assert inv["active_adapters"] == 9
    assert inv["retired_tools"] >= 5
