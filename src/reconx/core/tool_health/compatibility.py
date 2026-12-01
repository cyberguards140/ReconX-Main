"""
ReconX Stage 42 — Tool/Adapter Compatibility Matrix, Version-Specific Parameter Rules & Capabilities.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from reconx.core.parameters.registry import parameter_registry
from reconx.core.tech_lifecycle.version_engine import LifecycleVersionEngine
from reconx.core.tool_health.models import (
    AdapterCompatibilityReport,
    CapabilityStateRecord,
    CompatibilityPolicyRecord,
    CompatibilityState,
    ParameterCompatIssue,
    ToolCatalogEntry,
    ToolHealthConfig,
    ToolType,
    ToolVersionObservation,
)


def _ver_tuple(v: Optional[str]) -> Optional[Tuple[int, ...]]:
    if not v:
        return None
    det = LifecycleVersionEngine.parse_version(v)
    if det.major is None:
        nums = [int(x) for x in re.findall(r"\d+", v)[:3]]
        return tuple(nums) if nums else None
    parts = [det.major]
    if det.minor is not None:
        parts.append(det.minor)
    if det.patch is not None:
        parts.append(det.patch)
    return tuple(parts)


class CompatibilityEvaluator:
    """Evaluates installed tool versions against ReconX adapters & version-gated parameters."""

    @staticmethod
    def build_policy(entry: ToolCatalogEntry) -> CompatibilityPolicyRecord:
        return CompatibilityPolicyRecord(
            tool_id=entry.tool_id,
            adapter_id=entry.adapter_id,
            adapter_version="4.2.0",
            min_supported_version=entry.min_supported_version,
            max_tested_version=entry.max_tested_version,
            known_incompatible_versions=list(entry.known_incompatible_versions),
            deprecated_args=dict(entry.deprecated_args),
            changed_args=dict(entry.changed_args),
            release_notes_ref=entry.source_repo or entry.documentation_url,
        )

    @classmethod
    def check_parameters_for_version(
        cls,
        tool_id: str,
        installed_version: Optional[str],
        requested_options: Optional[Dict[str, Any]] = None,
        *,
        entry: Optional[ToolCatalogEntry] = None,
    ) -> List[ParameterCompatIssue]:
        """Check version-specific parameter constraints (`min_tool_version`, `max_tool_version`, deprecated flags)."""
        issues: List[ParameterCompatIssue] = []
        schema = parameter_registry.get_schema(tool_id)
        if not schema:
            return issues

        inst_tup = _ver_tuple(installed_version)
        req = requested_options or {}

        for pid, pdef in schema.parameters.items():
            active_in_req = (pid in req and req[pid] not in (None, False, "")) or (
                pdef.parameter_id in req and req[pdef.parameter_id] not in (None, False, "")
            )
            if requested_options is not None and not active_in_req:
                continue

            if inst_tup and pdef.min_tool_version:
                min_t = _ver_tuple(pdef.min_tool_version)
                if min_t and inst_tup[: len(min_t)] < min_t:
                    issues.append(
                        ParameterCompatIssue(
                            param_id=pid,
                            issue_kind="below_min_tool_version",
                            message=(
                                f"Parameter '{pid}' ({pdef.long_flag or pid}) requires '{tool_id}' >= "
                                f"{pdef.min_tool_version}, but installed version is {installed_version}."
                            ),
                            min_version=pdef.min_tool_version,
                        )
                    )
            if inst_tup and pdef.max_tool_version:
                max_t = _ver_tuple(pdef.max_tool_version)
                if max_t and inst_tup[: len(max_t)] > max_t:
                    issues.append(
                        ParameterCompatIssue(
                            param_id=pid,
                            issue_kind="above_max_tool_version",
                            message=(
                                f"Parameter '{pid}' ({pdef.long_flag or pid}) was removed/changed after "
                                f"'{tool_id}' {pdef.max_tool_version} (installed: {installed_version})."
                            ),
                            max_version=pdef.max_tool_version,
                        )
                    )
            if entry and (pid in entry.deprecated_args or (pdef.long_flag and pdef.long_flag in entry.deprecated_args)):
                note = entry.deprecated_args.get(pid) or entry.deprecated_args.get(pdef.long_flag or "", "Deprecated option")
                issues.append(
                    ParameterCompatIssue(
                        param_id=pid,
                        issue_kind="deprecated_argument",
                        message=f"Parameter '{pid}': {note}",
                    )
                )

        # Explicitly flag unknown arguments when caller provided options
        if requested_options:
            for k in requested_options:
                short_k = k.split(".")[-1]
                if short_k not in schema.parameters and k not in schema.parameters:
                    issues.append(
                        ParameterCompatIssue(
                            param_id=short_k,
                            issue_kind="unknown_argument",
                            message=f"Option '{k}' is undocumented/unknown in '{tool_id}' parameter registry.",
                        )
                    )

        return issues

    @classmethod
    def evaluate(
        cls,
        entry: ToolCatalogEntry,
        ver_obs: Optional[ToolVersionObservation],
        *,
        session_id: str = "",
        executable_found: bool = False,
        executable_ok: bool = False,
        requested_options: Optional[Dict[str, Any]] = None,
    ) -> AdapterCompatibilityReport:
        if entry.retired:
            return AdapterCompatibilityReport(
                session_id=session_id,
                tool_id=entry.tool_id,
                adapter_id=entry.adapter_id,
                installed_version=ver_obs.normalized_version if ver_obs else None,
                compatibility_state=CompatibilityState.DEPRECATED_ADAPTER,
                explanation=entry.policy_disabled_reason or "Tool retired by ReconX policy.",
            )

        if entry.tool_type in (ToolType.NATIVE_BUILTIN, ToolType.EXTERNAL_PROVIDER):
            st = (
                CompatibilityState.FULLY_COMPATIBLE_TESTED
                if entry.adapter_implemented
                else CompatibilityState.PARTIALLY_COMPATIBLE
            )
            return AdapterCompatibilityReport(
                session_id=session_id,
                tool_id=entry.tool_id,
                adapter_id=entry.adapter_id,
                installed_version=ver_obs.normalized_version if ver_obs else "builtin",
                compatibility_state=st,
                explanation="Built-in adapter/provider contract loaded cleanly.",
            )

        if not executable_found:
            return AdapterCompatibilityReport(
                session_id=session_id,
                tool_id=entry.tool_id,
                adapter_id=entry.adapter_id,
                compatibility_state=CompatibilityState.COMPATIBILITY_UNKNOWN,
                explanation="Executable not present on host; runtime version compatibility unverified.",
            )

        if ver_obs and ver_obs.version_scheme == "identity_mismatch":
            return AdapterCompatibilityReport(
                session_id=session_id,
                tool_id=entry.tool_id,
                adapter_id=entry.adapter_id,
                installed_version=ver_obs.normalized_version,
                compatibility_state=CompatibilityState.INCOMPATIBLE,
                explanation=ver_obs.error_output or "Binary failed identity verification against expected tool signature.",
            )

        det_ver = ver_obs.normalized_version if ver_obs else None
        if not det_ver or not executable_ok:
            return AdapterCompatibilityReport(
                session_id=session_id,
                tool_id=entry.tool_id,
                adapter_id=entry.adapter_id,
                compatibility_state=CompatibilityState.COMPATIBILITY_UNKNOWN,
                explanation="Version output could not be normalized cleanly; compatibility cannot be verified.",
            )

        param_issues = cls.check_parameters_for_version(
            entry.tool_id, det_ver, requested_options=requested_options, entry=entry
        )
        warnings = [f"{i.param_id}: {i.message}" for i in param_issues]

        inst_tup = _ver_tuple(det_ver)
        min_t = _ver_tuple(entry.min_supported_version)
        max_t = _ver_tuple(entry.max_tested_version)

        # Known explicit incompatible versions
        for ki in entry.known_incompatible_versions:
            if ki.startswith("<"):
                bound = _ver_tuple(ki[1:])
                if inst_tup and bound and inst_tup[: len(bound)] < bound:
                    return AdapterCompatibilityReport(
                        session_id=session_id,
                        tool_id=entry.tool_id,
                        adapter_id=entry.adapter_id,
                        installed_version=det_ver,
                        compatibility_state=CompatibilityState.INCOMPATIBLE,
                        incompatible_args=param_issues,
                        warnings=warnings,
                        explanation=f"Installed version {det_ver} matches known incompatible range '{ki}'.",
                    )

        if not entry.adapter_implemented:
            return AdapterCompatibilityReport(
                session_id=session_id,
                tool_id=entry.tool_id,
                adapter_id=entry.adapter_id,
                installed_version=det_ver,
                compatibility_state=CompatibilityState.PARTIALLY_COMPATIBLE,
                incompatible_args=param_issues,
                warnings=warnings + ["Preview entry: binary version detected cleanly, but Stage 6 Level-5 adapter is not implemented."],
                explanation=f"Detected {det_ver}, but execution adapter is preview-only.",
            )

        if min_t and inst_tup and inst_tup[: len(min_t)] < min_t:
            return AdapterCompatibilityReport(
                session_id=session_id,
                tool_id=entry.tool_id,
                adapter_id=entry.adapter_id,
                installed_version=det_ver,
                compatibility_state=CompatibilityState.UNSUPPORTED,
                incompatible_args=param_issues,
                warnings=warnings,
                explanation=f"Installed version {det_ver} is older than minimum supported adapter version {entry.min_supported_version}.",
            )

        if max_t and inst_tup and inst_tup[: len(max_t)] > max_t:
            return AdapterCompatibilityReport(
                session_id=session_id,
                tool_id=entry.tool_id,
                adapter_id=entry.adapter_id,
                installed_version=det_ver,
                compatibility_state=CompatibilityState.COMPATIBLE_UNTESTED_RECENT,
                incompatible_args=param_issues,
                warnings=warnings,
                explanation=f"Installed version {det_ver} exceeds maximum tested release {entry.max_tested_version}; newer flags may need validation.",
            )

        blocking_issues = [i for i in param_issues if i.issue_kind in ("below_min_tool_version", "above_max_tool_version")]
        if blocking_issues:
            return AdapterCompatibilityReport(
                session_id=session_id,
                tool_id=entry.tool_id,
                adapter_id=entry.adapter_id,
                installed_version=det_ver,
                compatibility_state=CompatibilityState.PARTIALLY_COMPATIBLE,
                incompatible_args=param_issues,
                warnings=warnings,
                explanation=f"Version {det_ver} supported, but {len(blocking_issues)} version-gated parameter constraint(s) apply.",
            )

        return AdapterCompatibilityReport(
            session_id=session_id,
            tool_id=entry.tool_id,
            adapter_id=entry.adapter_id,
            installed_version=det_ver,
            compatibility_state=CompatibilityState.FULLY_COMPATIBLE_TESTED,
            incompatible_args=param_issues,
            warnings=warnings,
            explanation=f"Installed version {det_ver} verified compatible with adapter '{entry.adapter_id}'.",
        )


class CapabilityMatrixBuilder:
    """Builds transparent capability readiness separating tool support vs ReconX implementation vs executability."""

    @staticmethod
    def build_for_tool(
        entry: ToolCatalogEntry,
        *,
        session_id: str = "",
        executable_ok: bool = False,
        compat_ok: bool = False,
        deps_ok: bool = True,
    ) -> List[CapabilityStateRecord]:
        has_schema = parameter_registry.get_schema(entry.tool_id) is not None or entry.tool_type in (
            ToolType.EXTERNAL_PROVIDER,
            ToolType.NATIVE_BUILTIN,
            ToolType.SUPPORTING_UTILITY,
        )
        can_run = (
            not entry.retired
            and entry.adapter_implemented
            and (executable_ok or entry.tool_type in (ToolType.NATIVE_BUILTIN, ToolType.EXTERNAL_PROVIDER))
            and compat_ok
            and deps_ok
        )
        out: List[CapabilityStateRecord] = []
        for cap in (entry.supported_capabilities or ["default_operation"]):
            out.append(
                CapabilityStateRecord(
                    session_id=session_id,
                    tool_id=entry.tool_id,
                    capability_id=cap,
                    tool_supports=True,
                    adapter_implements=entry.adapter_implemented,
                    registered=True,
                    configured=has_schema,
                    tested=entry.adapter_implemented and compat_ok,
                    currently_executable=can_run,
                    min_version=entry.min_supported_version,
                    notes=(
                        None
                        if can_run
                        else (
                            "Retired by policy"
                            if entry.retired
                            else ("Adapter not yet implemented" if not entry.adapter_implemented else "Executable/dependency/compatibility prerequisites not met")
                        )
                    ),
                )
            )
        return out
