"""
Unit tests for ReconX Stage 23: Network Tool Configuration, Advanced Parameter Parity & Unified Network Workflow Controls.
Verifies tool inventory, parameter parity catalogue, boolean toggle audit, validator,
argument serializer, configuration profiles, workflow planner, CLI commands, and REST API.
"""

from __future__ import annotations

import json
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest
from typer.testing import CliRunner

from reconx.api.main import app
from reconx.cli.main import app as cli_app
from reconx.core.network_config.catalogue import (
    NetworkParameterCatalogue,
    network_parameter_catalogue,
)
from reconx.core.network_config.inventory import (
    NetworkToolInventory,
    network_tool_inventory,
)
from reconx.core.network_config.models import (
    BooleanToggleMode,
    ExecutionReadiness,
    NetworkConfigurationProfile,
    NetworkParameterDefinition,
    NetworkProfileDomain,
    NetworkToolCategory,
    ParameterExposureStatus,
    SecurityLevel,
)
from reconx.core.network_config.profiles import (
    NetworkProfileManager,
    network_profile_manager,
)
from reconx.core.network_config.serialization import (
    NetworkArgumentSerializer,
    network_argument_serializer,
)
from reconx.core.network_config.service import (
    NetworkConfigurationService,
    network_config_service,
)
from reconx.core.network_config.validator import (
    NetworkParameterValidator,
    network_parameter_validator,
)
from reconx.core.network_config.workflow import (
    NetworkWorkflowController,
    network_workflow_controller,
)

runner = CliRunner()
client = TestClient(app)


# ---------------------------------------------------------------------------
# Test Inventory & Tool Discovery
# ---------------------------------------------------------------------------


class TestNetworkToolInventory:
    """Verifies network tool inventory, readiness detection, and categories."""

    def test_inventory_contains_all_target_tools(self):
        inventory = network_tool_inventory.list_tools()
        tool_ids = {t.tool_id for t in inventory}
        expected = {
            "nmap",
            "naabu",
            "rustscan",
            "masscan",
            "native_socket",
            "native_service",
            "native_banner",
            "zgrab2",
            "openssl",
            "native_tls",
            "sslscan",
            "testssl",
            "tlsx",
            "dnsx",
            "httpx",
        }
        assert expected.issubset(tool_ids)
        assert len(inventory) >= 15

    def test_active_tools_detected_on_host(self):
        # Verify deterministic detection for both present and absent host binaries
        # without requiring optional external scanners (e.g. nmap) on a clean checkout.
        import shutil as _shutil

        openssl = network_tool_inventory.get_tool("openssl")
        assert openssl is not None
        if _shutil.which("openssl"):
            assert openssl.is_installed is True
            assert openssl.readiness == ExecutionReadiness.INSTALLED_ACTIVE
        else:
            assert openssl.is_installed is False

        native_socket = network_tool_inventory.get_tool("native_socket")
        assert native_socket is not None
        assert native_socket.is_installed is True
        assert native_socket.readiness == ExecutionReadiness.INSTALLED_ACTIVE

        with patch("shutil.which", side_effect=lambda b: "/usr/bin/nmap" if b == "nmap" else None):
            inv_fresh = NetworkToolInventory()
            nmap_mocked = inv_fresh.get_tool("nmap")
            assert nmap_mocked is not None
            assert nmap_mocked.is_installed is True
            assert nmap_mocked.readiness == ExecutionReadiness.INSTALLED_ACTIVE
            assert nmap_mocked.category == NetworkToolCategory.PORT_DISCOVERY

        with patch("shutil.which", return_value=None):
            inv_missing = NetworkToolInventory()
            nmap_absent = inv_missing.get_tool("nmap")
            assert nmap_absent is not None
            assert nmap_absent.is_installed is False

    def test_fallback_tools_have_readiness(self):
        naabu = network_tool_inventory.get_tool("naabu")
        assert naabu is not None
        assert naabu.readiness in (
            ExecutionReadiness.INSTALLED_ACTIVE,
            ExecutionReadiness.PREVIEW_FALLBACK,
            ExecutionReadiness.NOT_INSTALLED,
        )

    def test_filter_by_category(self):
        port_tools = network_tool_inventory.list_tools(category=NetworkToolCategory.PORT_DISCOVERY)
        ids = [t.tool_id for t in port_tools]
        assert "nmap" in ids
        assert "naabu" in ids

        tls_tools = network_tool_inventory.list_tools(category=NetworkToolCategory.TLS_INTELLIGENCE)
        ids_tls = [t.tool_id for t in tls_tools]
        assert "openssl" in ids_tls
        assert "native_tls" in ids_tls


# ---------------------------------------------------------------------------
# Test Parameter Catalogue & Boolean Audit
# ---------------------------------------------------------------------------


class TestNetworkParameterCatalogue:
    """Verifies parameter registry coverage and boolean toggle audit."""

    def test_catalogue_total_count(self):
        all_params = network_parameter_catalogue.list_all_parameters()
        assert len(all_params) == 145

    def test_nmap_parameters(self):
        nmap_params = network_parameter_catalogue.list_parameters_for_tool("nmap")
        assert len(nmap_params) == 36
        names = {p.argument for p in nmap_params}
        assert "-sV" in names
        assert "-sC" in names
        assert "--top-ports" in names
        assert "-p" in names
        assert "-Pn" in names

    def test_openssl_parameters(self):
        openssl_params = network_parameter_catalogue.list_parameters_for_tool("openssl")
        assert len(openssl_params) == 8
        names = {p.argument for p in openssl_params}
        assert "-showcerts" in names
        assert "-servername" in names
        assert "-alpn" in names

    def test_native_parameters(self):
        assert len(network_parameter_catalogue.list_parameters_for_tool("native_socket")) == 3
        assert len(network_parameter_catalogue.list_parameters_for_tool("native_service")) == 2
        assert len(network_parameter_catalogue.list_parameters_for_tool("native_banner")) == 2
        assert len(network_parameter_catalogue.list_parameters_for_tool("native_tls")) == 3

    def test_boolean_audit(self):
        audit = network_parameter_catalogue.audit_boolean_toggles()
        assert "nmap" in audit
        assert audit["nmap"]["total_booleans"] == 17
        assert audit["nmap"]["positive_flags"] >= 14
        assert audit["nmap"]["negative_flags"] >= 2

        # Validate negative flag example: no_ping in nmap
        nmap_params = audit["nmap"]["parameters"]
        no_ping = next((p for p in nmap_params if p["argument"] == "-Pn"), None)
        assert no_ping is not None
        assert no_ping["mode"] in ("NEGATIVE_FLAG", "negative_flag")


# ---------------------------------------------------------------------------
# Test Parameter Validator
# ---------------------------------------------------------------------------


class TestNetworkParameterValidator:
    """Verifies parameter validation, bounds, dependencies, conflicts, and scope."""

    def test_valid_options_nmap(self):
        res = network_parameter_validator.validate(
            "nmap",
            {"service_version": True, "top_ports": 100, "timing": "T3"},
            target="example.com",
        )
        assert res.is_valid is True
        assert len(res.errors) == 0

    def test_invalid_integer_bounds(self):
        res = network_parameter_validator.validate(
            "nmap",
            {"top_ports": 100000},  # Max allowed is 65535
            target="example.com",
        )
        assert res.is_valid is False
        assert any("top_ports" in e for e in res.errors)

    def test_invalid_timing_template(self):
        res = network_parameter_validator.validate(
            "nmap",
            {"timing": "T9"},  # Valid is T0..T5
            target="example.com",
        )
        assert res.is_valid is False
        assert any("timing" in e for e in res.errors)

    def test_valid_ports_format(self):
        res = network_parameter_validator.validate(
            "nmap",
            {"ports": "80,443,8000-8080"},
            target="example.com",
        )
        assert res.is_valid is True

    def test_invalid_ports_format(self):
        res = network_parameter_validator.validate(
            "nmap",
            {"ports": "80,abc,999999"},
            target="example.com",
        )
        assert res.is_valid is False
        assert any("ports" in e for e in res.errors)

    def test_conflict_detection(self):
        # syn_scan (-sS) and connect_scan (-sT) conflict in nmap
        res = network_parameter_validator.validate(
            "nmap",
            {"syn_scan": True, "connect_scan": True},
            target="example.com",
        )
        assert res.is_valid is False
        assert any("conflicts" in e for e in res.errors)

    def test_scope_safety_blocks_private_by_default(self):
        # 192.168.1.1 is private, without allow_private it should fail
        res = network_parameter_validator.validate(
            "nmap",
            {"service_version": True},
            target="192.168.1.1",
            allow_private=False,
        )
        assert res.is_valid is False
        assert any("private/loopback" in e.lower() or "allow-private" in e.lower() for e in res.errors)

    def test_scope_safety_allows_private_when_explicit(self):
        res = network_parameter_validator.validate(
            "nmap",
            {"service_version": True},
            target="192.168.1.1",
            allow_private=True,
        )
        assert res.is_valid is True

    def test_unknown_parameter_warning(self):
        res = network_parameter_validator.validate(
            "nmap",
            {"unrecognized_custom_flag": True},
            target="example.com",
        )
        assert any("unknown" in w.lower() or "uncatalogued" in w.lower() for w in res.warnings)


# ---------------------------------------------------------------------------
# Test Argument Serialization
# ---------------------------------------------------------------------------


class TestNetworkArgumentSerializer:
    """Verifies CLI argument serialization, flag behavior, and secret redaction."""

    def test_serialize_nmap_flags(self):
        tokens, preview = network_argument_serializer.serialize_command(
            "nmap",
            "/usr/bin/nmap",
            {
                "syn_scan": True,
                "service_version": True,
                "no_ping": True,
                "top_ports": 100,
                "os_detection": False,  # False should be omitted
            },
            target="scanme.nmap.org",
        )
        assert "-sS" in tokens
        assert "-sV" in tokens
        assert "-Pn" in tokens
        assert "--top-ports" in tokens
        assert "100" in tokens
        assert "-O" not in tokens
        assert "scanme.nmap.org" in tokens

    def test_serialize_openssl_args(self):
        tokens, preview = network_argument_serializer.serialize_command(
            "openssl",
            "/usr/bin/openssl",
            {
                "showcerts": True,
                "servername": "example.com",
                "connect": "example.com:443",
            },
        )
        assert "s_client" in tokens
        assert "-showcerts" in tokens
        assert "-servername" in tokens
        assert "example.com" in tokens
        assert "-connect" in tokens
        assert "example.com:443" in tokens

    def test_dry_run_preview(self):
        tokens, preview = network_argument_serializer.serialize_command(
            "nmap",
            "/usr/bin/nmap",
            {"service_version": True, "top_ports": 10},
            target="example.com",
        )
        assert "nmap" in preview
        assert "-sV" in preview
        assert "--top-ports 10" in preview
        assert "example.com" in preview


# ---------------------------------------------------------------------------
# Test Configuration Profiles
# ---------------------------------------------------------------------------


class TestNetworkProfileManager:
    """Verifies pre-loaded domain profiles, CRUD, and duplication."""

    def test_all_10_builtin_domains_covered(self):
        profiles = network_profile_manager.list_profiles()
        assert len(profiles) >= 10
        domains = {p.domain for p in profiles}
        for d in NetworkProfileDomain:
            assert d in domains

    def test_get_profile(self):
        p = network_profile_manager.get_profile("port_discovery_default")
        assert p is not None
        assert p.is_builtin is True
        assert len(p.workflow_steps) > 0
        assert p.workflow_steps[0].tool_id in ("nmap", "naabu", "native_socket")

    def test_profile_crud(self):
        custom = NetworkConfigurationProfile(
            profile_id="test_custom_profile",
            name="Test Custom Profile",
            domain=NetworkProfileDomain.TCP_DISCOVERY,
            description="Profile for unit tests",
            workflow_steps=[],
            is_builtin=False,
        )
        network_profile_manager.save_custom_profile(custom)
        retrieved = network_profile_manager.get_profile("test_custom_profile")
        assert retrieved is not None
        assert retrieved.name == "Test Custom Profile"

        # Duplicate
        dup = network_profile_manager.duplicate_profile("test_custom_profile", "test_custom_profile_dup", "Duplicate")
        assert dup is not None
        assert dup.profile_id == "test_custom_profile_dup"

        # Delete
        assert network_profile_manager.delete_custom_profile("test_custom_profile") is True
        assert network_profile_manager.delete_custom_profile("test_custom_profile_dup") is True
        assert network_profile_manager.get_profile("test_custom_profile") is None

    def test_cannot_delete_builtin_profile(self):
        assert network_profile_manager.delete_custom_profile("port_discovery_default") is False


# ---------------------------------------------------------------------------
# Test Workflow Planning & Execution Compilation
# ---------------------------------------------------------------------------


class TestNetworkWorkflowController:
    """Verifies dry-run multi-stage execution plan compilation and fallback."""

    def test_compile_plan_default(self):
        plan = network_workflow_controller.compile_workflow_plan(
            target="example.com",
            profile_id="port_discovery_default",
            allow_private=False,
        )
        assert plan.target == "example.com"
        assert len(plan.steps) > 0
        assert len(plan.dry_run_commands) > 0
        assert len(plan.safe_command_previews) > 0

    def test_compile_plan_with_fallbacks(self):
        # Combined pipeline tests all domains
        plan = network_workflow_controller.compile_workflow_plan(
            target="example.com",
            profile_id="combined_network_recon_pipeline",
            allow_private=False,
        )
        assert plan.profile_id == "combined_network_recon_pipeline"
        assert len(plan.steps) >= 4

    def test_scope_safety_rejection_in_plan(self):
        with pytest.raises(ValueError, match="private/loopback address"):
            network_workflow_controller.compile_workflow_plan(
                target="10.0.0.1",
                profile_id="port_discovery_default",
                allow_private=False,
            )


# ---------------------------------------------------------------------------
# Test CLI Commands
# ---------------------------------------------------------------------------


class TestNetworkConfigCLI:
    """Verifies Typer CLI commands for network configuration."""

    def test_cli_tools(self):
        result = runner.invoke(cli_app, ["network-config", "tools"])
        assert result.exit_code == 0
        assert "Tool Inventory" in result.output
        assert "nmap" in result.output

    def test_cli_parameters(self):
        result = runner.invoke(cli_app, ["netcfg", "parameters", "nmap"])
        assert result.exit_code == 0
        assert "Network Parameter Catalogue: nmap" in result.output
        assert "-sV" in result.output

    def test_cli_audit(self):
        result = runner.invoke(cli_app, ["netcfg", "audit"])
        assert result.exit_code == 0
        assert "Audit" in result.output or "Booleans" in result.output or "nmap" in result.output

    def test_cli_validate_valid(self):
        result = runner.invoke(cli_app, ["netcfg", "validate", "nmap", "-o", "service_version=true,top_ports=100"])
        assert result.exit_code == 0
        assert "Validation Succeeded" in result.output

    def test_cli_validate_invalid(self):
        result = runner.invoke(cli_app, ["netcfg", "validate", "nmap", "-o", "top_ports=999999"])
        assert result.exit_code == 1
        assert "Validation Failed" in result.output

    def test_cli_build(self):
        result = runner.invoke(cli_app, ["netcfg", "build", "nmap", "scanme.nmap.org", "-o", "service_version=true"])
        assert result.exit_code == 0
        assert "Built Command for nmap" in result.output
        assert "-sV" in result.output

    def test_cli_profiles(self):
        result = runner.invoke(cli_app, ["netcfg", "profiles", "--json"])
        assert result.exit_code == 0
        assert "port_discovery_default" in result.output

    def test_cli_profile_show(self):
        result = runner.invoke(cli_app, ["netcfg", "profile-show", "port_discovery_default"])
        assert result.exit_code == 0
        assert "port_discovery_default" in result.output

    def test_cli_plan(self):
        result = runner.invoke(cli_app, ["netcfg", "plan", "example.com", "--profile", "port_discovery_default"])
        assert result.exit_code == 0
        assert "example.com" in result.output


# ---------------------------------------------------------------------------
# Test REST API Endpoints
# ---------------------------------------------------------------------------


class TestNetworkConfigAPI:
    """Verifies FastAPI network configuration endpoints."""

    def test_api_get_tools(self):
        resp = client.get("/api/v1/network-config/tools")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 15
        assert any(t["tool_id"] == "nmap" for t in data)

    def test_api_get_parameters(self):
        resp = client.get("/api/v1/network-config/parameters/nmap")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 36

    def test_api_get_audit(self):
        resp = client.get("/api/v1/network-config/audit")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_catalogued_parameters" in data
        assert data["total_catalogued_parameters"] == 145

    def test_api_validate(self):
        resp = client.post(
            "/api/v1/network-config/validate",
            json={
                "tool_id": "nmap",
                "options": {"service_version": True, "top_ports": 50},
                "target": "example.com",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["is_valid"] is True

    def test_api_serialize(self):
        resp = client.post(
            "/api/v1/network-config/serialize",
            json={
                "tool_id": "nmap",
                "options": {"service_version": True, "top_ports": 100},
                "target": "scanme.nmap.org",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["tool_id"] == "nmap"
        assert "-sV" in data["tokens"]
        assert "scanme.nmap.org" in data["tokens"]

    def test_api_profiles_list_and_get(self):
        resp = client.get("/api/v1/network-config/profiles")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 10

        resp_get = client.get("/api/v1/network-config/profiles/port_discovery_default")
        assert resp_get.status_code == 200
        p = resp_get.json()
        assert p["profile_id"] == "port_discovery_default"

    def test_api_plan(self):
        resp = client.post(
            "/api/v1/network-config/plan",
            json={
                "target": "example.com",
                "profile_id": "port_discovery_default",
                "allow_private": False,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["target"] == "example.com"
        assert len(data["steps"]) > 0
