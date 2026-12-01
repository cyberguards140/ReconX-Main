"""
ReconX Stage 42 — SQLite FK-Safe Persistence Repository Across All 15 `th_*` Tables.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    delete,
    desc,
    event,
    select,
)
from sqlalchemy.engine import Engine

from reconx.core.database.session import sync_engine
from reconx.core.tool_health.models import (
    AdapterCompatibilityReport,
    CandidateExecutableRecord,
    CapabilityStateRecord,
    CompatibilityPolicyRecord,
    CompatibilityState,
    DependencyHealthRecord,
    DiagnosticEvidenceRecord,
    FunctionalHealthCheckRecord,
    HealthChangeRecord,
    HealthChangeType,
    HealthDimensionName,
    HealthDimensionRecord,
    ParameterCompatIssue,
    ProviderHealthRecord,
    ToolCatalogEntry,
    ToolCategory,
    ToolHealthConfig,
    ToolHealthSession,
    ToolHealthState,
    ToolHealthSummaryRecord,
    ToolType,
    ToolVersionObservation,
    UpdateAdvisoryRecord,
    UpdateAvailabilityState,
)
from reconx.core.tool_health.security import redact_secrets_from_text

TH_METADATA = MetaData()

t_th_sessions = Table(
    "th_sessions",
    TH_METADATA,
    Column("session_id", String(64), primary_key=True),
    Column("profile", String(64), nullable=False),
    Column("status", String(32), nullable=False),
    Column("cancelled", Boolean, nullable=False),
    Column("dry_run", Boolean, nullable=False),
    Column("config_json", Text, nullable=True),
    Column("metrics_json", Text, nullable=True),
    Column("warnings_json", Text, nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True), nullable=True),
)

t_th_tools = Table(
    "th_tool_records",
    TH_METADATA,
    Column("record_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("th_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("tool_id", String(128), nullable=False),
    Column("display_name", String(256), nullable=False),
    Column("category", String(64), nullable=False),
    Column("tool_type", String(64), nullable=False),
    Column("vendor", String(256), nullable=True),
    Column("overall_health", String(64), nullable=False),
    Column("execution_readiness", String(64), nullable=False),
    Column("compatibility_state", String(64), nullable=False),
    Column("update_state", String(64), nullable=False),
    Column("lifecycle_status", String(64), nullable=False),
    Column("selected_executable_path", String(1024), nullable=True),
    Column("detected_version", String(128), nullable=True),
    Column("latest_known_version", String(128), nullable=True),
    Column("user_enabled", Boolean, nullable=False),
    Column("retired", Boolean, nullable=False),
    Column("metadata_json", Text, nullable=True),
    Column("checked_at", DateTime(timezone=True), nullable=False),
)

t_th_cands = Table(
    "th_executable_candidates",
    TH_METADATA,
    Column("cand_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("th_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("tool_id", String(128), nullable=False),
    Column("binary_name", String(256), nullable=False),
    Column("resolved_path", String(1024), nullable=False),
    Column("symlink_target", String(1024), nullable=True),
    Column("discovery_method", String(64), nullable=False),
    Column("exists_flag", Boolean, nullable=False),
    Column("is_regular_file", Boolean, nullable=False),
    Column("permissions_octal", String(16), nullable=True),
    Column("executable_flag", Boolean, nullable=False),
    Column("file_size_bytes", Integer, nullable=True),
    Column("sha256_prefix", String(32), nullable=True),
    Column("mtime_iso", String(64), nullable=True),
    Column("is_selected", Boolean, nullable=False),
    Column("identity_verified", Boolean, nullable=False),
    Column("rejection_reason", Text, nullable=True),
    Column("discovered_at", DateTime(timezone=True), nullable=False),
)

t_th_vers = Table(
    "th_version_observations",
    TH_METADATA,
    Column("obs_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("th_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("tool_id", String(128), nullable=False),
    Column("executable_path", String(1024), nullable=True),
    Column("detection_method", String(64), nullable=False),
    Column("raw_output", Text, nullable=True),
    Column("normalized_version", String(128), nullable=True),
    Column("version_scheme", String(64), nullable=True),
    Column("major", Integer, nullable=True),
    Column("minor", Integer, nullable=True),
    Column("patch", Integer, nullable=True),
    Column("build_id", String(128), nullable=True),
    Column("release_channel", String(32), nullable=True),
    Column("confidence", Float, nullable=False),
    Column("error_output", Text, nullable=True),
    Column("detected_at", DateTime(timezone=True), nullable=False),
)

t_th_dims = Table(
    "th_health_dimensions",
    TH_METADATA,
    Column("dim_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("th_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("tool_id", String(128), nullable=False),
    Column("dimension_name", String(64), nullable=False),
    Column("status", String(64), nullable=False),
    Column("passed", Boolean, nullable=False),
    Column("severity", String(32), nullable=False),
    Column("summary", Text, nullable=False),
    Column("details_json", Text, nullable=True),
    Column("evaluated_at", DateTime(timezone=True), nullable=False),
)

t_th_checks = Table(
    "th_health_checks",
    TH_METADATA,
    Column("check_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("th_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("tool_id", String(128), nullable=False),
    Column("check_category", String(64), nullable=False),
    Column("command_or_op", String(512), nullable=False),
    Column("args_json", Text, nullable=True),
    Column("timeout_seconds", Float, nullable=False),
    Column("expected_exit_code", Integer, nullable=True),
    Column("actual_exit_code", Integer, nullable=True),
    Column("passed", Boolean, nullable=False),
    Column("status", String(32), nullable=False),
    Column("duration_ms", Float, nullable=False),
    Column("error_details", Text, nullable=True),
    Column("evidence_ref", String(64), nullable=True),
    Column("executed_at", DateTime(timezone=True), nullable=False),
)

t_th_cpol = Table(
    "th_compatibility_policies",
    TH_METADATA,
    Column("policy_id", String(64), primary_key=True),
    Column("tool_id", String(128), nullable=False),
    Column("adapter_id", String(128), nullable=True),
    Column("adapter_version", String(64), nullable=False),
    Column("min_supported_version", String(64), nullable=True),
    Column("max_tested_version", String(64), nullable=True),
    Column("known_incompatible_json", Text, nullable=True),
    Column("deprecated_args_json", Text, nullable=True),
    Column("changed_args_json", Text, nullable=True),
    Column("param_version_rules_json", Text, nullable=True),
    Column("release_notes_ref", String(512), nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

t_th_acomp = Table(
    "th_adapter_compat_records",
    TH_METADATA,
    Column("compat_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("th_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("tool_id", String(128), nullable=False),
    Column("adapter_id", String(128), nullable=True),
    Column("installed_version", String(128), nullable=True),
    Column("compatibility_state", String(64), nullable=False),
    Column("incompatible_args_json", Text, nullable=True),
    Column("warnings_json", Text, nullable=True),
    Column("explanation", Text, nullable=False),
    Column("checked_at", DateTime(timezone=True), nullable=False),
)

t_th_caps = Table(
    "th_capability_states",
    TH_METADATA,
    Column("cap_rec_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("th_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("tool_id", String(128), nullable=False),
    Column("capability_id", String(128), nullable=False),
    Column("tool_supports", Boolean, nullable=False),
    Column("adapter_implements", Boolean, nullable=False),
    Column("registered", Boolean, nullable=False),
    Column("configured", Boolean, nullable=False),
    Column("tested", Boolean, nullable=False),
    Column("currently_executable", Boolean, nullable=False),
    Column("min_version", String(64), nullable=True),
    Column("notes", Text, nullable=True),
)

t_th_deps = Table(
    "th_dependency_records",
    TH_METADATA,
    Column("dep_rec_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("th_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("dep_id", String(128), nullable=False),
    Column("name", String(256), nullable=False),
    Column("dep_type", String(64), nullable=False),
    Column("required_flag", Boolean, nullable=False),
    Column("expected_version", String(64), nullable=True),
    Column("detected_version", String(128), nullable=True),
    Column("compatibility_state", String(64), nullable=False),
    Column("detection_method", String(64), nullable=False),
    Column("related_tools_json", Text, nullable=True),
    Column("remediation_guidance", Text, nullable=True),
    Column("docs_url", String(512), nullable=True),
    Column("checked_at", DateTime(timezone=True), nullable=False),
)

t_th_upd = Table(
    "th_update_advisories",
    TH_METADATA,
    Column("upd_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("th_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("tool_id", String(128), nullable=False),
    Column("installed_version", String(128), nullable=True),
    Column("latest_known_version", String(128), nullable=True),
    Column("latest_stable_version", String(128), nullable=True),
    Column("latest_supported_version", String(128), nullable=True),
    Column("release_channel", String(32), nullable=True),
    Column("update_state", String(64), nullable=False),
    Column("lifecycle_status", String(64), nullable=False),
    Column("source_name", String(128), nullable=True),
    Column("release_url", String(512), nullable=True),
    Column("release_date", String(64), nullable=True),
    Column("advisory_summary", Text, nullable=True),
    Column("breaking_changes", Text, nullable=True),
    Column("manual_guidance", Text, nullable=True),
    Column("target_vuln_assessed", Boolean, nullable=False),
    Column("checked_at", DateTime(timezone=True), nullable=False),
)

t_th_prov = Table(
    "th_provider_health",
    TH_METADATA,
    Column("prov_rec_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("th_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("provider_id", String(128), nullable=False),
    Column("display_name", String(256), nullable=False),
    Column("category", String(64), nullable=False),
    Column("base_url", String(512), nullable=True),
    Column("enabled", Boolean, nullable=False),
    Column("connectivity_state", String(64), nullable=False),
    Column("auth_state", String(64), nullable=False),
    Column("rate_limit_state", String(64), nullable=False),
    Column("quota_remaining", Integer, nullable=True),
    Column("latency_ms", Float, nullable=True),
    Column("api_version", String(64), nullable=True),
    Column("error_category", String(64), nullable=True),
    Column("retry_eligible", Boolean, nullable=False),
    Column("last_success_at", String(64), nullable=True),
    Column("last_failure_at", String(64), nullable=True),
    Column("checked_at", DateTime(timezone=True), nullable=False),
)

t_th_chg = Table(
    "th_health_changes",
    TH_METADATA,
    Column("change_id", String(64), primary_key=True),
    Column("baseline_session_id", String(64), nullable=False),
    Column("current_session_id", String(64), nullable=False),
    Column("tool_id", String(128), nullable=False),
    Column("change_type", String(64), nullable=False),
    Column("field_changed", String(128), nullable=False),
    Column("before_summary", Text, nullable=True),
    Column("after_summary", Text, nullable=True),
    Column("distinction_note", Text, nullable=True),
    Column("detected_at", DateTime(timezone=True), nullable=False),
)

t_th_ev = Table(
    "th_diagnostic_evidence",
    TH_METADATA,
    Column("ev_id", String(64), primary_key=True),
    Column("session_id", String(64), ForeignKey("th_sessions.session_id", ondelete="CASCADE"), nullable=False),
    Column("tool_id", String(128), nullable=False),
    Column("evidence_kind", String(64), nullable=False),
    Column("truncated_flag", Boolean, nullable=False),
    Column("redacted_flag", Boolean, nullable=False),
    Column("byte_length", Integer, nullable=False),
    Column("content_excerpt", Text, nullable=True),
    Column("sha256_hex", String(64), nullable=False),
    Column("captured_at", DateTime(timezone=True), nullable=False),
)

t_th_cfg = Table(
    "th_config_settings",
    TH_METADATA,
    Column("tool_id", String(128), primary_key=True),
    Column("selected_executable_path", String(1024), nullable=True),
    Column("user_enabled", Boolean, nullable=False),
    Column("custom_search_paths_json", Text, nullable=True),
    Column("check_interval_seconds", Integer, nullable=False),
    Column("policy_notes", Text, nullable=True),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)


def _utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _enable_sqlite_fk(engine: Engine) -> None:
    if engine.dialect.name != "sqlite":
        return

    @event.listens_for(engine, "connect")
    def _fk(dbapi_connection, _rec) -> None:
        cur = dbapi_connection.cursor()
        try:
            cur.execute("PRAGMA foreign_keys=ON")
        finally:
            cur.close()


class ToolHealthRepository:
    """FK-safe persistence repository across all 15 Stage 42 `th_*` tables."""

    def __init__(self, engine: Optional[Engine] = None) -> None:
        self._engine = engine or sync_engine
        _enable_sqlite_fk(self._engine)
        TH_METADATA.create_all(self._engine, checkfirst=True)

    def sync_policies(self, policies: List[CompatibilityPolicyRecord]) -> None:
        now = datetime.now(timezone.utc)
        with self._engine.begin() as conn:
            for p in policies:
                conn.execute(delete(t_th_cpol).where(t_th_cpol.c.tool_id == p.tool_id))
                conn.execute(
                    t_th_cpol.insert().values(
                        policy_id=p.policy_id,
                        tool_id=p.tool_id,
                        adapter_id=p.adapter_id,
                        adapter_version=p.adapter_version,
                        min_supported_version=p.min_supported_version,
                        max_tested_version=p.max_tested_version,
                        known_incompatible_json=json.dumps(p.known_incompatible_versions),
                        deprecated_args_json=json.dumps(p.deprecated_args),
                        changed_args_json=json.dumps(p.changed_args),
                        param_version_rules_json="{}",
                        release_notes_ref=p.release_notes_ref,
                        updated_at=now,
                    )
                )

    def save_tool_setting(
        self,
        tool_id: str,
        *,
        selected_executable_path: Optional[str] = None,
        user_enabled: bool = True,
        custom_search_paths: Optional[List[str]] = None,
        check_interval_seconds: int = 3600,
        policy_notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        with self._engine.begin() as conn:
            conn.execute(delete(t_th_cfg).where(t_th_cfg.c.tool_id == tool_id))
            conn.execute(
                t_th_cfg.insert().values(
                    tool_id=tool_id,
                    selected_executable_path=selected_executable_path,
                    user_enabled=user_enabled,
                    custom_search_paths_json=json.dumps(custom_search_paths or []),
                    check_interval_seconds=check_interval_seconds,
                    policy_notes=policy_notes,
                    updated_at=now,
                )
            )
        return self.get_tool_setting(tool_id)

    def get_tool_setting(self, tool_id: str) -> Dict[str, Any]:
        with self._engine.connect() as conn:
            row = conn.execute(select(t_th_cfg).where(t_th_cfg.c.tool_id == tool_id)).mappings().first()
            if not row:
                return {"tool_id": tool_id, "selected_executable_path": None, "user_enabled": True, "custom_search_paths": [], "check_interval_seconds": 3600}
            return {
                "tool_id": row["tool_id"],
                "selected_executable_path": row["selected_executable_path"],
                "user_enabled": bool(row["user_enabled"]),
                "custom_search_paths": json.loads(row["custom_search_paths_json"] or "[]"),
                "check_interval_seconds": row["check_interval_seconds"],
                "policy_notes": row["policy_notes"],
            }

    def list_all_settings(self) -> Dict[str, Dict[str, Any]]:
        out: Dict[str, Dict[str, Any]] = {}
        with self._engine.connect() as conn:
            for row in conn.execute(select(t_th_cfg)).mappings():
                out[row["tool_id"]] = {
                    "tool_id": row["tool_id"],
                    "selected_executable_path": row["selected_executable_path"],
                    "user_enabled": bool(row["user_enabled"]),
                    "custom_search_paths": json.loads(row["custom_search_paths_json"] or "[]"),
                    "check_interval_seconds": row["check_interval_seconds"],
                    "policy_notes": row["policy_notes"],
                }
        return out

    def save_session(self, session: ToolHealthSession) -> None:
        with self._engine.begin() as conn:
            conn.execute(delete(t_th_sessions).where(t_th_sessions.c.session_id == session.session_id))
            conn.execute(
                t_th_sessions.insert().values(
                    session_id=session.session_id,
                    profile=session.profile,
                    status=session.status,
                    cancelled=session.cancelled,
                    dry_run=session.dry_run,
                    config_json=redact_secrets_from_text(session.config.model_dump_json()),
                    metrics_json=json.dumps(session.metrics),
                    warnings_json=json.dumps(session.warnings),
                    created_at=_utc(session.created_at),
                    completed_at=_utc(session.completed_at),
                )
            )
            if session.tools:
                conn.execute(
                    t_th_tools.insert(),
                    [
                        {
                            "record_id": t.record_id,
                            "session_id": session.session_id,
                            "tool_id": t.tool_id,
                            "display_name": t.display_name,
                            "category": t.category.value,
                            "tool_type": t.tool_type.value,
                            "vendor": t.vendor,
                            "overall_health": t.overall_health.value,
                            "execution_readiness": t.execution_readiness,
                            "compatibility_state": t.compatibility_state.value,
                            "update_state": t.update_state.value,
                            "lifecycle_status": t.lifecycle_status,
                            "selected_executable_path": t.selected_executable_path,
                            "detected_version": t.detected_version,
                            "latest_known_version": t.latest_known_version,
                            "user_enabled": t.user_enabled,
                            "retired": t.retired,
                            "metadata_json": json.dumps({**t.metadata, "explanation": t.explanation, "remediation": t.remediation_guidance}),
                            "checked_at": _utc(t.checked_at),
                        }
                        for t in session.tools
                    ],
                )
            if session.candidates:
                conn.execute(
                    t_th_cands.insert(),
                    [
                        {
                            "cand_id": c.cand_id,
                            "session_id": session.session_id,
                            "tool_id": c.tool_id,
                            "binary_name": c.binary_name,
                            "resolved_path": c.resolved_path,
                            "symlink_target": c.symlink_target,
                            "discovery_method": c.discovery_method,
                            "exists_flag": c.exists_flag,
                            "is_regular_file": c.is_regular_file,
                            "permissions_octal": c.permissions_octal,
                            "executable_flag": c.executable_flag,
                            "file_size_bytes": c.file_size_bytes,
                            "sha256_prefix": c.sha256_prefix,
                            "mtime_iso": c.mtime_iso,
                            "is_selected": c.is_selected,
                            "identity_verified": c.identity_verified,
                            "rejection_reason": c.rejection_reason,
                            "discovered_at": _utc(c.discovered_at),
                        }
                        for c in session.candidates
                    ],
                )
            if session.versions:
                conn.execute(
                    t_th_vers.insert(),
                    [
                        {
                            "obs_id": v.obs_id,
                            "session_id": session.session_id,
                            "tool_id": v.tool_id,
                            "executable_path": v.executable_path,
                            "detection_method": v.detection_method,
                            "raw_output": redact_secrets_from_text(v.raw_output or "") or None,
                            "normalized_version": v.normalized_version,
                            "version_scheme": v.version_scheme,
                            "major": v.major,
                            "minor": v.minor,
                            "patch": v.patch,
                            "build_id": v.build_id,
                            "release_channel": v.release_channel,
                            "confidence": v.confidence,
                            "error_output": redact_secrets_from_text(v.error_output or "") or None,
                            "detected_at": _utc(v.detected_at),
                        }
                        for v in session.versions
                    ],
                )
            if session.dimensions:
                conn.execute(
                    t_th_dims.insert(),
                    [
                        {
                            "dim_id": d.dim_id,
                            "session_id": session.session_id,
                            "tool_id": d.tool_id,
                            "dimension_name": d.dimension_name.value,
                            "status": d.status,
                            "passed": d.passed,
                            "severity": d.severity,
                            "summary": d.summary,
                            "details_json": json.dumps(d.details),
                            "evaluated_at": _utc(d.evaluated_at),
                        }
                        for d in session.dimensions
                    ],
                )
            if session.checks:
                conn.execute(
                    t_th_checks.insert(),
                    [
                        {
                            "check_id": k.check_id,
                            "session_id": session.session_id,
                            "tool_id": k.tool_id,
                            "check_category": k.check_category,
                            "command_or_op": k.command_or_op,
                            "args_json": json.dumps(k.args),
                            "timeout_seconds": k.timeout_seconds,
                            "expected_exit_code": k.expected_exit_code,
                            "actual_exit_code": k.actual_exit_code,
                            "passed": k.passed,
                            "status": k.status,
                            "duration_ms": k.duration_ms,
                            "error_details": redact_secrets_from_text(k.error_details or "") or None,
                            "evidence_ref": k.evidence_ref,
                            "executed_at": _utc(k.executed_at),
                        }
                        for k in session.checks
                    ],
                )
            if session.compatibility_reports:
                conn.execute(
                    t_th_acomp.insert(),
                    [
                        {
                            "compat_id": r.compat_id,
                            "session_id": session.session_id,
                            "tool_id": r.tool_id,
                            "adapter_id": r.adapter_id,
                            "installed_version": r.installed_version,
                            "compatibility_state": r.compatibility_state.value,
                            "incompatible_args_json": json.dumps([i.model_dump() for i in r.incompatible_args]),
                            "warnings_json": json.dumps(r.warnings),
                            "explanation": r.explanation,
                            "checked_at": _utc(r.checked_at),
                        }
                        for r in session.compatibility_reports
                    ],
                )
            if session.capabilities:
                conn.execute(
                    t_th_caps.insert(),
                    [
                        {
                            "cap_rec_id": c.cap_rec_id,
                            "session_id": session.session_id,
                            "tool_id": c.tool_id,
                            "capability_id": c.capability_id,
                            "tool_supports": c.tool_supports,
                            "adapter_implements": c.adapter_implements,
                            "registered": c.registered,
                            "configured": c.configured,
                            "tested": c.tested,
                            "currently_executable": c.currently_executable,
                            "min_version": c.min_version,
                            "notes": c.notes,
                        }
                        for c in session.capabilities
                    ],
                )
            if session.dependencies:
                conn.execute(
                    t_th_deps.insert(),
                    [
                        {
                            "dep_rec_id": d.dep_rec_id,
                            "session_id": session.session_id,
                            "dep_id": d.dep_id,
                            "name": d.name,
                            "dep_type": d.dep_type,
                            "required_flag": d.required_flag,
                            "expected_version": d.expected_version,
                            "detected_version": d.detected_version,
                            "compatibility_state": d.compatibility_state,
                            "detection_method": d.detection_method,
                            "related_tools_json": json.dumps(d.related_tools),
                            "remediation_guidance": d.remediation_guidance,
                            "docs_url": d.docs_url,
                            "checked_at": _utc(d.checked_at),
                        }
                        for d in session.dependencies
                    ],
                )
            if session.updates:
                conn.execute(
                    t_th_upd.insert(),
                    [
                        {
                            "upd_id": u.upd_id,
                            "session_id": session.session_id,
                            "tool_id": u.tool_id,
                            "installed_version": u.installed_version,
                            "latest_known_version": u.latest_known_version,
                            "latest_stable_version": u.latest_stable_version,
                            "latest_supported_version": u.latest_supported_version,
                            "release_channel": u.release_channel,
                            "update_state": u.update_state.value,
                            "lifecycle_status": u.lifecycle_status,
                            "source_name": u.source_name,
                            "release_url": u.release_url,
                            "release_date": u.release_date,
                            "advisory_summary": u.advisory_summary,
                            "breaking_changes": u.breaking_changes,
                            "manual_guidance": u.manual_guidance,
                            "target_vuln_assessed": u.target_vuln_assessed,
                            "checked_at": _utc(u.checked_at),
                        }
                        for u in session.updates
                    ],
                )
            if session.providers:
                conn.execute(
                    t_th_prov.insert(),
                    [
                        {
                            "prov_rec_id": p.prov_rec_id,
                            "session_id": session.session_id,
                            "provider_id": p.provider_id,
                            "display_name": p.display_name,
                            "category": p.category,
                            "base_url": p.base_url,
                            "enabled": p.enabled,
                            "connectivity_state": p.connectivity_state,
                            "auth_state": p.auth_state,
                            "rate_limit_state": p.rate_limit_state,
                            "quota_remaining": p.quota_remaining,
                            "latency_ms": p.latency_ms,
                            "api_version": p.api_version,
                            "error_category": p.error_category,
                            "retry_eligible": p.retry_eligible,
                            "last_success_at": p.last_success_at,
                            "last_failure_at": p.last_failure_at,
                            "checked_at": _utc(p.checked_at),
                        }
                        for p in session.providers
                    ],
                )
            if session.evidence:
                conn.execute(
                    t_th_ev.insert(),
                    [
                        {
                            "ev_id": e.ev_id,
                            "session_id": session.session_id,
                            "tool_id": e.tool_id,
                            "evidence_kind": e.evidence_kind,
                            "truncated_flag": e.truncated_flag,
                            "redacted_flag": e.redacted_flag,
                            "byte_length": e.byte_length,
                            "content_excerpt": redact_secrets_from_text(e.content_excerpt),
                            "sha256_hex": e.sha256_hex,
                            "captured_at": _utc(e.captured_at),
                        }
                        for e in session.evidence
                    ],
                )
            if session.changes:
                conn.execute(
                    t_th_chg.insert(),
                    [
                        {
                            "change_id": c.change_id,
                            "baseline_session_id": c.baseline_session_id,
                            "current_session_id": c.current_session_id,
                            "tool_id": c.tool_id,
                            "change_type": c.change_type.value,
                            "field_changed": c.field_changed,
                            "before_summary": c.before_summary,
                            "after_summary": c.after_summary,
                            "distinction_note": c.distinction_note,
                            "detected_at": _utc(c.detected_at),
                        }
                        for c in session.changes
                    ],
                )

    def load_session(self, session_id: str) -> Optional[ToolHealthSession]:
        with self._engine.connect() as conn:
            srow = conn.execute(select(t_th_sessions).where(t_th_sessions.c.session_id == session_id)).mappings().first()
            if not srow:
                return None

            tools: List[ToolHealthSummaryRecord] = []
            for r in conn.execute(select(t_th_tools).where(t_th_tools.c.session_id == session_id)).mappings():
                meta = json.loads(r["metadata_json"] or "{}")
                expl = meta.pop("explanation", "")
                rem = meta.pop("remediation", None)
                tools.append(
                    ToolHealthSummaryRecord(
                        record_id=r["record_id"],
                        session_id=session_id,
                        tool_id=r["tool_id"],
                        display_name=r["display_name"],
                        category=ToolCategory(r["category"]),
                        tool_type=ToolType(r["tool_type"]),
                        vendor=r["vendor"] or "",
                        overall_health=ToolHealthState(r["overall_health"]),
                        execution_readiness=r["execution_readiness"],
                        compatibility_state=CompatibilityState(r["compatibility_state"]),
                        update_state=UpdateAvailabilityState(r["update_state"]),
                        lifecycle_status=r["lifecycle_status"],
                        selected_executable_path=r["selected_executable_path"],
                        detected_version=r["detected_version"],
                        latest_known_version=r["latest_known_version"],
                        user_enabled=bool(r["user_enabled"]),
                        retired=bool(r["retired"]),
                        explanation=expl,
                        remediation_guidance=rem,
                        metadata=meta,
                        checked_at=_utc(r["checked_at"]),
                    )
                )

            cands = [
                CandidateExecutableRecord(
                    cand_id=r["cand_id"],
                    session_id=session_id,
                    tool_id=r["tool_id"],
                    binary_name=r["binary_name"],
                    resolved_path=r["resolved_path"],
                    symlink_target=r["symlink_target"],
                    discovery_method=r["discovery_method"],
                    exists_flag=bool(r["exists_flag"]),
                    is_regular_file=bool(r["is_regular_file"]),
                    permissions_octal=r["permissions_octal"],
                    executable_flag=bool(r["executable_flag"]),
                    file_size_bytes=r["file_size_bytes"],
                    sha256_prefix=r["sha256_prefix"],
                    mtime_iso=r["mtime_iso"],
                    is_selected=bool(r["is_selected"]),
                    identity_verified=bool(r["identity_verified"]),
                    rejection_reason=r["rejection_reason"],
                    discovered_at=_utc(r["discovered_at"]),
                )
                for r in conn.execute(select(t_th_cands).where(t_th_cands.c.session_id == session_id)).mappings()
            ]

            vers = [
                ToolVersionObservation(
                    obs_id=r["obs_id"],
                    session_id=session_id,
                    tool_id=r["tool_id"],
                    executable_path=r["executable_path"],
                    detection_method=r["detection_method"],
                    raw_output=r["raw_output"],
                    normalized_version=r["normalized_version"],
                    version_scheme=r["version_scheme"] or "unknown",
                    major=r["major"],
                    minor=r["minor"],
                    patch=r["patch"],
                    build_id=r["build_id"],
                    release_channel=r["release_channel"] or "unknown",
                    confidence=float(r["confidence"]),
                    error_output=r["error_output"],
                    detected_at=_utc(r["detected_at"]),
                )
                for r in conn.execute(select(t_th_vers).where(t_th_vers.c.session_id == session_id)).mappings()
            ]

            dims = [
                HealthDimensionRecord(
                    dim_id=r["dim_id"],
                    session_id=session_id,
                    tool_id=r["tool_id"],
                    dimension_name=HealthDimensionName(r["dimension_name"]),
                    status=r["status"],
                    passed=bool(r["passed"]),
                    severity=r["severity"],
                    summary=r["summary"],
                    details=json.loads(r["details_json"] or "{}"),
                    evaluated_at=_utc(r["evaluated_at"]),
                )
                for r in conn.execute(select(t_th_dims).where(t_th_dims.c.session_id == session_id)).mappings()
            ]

            checks = [
                FunctionalHealthCheckRecord(
                    check_id=r["check_id"],
                    session_id=session_id,
                    tool_id=r["tool_id"],
                    check_category=r["check_category"],
                    command_or_op=r["command_or_op"],
                    args=json.loads(r["args_json"] or "[]"),
                    timeout_seconds=float(r["timeout_seconds"]),
                    expected_exit_code=r["expected_exit_code"],
                    actual_exit_code=r["actual_exit_code"],
                    passed=bool(r["passed"]),
                    status=r["status"],
                    duration_ms=float(r["duration_ms"]),
                    error_details=r["error_details"],
                    evidence_ref=r["evidence_ref"],
                    executed_at=_utc(r["executed_at"]),
                )
                for r in conn.execute(select(t_th_checks).where(t_th_checks.c.session_id == session_id)).mappings()
            ]

            compats = [
                AdapterCompatibilityReport(
                    compat_id=r["compat_id"],
                    session_id=session_id,
                    tool_id=r["tool_id"],
                    adapter_id=r["adapter_id"],
                    installed_version=r["installed_version"],
                    compatibility_state=CompatibilityState(r["compatibility_state"]),
                    incompatible_args=[ParameterCompatIssue(**x) for x in json.loads(r["incompatible_args_json"] or "[]")],
                    warnings=json.loads(r["warnings_json"] or "[]"),
                    explanation=r["explanation"],
                    checked_at=_utc(r["checked_at"]),
                )
                for r in conn.execute(select(t_th_acomp).where(t_th_acomp.c.session_id == session_id)).mappings()
            ]

            caps = [
                CapabilityStateRecord(
                    cap_rec_id=r["cap_rec_id"],
                    session_id=session_id,
                    tool_id=r["tool_id"],
                    capability_id=r["capability_id"],
                    tool_supports=bool(r["tool_supports"]),
                    adapter_implements=bool(r["adapter_implements"]),
                    registered=bool(r["registered"]),
                    configured=bool(r["configured"]),
                    tested=bool(r["tested"]),
                    currently_executable=bool(r["currently_executable"]),
                    min_version=r["min_version"],
                    notes=r["notes"],
                )
                for r in conn.execute(select(t_th_caps).where(t_th_caps.c.session_id == session_id)).mappings()
            ]

            deps = [
                DependencyHealthRecord(
                    dep_rec_id=r["dep_rec_id"],
                    session_id=session_id,
                    dep_id=r["dep_id"],
                    name=r["name"],
                    dep_type=r["dep_type"],
                    required_flag=bool(r["required_flag"]),
                    expected_version=r["expected_version"],
                    detected_version=r["detected_version"],
                    compatibility_state=r["compatibility_state"],
                    detection_method=r["detection_method"],
                    related_tools=json.loads(r["related_tools_json"] or "[]"),
                    remediation_guidance=r["remediation_guidance"],
                    docs_url=r["docs_url"],
                    checked_at=_utc(r["checked_at"]),
                )
                for r in conn.execute(select(t_th_deps).where(t_th_deps.c.session_id == session_id)).mappings()
            ]

            upds = [
                UpdateAdvisoryRecord(
                    upd_id=r["upd_id"],
                    session_id=session_id,
                    tool_id=r["tool_id"],
                    installed_version=r["installed_version"],
                    latest_known_version=r["latest_known_version"],
                    latest_stable_version=r["latest_stable_version"],
                    latest_supported_version=r["latest_supported_version"],
                    release_channel=r["release_channel"] or "stable",
                    update_state=UpdateAvailabilityState(r["update_state"]),
                    lifecycle_status=r["lifecycle_status"],
                    source_name=r["source_name"],
                    release_url=r["release_url"],
                    release_date=r["release_date"],
                    advisory_summary=r["advisory_summary"],
                    breaking_changes=r["breaking_changes"],
                    manual_guidance=r["manual_guidance"],
                    target_vuln_assessed=bool(r["target_vuln_assessed"]),
                    checked_at=_utc(r["checked_at"]),
                )
                for r in conn.execute(select(t_th_upd).where(t_th_upd.c.session_id == session_id)).mappings()
            ]

            provs = [
                ProviderHealthRecord(
                    prov_rec_id=r["prov_rec_id"],
                    session_id=session_id,
                    provider_id=r["provider_id"],
                    display_name=r["display_name"],
                    category=r["category"],
                    base_url=r["base_url"],
                    enabled=bool(r["enabled"]),
                    connectivity_state=r["connectivity_state"],
                    auth_state=r["auth_state"],
                    rate_limit_state=r["rate_limit_state"],
                    quota_remaining=r["quota_remaining"],
                    latency_ms=r["latency_ms"],
                    api_version=r["api_version"],
                    error_category=r["error_category"],
                    retry_eligible=bool(r["retry_eligible"]),
                    last_success_at=r["last_success_at"],
                    last_failure_at=r["last_failure_at"],
                    checked_at=_utc(r["checked_at"]),
                )
                for r in conn.execute(select(t_th_prov).where(t_th_prov.c.session_id == session_id)).mappings()
            ]

            evs = [
                DiagnosticEvidenceRecord(
                    ev_id=r["ev_id"],
                    session_id=session_id,
                    tool_id=r["tool_id"],
                    evidence_kind=r["evidence_kind"],
                    truncated_flag=bool(r["truncated_flag"]),
                    redacted_flag=bool(r["redacted_flag"]),
                    byte_length=int(r["byte_length"]),
                    content_excerpt=r["content_excerpt"] or "",
                    sha256_hex=r["sha256_hex"],
                    captured_at=_utc(r["captured_at"]),
                )
                for r in conn.execute(select(t_th_ev).where(t_th_ev.c.session_id == session_id)).mappings()
            ]

            chgs = [
                HealthChangeRecord(
                    change_id=r["change_id"],
                    baseline_session_id=r["baseline_session_id"],
                    current_session_id=r["current_session_id"],
                    tool_id=r["tool_id"],
                    change_type=HealthChangeType(r["change_type"]),
                    field_changed=r["field_changed"],
                    before_summary=r["before_summary"],
                    after_summary=r["after_summary"],
                    distinction_note=r["distinction_note"],
                    detected_at=_utc(r["detected_at"]),
                )
                for r in conn.execute(select(t_th_chg).where(t_th_chg.c.current_session_id == session_id)).mappings()
            ]

            return ToolHealthSession(
                session_id=session_id,
                profile=srow["profile"],
                status=srow["status"],
                cancelled=bool(srow["cancelled"]),
                dry_run=bool(srow["dry_run"]),
                config=ToolHealthConfig.model_validate_json(srow["config_json"]) if srow["config_json"] else ToolHealthConfig(),
                tools=tools,
                candidates=cands,
                versions=vers,
                dimensions=dims,
                checks=checks,
                compatibility_reports=compats,
                capabilities=caps,
                dependencies=deps,
                updates=upds,
                providers=provs,
                changes=chgs,
                evidence=evs,
                metrics=json.loads(srow["metrics_json"] or "{}"),
                warnings=json.loads(srow["warnings_json"] or "[]"),
                created_at=_utc(srow["created_at"]),
                completed_at=_utc(srow["completed_at"]),
            )

    def list_sessions(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._engine.connect() as conn:
            rows = conn.execute(select(t_th_sessions).order_by(desc(t_th_sessions.c.created_at)).limit(limit)).mappings()
            return [
                {
                    "session_id": r["session_id"],
                    "profile": r["profile"],
                    "status": r["status"],
                    "dry_run": bool(r["dry_run"]),
                    "metrics": json.loads(r["metrics_json"] or "{}"),
                    "created_at": _utc(r["created_at"]).isoformat() if r["created_at"] else None,
                }
                for r in rows
            ]

    def delete_session(self, session_id: str) -> bool:
        with self._engine.begin() as conn:
            res = conn.execute(delete(t_th_sessions).where(t_th_sessions.c.session_id == session_id))
            return res.rowcount > 0

    def save_changes(self, changes: List[HealthChangeRecord]) -> None:
        if not changes:
            return
        with self._engine.begin() as conn:
            conn.execute(
                t_th_chg.insert(),
                [
                    {
                        "change_id": c.change_id,
                        "baseline_session_id": c.baseline_session_id,
                        "current_session_id": c.current_session_id,
                        "tool_id": c.tool_id,
                        "change_type": c.change_type.value,
                        "field_changed": c.field_changed,
                        "before_summary": c.before_summary,
                        "after_summary": c.after_summary,
                        "distinction_note": c.distinction_note,
                        "detected_at": _utc(c.detected_at),
                    }
                    for c in changes
                ],
            )
