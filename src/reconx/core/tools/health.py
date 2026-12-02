"""
Comprehensive health management and diagnostic checks for ReconX tools.
"""

import os
import sys
from datetime import datetime, timezone
from typing import Any

from reconx.core.tools.definitions import (
    ExecutionReadinessStatus,
    HealthCheckResult,
    HealthStatus,
    InstallationStatus,
    ToolDefinition,
    ToolHealthReport,
    VersionStatus,
)
from reconx.core.tools.discovery import ExecutableDiscoveryService, is_projectdiscovery_httpx
from reconx.core.tools.versioning import VersionDetectionService


class ToolHealthManager:
    """Evaluates multi-dimensional health, version compatibility, and execution readiness."""

    @classmethod
    def evaluate_tool_health(
        cls,
        definition: ToolDefinition,
        adapter_instance: Any | None = None,
        custom_path: str | None = None,
    ) -> ToolHealthReport:
        """Run all 8 non-intrusive health checks for a tool.

        Guarantees ZERO network calls or target probes during execution.
        """
        checks: list[HealthCheckResult] = []

        # 1. Executable Available Check
        inst_status, path, disc_err = ExecutableDiscoveryService.discover(
            binary_name=definition.executable.name,
            custom_path=custom_path or definition.executable.custom_path,
            search_paths=definition.executable.search_paths,
        )
        if inst_status == InstallationStatus.INSTALLED and path and definition.id == "httpx":
            if not is_projectdiscovery_httpx(path):
                inst_status = InstallationStatus.MISSING
                disc_err = (
                    f"Binary at '{path}' is not ProjectDiscovery httpx "
                    "(Python httpx CLI collision rejected)"
                )
                path = None

        checks.append(
            HealthCheckResult(
                check_name="executable_available",
                passed=(inst_status == InstallationStatus.INSTALLED),
                status="pass" if inst_status == InstallationStatus.INSTALLED else "fail",
                message=f"Executable located at '{path}'" if path else (disc_err or "Binary not found"),
            )
        )

        # 2. Executable Permission Check
        has_perm = False
        if path and os.path.exists(path):
            has_perm = os.access(path, os.X_OK)

        checks.append(
            HealthCheckResult(
                check_name="executable_permission",
                passed=has_perm,
                status="pass" if has_perm else "fail",
                message="Executable permission verified (X_OK)" if has_perm else f"Cannot execute binary '{path}'",
            )
        )

        # 3. Version Detectable Check
        ver_status = VersionStatus.MISSING
        ver_str = None
        ver_details = "Binary not installed"
        if has_perm and path:
            ver_status, ver_str, ver_details = VersionDetectionService.detect(
                path, definition.version_config
            )

        ver_detectable = ver_status not in (VersionStatus.MISSING, VersionStatus.FAILED)
        checks.append(
            HealthCheckResult(
                check_name="version_detectable",
                passed=ver_detectable,
                status="pass" if ver_detectable else ("warn" if path else "fail"),
                message=f"Detected version: {ver_str}" if ver_str else f"Detection output: {ver_details}",
            )
        )

        # 4. Version Compatible Check
        ver_compatible = ver_status in (VersionStatus.COMPATIBLE, VersionStatus.COMPATIBLE_WITH_WARNING)
        checks.append(
            HealthCheckResult(
                check_name="version_compatible",
                passed=ver_compatible,
                status="pass" if ver_compatible else ("warn" if ver_status == VersionStatus.UNKNOWN else "fail"),
                message=ver_details,
            )
        )

        # 5. Configuration Valid Check
        config_ok = True
        config_msg = "Configuration and environment valid"
        if definition.id == "gobuster":
            # Verify wordlists
            from reconx.core.tools.wordlist_manager import wordlist_manager
            _, meta = wordlist_manager.resolve_wordlist()
            if not meta.is_valid:
                config_ok = False
                config_msg = "No valid standard wordlist found for directory discovery"
        checks.append(
            HealthCheckResult(
                check_name="configuration_valid",
                passed=config_ok,
                status="pass" if config_ok else "warn",
                message=config_msg,
            )
        )

        # 6. Adapter Registered Check
        adapter_ok = adapter_instance is not None
        checks.append(
            HealthCheckResult(
                check_name="adapter_registered",
                passed=adapter_ok,
                status="pass" if adapter_ok else "warn",
                message=f"Level 5 adapter '{definition.adapter_class}' loaded" if adapter_ok else "Level 1 preview (adapter not yet loaded)",
            )
        )

        # 7. Parameter Metadata Valid Check
        param_ref_ok = bool(definition.parameter_ref.registry_id)
        checks.append(
            HealthCheckResult(
                check_name="parameter_metadata_valid",
                passed=param_ref_ok,
                status="pass" if param_ref_ok else "warn",
                message=f"Parameter registry ID '{definition.parameter_ref.registry_id}' registered with {definition.parameter_ref.total_parameters} parameters" if param_ref_ok else "Parameter metadata reference missing",
            )
        )

        # 8. Platform Supported Check
        current_platform = "linux" if sys.platform.startswith("linux") else ("darwin" if sys.platform == "darwin" else "windows")
        platform_ok = current_platform in definition.supported_platforms
        checks.append(
            HealthCheckResult(
                check_name="platform_supported",
                passed=platform_ok,
                status="pass" if platform_ok else "fail",
                message=f"Host platform '{current_platform}' is officially supported",
            )
        )

        # Determine Overall Health Status
        failures = [c for c in checks if c.status == "fail"]
        warnings = [c for c in checks if c.status == "warn"]

        if not path:
            overall_health = HealthStatus.UNHEALTHY
            readiness = ExecutionReadinessStatus.BLOCKED
        elif failures:
            overall_health = HealthStatus.UNHEALTHY
            readiness = ExecutionReadinessStatus.BLOCKED
        elif warnings:
            overall_health = HealthStatus.WARNING
            readiness = ExecutionReadinessStatus.READY if adapter_ok else ExecutionReadinessStatus.REQUIRES_CONFIGURATION
        else:
            overall_health = HealthStatus.HEALTHY
            readiness = ExecutionReadinessStatus.READY if adapter_ok else ExecutionReadinessStatus.REQUIRES_CONFIGURATION

        if adapter_instance and hasattr(adapter_instance, "metadata"):
            adapter_instance.metadata.installed = (inst_status == InstallationStatus.INSTALLED)
            adapter_instance.metadata.executable_path = path
            if ver_str:
                adapter_instance.metadata.version = ver_str

        return ToolHealthReport(
            tool_id=definition.id,
            overall_health=overall_health,
            execution_readiness=readiness,
            installation_status=inst_status,
            version_status=ver_status,
            resolved_path=path,
            detected_version=ver_str,
            last_checked=datetime.now(timezone.utc).isoformat(),
            checks=checks,
        )
