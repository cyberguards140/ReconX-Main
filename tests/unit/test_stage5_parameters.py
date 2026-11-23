"""Comprehensive unit and integration test suite for Stage 5: Universal Tool Parameter Registry.

Verifies:
1. Complete parameter catalogues across all 23 tools (schemas, groups, counts, booleans).
2. Parameter validation engine (type checking, ranges, enums, regex, dependencies, conflicts).
3. Universal argument builder (safe token arrays, target positioning, secret masking).
4. Configuration persistence and legacy option migration.
5. REST API parameter endpoints (/api/v1/parameters/*).
6. CLI parameter subcommands (reconx parameter list, show, validate, build, coverage).
7. Dashboard V2 parameter parity and layout invariance.
"""

from pathlib import Path
import pytest
from typer.testing import CliRunner
from fastapi.testclient import TestClient

from reconx.api.main import app as fastapi_app
from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.database.models import User
from reconx.core.parameters.definitions import (
    ParameterType,
    ParameterControl,
    ParameterSerialization,
    ParameterGroup,
    ParameterDefinition,
    ToolParameterSchema,
)
from reconx.core.parameters.registry import UniversalParameterRegistry, parameter_registry
from reconx.core.parameters.validator import ParameterValidator
from reconx.core.parameters.builder import UniversalArgumentBuilder
from reconx.core.parameters.persistence import ConfigurationPersistenceManager
from reconx.cli.main import app as cli_app


# ==============================================================================
# 1. CATALOGUE & SCHEMA VERIFICATION
# ==============================================================================

def test_registry_tool_count_and_enumeration():
    """Verify registry has registered all 23 ReconX platform tools."""
    schemas = parameter_registry.list_schemas()
    assert len(schemas) == 23

    expected_tools = {
        "subfinder", "dnsx", "httpx", "nmap", "gobuster", "katana", "ffuf", "gau",
        "nuclei", "nikto", "searchsploit", "vulners", "wpscan",
        "amass", "assetfinder", "findomain", "chaos", "masscan", "naabu",
        "theharvester", "shodan", "sslscan", "waybackurls"
    }
    assert set(schemas.keys()) == expected_tools


def test_core_tools_exact_parameter_and_boolean_counts():
    """Verify parameter and boolean counts for all core executable tools."""
    expected_counts = {
        "subfinder": (30, 13),
        "dnsx": (40, 27),
        "httpx": (41, 26),
        "nmap": (36, 21),
        "gobuster": (27, 11),
        "katana": (36, 21),
        "ffuf": (26, 7),
        "gau": (16, 4),
    }
    for tool_id, (expected_total, expected_bools) in expected_counts.items():
        schema = parameter_registry.get_schema(tool_id)
        assert schema is not None, f"Schema for {tool_id} must exist"
        assert schema.total_parameters == expected_total, (
            f"{tool_id} expected {expected_total} total params, got {schema.total_parameters}"
        )
        assert schema.boolean_count == expected_bools, (
            f"{tool_id} expected {expected_bools} booleans, got {schema.boolean_count}"
        )


def test_retired_tools_zero_active_parameters():
    """Verify retired vulnerability/exploit tools have 0 active parameters and are flagged."""
    retired_tools = ["nuclei", "nikto", "searchsploit", "vulners", "wpscan"]
    for tool_id in retired_tools:
        schema = parameter_registry.get_schema(tool_id)
        assert schema is not None, f"Schema for retired tool {tool_id} must exist"
        assert schema.total_parameters == 0
        assert schema.boolean_count == 0
        assert schema.is_retired is True


def test_coverage_audit_metrics():
    """Verify global coverage audit across all tools."""
    audit = parameter_registry.get_coverage_audit()
    assert audit["total_registered_tools"] == 23
    assert audit["total_catalogued_parameters"] == 272
    assert audit["total_boolean_switches"] == 144
    assert audit["total_supported_parameters"] == 263
    assert audit["total_unsupported_parameters"] == 14
    assert audit["overall_supported_percentage"] > 95.0


# ==============================================================================
# 2. VALIDATION ENGINE & CONFLICT RESOLUTION
# ==============================================================================

def test_validator_type_checking():
    """Verify validation engine validates parameter types accurately."""
    validator = ParameterValidator()
    nmap_schema = parameter_registry.get_schema("nmap")

    # Valid options
    valid, sanitized, errors = validator.validate(
        nmap_schema,
        {"ports": "80,443", "timing": "-T4", "version_detection": True}
    )
    assert valid is True
    assert errors == []
    assert sanitized["ports"] == "80,443"
    assert sanitized["timing"] == "-T4"
    assert sanitized["version_detection"] is True

    # Invalid enum value
    valid, _, errors = validator.validate(
        nmap_schema,
        {"timing": "INVALID_TIMING"}
    )
    assert valid is False
    assert any("Allowed values" in err or "allowed choices" in err for err in errors)

    # Invalid integer range for gobuster threads
    gobuster_schema = parameter_registry.get_schema("gobuster")
    valid, _, errors = validator.validate(
        gobuster_schema,
        {"threads": 99999}
    )
    assert valid is False
    assert any("exceeds maximum" in err for err in errors)


def test_validator_mutual_exclusions_and_overrides():
    """Verify mutual exclusions prune conflicting defaults and report explicit conflicts."""
    validator = ParameterValidator()
    nmap_schema = parameter_registry.get_schema("nmap")

    # Explicit ports should override default top_ports without conflict error
    valid, sanitized, errors = validator.validate(
        nmap_schema,
        {"ports": "1-1024"}
    )
    assert valid is True
    assert errors == []
    assert sanitized["ports"] == "1-1024"
    assert "top_ports" not in sanitized

    # Two explicitly conflicting options passed by user should fail
    valid, _, errors = validator.validate(
        nmap_schema,
        {"ports": "80,443", "top_ports": 100}
    )
    assert valid is False
    assert any("conflicts with" in err for err in errors)


def test_validator_dependencies_enforcement():
    """Verify dependent parameters require parent activation."""
    validator = ParameterValidator()
    nmap_schema = parameter_registry.get_schema("nmap")

    # When version_detection is False, version_intensity should not be allowed
    valid, sanitized, errors = validator.validate(
        nmap_schema,
        {"version_detection": False}
    )
    assert valid is True

    # Explicitly requesting version_intensity without version_detection triggers dependency error
    valid, _, errors = validator.validate(
        nmap_schema,
        {"version_detection": False, "version_intensity": 7}
    )
    assert valid is False
    assert any("requires" in err for err in errors)


# ==============================================================================
# 3. UNIVERSAL ARGUMENT BUILDER
# ==============================================================================

def test_argument_builder_nmap():
    """Verify argument construction for Nmap."""
    builder = UniversalArgumentBuilder()
    nmap_schema = parameter_registry.get_schema("nmap")

    cmd = builder.build(
        nmap_schema,
        "scanme.nmap.org",
        {
            "scan_type": "-sS",
            "timing": "-T4",
            "ports": "22,80,443",
            "version_detection": True,
            "os_detection": True,
            "script_scan": True,
        }
    )
    assert cmd[0] == "nmap"
    assert "-sS" in cmd
    assert "-T4" in cmd
    assert "-p" in cmd
    assert "22,80,443" in cmd
    assert "-sV" in cmd
    assert "-O" in cmd
    assert "-sC" in cmd
    assert cmd[-1] == "scanme.nmap.org"


def test_argument_builder_subfinder():
    """Verify argument construction for Subfinder."""
    builder = UniversalArgumentBuilder()
    subfinder_schema = parameter_registry.get_schema("subfinder")

    cmd = builder.build(
        subfinder_schema,
        "example.com",
        {"all": True, "silent": True, "active": True, "threads": 25}
    )
    assert cmd[0] == "subfinder"
    assert "-d" in cmd
    assert "example.com" in cmd
    assert "-all" in cmd
    assert "-silent" in cmd
    assert "-t" in cmd
    assert "25" in cmd


def test_argument_builder_gobuster_positional_subcommand():
    """Verify Gobuster includes positional 'dir' subcommand correctly."""
    builder = UniversalArgumentBuilder()
    gobuster_schema = parameter_registry.get_schema("gobuster")

    cmd = builder.build(
        gobuster_schema,
        "https://example.com",
        {"wordlist": "/usr/share/wordlists/dir.txt", "threads": 30, "expanded": True}
    )
    assert cmd[0] == "gobuster"
    assert "dir" in cmd
    assert "-u" in cmd or "--url" in cmd
    assert "https://example.com" in cmd
    assert "-w" in cmd or "--wordlist" in cmd
    assert "/usr/share/wordlists/dir.txt" in cmd
    assert "-t" in cmd or "--threads" in cmd
    assert "30" in cmd
    assert "-e" in cmd or "--expanded" in cmd


def test_argument_builder_secret_masking():
    """Verify secrets are redacted in log-safe masked command."""
    builder = UniversalArgumentBuilder()
    schema = ToolParameterSchema(
        tool_id="mock_api_tool",
        tool_name="Mock API Tool",
        parameters={
            "api_key": ParameterDefinition(
                parameter_id="api_key",
                tool_id="mock_api_tool",
                name="API Key",
                description="Secret token",
                long_flag="--api-key",
                param_type=ParameterType.SECRET,
                control=ParameterControl.MASKED_INPUT,
                is_secret=True,
            )
        }
    )
    options = {"api_key": "super_secret_token_12345"}
    raw_cmd = builder.build(schema, "example.com", options, mask_secrets=False)
    assert "super_secret_token_12345" in raw_cmd

    masked_cmd = builder.build(schema, "example.com", options, mask_secrets=True)
    assert "super_secret_token_12345" not in masked_cmd
    assert "***REDACTED***" in masked_cmd


# ==============================================================================
# 4. CONFIGURATION PERSISTENCE & MIGRATION
# ==============================================================================

def test_persistence_manager_save_load_reset(tmp_path):
    """Verify configuration saving, retrieval, reset, and migration."""
    mgr = ConfigurationPersistenceManager(base_dir=tmp_path)

    # Save custom config
    cfg = {"timing": "-T5", "ports": "80,443,8080"}
    mgr.save_config("nmap", cfg, preset_name="fast_scan")

    # Load custom config
    loaded = mgr.load_config("nmap", preset_name="fast_scan")
    assert loaded["timing"] == "-T5"
    assert loaded["ports"] == "80,443,8080"

    # Reset
    assert mgr.reset_config("nmap", preset_name="fast_scan") is True
    assert mgr.load_config("nmap", preset_name="fast_scan") == {}


def test_legacy_option_migration():
    """Verify legacy dashboard keys map to canonical parameter IDs."""
    mgr = ConfigurationPersistenceManager()
    legacy_nmap = {
        "scanType": "-sS",
        "ports": "1-100",
        "timing": "T4",
        "sV": True,
        "os": True,
        "sC": True,
    }
    migrated = mgr.migrate_legacy_options("nmap", legacy_nmap)
    assert migrated["scan_type"] == "-sS"
    assert migrated["ports"] == "1-100"
    assert migrated["timing"] == "T4"
    assert migrated["version_detection"] is True
    assert migrated["os_detection"] is True
    assert migrated["script_scan"] is True


# ==============================================================================
# 5. REST API PARAMETER ROUTES
# ==============================================================================

def test_api_parameter_endpoints():
    """Verify REST API routes for parameter queries, validation, and building."""
    mock_user = User(id="user_admin", username="admin", email="admin@test.local", role="admin")
    fastapi_app.dependency_overrides[get_current_user] = lambda: mock_user
    fastapi_app.dependency_overrides[require_operator] = lambda: mock_user

    client = TestClient(fastapi_app)
    try:
        # 1. Get tool schema
        res = client.get("/api/v1/parameters/nmap")
        assert res.status_code == 200
        data = res.json()
        assert data["tool_id"] == "nmap"
        assert data["total_parameters"] == 36
        assert data["boolean_count"] == 21
        assert len(data["parameters"]) == 36

        # 2. Get summary
        res = client.get("/api/v1/parameters/summary")
        assert res.status_code == 200
        summaries = res.json()
        assert len(summaries) == 23

        # 3. Validate options
        val_payload = {
            "tool_id": "nmap",
            "options": {"ports": "80,443", "timing": "-T4"}
        }
        res = client.post("/api/v1/parameters/validate", json=val_payload)
        assert res.status_code == 200
        val_data = res.json()
        assert val_data["valid"] is True
        assert val_data["sanitized_options"]["ports"] == "80,443"

        # 4. Build arguments
        build_payload = {
            "tool_id": "nmap",
            "target": "scanme.nmap.org",
            "options": {"timing": "-T4", "version_detection": True}
        }
        res = client.post("/api/v1/parameters/build", json=build_payload)
        assert res.status_code == 200
        b_data = res.json()
        assert b_data["command_args"][0] == "nmap"
        assert "-sV" in b_data["command_args"]
        assert "scanme.nmap.org" in b_data["command_args"]

        # 5. Coverage audit
        res = client.get("/api/v1/parameters/audit/coverage")
        assert res.status_code == 200
        cov_data = res.json()
        assert cov_data["total_registered_tools"] == 23
        assert cov_data["total_catalogued_parameters"] == 272
    finally:
        fastapi_app.dependency_overrides.pop(get_current_user, None)
        fastapi_app.dependency_overrides.pop(require_operator, None)


# ==============================================================================
# 6. CLI PARAMETER SUBCOMMANDS
# ==============================================================================

def test_cli_parameter_list_command():
    """Verify 'reconx parameter list <tool_id>' CLI subcommand."""
    runner = CliRunner()
    result = runner.invoke(cli_app, ["parameter", "list", "nmap"])
    assert result.exit_code == 0
    assert "Parameter Registry: Nmap" in result.stdout
    assert "version_detection" in result.stdout
    assert "scan_type" in result.stdout


def test_cli_parameter_show_command():
    """Verify 'reconx parameter show <tool_id> <param_id>' CLI subcommand."""
    runner = CliRunner()
    result = runner.invoke(cli_app, ["parameter", "show", "subfinder", "silent"])
    assert result.exit_code == 0
    assert "Parameter: subfinder.silent" in result.stdout
    assert "Data Type:" in result.stdout
    assert "boolean" in result.stdout.lower()


def test_cli_parameter_validate_command():
    """Verify 'reconx parameter validate' CLI subcommand."""
    runner = CliRunner()
    result = runner.invoke(
        cli_app,
        ["parameter", "validate", "nmap", "--options", '{"timing": "-T4", "ports": "80,443"}']
    )
    assert result.exit_code == 0
    assert "Validation Passed" in result.stdout


def test_cli_parameter_build_command():
    """Verify 'reconx parameter build' CLI subcommand."""
    runner = CliRunner()
    result = runner.invoke(
        cli_app,
        ["parameter", "build", "subfinder", "example.com", "--options", '{"silent": true}']
    )
    assert result.exit_code == 0
    assert "Built Command for subfinder" in result.stdout
    assert "subfinder" in result.stdout
    assert "example.com" in result.stdout


def test_cli_parameter_coverage_command():
    """Verify 'reconx parameter coverage' CLI subcommand."""
    runner = CliRunner()
    result = runner.invoke(cli_app, ["parameter", "coverage"])
    assert result.exit_code == 0
    assert "ReconX Universal Parameter Coverage Audit" in result.stdout
    assert "total" in result.stdout.lower()
    assert "272" in result.stdout


# ==============================================================================
# 7. DASHBOARD V2 PARAMETER PARITY & INVARIANCE
# ==============================================================================

def test_dashboard_v2_parameter_matrix_and_dom_invariance():
    """Verify Dashboard V2 contains parameter matrix, drawers, and preserves layout."""
    dashboard_path = Path(__file__).resolve().parent.parent.parent / "src" / "reconx" / "dashboard" / "reconx-dashboard-v2.html"
    assert dashboard_path.exists(), "reconx-dashboard-v2.html must exist"
    content = dashboard_path.read_text(encoding="utf-8")

    # 1. Authoritative Parameter Catalog
    assert "const TOOL_PARAMETER_CATALOG =" in content
    assert "renderToolDrawer" in content
    assert "toggleToolParam" in content
    assert "setToolParam" in content
    assert "resetToolParams" in content

    # 2. Drawer and container preservation
    assert "id=\"categoryToolsContainer\"" in content
    assert "expand-${toolId}" in content or "expand-${tool.id}" in content
    assert "tool-expanded" in content

    # 3. Preserved 7 TopNav Category Tabs
    category_keys = ['recon', 'subdomain', 'fuzzing', 'exposure', 'web', 'cloud']
    for ckey in category_keys:
        assert f"switchTab(this,'{ckey}')" in content, f"Category tab switchTab(this,'{ckey}') must exist"

    # 4. Preserved 10 Right Cockpit Tabs
    right_tabs = [
        'tab-terminal', 'tab-subdomains', 'tab-fuzzing', 'tab-findings',
        'tab-graph', 'tab-tech', 'tab-email', 'tab-timeline',
        'tab-report', 'tab-history'
    ]
    for rtab in right_tabs:
        assert f"id=\"{rtab}\"" in content, f"Right cockpit tab {rtab} must exist"

    # 5. Core execution wiring
    assert "EXECUTABLE_TOOLS" in content
    assert "executeWorkflow" in content
    assert "fetch(`/api/v1/tools/${t.id}/run`" in content or "fetch(`/api/v1/tools/" in content
