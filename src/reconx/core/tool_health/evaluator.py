"""
ReconX Stage 42 — 12-Dimension / 22-State Transparent Tool Health Evaluation Engine.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from reconx.core.tool_health.models import (
    AdapterCompatibilityReport,
    CandidateExecutableRecord,
    CompatibilityState,
    DependencyHealthRecord,
    FunctionalHealthCheckRecord,
    HealthDimensionName,
    HealthDimensionRecord,
    ProviderHealthRecord,
    ToolCatalogEntry,
    ToolHealthConfig,
    ToolHealthState,
    ToolHealthSummaryRecord,
    ToolType,
    ToolVersionObservation,
    UpdateAdvisoryRecord,
    UpdateAvailabilityState,
)


class ToolHealthStatusEngine:
    """Computes 12 independent health dimensions and derives transparent overall state."""

    @classmethod
    def evaluate_tool(
        cls,
        *,
        session_id: str,
        entry: ToolCatalogEntry,
        config: ToolHealthConfig,
        user_enabled: bool = True,
        candidates: List[CandidateExecutableRecord],
        selected_candidate: Optional[CandidateExecutableRecord],
        ver_obs: Optional[ToolVersionObservation],
        checks: List[FunctionalHealthCheckRecord],
        compat: AdapterCompatibilityReport,
        deps: List[DependencyHealthRecord],
        upd: UpdateAdvisoryRecord,
        provider_rec: Optional[ProviderHealthRecord] = None,
    ) -> Tuple[ToolHealthSummaryRecord, List[HealthDimensionRecord]]:
        dims: List[HealthDimensionRecord] = []

        def _add(
            name: HealthDimensionName,
            status: str,
            passed: bool,
            sev: str,
            summary: str,
            details: Optional[Dict] = None,
        ) -> None:
            dims.append(
                HealthDimensionRecord(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    dimension_name=name,
                    status=status,
                    passed=passed,
                    severity=sev,
                    summary=summary,
                    details=details or {},
                )
            )

        is_binary = entry.tool_type in (ToolType.EXTERNAL_BINARY, ToolType.PYTHON_CLI, ToolType.SUPPORTING_UTILITY, ToolType.RETIRED_TOOL)
        is_provider = entry.tool_type == ToolType.EXTERNAL_PROVIDER

        # 1. Installation Dimension
        inst_found = (not is_binary) or any(c.exists_flag for c in candidates)
        _add(
            HealthDimensionName.INSTALLATION,
            "installed" if inst_found else "missing",
            inst_found,
            "info" if inst_found else "warn",
            f"Found {len(candidates)} candidate(s)" if inst_found else "No binary discovered on system paths",
            {"candidate_count": len(candidates)},
        )

        # 2. Executable Dimension
        if not is_binary:
            exec_ok = True
            exec_state = "not_applicable"
            _add(HealthDimensionName.EXECUTABLE, exec_state, True, "info", "Built-in/API integration does not require local binary")
        elif not selected_candidate or not selected_candidate.exists_flag:
            exec_ok = False
            exec_state = "missing"
            _add(HealthDimensionName.EXECUTABLE, exec_state, False, "error", "Binary missing from search paths")
        elif not selected_candidate.executable_flag:
            exec_ok = False
            exec_state = "permission_denied" if "permission" in (selected_candidate.rejection_reason or "").lower() else "not_executable"
            _add(HealthDimensionName.EXECUTABLE, exec_state, False, "error", selected_candidate.rejection_reason or "File lacks execute permissions")
        else:
            exec_ok = True
            exec_state = "executable"
            _add(HealthDimensionName.EXECUTABLE, exec_state, True, "info", f"Executable ready at {selected_candidate.resolved_path}")

        # 3. Version Detection Dimension
        if ver_obs and ver_obs.normalized_version and ver_obs.identity_verified:
            ver_ok = True
            _add(HealthDimensionName.VERSION_DETECTION, "detected", True, "info", f"Version {ver_obs.normalized_version} via {ver_obs.detection_method}")
        elif ver_obs and ver_obs.version_scheme == "identity_mismatch" and is_binary and inst_found:
            ver_ok = False
            _add(HealthDimensionName.VERSION_DETECTION, "identity_mismatch", False, "error", ver_obs.error_output or "Binary identity verification failed")
        elif not inst_found:
            ver_ok = False
            _add(HealthDimensionName.VERSION_DETECTION, "skipped_missing", False, "info", "Skipped: binary missing")
        else:
            ver_ok = False
            _add(HealthDimensionName.VERSION_DETECTION, "failed", False, "warn", (ver_obs.error_output if ver_obs else "Version detection not performed"))

        # 4. Version Compatibility Dimension
        compat_ok = compat.compatibility_state in (
            CompatibilityState.FULLY_COMPATIBLE_TESTED,
            CompatibilityState.COMPATIBLE_UNTESTED_RECENT,
        )
        _add(HealthDimensionName.VERSION_COMPATIBILITY, compat.compatibility_state.value, compat_ok, "info" if compat_ok else "warn", compat.explanation)

        # 5. Dependency Dimension
        rel_deps = [d for d in deps if entry.tool_id in d.related_tools or (entry.tool_id in ("reconx", "python3") and d.required_flag)]
        req_missing = [d for d in rel_deps if d.required_flag and d.compatibility_state in ("missing", "incompatible")]
        opt_missing = [d for d in rel_deps if not d.required_flag and d.compatibility_state in ("missing", "incompatible")]
        deps_ok = len(req_missing) == 0 and not (config.dependency_policy == "strict_block_any" and len(opt_missing) > 0)
        _add(
            HealthDimensionName.DEPENDENCY,
            "satisfied" if deps_ok else ("dependency_missing" if req_missing else "optional_missing"),
            deps_ok,
            "info" if deps_ok else ("error" if req_missing else "warn"),
            "All required dependencies satisfied" if deps_ok else f"Missing/incompatible: {', '.join(d.name for d in (req_missing or opt_missing))}",
        )

        # 6. Configuration Dimension
        param_chk = next((c for c in checks if c.check_category == "parameter_registry"), None)
        cfg_ok = param_chk.passed if param_chk else True
        _add(HealthDimensionName.CONFIGURATION, "valid" if cfg_ok else "invalid", cfg_ok, "info" if cfg_ok else "warn", param_chk.error_details or "Parameter schema available" if param_chk else "OK")

        # 7. Adapter Dimension
        ad_ok = entry.adapter_implemented
        _add(
            HealthDimensionName.ADAPTER,
            "registered" if ad_ok else "adapter_unavailable",
            ad_ok,
            "info" if ad_ok else "warn",
            f"Adapter '{entry.adapter_id}' available" if ad_ok else "Preview tool: Level-5 execution adapter not implemented",
        )

        # 8. Provider Connectivity & 9. Authentication State
        if is_provider and provider_rec:
            conn_ok = provider_rec.connectivity_state in ("reachable", "available_unprobed")
            _add(HealthDimensionName.PROVIDER_CONNECTIVITY, provider_rec.connectivity_state, conn_ok, "info" if conn_ok else "warn", f"Provider connectivity: {provider_rec.connectivity_state}")
            auth_ok = provider_rec.auth_state in ("not_required", "configured")
            _add(HealthDimensionName.AUTHENTICATION, provider_rec.auth_state, auth_ok, "info" if auth_ok else "warn", f"Authentication state: {provider_rec.auth_state}")
        else:
            _add(HealthDimensionName.PROVIDER_CONNECTIVITY, "not_applicable", True, "info", "Local tool / builtin")
            _add(HealthDimensionName.AUTHENTICATION, "not_required", True, "info", "No external provider auth required")

        # 10. Execution Diagnostic Health
        cli_chk = next((c for c in checks if c.check_category == "harmless_cli_diagnostic"), None)
        if cli_chk:
            ex_ok = cli_chk.passed
            _add(HealthDimensionName.EXECUTION, "passed" if ex_ok else "execution_failed", ex_ok, "info" if ex_ok else "error", cli_chk.error_details or f"Diagnostic exit {cli_chk.actual_exit_code} in {cli_chk.duration_ms}ms")
        else:
            ex_ok = True
            _add(HealthDimensionName.EXECUTION, "not_run", True, "info", "CLI diagnostic probe skipped/not required")

        # 11. Lifecycle Dimension (Stage 41)
        lc_ok = upd.lifecycle_status not in ("end_of_life", "unsupported")
        _add(HealthDimensionName.LIFECYCLE, upd.lifecycle_status, lc_ok, "info" if lc_ok else "warn", f"Lifecycle status: {upd.lifecycle_status} (update_state={upd.update_state.value})")

        # 12. User-Enabled Dimension
        _add(HealthDimensionName.USER_ENABLED, "enabled" if user_enabled else "disabled_by_user", user_enabled, "info" if user_enabled else "warn", "Enabled in config" if user_enabled else "Explicitly disabled by user")

        # ── Transparent Overall Status & Readiness Derivation ───────────────────────────────────
        if entry.retired:
            overall = ToolHealthState.DISABLED_BY_POLICY
            readiness = "blocked"
            expl = entry.policy_disabled_reason or "Tool retired under ReconX pure-reconnaissance policy."
        elif not user_enabled:
            overall = ToolHealthState.DISABLED_BY_USER
            readiness = "disabled"
            expl = "Tool explicitly disabled by user configuration (`th_config_settings`)."
        elif is_provider and provider_rec:
            if not provider_rec.enabled:
                overall = ToolHealthState.DISABLED_BY_USER
                readiness = "disabled"
                expl = "External provider disabled in Stage 40/42 config."
            elif provider_rec.rate_limit_state == "rate_limited":
                overall = ToolHealthState.RATE_LIMITED
                readiness = "blocked"
                expl = "Provider circuit breaker / cooldown is currently active."
            elif provider_rec.auth_state == "auth_failed":
                overall = ToolHealthState.AUTH_FAILED
                readiness = "blocked"
                expl = "Configured provider credential failed authentication."
            elif provider_rec.auth_state == "auth_required":
                overall = ToolHealthState.AUTH_REQUIRED
                readiness = "requires_configuration"
                expl = "API key / token not yet configured in Stage 40 vault or environment (provider not broken)."
            elif provider_rec.connectivity_state == "unavailable":
                overall = ToolHealthState.PROVIDER_UNAVAILABLE
                readiness = "blocked"
                expl = f"Provider endpoint unavailable ({provider_rec.error_category or 'unreachable'})."
            else:
                overall = ToolHealthState.HEALTHY if ad_ok else ToolHealthState.ADAPTER_UNAVAILABLE
                readiness = "ready" if ad_ok else "requires_configuration"
                expl = f"Provider '{entry.display_name}' ready (auth={provider_rec.auth_state})."
        elif is_binary and not inst_found:
            overall = ToolHealthState.MISSING
            readiness = "blocked" if not ad_ok else ("ready_with_fallback" if "network_fallback" in entry.supported_capabilities else "blocked")
            expl = f"Binary '{entry.executable_name}' not installed on search paths."
        elif is_binary and exec_state == "permission_denied":
            overall = ToolHealthState.PERMISSION_DENIED
            readiness = "blocked"
            expl = selected_candidate.rejection_reason if selected_candidate else "Permission denied."
        elif is_binary and exec_state == "not_executable":
            overall = ToolHealthState.NOT_EXECUTABLE
            readiness = "blocked"
            expl = selected_candidate.rejection_reason if selected_candidate else "Found file is not executable."
        elif compat.compatibility_state == CompatibilityState.INCOMPATIBLE:
            overall = ToolHealthState.INCOMPATIBLE_VERSION
            readiness = "blocked" if config.block_incompatible_execution else "requires_configuration"
            expl = compat.explanation
        elif compat.compatibility_state == CompatibilityState.UNSUPPORTED:
            overall = ToolHealthState.UNSUPPORTED_VERSION
            readiness = "blocked" if config.strict_compatibility_gate else "ready"
            expl = compat.explanation
        elif is_binary and ver_obs and ver_obs.identity_verified and not ver_obs.normalized_version:
            overall = ToolHealthState.VERSION_DETECTION_FAILED
            readiness = "requires_configuration"
            expl = ver_obs.error_output or "Version detection failed."
        elif req_missing:
            overall = ToolHealthState.DEPENDENCY_MISSING
            readiness = "blocked"
            expl = f"Required dependencies missing: {', '.join(d.name for d in req_missing)}"
        elif not cfg_ok:
            overall = ToolHealthState.CONFIG_INVALID
            readiness = "requires_configuration"
            expl = "Parameter/configuration schema validation failed."
        elif not ex_ok:
            overall = ToolHealthState.EXECUTION_FAILED
            readiness = "blocked"
            expl = cli_chk.error_details if cli_chk and cli_chk.error_details else "Diagnostic command failed."
        elif not ad_ok:
            overall = ToolHealthState.ADAPTER_UNAVAILABLE
            readiness = "requires_configuration"
            expl = "Executable installed, but Level-5 ReconX execution adapter is not implemented."
        elif upd.lifecycle_status in ("end_of_life", "unsupported"):
            overall = ToolHealthState.UNSUPPORTED_VERSION
            readiness = "blocked" if config.strict_compatibility_gate else "ready"
            expl = f"Tool/runtime version {ver_obs.normalized_version if ver_obs else ''} is lifecycle '{upd.lifecycle_status}'."
        elif upd.update_state in (UpdateAvailabilityState.UPDATE_AVAILABLE, UpdateAvailabilityState.MAJOR_UPDATE_AVAILABLE):
            overall = ToolHealthState.OUTDATED
            readiness = "ready"
            expl = f"Installed {upd.installed_version}; newer release {upd.latest_known_version} available manually."
        else:
            overall = ToolHealthState.HEALTHY
            readiness = "ready"
            expl = compat.explanation or f"{entry.display_name} passed all active health checks."

        rem = upd.manual_guidance
        if overall == ToolHealthState.MISSING and entry.install_guidance:
            rem = f"Install manually: {entry.install_guidance} (Docs: {entry.documentation_url})"
        elif overall == ToolHealthState.INCOMPATIBLE_VERSION and entry.install_guidance:
            rem = f"Executable identity/version incompatible. Install authentic release manually: {entry.install_guidance} and configure explicit path if another tool shares the binary name."

        rec = ToolHealthSummaryRecord(
            session_id=session_id,
            tool_id=entry.tool_id,
            display_name=entry.display_name,
            category=entry.category,
            tool_type=entry.tool_type,
            vendor=entry.vendor,
            overall_health=overall,
            execution_readiness=readiness,
            compatibility_state=compat.compatibility_state,
            update_state=upd.update_state,
            lifecycle_status=upd.lifecycle_status,
            selected_executable_path=selected_candidate.resolved_path if selected_candidate else ("python:internal" if entry.tool_type == ToolType.NATIVE_BUILTIN else None),
            candidate_count=len(candidates),
            detected_version=ver_obs.normalized_version if ver_obs else None,
            latest_known_version=upd.latest_known_version,
            user_enabled=user_enabled,
            retired=entry.retired,
            explanation=expl,
            remediation_guidance=rem if config.include_remediation else None,
            metadata={
                "source_repo": entry.source_repo,
                "documentation_url": entry.documentation_url,
                "adapter_id": entry.adapter_id,
                "parameter_registry_id": entry.parameter_registry_id,
                "ambiguous_candidates": len({c.resolved_path for c in candidates if c.executable_flag}) > 1,
                "warnings_count": len(compat.warnings),
            },
        )
        return rec, dims
