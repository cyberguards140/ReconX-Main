"""
ReconX Stage 42 — Longitudinal Tool Health History & State Change Differentiation.
"""

from __future__ import annotations

from typing import Dict, List

from reconx.core.tool_health.models import (
    HealthChangeRecord,
    HealthChangeType,
    ToolHealthDiffReport,
    ToolHealthSession,
    ToolHealthState,
    ToolHealthSummaryRecord,
)


class ToolHealthHistoryTracker:
    """Computes clean longitudinal tool health diffs distinguishing missing vs disabled vs permission failures."""

    @classmethod
    def compare_sessions(
        cls,
        baseline: ToolHealthSession,
        current: ToolHealthSession,
    ) -> ToolHealthDiffReport:
        m1: Dict[str, ToolHealthSummaryRecord] = {t.tool_id: t for t in baseline.tools}
        m2: Dict[str, ToolHealthSummaryRecord] = {t.tool_id: t for t in current.tools}
        changes: List[HealthChangeRecord] = []

        newly = 0
        gone = 0
        ver_chg = 0
        compat_chg = 0
        upd_avail = 0

        for tid, cur in m2.items():
            if tid not in m1:
                newly += 1
                changes.append(
                    HealthChangeRecord(
                        baseline_session_id=baseline.session_id,
                        current_session_id=current.session_id,
                        tool_id=tid,
                        change_type=HealthChangeType.TOOL_NEWLY_DISCOVERED,
                        field_changed="registration",
                        after_summary=f"{cur.display_name} ({cur.overall_health.value})",
                        distinction_note="Tool added or newly included in Stage 42 session filter.",
                    )
                )
                continue

            old = m1[tid]
            if old.selected_executable_path != cur.selected_executable_path:
                changes.append(
                    HealthChangeRecord(
                        baseline_session_id=baseline.session_id,
                        current_session_id=current.session_id,
                        tool_id=tid,
                        change_type=HealthChangeType.EXECUTABLE_PATH_CHANGED,
                        field_changed="selected_executable_path",
                        before_summary=str(old.selected_executable_path),
                        after_summary=str(cur.selected_executable_path),
                        distinction_note=(
                            "PATH / symlink / user-configured binary selection shifted."
                            if cur.selected_executable_path
                            else f"Binary no longer selected ({cur.overall_health.value})."
                        ),
                    )
                )

            if old.detected_version != cur.detected_version:
                if old.detected_version and not cur.detected_version and cur.overall_health == ToolHealthState.VERSION_DETECTION_FAILED:
                    ct = HealthChangeType.VERSION_DETECTION_FAILED
                    note = "Temporary failure/parse error — NOT treated as confirmed uninstall."
                else:
                    ver_chg += 1
                    ct = HealthChangeType.VERSION_CHANGED
                    note = "Installed/detected version string changed."
                changes.append(
                    HealthChangeRecord(
                        baseline_session_id=baseline.session_id,
                        current_session_id=current.session_id,
                        tool_id=tid,
                        change_type=ct,
                        field_changed="detected_version",
                        before_summary=str(old.detected_version),
                        after_summary=str(cur.detected_version),
                        distinction_note=note,
                    )
                )

            if old.compatibility_state != cur.compatibility_state:
                compat_chg += 1
                ct = (
                    HealthChangeType.BECAME_INCOMPATIBLE
                    if cur.compatibility_state.value in ("incompatible", "unsupported")
                    else HealthChangeType.BECAME_COMPATIBLE
                )
                changes.append(
                    HealthChangeRecord(
                        baseline_session_id=baseline.session_id,
                        current_session_id=current.session_id,
                        tool_id=tid,
                        change_type=ct,
                        field_changed="compatibility_state",
                        before_summary=old.compatibility_state.value,
                        after_summary=cur.compatibility_state.value,
                    )
                )

            if old.overall_health != cur.overall_health:
                note = "Overall health state transitioned cleanly."
                if cur.overall_health == ToolHealthState.DISABLED_BY_USER:
                    ct = HealthChangeType.CONFIGURATION_CHANGED
                    note = "Tool intentionally disabled by user — executable not necessarily missing."
                elif cur.overall_health == ToolHealthState.PERMISSION_DENIED:
                    ct = HealthChangeType.HEALTH_CHECK_CHANGED
                    note = "Executable exists on disk but permission denied (chmod +x needed), NOT uninstalled."
                elif cur.overall_health == ToolHealthState.MISSING and old.overall_health != ToolHealthState.MISSING:
                    gone += 1
                    ct = HealthChangeType.TOOL_NO_LOWER_DISCOVERABLE
                    note = "Binary no longer discoverable across configured PATH/directories; verify PATH vs uninstall."
                elif cur.overall_health in (ToolHealthState.PROVIDER_UNAVAILABLE, ToolHealthState.RATE_LIMITED):
                    ct = HealthChangeType.PROVIDER_UNAVAILABLE
                    note = "Transient provider/network/rate-limit condition."
                elif cur.overall_health in (ToolHealthState.AUTH_REQUIRED, ToolHealthState.AUTH_FAILED):
                    ct = HealthChangeType.AUTH_STATE_CHANGED
                    note = "Provider authentication state changed."
                elif cur.overall_health == ToolHealthState.DEPENDENCY_MISSING:
                    ct = HealthChangeType.DEPENDENCY_UNAVAILABLE
                else:
                    ct = HealthChangeType.HEALTH_CHECK_CHANGED
                changes.append(
                    HealthChangeRecord(
                        baseline_session_id=baseline.session_id,
                        current_session_id=current.session_id,
                        tool_id=tid,
                        change_type=ct,
                        field_changed="overall_health",
                        before_summary=old.overall_health.value,
                        after_summary=cur.overall_health.value,
                        distinction_note=note,
                    )
                )

            if old.update_state != cur.update_state and "update_available" in cur.update_state.value:
                upd_avail += 1
                changes.append(
                    HealthChangeRecord(
                        baseline_session_id=baseline.session_id,
                        current_session_id=current.session_id,
                        tool_id=tid,
                        change_type=HealthChangeType.UPDATE_AVAILABLE,
                        field_changed="update_state",
                        before_summary=old.update_state.value,
                        after_summary=f"{cur.update_state.value} (latest={cur.latest_known_version})",
                    )
                )

        return ToolHealthDiffReport(
            baseline_session_id=baseline.session_id,
            current_session_id=current.session_id,
            total_changes=len(changes),
            newly_discovered_count=newly,
            no_longer_discoverable_count=gone,
            version_changed_count=ver_chg,
            compatibility_changed_count=compat_chg,
            update_available_count=upd_avail,
            changes=changes,
        )
