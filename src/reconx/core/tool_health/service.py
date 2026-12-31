"""
ReconX Stage 42 — Master External Tool Health, Compatibility, Version & Update Intelligence Service.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import sys
import threading
from typing import Any, Callable, Dict, List, Optional, Tuple
import uuid

from reconx.core.tool_health.catalogue import (
    STAGE42_PROFILES,
    ToolInventoryCatalogue,
    resolve_stage42_config,
)
from reconx.core.tool_health.checks import FunctionalHealthChecker
from reconx.core.tool_health.compatibility import CapabilityMatrixBuilder, CompatibilityEvaluator
from reconx.core.tool_health.dependencies import DependencyHealthAuditor
from reconx.core.tool_health.discovery import MultiPathExecutableDiscovery
from reconx.core.tool_health.evaluator import ToolHealthStatusEngine
from reconx.core.tool_health.exporter import ToolHealthExporter
from reconx.core.tool_health.history import ToolHealthHistoryTracker
from reconx.core.tool_health.models import (
    AdapterCompatibilityReport,
    CandidateExecutableRecord,
    CapabilityStateRecord,
    CompatibilityState,
    DependencyHealthRecord,
    DiagnosticEvidenceRecord,
    FunctionalHealthCheckRecord,
    HealthDimensionRecord,
    ProviderHealthRecord,
    ToolCatalogEntry,
    ToolHealthDiffReport,
    ToolHealthSession,
    ToolHealthState,
    ToolHealthSummaryRecord,
    ToolType,
    ToolVersionObservation,
    UpdateAdvisoryRecord,
    UpdateAvailabilityState,
)
from reconx.core.tool_health.persistence import ToolHealthRepository
from reconx.core.tool_health.providers_health import ProviderHealthInspector, ProviderPingFn
from reconx.core.tool_health.security import reject_auto_update_attempt, validate_safe_executable_path
from reconx.core.tool_health.updates import UpdateAndAdvisoryIntelligence
from reconx.core.tool_health.versioning import ToolVersionDetector


def _compute_metrics(sess: ToolHealthSession) -> Dict[str, Any]:
    tools = sess.tools
    return {
        "total_tools": len(tools),
        "installed_tools": sum(1 for t in tools if t.selected_executable_path and t.overall_health != ToolHealthState.MISSING),
        "healthy_tools": sum(1 for t in tools if t.overall_health == ToolHealthState.HEALTHY),
        "missing_tools": sum(1 for t in tools if t.overall_health == ToolHealthState.MISSING),
        "incompatible_tools": sum(
            1 for t in tools
            if t.overall_health == ToolHealthState.INCOMPATIBLE_VERSION
            or t.compatibility_state == CompatibilityState.INCOMPATIBLE
        ),
        "outdated_tools": sum(1 for t in tools if t.overall_health == ToolHealthState.OUTDATED),
        "unsupported_tools": sum(
            1 for t in tools
            if t.overall_health in (ToolHealthState.UNSUPPORTED_VERSION, ToolHealthState.DISABLED_BY_POLICY)
        ),
        "failed_check_tools": sum(
            1 for t in tools
            if t.overall_health in (ToolHealthState.EXECUTION_FAILED, ToolHealthState.VERSION_DETECTION_FAILED, ToolHealthState.PERMISSION_DENIED, ToolHealthState.NOT_EXECUTABLE)
        ),
        "missing_dependencies": sum(1 for d in sess.dependencies if d.compatibility_state == "missing"),
        "providers_auth_required": sum(1 for p in sess.providers if p.auth_state == "auth_required"),
        "providers_unavailable": sum(1 for p in sess.providers if p.connectivity_state in ("unavailable", "rate_limited", "temporarily_unavailable")),
        "updates_available": sum(
            1 for t in tools
            if t.update_state in (UpdateAvailabilityState.UPDATE_AVAILABLE, UpdateAvailabilityState.MAJOR_UPDATE_AVAILABLE)
        ),
        "total_candidates": len(sess.candidates),
        "total_checks": len(sess.checks),
    }


class ToolHealthService:
    """Orchestrates unified Stage 42 tool health, discovery, compatibility, dependency & update intel."""

    def __init__(
        self,
        catalogue: Optional[ToolInventoryCatalogue] = None,
        repository: Optional[ToolHealthRepository] = None,
        updater: Optional[UpdateAndAdvisoryIntelligence] = None,
    ) -> None:
        self.catalogue = catalogue or ToolInventoryCatalogue()
        self._repository = repository
        self.updater = updater or UpdateAndAdvisoryIntelligence()
        self._mem_sessions: Dict[str, ToolHealthSession] = {}
        self._cancelled_ids: set[str] = set()
        self._bootstrapped = False
        self._bootstrap_lock = threading.Lock()
        if repository is not None:
            self._ensure_bootstrapped()

    def _ensure_bootstrapped(self) -> None:
        with self._bootstrap_lock:
            if self._repository is None:
                self._repository = ToolHealthRepository()
            if not self._bootstrapped:
                policies = [CompatibilityEvaluator.build_policy(e) for e in self.catalogue.list_entries()]
                self._repository.sync_policies(policies)
                self._bootstrapped = True

    @property
    def repository(self) -> ToolHealthRepository:
        self._ensure_bootstrapped()
        assert self._repository is not None
        return self._repository

    @repository.setter
    def repository(self, value: ToolHealthRepository) -> None:
        self._repository = value
        self._bootstrapped = False

    def attempt_auto_update(self, tool_id: str) -> None:
        """Explicitly rejects any automated tool installation or binary upgrade."""
        reject_auto_update_attempt(f"auto_update:{tool_id}")

    def list_catalog(
        self,
        *,
        category: Optional[str] = None,
        tool_type: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[ToolCatalogEntry]:
        return self.catalogue.list_entries(category=category, tool_type=tool_type, search=search)

    def get_catalog_entry(self, tool_id: str) -> Optional[ToolCatalogEntry]:
        return self.catalogue.get_entry(tool_id)

    def configure_tool_setting(
        self,
        tool_id: str,
        *,
        selected_executable_path: Optional[str] = None,
        user_enabled: bool = True,
        custom_search_paths: Optional[List[str]] = None,
        check_interval_seconds: int = 3600,
        policy_notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        entry = self.catalogue.get_entry(tool_id)
        if not entry:
            raise ValueError(f"Unknown tool '{tool_id}' in catalogue.")
        if selected_executable_path:
            allowed = {entry.executable_name} if entry.executable_name else None
            resolved, _ = validate_safe_executable_path(selected_executable_path, expected_binary_names=allowed)
            selected_executable_path = str(resolved)
        return self.repository.save_tool_setting(
            tool_id,
            selected_executable_path=selected_executable_path,
            user_enabled=user_enabled,
            custom_search_paths=custom_search_paths,
            check_interval_seconds=check_interval_seconds,
            policy_notes=policy_notes,
        )

    def get_tool_setting(self, tool_id: str) -> Dict[str, Any]:
        return self.repository.get_tool_setting(tool_id)

    def check_parameter_compatibility(
        self,
        tool_id: str,
        *,
        options: Optional[Dict[str, Any]] = None,
        installed_version: Optional[str] = None,
    ) -> Dict[str, Any]:
        entry = self.catalogue.get_entry(tool_id)
        if not entry:
            raise ValueError(f"Tool '{tool_id}' not found in catalogue.")
        ver = installed_version
        if not ver and entry.executable_name:
            cands, _ = MultiPathExecutableDiscovery.discover_candidates(entry, find_all=False)
            sel = MultiPathExecutableDiscovery.select_candidate(cands)
            obs, _ = ToolVersionDetector.detect(entry, executable_path=sel.resolved_path if sel else None)
            ver = obs.normalized_version
        issues = CompatibilityEvaluator.check_parameters_for_version(tool_id, ver, requested_options=options, entry=entry)
        return {
            "tool_id": tool_id,
            "installed_version": ver,
            "compatible": not any(i.issue_kind in ("below_min_tool_version", "above_max_tool_version", "unknown_argument") for i in issues),
            "issues": [i.model_dump() for i in issues],
        }

    async def run_health_audit_async(
        self,
        *,
        profile: Optional[str] = None,
        explicit_overrides: Optional[Dict[str, Any]] = None,
        dry_run: bool = False,
        http_fetcher: Optional[Callable[[str, Any, float, int], Tuple[int, Dict[str, str], str]]] = None,
        provider_pinger: Optional[ProviderPingFn] = None,
    ) -> ToolHealthSession:
        sid = f"th_{uuid.uuid4().hex[:12]}"
        config, _, warns = resolve_stage42_config(profile=profile, explicit_overrides=explicit_overrides)
        self.catalogue.refresh_from_registries()

        selected_ids = (
            {x.strip().lower() for x in config.selected_tool_ids.split(",") if x.strip()}
            if config.selected_tool_ids
            else None
        )
        selected_cats = (
            {x.strip().lower() for x in config.selected_categories.split(",") if x.strip()}
            if config.selected_categories
            else None
        )

        cur_plat = "linux" if sys.platform.startswith("linux") else ("darwin" if sys.platform == "darwin" else "windows")
        check_plat = config.platform_filter or cur_plat

        entries: List[ToolCatalogEntry] = []
        for e in self.catalogue.list_entries():
            if selected_ids and e.tool_id.lower() not in selected_ids:
                continue
            if selected_cats and e.category.value.lower() not in selected_cats:
                continue
            if e.retired and not config.include_retired_tools:
                continue
            if e.tool_type == ToolType.EXTERNAL_BINARY and not config.include_binary_tools:
                continue
            if e.tool_type == ToolType.NATIVE_BUILTIN and not config.include_network_utilities:
                continue
            if e.tool_type in (ToolType.SUPPORTING_UTILITY, ToolType.PYTHON_CLI) and not config.include_supporting_utilities:
                continue
            if e.tool_type == ToolType.EXTERNAL_PROVIDER and not config.include_external_providers:
                continue
            if check_plat not in e.supported_platforms:
                continue
            entries.append(e)

        deps: List[DependencyHealthRecord] = (
            DependencyHealthAuditor.audit_all(session_id=sid)
            if config.enable_dependency_audit
            else []
        )

        providers: List[ProviderHealthRecord] = (
            ProviderHealthInspector.inspect_all(
                session_id=sid,
                probe_live=(config.probe_external_provider_live and not dry_run),
                http_pinger=provider_pinger,
            )
            if config.enable_provider_health_check
            else []
        )
        prov_map = {p.provider_id: p for p in providers}
        saved_settings = self.repository.list_all_settings()

        custom_dirs = (
            [d.strip() for d in config.custom_discovery_paths.split(",") if d.strip()]
            if config.custom_discovery_paths
            else None
        )

        sem = asyncio.Semaphore(max(1, config.max_concurrency))
        all_tools: List[ToolHealthSummaryRecord] = []
        all_cands: List[CandidateExecutableRecord] = []
        all_vers: List[ToolVersionObservation] = []
        all_dims: List[HealthDimensionRecord] = []
        all_checks: List[FunctionalHealthCheckRecord] = []
        all_compats: List[AdapterCompatibilityReport] = []
        all_caps: List[CapabilityStateRecord] = []
        all_upds: List[UpdateAdvisoryRecord] = []
        all_evs: List[DiagnosticEvidenceRecord] = []

        async def _eval_entry(entry: ToolCatalogEntry) -> None:
            if sid in self._cancelled_ids:
                return
            async with sem:
                if sid in self._cancelled_ids:
                    return
                t_set = saved_settings.get(entry.tool_id, {})
                user_enabled = bool(t_set.get("user_enabled", True))
                conf_path = t_set.get("selected_executable_path") if config.prefer_custom_then_path else None
                merged_dirs = (t_set.get("custom_search_paths") or []) + (custom_dirs or [])

                def _blocking_work():
                    cands, c_warns = MultiPathExecutableDiscovery.discover_candidates(
                        entry,
                        session_id=sid,
                        configured_path=conf_path,
                        custom_search_paths=merged_dirs or None,
                        find_all=config.enable_multi_version_discovery,
                    )
                    sel = MultiPathExecutableDiscovery.select_candidate(cands, policy=config.path_resolution_policy)
                    if not config.allow_ambiguous_executable:
                        warns.extend(c_warns)

                    ver_obs = None
                    ev_list: List[DiagnosticEvidenceRecord] = []
                    if config.enable_version_detection:
                        ver_obs, v_ev = ToolVersionDetector.detect(
                            entry,
                            session_id=sid,
                            executable_path=sel.resolved_path if sel else None,
                            timeout_seconds=config.check_timeout_seconds,
                            max_output_bytes=config.max_output_bytes,
                            dry_run=dry_run,
                        )
                        if v_ev:
                            ev_list.append(v_ev)

                    chks, c_evs = FunctionalHealthChecker.run_checks(
                        entry,
                        session_id=sid,
                        executable_path=sel.resolved_path if sel else None,
                        ver_obs=ver_obs,
                        timeout_seconds=config.check_timeout_seconds,
                        max_output_bytes=config.max_output_bytes,
                        run_cli_probe=config.enable_functional_checks,
                        dry_run=dry_run,
                    )
                    ev_list.extend(c_evs)

                    exec_found = any(c.exists_flag for c in cands)
                    exec_ok = bool(sel and sel.exists_flag and sel.executable_flag)
                    compat = (
                        CompatibilityEvaluator.evaluate(
                            entry,
                            ver_obs,
                            session_id=sid,
                            executable_found=exec_found,
                            executable_ok=exec_ok,
                        )
                        if config.enable_adapter_compatibility
                        else AdapterCompatibilityReport(session_id=sid, tool_id=entry.tool_id)
                    )

                    caps = (
                        CapabilityMatrixBuilder.build_for_tool(
                            entry,
                            session_id=sid,
                            executable_ok=(exec_ok or entry.tool_type in (ToolType.NATIVE_BUILTIN, ToolType.EXTERNAL_PROVIDER)),
                            compat_ok=(compat.compatibility_state in (CompatibilityState.FULLY_COMPATIBLE_TESTED, CompatibilityState.COMPATIBLE_UNTESTED_RECENT)),
                        )
                        if config.enable_capability_matrix
                        else []
                    )

                    upd = self.updater.evaluate_update(
                        entry,
                        ver_obs.normalized_version if ver_obs else None,
                        session_id=sid,
                        config=config,
                        http_fetcher=http_fetcher if not dry_run else None,
                    )

                    p_id = entry.tool_id.removeprefix("provider:")
                    summ, dims = ToolHealthStatusEngine.evaluate_tool(
                        session_id=sid,
                        entry=entry,
                        config=config,
                        user_enabled=user_enabled,
                        candidates=cands,
                        selected_candidate=sel,
                        ver_obs=ver_obs,
                        checks=chks,
                        compat=compat,
                        deps=deps,
                        upd=upd,
                        provider_rec=prov_map.get(p_id),
                    )
                    return summ, cands, ver_obs, dims, chks, compat, caps, upd, ev_list

                res = await asyncio.to_thread(_blocking_work)
                summ, cands, ver_obs, dims, chks, compat, caps, upd, ev_list = res
                all_tools.append(summ)
                all_cands.extend(cands)
                if ver_obs:
                    all_vers.append(ver_obs)
                all_dims.extend(dims)
                all_checks.extend(chks)
                all_compats.append(compat)
                all_caps.extend(caps)
                all_upds.append(upd)
                all_evs.extend(ev_list)

        await asyncio.gather(*(_eval_entry(e) for e in entries))

        cancelled = sid in self._cancelled_ids
        sess = ToolHealthSession(
            session_id=sid,
            profile=config.profile,
            status="cancelled" if cancelled else ("dry_run" if dry_run else "completed"),
            cancelled=cancelled,
            dry_run=dry_run,
            config=config,
            tools=sorted(all_tools, key=lambda x: x.tool_id),
            candidates=all_cands,
            versions=all_vers,
            dimensions=all_dims,
            checks=all_checks,
            compatibility_reports=all_compats,
            capabilities=all_caps,
            dependencies=deps,
            updates=all_upds,
            providers=providers,
            evidence=all_evs if config.include_evidence else [],
            warnings=list(dict.fromkeys(warns)),
            completed_at=datetime.now(timezone.utc),
        )
        sess.metrics = _compute_metrics(sess)

        # Compute longitudinal diff vs most recent prior non-cancelled full session cleanly
        if config.enable_history_tracking and not dry_run:
            prior_list = self.repository.list_sessions(limit=5)
            for pr in prior_list:
                if pr["session_id"] != sid:
                    prior_sess = self.get_session(pr["session_id"])
                    if prior_sess and prior_sess.tools:
                        diff = ToolHealthHistoryTracker.compare_sessions(prior_sess, sess)
                        sess.changes = diff.changes
                        break

        self.repository.save_session(sess)
        self._mem_sessions[sid] = sess
        return sess

    def run_health_audit(self, **kwargs) -> ToolHealthSession:
        return asyncio.run(self.run_health_audit_async(**kwargs))

    def cancel_session(self, session_id: str) -> bool:
        self._cancelled_ids.add(session_id)
        sess = self.get_session(session_id)
        if not sess:
            return True
        sess.cancelled = True
        sess.status = "cancelled"
        self.repository.save_session(sess)
        self._mem_sessions[session_id] = sess
        return True

    def get_session(self, session_id: str) -> Optional[ToolHealthSession]:
        if session_id in self._mem_sessions:
            return self._mem_sessions[session_id]
        sess = self.repository.load_session(session_id)
        if sess:
            self._mem_sessions[session_id] = sess
        return sess

    def list_sessions(self, limit: int = 50) -> List[Dict[str, Any]]:
        return self.repository.list_sessions(limit=limit)

    def delete_session(self, session_id: str) -> bool:
        self._mem_sessions.pop(session_id, None)
        return self.repository.delete_session(session_id)

    def diff_sessions(self, baseline_session_id: str, current_session_id: str) -> ToolHealthDiffReport:
        b = self.get_session(baseline_session_id)
        c = self.get_session(current_session_id)
        if not b or not c:
            raise ValueError("Both baseline_session_id and current_session_id must exist.")
        diff = ToolHealthHistoryTracker.compare_sessions(b, c)
        self.repository.save_changes(diff.changes)
        return diff

    def export_session(self, session_id: str, fmt: str = "json", *, report_kind: str = "inventory") -> str:
        sess = self.get_session(session_id)
        if not sess:
            raise ValueError(f"Tool health session '{session_id}' not found.")
        return ToolHealthExporter.export(sess, fmt=fmt, report_kind=report_kind)

    def dashboard_overview_summary(self) -> Dict[str, Any]:
        """Return latest persisted Stage 42 KPI counts without triggering unintended live external API polling."""
        sessions = self.repository.list_sessions(limit=1)
        if sessions:
            latest = self.get_session(sessions[0]["session_id"])
            if latest:
                return {"session_id": latest.session_id, "cached": True, "metrics": latest.metrics, "tools_count": len(latest.tools)}
        return {"session_id": None, "cached": False, "metrics": _compute_metrics(ToolHealthSession()), "tools_count": 0}


tool_health_service = ToolHealthService()
