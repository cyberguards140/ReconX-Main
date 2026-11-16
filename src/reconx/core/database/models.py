import enum
import hashlib
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from reconx.core.database.base import BaseModel


class SeverityEnum(str, enum.Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"
    info = "info"


class User(BaseModel):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(50), default="viewer")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    projects: Mapped[list["Project"]] = relationship(back_populates="owner")
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    sessions: Mapped[list["Session"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    password_history: Mapped[list["PasswordHistory"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Project(BaseModel):
    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(100), index=True)
    slug: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)

    owner: Mapped["User"] = relationship(back_populates="projects")
    targets: Mapped[list["Target"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    scope_rules: Mapped[list["ScopeRule"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    scans: Mapped[list["Scan"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    reports: Mapped[list["Report"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    assets: Mapped[list["Asset"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    discoveries: Mapped[list["Discovery"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    web_origins: Mapped[list["WebOrigin"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    web_endpoints: Mapped[list["WebEndpoint"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    crawl_sessions: Mapped[list["CrawlSession"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    analysis_sessions: Mapped[list["AnalysisSession"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    security_findings: Mapped[list["SecurityFinding"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    security_indicators: Mapped[list["SecurityIndicator"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    security_candidates: Mapped[list["SecurityCandidate"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    verification_sessions: Mapped[list["VerificationSession"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    attack_paths: Mapped[list["AttackPath"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    security_relationships: Mapped[list["SecurityRelationship"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    assessment_sessions: Mapped[list["AssessmentSession"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    assessment_tasks: Mapped[list["AssessmentTask"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    workflow_definitions: Mapped[list["WorkflowDefinition"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    workflow_runs: Mapped[list["WorkflowRun"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    security_snapshots: Mapped[list["SecuritySnapshot"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    snapshot_diffs: Mapped[list["SnapshotDiff"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    change_events: Mapped[list["ChangeEvent"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    notifications: Mapped[list["Notification"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    analyst_cases: Mapped[list["AnalystCase"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    analyst_notes: Mapped[list["AnalystNote"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    dead_letter_tasks: Mapped[list["DeadLetterTask"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    security_insights: Mapped[list["SecurityInsight"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    security_hypotheses: Mapped[list["SecurityHypothesis"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    investigations: Mapped[list["Investigation"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    evidence_references: Mapped[list["EvidenceReferenceRecord"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    technology_intelligence: Mapped[list["TechnologyIntelligence"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    endpoint_intelligence: Mapped[list["EndpointIntelligence"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    parameter_intelligence: Mapped[list["ParameterIntelligence"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    authentication_contexts: Mapped[list["AuthenticationContextRecord"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    ai_requests: Mapped[list["AIRequestRecord"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    ai_usage: Mapped[list["AIUsageRecord"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    ai_audit_events: Mapped[list["AIAuditEvent"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    security_queries: Mapped[list["SecurityQueryRecord"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    copilot_sessions: Mapped[list["CopilotSession"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    program_policies: Mapped[list["ProgramPolicy"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    knowledge_objects: Mapped[list["KnowledgeObject"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    security_patterns: Mapped[list["SecurityPattern"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    knowledge_conflicts: Mapped[list["KnowledgeConflict"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    knowledge_snapshots: Mapped[list["KnowledgeSnapshot"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    campaign_plans: Mapped[list["CampaignPlanRecord"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    security_issues: Mapped[list["SecurityIssue"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    remediation_tasks: Mapped[list["RemediationTask"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    security_exceptions: Mapped[list["SecurityException"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    sla_policies: Mapped[list["SLAPolicy"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    asset_ownerships: Mapped[list["AssetOwnership"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class ScopeRule(BaseModel):
    __tablename__ = "scope_rules"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    rule_type: Mapped[str] = mapped_column(String(20), index=True)
    pattern: Mapped[str] = mapped_column(String(2048))
    normalized_pattern: Mapped[str] = mapped_column(String(2048), index=True)
    resource_type: Mapped[str] = mapped_column(String(50), index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    project: Mapped["Project"] = relationship(back_populates="scope_rules")


class Target(BaseModel):
    __tablename__ = "targets"

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True)
    target: Mapped[str] = mapped_column(String(255))
    target_type: Mapped[str] = mapped_column(String(50))
    normalized_value: Mapped[str | None] = mapped_column(
        String(2048), nullable=True, default="", index=True
    )
    in_scope: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    is_scope_rule: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    status: Mapped[str] = mapped_column(String(50), default="active")

    project: Mapped["Project"] = relationship(back_populates="targets")
    scans: Mapped[list["Scan"]] = relationship(
        back_populates="target", cascade="all, delete-orphan"
    )
    plugin_executions: Mapped[list["PluginExecution"]] = relationship(
        back_populates="target", cascade="all, delete-orphan"
    )
    discoveries: Mapped[list["Discovery"]] = relationship(
        back_populates="target", cascade="all, delete-orphan"
    )


class Scan(BaseModel):
    __tablename__ = "scans"

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True)
    target_id: Mapped[str] = mapped_column(ForeignKey("targets.id"), index=True)
    scan_type: Mapped[str] = mapped_column(String(50))
    profile: Mapped[str] = mapped_column(String(50), default="basic", index=True)
    status: Mapped[str] = mapped_column(String(50), default="pending")
    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship(back_populates="scans")
    target: Mapped["Target"] = relationship(back_populates="scans")
    findings: Mapped[list["Finding"]] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )
    targets: Mapped[list["ScanTarget"]] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )
    jobs: Mapped[list["Job"]] = relationship(back_populates="scan", cascade="all, delete-orphan")
    configuration_snapshot: Mapped[Optional["ScanConfigurationSnapshot"]] = relationship(
        back_populates="scan", uselist=False, cascade="all, delete-orphan"
    )
    audit_trail: Mapped[list["ScanAuditTrail"]] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )


class ScanTarget(BaseModel):
    __tablename__ = "scan_targets"

    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id"), index=True)
    target_id: Mapped[str] = mapped_column(ForeignKey("targets.id"), index=True)

    scan: Mapped["Scan"] = relationship(back_populates="targets")
    target: Mapped["Target"] = relationship()


class Job(BaseModel):
    __tablename__ = "jobs"

    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id"), index=True)
    tool_id: Mapped[str] = mapped_column(String(100), index=True)
    status: Mapped[str] = mapped_column(String(20), default="QUEUED", index=True)
    priority: Mapped[int] = mapped_column(Integer, default=100)
    worker_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    exit_code: Mapped[int | None] = mapped_column(nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    execution_mode: Mapped[str] = mapped_column(
        String(50), default="native", server_default="native"
    )
    capability_level: Mapped[str] = mapped_column(String(50), default="full", server_default="full")
    fallback_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    scan: Mapped["Scan"] = relationship(back_populates="jobs")
    execution_provenance: Mapped[Optional["JobExecutionProvenance"]] = relationship(
        back_populates="job", uselist=False, cascade="all, delete-orphan"
    )


class ScanConfigurationSnapshot(BaseModel):
    __tablename__ = "scan_configuration_snapshots"

    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id"), unique=True, index=True)
    schema_version: Mapped[str] = mapped_column(String(20), default="1.0.0")
    fingerprint_sha256: Mapped[str] = mapped_column(String(64), index=True)
    target: Mapped[str] = mapped_column(String(255))
    target_scope_json: Mapped[str] = mapped_column(Text)
    tools_inventory_json: Mapped[str] = mapped_column(Text)
    tool_versions_json: Mapped[str] = mapped_column(Text)
    nuclei_metadata_json: Mapped[str] = mapped_column(Text)
    wordlist_metadata_json: Mapped[str] = mapped_column(Text)
    limits_and_concurrency_json: Mapped[str] = mapped_column(Text)
    validation_reporting_json: Mapped[str] = mapped_column(Text)
    effective_settings_json: Mapped[str] = mapped_column(Text)
    is_immutable: Mapped[bool] = mapped_column(Boolean, default=True)
    created_by: Mapped[str] = mapped_column(String(100), default="operator")

    scan: Mapped["Scan"] = relationship(back_populates="configuration_snapshot")


class JobExecutionProvenance(BaseModel):
    __tablename__ = "job_execution_provenance"

    job_id: Mapped[str] = mapped_column(ForeignKey("jobs.id"), unique=True, index=True)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id"), index=True)
    tool_id: Mapped[str] = mapped_column(String(100), index=True)
    tool_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    execution_mode: Mapped[str] = mapped_column(String(50), default="native")
    config_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    command_executed: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    exit_status: Mapped[str] = mapped_column(String(50), default="COMPLETED", index=True)
    exit_code: Mapped[int | None] = mapped_column(nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_output_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_output_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    raw_output_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_truncated: Mapped[bool] = mapped_column(Boolean, default=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)

    job: Mapped["Job"] = relationship(back_populates="execution_provenance")
    scan: Mapped["Scan"] = relationship()


class ScanAuditTrail(BaseModel):
    __tablename__ = "scan_audit_trail"

    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id"), index=True)
    event_type: Mapped[str] = mapped_column(String(100), index=True)
    actor: Mapped[str] = mapped_column(String(100), default="system")
    target_object_id: Mapped[str] = mapped_column(String(100), index=True)
    target_object_type: Mapped[str] = mapped_column(String(50))
    action_details_json: Mapped[str] = mapped_column(Text, default="{}")
    event_hash: Mapped[str] = mapped_column(String(64), index=True)
    previous_event_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_tamper_evident: Mapped[bool] = mapped_column(Boolean, default=True)

    scan: Mapped["Scan"] = relationship(back_populates="audit_trail")


class Finding(BaseModel):
    __tablename__ = "findings"

    scan_id: Mapped[str] = mapped_column(ForeignKey("scans.id"), index=True)
    severity: Mapped[SeverityEnum] = mapped_column(Enum(SeverityEnum), index=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)

    scan: Mapped["Scan"] = relationship(back_populates="findings")


class Asset(BaseModel):
    __tablename__ = "assets"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    asset_type: Mapped[str] = mapped_column(String(50), index=True)
    value: Mapped[str] = mapped_column(String(2048))
    normalized_value: Mapped[str] = mapped_column(String(2048), default="", index=True)
    scope_status: Mapped[str] = mapped_column(String(20), default="UNKNOWN", index=True)
    scope_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    scope_rule_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(30), default="DISCOVERED", index=True)
    confidence: Mapped[str] = mapped_column(String(20), default="UNKNOWN", index=True)
    source: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_type: Mapped[str] = mapped_column(String(30), default="MANUAL", index=True)
    source_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship(back_populates="assets")


class Report(BaseModel):
    __tablename__ = "reports"

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True)
    report_type: Mapped[str] = mapped_column(String(50))
    file_path: Mapped[str] = mapped_column(String(500))
    generated_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))

    project: Mapped["Project"] = relationship(back_populates="reports")


class PluginExecution(BaseModel):
    __tablename__ = "plugin_executions"

    plugin_name: Mapped[str] = mapped_column(String(100), index=True)
    target_id: Mapped[str] = mapped_column(ForeignKey("targets.id"), index=True)
    status: Mapped[str] = mapped_column(String(50), default="running")
    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(nullable=True)
    output: Mapped[str | None] = mapped_column(Text, nullable=True)

    target: Mapped["Target"] = relationship(back_populates="plugin_executions")


class RefreshToken(BaseModel):
    __tablename__ = "refresh_tokens"

    token_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    issued_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))
    expires_at: Mapped[datetime] = mapped_column()
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped["User"] = relationship(back_populates="refresh_tokens")


class Session(BaseModel):
    __tablename__ = "sessions"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    session_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    ip_address: Mapped[str | None] = mapped_column(String(50), nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    login_time: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))
    logout_time: Mapped[datetime | None] = mapped_column(nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    user: Mapped["User"] = relationship(back_populates="sessions")


class AuditLog(BaseModel):
    __tablename__ = "audit_logs"

    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), index=True, nullable=True)
    action: Mapped[str] = mapped_column(String(100), index=True)
    resource: Mapped[str | None] = mapped_column(String(255), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))
    ip_address: Mapped[str | None] = mapped_column(String(50), nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)

    user: Mapped[Optional["User"]] = relationship(back_populates="audit_logs")


class PasswordHistory(BaseModel):
    __tablename__ = "password_history"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    password_hash: Mapped[str] = mapped_column(String(255))

    user: Mapped["User"] = relationship(back_populates="password_history")


class LoginAttempt(BaseModel):
    __tablename__ = "login_attempts"

    username: Mapped[str] = mapped_column(String(255), index=True)
    ip_address: Mapped[str] = mapped_column(String(50))
    timestamp: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))
    successful: Mapped[bool] = mapped_column(Boolean)


class WorkflowExecution(BaseModel):
    __tablename__ = "workflow_executions"

    workflow_name: Mapped[str] = mapped_column(String(100), index=True)
    status: Mapped[str] = mapped_column(String(50), default="PENDING")
    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(nullable=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    target: Mapped[str] = mapped_column(String(255), index=True)
    result_summary: Mapped[str | None] = mapped_column(Text, nullable=True)


class AssetRelationship(BaseModel):
    __tablename__ = "asset_relationships"

    parent_asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"), index=True)
    child_asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"), index=True)
    relationship_type: Mapped[str] = mapped_column(String(50))

    parent_asset: Mapped["Asset"] = relationship("Asset", foreign_keys=[parent_asset_id])
    child_asset: Mapped["Asset"] = relationship("Asset", foreign_keys=[child_asset_id])


class AssetHistory(BaseModel):
    __tablename__ = "asset_history"

    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"), index=True)
    timestamp: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))
    event: Mapped[str] = mapped_column(String(255))

    asset: Mapped["Asset"] = relationship("Asset", foreign_keys=[asset_id])


class AssetTag(BaseModel):
    __tablename__ = "asset_tags"

    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"), index=True)
    tag: Mapped[str] = mapped_column(String(50), index=True)

    asset: Mapped["Asset"] = relationship("Asset", foreign_keys=[asset_id])


class IntelligenceRecord(BaseModel):
    __tablename__ = "intelligence_records"

    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"), index=True)
    source: Mapped[str] = mapped_column(String(100))
    data: Mapped[str] = mapped_column(Text)
    confidence: Mapped[int] = mapped_column(default=100)

    asset: Mapped["Asset"] = relationship("Asset", foreign_keys=[asset_id])


class ScheduledReport(BaseModel):
    __tablename__ = "scheduled_reports"

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True)
    report_type: Mapped[str] = mapped_column(String(50))
    frequency: Mapped[str] = mapped_column(String(50))
    last_run: Mapped[datetime | None] = mapped_column(nullable=True)
    next_run: Mapped[datetime | None] = mapped_column(nullable=True)


class DashboardSnapshot(BaseModel):
    __tablename__ = "dashboard_snapshots"

    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True)
    timestamp: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))
    metrics_json: Mapped[str] = mapped_column(Text)


class Discovery(BaseModel):
    __tablename__ = "discoveries"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    target_id: Mapped[str] = mapped_column(ForeignKey("targets.id", ondelete="CASCADE"), index=True)
    profile: Mapped[str] = mapped_column(String(32), default="BASIC", index=True)
    status: Mapped[str] = mapped_column(String(32), default="CREATED", index=True)
    dry_run: Mapped[bool] = mapped_column(Boolean, default=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship(back_populates="discoveries")
    target: Mapped["Target"] = relationship(back_populates="discoveries")
    tasks: Mapped[list["DiscoveryTask"]] = relationship(
        back_populates="discovery", cascade="all, delete-orphan"
    )
    observations: Mapped[list["DiscoveryObservation"]] = relationship(
        back_populates="discovery", cascade="all, delete-orphan"
    )
    events: Mapped[list["DiscoveryEvent"]] = relationship(
        back_populates="discovery", cascade="all, delete-orphan"
    )


class DiscoveryTask(BaseModel):
    __tablename__ = "discovery_tasks"

    discovery_id: Mapped[str] = mapped_column(
        ForeignKey("discoveries.id", ondelete="CASCADE"), index=True
    )
    provider_name: Mapped[str] = mapped_column(String(64), index=True)
    stage: Mapped[str] = mapped_column(String(32), index=True)
    status: Mapped[str] = mapped_column(String(32), default="QUEUED", index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    raw_output_ref: Mapped[str | None] = mapped_column(String(512), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    stats_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    discovery: Mapped["Discovery"] = relationship(back_populates="tasks")
    observations: Mapped[list["DiscoveryObservation"]] = relationship(
        back_populates="task", cascade="all, delete-orphan"
    )


class DiscoveryObservation(BaseModel):
    __tablename__ = "discovery_observations"

    discovery_id: Mapped[str] = mapped_column(
        ForeignKey("discoveries.id", ondelete="CASCADE"), index=True
    )
    task_id: Mapped[str | None] = mapped_column(
        ForeignKey("discovery_tasks.id", ondelete="CASCADE"), nullable=True, index=True
    )
    asset_id: Mapped[str | None] = mapped_column(
        ForeignKey("assets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    observation_type: Mapped[str] = mapped_column(String(64), index=True)
    raw_data_json: Mapped[str] = mapped_column(Text)

    discovery: Mapped["Discovery"] = relationship(back_populates="observations")
    task: Mapped["DiscoveryTask | None"] = relationship(back_populates="observations")
    asset: Mapped["Asset | None"] = relationship("Asset")


class DiscoveryEvent(BaseModel):
    __tablename__ = "discovery_events"

    discovery_id: Mapped[str] = mapped_column(
        ForeignKey("discoveries.id", ondelete="CASCADE"), index=True
    )
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    payload_json: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    discovery: Mapped["Discovery"] = relationship(back_populates="events")


class WebOrigin(BaseModel):
    __tablename__ = "web_origins"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    asset_id: Mapped[str | None] = mapped_column(
        ForeignKey("assets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    scheme: Mapped[str] = mapped_column(String(16))
    hostname: Mapped[str] = mapped_column(String(255), index=True)
    port: Mapped[int] = mapped_column(Integer)
    origin: Mapped[str] = mapped_column(String(512), index=True)

    __table_args__ = (
        UniqueConstraint("project_id", "origin", name="uq_web_origins_project_origin"),
    )

    project: Mapped["Project"] = relationship(back_populates="web_origins")
    asset: Mapped["Asset | None"] = relationship("Asset")
    endpoints: Mapped[list["WebEndpoint"]] = relationship(
        back_populates="web_origin", cascade="all, delete-orphan"
    )
    javascript_assets: Mapped[list["WebJavaScript"]] = relationship(
        back_populates="web_origin", cascade="all, delete-orphan"
    )
    crawl_sessions: Mapped[list["CrawlSession"]] = relationship(
        back_populates="web_origin", cascade="all, delete-orphan"
    )


class WebEndpoint(BaseModel):
    __tablename__ = "web_endpoints"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    origin_id: Mapped[str] = mapped_column(
        ForeignKey("web_origins.id", ondelete="CASCADE"), index=True
    )
    method: Mapped[str] = mapped_column(String(16), default="GET", index=True)
    path: Mapped[str] = mapped_column(Text)
    normalized_url: Mapped[str] = mapped_column(Text, index=True)
    content_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    auth_indication: Mapped[str | None] = mapped_column(String(64), nullable=True)
    source: Mapped[str] = mapped_column(String(64), default="CRAWL")
    confidence: Mapped[str] = mapped_column(String(32), default="CONFIRMED")
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (
        UniqueConstraint(
            "project_id", "method", "normalized_url", name="uq_web_endpoints_project_method_url"
        ),
    )

    project: Mapped["Project"] = relationship(back_populates="web_endpoints")
    web_origin: Mapped["WebOrigin"] = relationship(back_populates="endpoints")
    parameters: Mapped[list["WebParameter"]] = relationship(
        back_populates="endpoint", cascade="all, delete-orphan"
    )
    forms: Mapped[list["WebForm"]] = relationship(
        back_populates="endpoint", cascade="all, delete-orphan"
    )
    observations: Mapped[list["HTTPObservation"]] = relationship(
        back_populates="endpoint", cascade="all, delete-orphan"
    )

    @property
    def canonical_url(self) -> str:
        return self.normalized_url

    @canonical_url.setter
    def canonical_url(self, value: str) -> None:
        self.normalized_url = value


class WebParameter(BaseModel):
    __tablename__ = "web_parameters"

    endpoint_id: Mapped[str] = mapped_column(
        ForeignKey("web_endpoints.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255), index=True)
    param_type: Mapped[str] = mapped_column(String(32), index=True)
    value_present: Mapped[bool] = mapped_column(Boolean, default=False)
    sample_value_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_sensitive: Mapped[bool] = mapped_column(Boolean, default=False)

    __table_args__ = (
        UniqueConstraint(
            "endpoint_id", "name", "param_type", name="uq_web_parameters_endpoint_name_type"
        ),
    )

    endpoint: Mapped["WebEndpoint"] = relationship(back_populates="parameters")


class WebForm(BaseModel):
    __tablename__ = "web_forms"

    endpoint_id: Mapped[str] = mapped_column(
        ForeignKey("web_endpoints.id", ondelete="CASCADE"), index=True
    )
    action: Mapped[str] = mapped_column(String(2048))
    method: Mapped[str] = mapped_column(String(16), default="POST")
    enctype: Mapped[str] = mapped_column(String(128), default="application/x-www-form-urlencoded")
    inputs_json: Mapped[str] = mapped_column(Text, default="[]")

    endpoint: Mapped["WebEndpoint"] = relationship(back_populates="forms")


class WebJavaScript(BaseModel):
    __tablename__ = "web_javascript"

    origin_id: Mapped[str] = mapped_column(
        ForeignKey("web_origins.id", ondelete="CASCADE"), index=True
    )
    url: Mapped[str] = mapped_column(String(2048), index=True)
    hash: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    source_map_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    endpoints_discovered_json: Mapped[str] = mapped_column(Text, default="[]")
    params_discovered_json: Mapped[str] = mapped_column(Text, default="[]")
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    __table_args__ = (UniqueConstraint("origin_id", "url", name="uq_web_javascript_origin_url"),)

    web_origin: Mapped["WebOrigin"] = relationship(back_populates="javascript_assets")


class CrawlSession(BaseModel):
    __tablename__ = "crawl_sessions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    origin_id: Mapped[str] = mapped_column(
        ForeignKey("web_origins.id", ondelete="CASCADE"), index=True
    )
    profile: Mapped[str] = mapped_column(String(32), default="STANDARD")
    max_depth: Mapped[int] = mapped_column(Integer, default=3)
    max_pages: Mapped[int] = mapped_column(Integer, default=100)
    status: Mapped[str] = mapped_column(String(32), default="CREATED", index=True)
    pages_crawled: Mapped[int] = mapped_column(Integer, default=0)
    urls_discovered: Mapped[int] = mapped_column(Integer, default=0)
    urls_blocked: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    summary_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped["Project"] = relationship(back_populates="crawl_sessions")
    web_origin: Mapped["WebOrigin"] = relationship(back_populates="crawl_sessions")
    tasks: Mapped[list["CrawlTask"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )
    observations: Mapped[list["HTTPObservation"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class CrawlTask(BaseModel):
    __tablename__ = "crawl_tasks"

    crawl_session_id: Mapped[str] = mapped_column(
        ForeignKey("crawl_sessions.id", ondelete="CASCADE"), index=True
    )
    url: Mapped[str] = mapped_column(String(2048))
    depth: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="QUEUED", index=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    session: Mapped["CrawlSession"] = relationship(back_populates="tasks")


class HTTPObservation(BaseModel):
    __tablename__ = "http_observations"

    crawl_session_id: Mapped[str | None] = mapped_column(
        ForeignKey("crawl_sessions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    endpoint_id: Mapped[str | None] = mapped_column(
        ForeignKey("web_endpoints.id", ondelete="CASCADE"), nullable=True, index=True
    )
    request_method: Mapped[str] = mapped_column(String(16), default="GET")
    url: Mapped[str] = mapped_column(String(2048))
    status_code: Mapped[int] = mapped_column(Integer)
    content_type: Mapped[str | None] = mapped_column(String(128), nullable=True)
    response_length: Mapped[int] = mapped_column(Integer, default=0)
    response_time_ms: Mapped[float] = mapped_column(Float, default=0.0)
    headers_json: Mapped[str] = mapped_column(Text, default="{}")
    body_sample: Mapped[str | None] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    session: Mapped["CrawlSession | None"] = relationship(back_populates="observations")
    endpoint: Mapped["WebEndpoint | None"] = relationship(back_populates="observations")


class AnalysisSession(BaseModel):
    __tablename__ = "analysis_sessions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    profile: Mapped[str] = mapped_column(String(32), default="PASSIVE", index=True)
    status: Mapped[str] = mapped_column(String(32), default="CREATED", index=True)
    rules_enabled_json: Mapped[str] = mapped_column(Text, default="[]")
    summary_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped["Project"] = relationship(back_populates="analysis_sessions")
    findings: Mapped[list["SecurityFinding"]] = relationship(back_populates="analysis_session")
    indicators: Mapped[list["SecurityIndicator"]] = relationship(
        back_populates="analysis_session", cascade="all, delete-orphan"
    )
    candidates: Mapped[list["SecurityCandidate"]] = relationship(
        back_populates="analysis_session", cascade="all, delete-orphan"
    )
    verifications: Mapped[list["SecurityVerification"]] = relationship(
        back_populates="analysis_session", cascade="all, delete-orphan"
    )


class SecurityFinding(BaseModel):
    __tablename__ = "security_findings"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    analysis_id: Mapped[str | None] = mapped_column(
        ForeignKey("analysis_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    rule_id: Mapped[str] = mapped_column(String(100), index=True)
    title: Mapped[str] = mapped_column(String(255))
    summary: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(50), index=True)
    severity: Mapped[str] = mapped_column(String(20), default="INFO", index=True)
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    status: Mapped[str] = mapped_column(String(30), default="DISCOVERED", index=True)
    affected_origin: Mapped[str] = mapped_column(String(2048), default="")
    affected_endpoint: Mapped[str] = mapped_column(String(2048), default="")
    http_method: Mapped[str] = mapped_column(String(16), default="GET")
    parameter: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str] = mapped_column(Text, default="")
    evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    impact: Mapped[str] = mapped_column(Text, default="")
    manual_verification: Mapped[str] = mapped_column(Text, default="")
    remediation_guidance: Mapped[str] = mapped_column(Text, default="")
    fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    suppressed: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    __table_args__ = (
        UniqueConstraint(
            "project_id", "fingerprint", name="uq_security_findings_project_fingerprint"
        ),
    )

    project: Mapped["Project"] = relationship(back_populates="security_findings")
    analysis_session: Mapped["AnalysisSession | None"] = relationship(back_populates="findings")
    evidence_items: Mapped[list["SecurityEvidence"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )
    candidates: Mapped[list["SecurityCandidate"]] = relationship(back_populates="finding")
    confidence_history: Mapped[list["ConfidenceHistory"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )
    verification_history: Mapped[list["FindingVerificationHistory"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )
    verification_plans: Mapped[list["VerificationPlan"]] = relationship(back_populates="finding")


class SecurityIndicator(BaseModel):
    __tablename__ = "security_indicators"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    analysis_id: Mapped[str] = mapped_column(
        ForeignKey("analysis_sessions.id", ondelete="CASCADE"), index=True
    )
    rule_id: Mapped[str] = mapped_column(String(100), index=True)
    endpoint_id: Mapped[str | None] = mapped_column(
        ForeignKey("web_endpoints.id", ondelete="SET NULL"), nullable=True, index=True
    )
    parameter_id: Mapped[str | None] = mapped_column(
        ForeignKey("web_parameters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    indicator_type: Mapped[str] = mapped_column(String(50), index=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    evidence_json: Mapped[str] = mapped_column(Text, default="{}")
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM")

    project: Mapped["Project"] = relationship(back_populates="security_indicators")
    analysis_session: Mapped["AnalysisSession"] = relationship(back_populates="indicators")
    endpoint: Mapped["WebEndpoint | None"] = relationship()
    parameter: Mapped["WebParameter | None"] = relationship()


class SecurityCandidate(BaseModel):
    __tablename__ = "security_candidates"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    analysis_id: Mapped[str] = mapped_column(
        ForeignKey("analysis_sessions.id", ondelete="CASCADE"), index=True
    )
    rule_id: Mapped[str] = mapped_column(String(100), index=True)
    finding_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_findings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(String(30), default="PENDING", index=True)
    hypothesis: Mapped[str] = mapped_column(Text)
    verification_strategy: Mapped[str] = mapped_column(Text)
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM")

    project: Mapped["Project"] = relationship(back_populates="security_candidates")
    analysis_session: Mapped["AnalysisSession"] = relationship(back_populates="candidates")
    finding: Mapped["SecurityFinding | None"] = relationship(back_populates="candidates")
    verifications: Mapped[list["SecurityVerification"]] = relationship(back_populates="candidate")
    evidence_items: Mapped[list["SecurityEvidence"]] = relationship(
        back_populates="candidate", cascade="all, delete-orphan"
    )
    verification_plans: Mapped[list["VerificationPlan"]] = relationship(
        back_populates="candidate", cascade="all, delete-orphan"
    )


class SecurityVerification(BaseModel):
    __tablename__ = "security_verifications"

    analysis_id: Mapped[str] = mapped_column(
        ForeignKey("analysis_sessions.id", ondelete="CASCADE"), index=True
    )
    candidate_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_candidates.id", ondelete="SET NULL"), nullable=True, index=True
    )
    request_url: Mapped[str] = mapped_column(String(2048))
    method: Mapped[str] = mapped_column(String(16), default="GET")
    verification_type: Mapped[str] = mapped_column(String(50))
    outcome: Mapped[str] = mapped_column(String(30), default="INCONCLUSIVE", index=True)
    evidence_summary: Mapped[str] = mapped_column(Text)
    response_status: Mapped[int | None] = mapped_column(Integer, nullable=True)

    analysis_session: Mapped["AnalysisSession"] = relationship(back_populates="verifications")
    candidate: Mapped["SecurityCandidate | None"] = relationship(back_populates="verifications")


class SecurityEvidence(BaseModel):
    __tablename__ = "security_evidence"

    finding_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_findings.id", ondelete="CASCADE"), nullable=True, index=True
    )
    candidate_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_candidates.id", ondelete="CASCADE"), nullable=True, index=True
    )
    evidence_type: Mapped[str] = mapped_column(String(50), index=True)
    source: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    sanitized_content: Mapped[str] = mapped_column(Text)
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    finding: Mapped["SecurityFinding | None"] = relationship(back_populates="evidence_items")
    candidate: Mapped["SecurityCandidate | None"] = relationship(back_populates="evidence_items")


class VerificationSession(BaseModel):
    __tablename__ = "verification_sessions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    analysis_id: Mapped[str | None] = mapped_column(
        ForeignKey("analysis_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    profile: Mapped[str] = mapped_column(String(32), default="SAFE_ACTIVE")
    status: Mapped[str] = mapped_column(String(32), default="CREATED", index=True)
    dry_run: Mapped[bool] = mapped_column(Boolean, default=False)
    policy_json: Mapped[str] = mapped_column(Text, default="{}")
    candidates_total: Mapped[int] = mapped_column(Integer, default=0)
    plans_total: Mapped[int] = mapped_column(Integer, default=0)
    verified_count: Mapped[int] = mapped_column(Integer, default=0)
    confirmed_count: Mapped[int] = mapped_column(Integer, default=0)
    inconclusive_count: Mapped[int] = mapped_column(Integer, default=0)
    rejected_count: Mapped[int] = mapped_column(Integer, default=0)
    blocked_count: Mapped[int] = mapped_column(Integer, default=0)
    requests_sent: Mapped[int] = mapped_column(Integer, default=0)
    summary_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped["Project"] = relationship(back_populates="verification_sessions")
    plans: Mapped[list["VerificationPlan"]] = relationship(
        back_populates="verification_session", cascade="all, delete-orphan"
    )


class VerificationPlan(BaseModel):
    __tablename__ = "verification_plans"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    session_id: Mapped[str] = mapped_column(
        ForeignKey("verification_sessions.id", ondelete="CASCADE"), index=True
    )
    candidate_id: Mapped[str] = mapped_column(
        ForeignKey("security_candidates.id", ondelete="CASCADE"), index=True
    )
    finding_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_findings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    rule_id: Mapped[str] = mapped_column(String(100), index=True)
    verification_type: Mapped[str] = mapped_column(String(50), index=True)
    status: Mapped[str] = mapped_column(String(30), default="PLANNED", index=True)
    approval_status: Mapped[str] = mapped_column(String(30), default="AUTO_ALLOWED", index=True)
    risk_level: Mapped[str] = mapped_column(String(20), default="LOW")
    estimated_requests: Mapped[int] = mapped_column(Integer, default=1)
    required_requests_json: Mapped[str] = mapped_column(Text, default="[]")
    expected_observation: Mapped[str] = mapped_column(Text, default="")
    stop_conditions_json: Mapped[str] = mapped_column(Text, default="[]")
    auth_requirements_json: Mapped[str] = mapped_column(Text, default="{}")

    verification_session: Mapped["VerificationSession"] = relationship(back_populates="plans")
    candidate: Mapped["SecurityCandidate"] = relationship(back_populates="verification_plans")
    finding: Mapped["SecurityFinding | None"] = relationship(back_populates="verification_plans")
    requests: Mapped[list["VerificationRequest"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan"
    )
    results: Mapped[list["VerificationResult"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan"
    )
    approvals: Mapped[list["VerificationApproval"]] = relationship(
        back_populates="plan", cascade="all, delete-orphan"
    )


class VerificationRequest(BaseModel):
    __tablename__ = "verification_requests"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    plan_id: Mapped[str] = mapped_column(
        ForeignKey("verification_plans.id", ondelete="CASCADE"), index=True
    )
    candidate_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    step_index: Mapped[int] = mapped_column(Integer, default=0)
    request_id: Mapped[str] = mapped_column(String(64), index=True)
    origin: Mapped[str] = mapped_column(String(2048))
    method: Mapped[str] = mapped_column(String(16), default="GET")
    path: Mapped[str] = mapped_column(String(2048))
    query_json: Mapped[str] = mapped_column(Text, default="{}")
    headers_json: Mapped[str] = mapped_column(Text, default="{}")
    body: Mapped[str | None] = mapped_column(Text, nullable=True)
    auth_context_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    verification_type: Mapped[str] = mapped_column(String(50))
    is_baseline: Mapped[bool] = mapped_column(Boolean, default=False)
    mutation_type: Mapped[str] = mapped_column(String(50), default="NONE")
    expected_behavior: Mapped[str] = mapped_column(Text, default="")
    stop_conditions_json: Mapped[str] = mapped_column(Text, default="[]")

    plan: Mapped["VerificationPlan"] = relationship(back_populates="requests")


class VerificationResult(BaseModel):
    __tablename__ = "verification_results"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    plan_id: Mapped[str] = mapped_column(
        ForeignKey("verification_plans.id", ondelete="CASCADE"), index=True
    )
    request_id: Mapped[str | None] = mapped_column(
        ForeignKey("verification_requests.id", ondelete="CASCADE"), nullable=True, index=True
    )
    response_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    response_headers_json: Mapped[str] = mapped_column(Text, default="{}")
    response_body_sample: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_size: Mapped[int] = mapped_column(Integer, default=0)
    elapsed_ms: Mapped[float] = mapped_column(Float, default=0.0)
    diff_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    outcome: Mapped[str] = mapped_column(String(30), default="INCONCLUSIVE", index=True)
    evidence_summary: Mapped[str] = mapped_column(Text, default="")
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    plan: Mapped["VerificationPlan"] = relationship(back_populates="results")


class VerificationApproval(BaseModel):
    __tablename__ = "verification_approvals"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    plan_id: Mapped[str] = mapped_column(
        ForeignKey("verification_plans.id", ondelete="CASCADE"), index=True
    )
    candidate_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    operator_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(String(30), default="PENDING", index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    scope_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    plan: Mapped["VerificationPlan"] = relationship(back_populates="approvals")


class VerificationAttempt(BaseModel):
    __tablename__ = "verification_attempts"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    candidate_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    finding_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    request_id: Mapped[str] = mapped_column(String(64), index=True)
    verification_type: Mapped[str] = mapped_column(String(50))
    target_url: Mapped[str] = mapped_column(String(2048))
    http_method: Mapped[str] = mapped_column(String(16), default="GET")
    baseline_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    test_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    outcome: Mapped[str] = mapped_column(String(32), default="INCONCLUSIVE", index=True)
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    evidence_summary: Mapped[str] = mapped_column(Text, default="")
    diff_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    duration_ms: Mapped[float] = mapped_column(Float, default=0.0)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)


class GroundTruthRecord(BaseModel):
    __tablename__ = "ground_truth_records"

    target: Mapped[str] = mapped_column(String(255), index=True)
    endpoint: Mapped[str] = mapped_column(String(1024))
    http_method: Mapped[str] = mapped_column(String(16), default="GET")
    parameter: Mapped[str | None] = mapped_column(String(255), nullable=True)
    vulnerability_class: Mapped[str] = mapped_column(String(64), index=True)
    expected_classification: Mapped[str] = mapped_column(String(32))
    is_vulnerable: Mapped[bool] = mapped_column(Boolean, default=True)
    description: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class DetectionAccuracyMetric(BaseModel):
    __tablename__ = "detection_accuracy_metrics"

    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    vulnerability_class: Mapped[str] = mapped_column(String(64), index=True)
    tp: Mapped[int] = mapped_column(Integer, default=0)
    fp: Mapped[int] = mapped_column(Integer, default=0)
    tn: Mapped[int] = mapped_column(Integer, default=0)
    fn: Mapped[int] = mapped_column(Integer, default=0)
    inc: Mapped[int] = mapped_column(Integer, default=0)
    not_tested: Mapped[int] = mapped_column(Integer, default=0)
    precision_score: Mapped[float] = mapped_column(Float, default=0.0)
    recall_score: Mapped[float] = mapped_column(Float, default=0.0)
    f1_score: Mapped[float] = mapped_column(Float, default=0.0)
    fpr_score: Mapped[float] = mapped_column(Float, default=0.0)
    fnr_score: Mapped[float] = mapped_column(Float, default=0.0)
    coverage_score: Mapped[float] = mapped_column(Float, default=0.0)
    verification_rate: Mapped[float] = mapped_column(Float, default=0.0)
    summary_json: Mapped[str] = mapped_column(Text, default="{}")


class CanonicalVulnerability(BaseModel):
    __tablename__ = "canonical_vulnerabilities"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    canonical_fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    title: Mapped[str] = mapped_column(String(255))
    vulnerability_class: Mapped[str] = mapped_column(String(64), index=True)
    asset: Mapped[str] = mapped_column(String(255))
    endpoint: Mapped[str] = mapped_column(String(2048))
    parameter: Mapped[str | None] = mapped_column(String(255), nullable=True)
    location: Mapped[str] = mapped_column(String(50), default="QUERY")
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    status: Mapped[str] = mapped_column(String(30), default="NEW", index=True)
    primary_finding_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    suppression_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    observations_json: Mapped[str] = mapped_column(Text, default="[]")
    verification_attempts_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class EvidenceNode(BaseModel):
    __tablename__ = "evidence_nodes"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    node_type: Mapped[str] = mapped_column(String(32), index=True)
    identifier: Mapped[str] = mapped_column(String(255), index=True)
    label: Mapped[str] = mapped_column(String(255))
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class EvidenceEdge(BaseModel):
    __tablename__ = "evidence_edges"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    source_node_id: Mapped[str] = mapped_column(String(36), index=True)
    target_node_id: Mapped[str] = mapped_column(String(36), index=True)
    edge_type: Mapped[str] = mapped_column(String(32), index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class TriageAuditRecord(BaseModel):
    __tablename__ = "triage_audit_records"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    canonical_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    finding_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(32), index=True)
    reason: Mapped[str] = mapped_column(String(255))
    actor: Mapped[str] = mapped_column(String(64), default="HORIZON_CORRELATION_ENGINE")
    details_json: Mapped[str] = mapped_column(Text, default="{}")


class Application(BaseModel):
    __tablename__ = "applications"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    base_url: Mapped[str] = mapped_column(String(2048))
    app_type: Mapped[str] = mapped_column(String(50), default="REST")
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class ApplicationAsset(BaseModel):
    __tablename__ = "application_assets"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    application_id: Mapped[str] = mapped_column(String(36), index=True)
    host: Mapped[str] = mapped_column(String(255), index=True)
    port: Mapped[int] = mapped_column(Integer, default=443)
    service: Mapped[str] = mapped_column(String(50), default="https")
    role: Mapped[str] = mapped_column(String(50), default="PRIMARY")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class ApiSpecification(BaseModel):
    __tablename__ = "api_specifications"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    application_id: Mapped[str] = mapped_column(String(36), index=True)
    spec_type: Mapped[str] = mapped_column(String(50), default="OPENAPI")
    version: Mapped[str] = mapped_column(String(32), default="3.0.0")
    source_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    title: Mapped[str] = mapped_column(String(255))
    raw_spec: Mapped[str] = mapped_column(Text)
    parsed_summary_json: Mapped[str] = mapped_column(Text, default="{}")


class ApiOperation(BaseModel):
    __tablename__ = "api_operations"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    application_id: Mapped[str] = mapped_column(String(36), index=True)
    spec_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    operation_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    path: Mapped[str] = mapped_column(String(2048), index=True)
    http_method: Mapped[str] = mapped_column(String(10), index=True)
    summary: Mapped[str | None] = mapped_column(String(512), nullable=True)
    parameters_schema_json: Mapped[str] = mapped_column(Text, default="[]")
    request_body_schema_json: Mapped[str] = mapped_column(Text, default="{}")
    response_schema_json: Mapped[str] = mapped_column(Text, default="{}")
    auth_scopes_json: Mapped[str] = mapped_column(Text, default="[]")
    is_observed: Mapped[bool] = mapped_column(Boolean, default=True)
    deprecated: Mapped[bool] = mapped_column(Boolean, default=False)


class AppAuthenticationContext(BaseModel):
    __tablename__ = "app_authentication_contexts"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    application_id: Mapped[str] = mapped_column(String(36), index=True)
    context_type: Mapped[str] = mapped_column(String(32), default="UNAUTHENTICATED", index=True)
    role_name: Mapped[str] = mapped_column(String(64), default="anonymous")
    header_template_json: Mapped[str] = mapped_column(Text, default="{}")
    session_state_json: Mapped[str] = mapped_column(Text, default="{}")
    description: Mapped[str | None] = mapped_column(String(512), nullable=True)


class ResourceRelationship(BaseModel):
    __tablename__ = "resource_relationships"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    application_id: Mapped[str] = mapped_column(String(36), index=True)
    source_resource_type: Mapped[str] = mapped_column(String(64), index=True)
    source_identifier: Mapped[str] = mapped_column(String(255), index=True)
    target_resource_type: Mapped[str] = mapped_column(String(64), index=True)
    target_identifier: Mapped[str] = mapped_column(String(255), index=True)
    relationship_type: Mapped[str] = mapped_column(String(32), default="REFERENCES", index=True)
    evidence_json: Mapped[str] = mapped_column(Text, default="{}")


class EndpointRelationship(BaseModel):
    __tablename__ = "endpoint_relationships"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    application_id: Mapped[str] = mapped_column(String(36), index=True)
    source_endpoint: Mapped[str] = mapped_column(String(2048), index=True)
    source_method: Mapped[str] = mapped_column(String(10), default="GET")
    target_endpoint: Mapped[str] = mapped_column(String(2048), index=True)
    target_method: Mapped[str] = mapped_column(String(10), default="GET")
    relationship_type: Mapped[str] = mapped_column(String(32), default="PRODUCES_PARAM", index=True)
    parameter_mapping_json: Mapped[str] = mapped_column(Text, default="{}")


class AuthorizationObservation(BaseModel):
    __tablename__ = "authorization_observations"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    application_id: Mapped[str] = mapped_column(String(36), index=True)
    endpoint: Mapped[str] = mapped_column(String(2048), index=True)
    http_method: Mapped[str] = mapped_column(String(10), default="GET")
    resource_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    context_a: Mapped[str] = mapped_column(String(32))
    status_a: Mapped[int] = mapped_column(Integer)
    context_b: Mapped[str] = mapped_column(String(32))
    status_b: Mapped[int] = mapped_column(Integer)
    observation_type: Mapped[str] = mapped_column(String(64), index=True)
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    evidence_json: Mapped[str] = mapped_column(Text, default="{}")


class WorkflowObservation(BaseModel):
    __tablename__ = "workflow_observations"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    application_id: Mapped[str] = mapped_column(String(36), index=True)
    workflow_name: Mapped[str] = mapped_column(String(128), index=True)
    step_sequence_json: Mapped[str] = mapped_column(Text, default="[]")
    transition_state: Mapped[str] = mapped_column(String(64), default="VALID")
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False)
    anomaly_type: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    evidence_json: Mapped[str] = mapped_column(Text, default="{}")


# ---------------------------------------------------------------------------
# Phase 56: Attack-Path Intelligence, Risk Prioritization & Finding Decisions
# ---------------------------------------------------------------------------

class SecurityAssetNode(BaseModel):
    __tablename__ = "security_asset_nodes"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    application_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    node_type: Mapped[str] = mapped_column(String(50), index=True)
    entity_id: Mapped[str] = mapped_column(String(255), index=True)
    label: Mapped[str] = mapped_column(String(255))
    exposure: Mapped[str] = mapped_column(String(50), default="INTERNAL", index=True)
    criticality: Mapped[str] = mapped_column(String(50), default="MEDIUM", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityAssetEdge(BaseModel):
    __tablename__ = "security_asset_edges"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    source_node_id: Mapped[str] = mapped_column(String(36), index=True)
    target_node_id: Mapped[str] = mapped_column(String(36), index=True)
    edge_type: Mapped[str] = mapped_column(String(50), index=True)
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    provenance_json: Mapped[str] = mapped_column(Text, default="{}")


class RiskAssessment(BaseModel):
    __tablename__ = "risk_assessments"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    entity_type: Mapped[str] = mapped_column(String(50), index=True)
    entity_id: Mapped[str] = mapped_column(String(255), index=True)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0, index=True)
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    impact_score: Mapped[float] = mapped_column(Float, default=0.0)
    exposure_score: Mapped[float] = mapped_column(Float, default=0.0)
    exploitability_score: Mapped[float] = mapped_column(Float, default=0.0)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)
    criticality_score: Mapped[float] = mapped_column(Float, default=0.0)
    path_relevance_score: Mapped[float] = mapped_column(Float, default=0.0)
    justifications_json: Mapped[str] = mapped_column(Text, default="[]")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class WorkflowState(BaseModel):
    __tablename__ = "workflow_states"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    workflow_name: Mapped[str] = mapped_column(String(128), index=True)
    state_name: Mapped[str] = mapped_column(String(64), index=True)
    is_initial: Mapped[bool] = mapped_column(Boolean, default=False)
    is_terminal: Mapped[bool] = mapped_column(Boolean, default=False)
    preconditions_json: Mapped[str] = mapped_column(Text, default="[]")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class WorkflowTransition(BaseModel):
    __tablename__ = "workflow_transitions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    workflow_name: Mapped[str] = mapped_column(String(128), index=True)
    from_state: Mapped[str] = mapped_column(String(64), index=True)
    to_state: Mapped[str] = mapped_column(String(64), index=True)
    action_endpoint: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    http_method: Mapped[str] = mapped_column(String(10), default="POST")
    is_allowed: Mapped[bool] = mapped_column(Boolean, default=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class IdentityRelationship(BaseModel):
    __tablename__ = "identity_relationships"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    identity_name: Mapped[str] = mapped_column(String(128), index=True)
    role_name: Mapped[str] = mapped_column(String(64), index=True)
    permission: Mapped[str] = mapped_column(String(128), index=True)
    resource_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    endpoint: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    http_method: Mapped[str] = mapped_column(String(10), default="GET")
    is_expected: Mapped[bool] = mapped_column(Boolean, default=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class EvidenceAssessment(BaseModel):
    __tablename__ = "evidence_assessments"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    finding_fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    completeness_score: Mapped[float] = mapped_column(Float, default=0.0, index=True)
    dimensions_evaluated: Mapped[int] = mapped_column(Integer, default=10)
    dimensions_satisfied: Mapped[int] = mapped_column(Integer, default=0)
    dimension_breakdown_json: Mapped[str] = mapped_column(Text, default="{}")
    missing_elements_json: Mapped[str] = mapped_column(Text, default="[]")


class EvidenceContradiction(BaseModel):
    __tablename__ = "evidence_contradictions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    finding_fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    contradiction_type: Mapped[str] = mapped_column(String(64), index=True)
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    observation_a_id: Mapped[str] = mapped_column(String(64))
    observation_b_id: Mapped[str] = mapped_column(String(64))
    description: Mapped[str] = mapped_column(Text)
    downgrade_applied: Mapped[bool] = mapped_column(Boolean, default=False)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class FindingDecision(BaseModel):
    __tablename__ = "finding_decisions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    finding_fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    machine_recommendation: Mapped[str] = mapped_column(String(32), index=True)
    analyst_decision: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    analyst_user_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="PENDING_REVIEW", index=True)
    decision_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    reasons_json: Mapped[str] = mapped_column(Text, default="[]")
    audit_trail_json: Mapped[str] = mapped_column(Text, default="[]")


# ---------------------------------------------------------------------------
# Phase 57: Continuous Security Validation, Temporal Drift & Regression
# ---------------------------------------------------------------------------

class SecurityBaseline(BaseModel):
    __tablename__ = "security_baselines"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    scan_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    scope_version: Mapped[str] = mapped_column(String(32), default="1.0.0")
    scope_hash: Mapped[str] = mapped_column(String(64), index=True)
    policy_version: Mapped[str] = mapped_column(String(32), default="1.0.0")
    engine_version: Mapped[str] = mapped_column(String(32), default="3.0.0")
    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)
    snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    validation_errors_json: Mapped[str] = mapped_column(Text, default="[]")
    is_trusted: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityBaselineAsset(BaseModel):
    __tablename__ = "security_baseline_assets"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    baseline_id: Mapped[str] = mapped_column(
        ForeignKey("security_baselines.id", ondelete="CASCADE"), index=True
    )
    asset_type: Mapped[str] = mapped_column(String(50), index=True)
    entity_id: Mapped[str] = mapped_column(String(255), index=True)
    label: Mapped[str] = mapped_column(String(255))
    exposure: Mapped[str] = mapped_column(String(50), default="INTERNAL")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityBaselineFinding(BaseModel):
    __tablename__ = "security_baseline_findings"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    baseline_id: Mapped[str] = mapped_column(
        ForeignKey("security_baselines.id", ondelete="CASCADE"), index=True
    )
    finding_fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    vulnerability_class: Mapped[str] = mapped_column(String(64), index=True)
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class TemporalSecurityEvent(BaseModel):
    __tablename__ = "temporal_security_events"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    baseline_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    entity_type: Mapped[str] = mapped_column(String(50), index=True)
    entity_id: Mapped[str] = mapped_column(String(255), index=True)
    actor: Mapped[str] = mapped_column(String(64), default="HORIZON_TEMPORAL_ENGINE")
    source: Mapped[str] = mapped_column(String(64), default="DIFFERENTIAL_SCAN")
    previous_state_json: Mapped[str] = mapped_column(Text, default="{}")
    new_state_json: Mapped[str] = mapped_column(Text, default="{}")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")


class SecurityDelta(BaseModel):
    __tablename__ = "security_deltas"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    baseline_id: Mapped[str] = mapped_column(String(36), index=True)
    scan_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    delta_fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    total_added: Mapped[int] = mapped_column(Integer, default=0)
    total_removed: Mapped[int] = mapped_column(Integer, default=0)
    total_changed: Mapped[int] = mapped_column(Integer, default=0)
    risk_delta: Mapped[float] = mapped_column(Float, default=0.0)
    summary_json: Mapped[str] = mapped_column(Text, default="{}")


class EndpointDriftEvent(BaseModel):
    __tablename__ = "endpoint_drift_events"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    delta_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    endpoint: Mapped[str] = mapped_column(String(2048), index=True)
    http_method: Mapped[str] = mapped_column(String(10), default="GET", index=True)
    drift_type: Mapped[str] = mapped_column(String(50), index=True)
    classification: Mapped[str] = mapped_column(String(32), default="BENIGN", index=True)
    details_json: Mapped[str] = mapped_column(Text, default="{}")


class ApiDriftEvent(BaseModel):
    __tablename__ = "api_drift_events"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    delta_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    path: Mapped[str] = mapped_column(String(2048), index=True)
    http_method: Mapped[str] = mapped_column(String(10), default="GET", index=True)
    drift_type: Mapped[str] = mapped_column(String(50), index=True)
    is_security_relevant: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    details_json: Mapped[str] = mapped_column(Text, default="{}")


class FindingLifecycleEvent(BaseModel):
    __tablename__ = "finding_lifecycle_events"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    finding_fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    previous_lifecycle_state: Mapped[str] = mapped_column(String(32), index=True)
    new_lifecycle_state: Mapped[str] = mapped_column(String(32), index=True)
    reason: Mapped[str] = mapped_column(String(255))
    fresh_evidence_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class RiskRegressionEvent(BaseModel):
    __tablename__ = "risk_regression_events"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    delta_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    baseline_risk: Mapped[float] = mapped_column(Float, default=0.0)
    current_risk: Mapped[float] = mapped_column(Float, default=0.0)
    risk_delta: Mapped[float] = mapped_column(Float, default=0.0)
    direction: Mapped[str] = mapped_column(String(20), default="UNCHANGED", index=True)
    drivers_json: Mapped[str] = mapped_column(Text, default="[]")


class SecurityControlState(BaseModel):
    __tablename__ = "security_control_states"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    control_name: Mapped[str] = mapped_column(String(64), index=True)
    target_endpoint: Mapped[str] = mapped_column(String(2048), index=True)
    baseline_state: Mapped[str] = mapped_column(String(64))
    current_state: Mapped[str] = mapped_column(String(64))
    regression_detected: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    evidence_json: Mapped[str] = mapped_column(Text, default="{}")


class WorkflowRegressionEvent(BaseModel):
    __tablename__ = "workflow_regression_events"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    workflow_name: Mapped[str] = mapped_column(String(128), index=True)
    regression_type: Mapped[str] = mapped_column(String(64), index=True)
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    details_json: Mapped[str] = mapped_column(Text, default="{}")


class IdentityDriftEvent(BaseModel):
    __tablename__ = "identity_drift_events"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    identity_name: Mapped[str] = mapped_column(String(128), index=True)
    role_name: Mapped[str] = mapped_column(String(64), index=True)
    drift_type: Mapped[str] = mapped_column(String(64), index=True)
    details_json: Mapped[str] = mapped_column(Text, default="{}")


class EvidenceFreshnessRecord(BaseModel):
    __tablename__ = "evidence_freshness_records"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    evidence_id: Mapped[str] = mapped_column(String(64), index=True)
    evidence_type: Mapped[str] = mapped_column(String(50), index=True)
    state: Mapped[str] = mapped_column(String(32), default="FRESH", index=True)
    ttl_seconds: Mapped[int] = mapped_column(Integer, default=86400)
    last_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class DifferentialScanRun(BaseModel):
    __tablename__ = "differential_scan_runs"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    baseline_id: Mapped[str] = mapped_column(String(36), index=True)
    scan_scope_json: Mapped[str] = mapped_column(Text, default="{}")
    changed_surface_json: Mapped[str] = mapped_column(Text, default="[]")
    validation_plan_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="COMPLETED", index=True)


class ChangeImpactRecord(BaseModel):
    __tablename__ = "change_impact_records"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    delta_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    changed_entity_id: Mapped[str] = mapped_column(String(255), index=True)
    affected_endpoints_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_findings_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_paths_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_risk_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityTimelineEvent(BaseModel):
    __tablename__ = "security_timeline_events"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    event_category: Mapped[str] = mapped_column(String(50), index=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    evidence_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    finding_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    risk_delta: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(32), default="RECORDED")


class RegressionDecision(BaseModel):
    __tablename__ = "regression_decisions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    event_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    decision: Mapped[str] = mapped_column(String(32), index=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


# ---------------------------------------------------------------------------
# Phase 58: Security Knowledge Graph, Campaign Intelligence & Adaptive Orchestration
# ---------------------------------------------------------------------------

class KnowledgeNodeRecord(BaseModel):
    __tablename__ = "knowledge_nodes"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    tenant_id: Mapped[str] = mapped_column(String(64), default="default-tenant", index=True)
    scope_id: Mapped[str] = mapped_column(String(64), default="default-scope", index=True)
    node_type: Mapped[str] = mapped_column(String(64), index=True)
    label: Mapped[str] = mapped_column(String(512), index=True)
    canonical_id: Mapped[str] = mapped_column(String(512), index=True)
    fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    criticality: Mapped[float] = mapped_column(Float, default=1.0)
    is_crown_jewel: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    state: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)


class KnowledgeEdgeRecord(BaseModel):
    __tablename__ = "knowledge_edges"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    tenant_id: Mapped[str] = mapped_column(String(64), default="default-tenant", index=True)
    scope_id: Mapped[str] = mapped_column(String(64), default="default-scope", index=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    target_id: Mapped[str] = mapped_column(String(64), index=True)
    edge_type: Mapped[str] = mapped_column(String(64), index=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    provenance: Mapped[str] = mapped_column(String(128), default="DIRECT_OBSERVATION")
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class UnifiedKnowledgeSnapshotRecord(BaseModel):
    __tablename__ = "unified_knowledge_snapshots"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    tenant_id: Mapped[str] = mapped_column(String(64), default="default-tenant", index=True)
    scope_id: Mapped[str] = mapped_column(String(64), default="default-scope", index=True)
    label: Mapped[str] = mapped_column(String(255))
    nodes_count: Mapped[int] = mapped_column(Integer, default=0)
    edges_count: Mapped[int] = mapped_column(Integer, default=0)
    snapshot_json: Mapped[str] = mapped_column(Text, default="{}")


class ValidationCampaignRecord(BaseModel):
    __tablename__ = "campaigns"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    tenant_id: Mapped[str] = mapped_column(String(64), default="default-tenant", index=True)
    scope_id: Mapped[str] = mapped_column(String(64), default="default-scope", index=True)
    campaign_type: Mapped[str] = mapped_column(String(64), index=True)
    objective: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)
    fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    scope_definition_json: Mapped[str] = mapped_column(Text, default="[]")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class CampaignTaskRecord(BaseModel):
    __tablename__ = "campaign_tasks"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("campaigns.id", ondelete="CASCADE"), index=True
    )
    target_endpoint: Mapped[str] = mapped_column(String(2048), index=True)
    http_method: Mapped[str] = mapped_column(String(16), default="GET")
    validation_class: Mapped[str] = mapped_column(String(64), default="endpoint_validation", index=True)
    priority_score: Mapped[float] = mapped_column(Float, default=50.0, index=True)
    priority_rank: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    result_outcome: Mapped[str | None] = mapped_column(String(64), nullable=True)
    evidence_json: Mapped[str] = mapped_column(Text, default="{}")


class CampaignBudgetRecord(BaseModel):
    __tablename__ = "campaign_budgets"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("campaigns.id", ondelete="CASCADE"), index=True
    )
    max_requests: Mapped[int] = mapped_column(Integer, default=500)
    requests_consumed: Mapped[int] = mapped_column(Integer, default=0)
    max_targets: Mapped[int] = mapped_column(Integer, default=50)
    max_concurrent_workers: Mapped[int] = mapped_column(Integer, default=10)
    max_duration_seconds: Mapped[int] = mapped_column(Integer, default=900)


class ValidationCampaignEventRecord(BaseModel):
    __tablename__ = "validation_campaign_events"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("campaigns.id", ondelete="CASCADE"), index=True
    )
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class RiskSignalRecord(BaseModel):
    __tablename__ = "risk_signals"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    tenant_id: Mapped[str] = mapped_column(String(64), default="default-tenant", index=True)
    indicator_type: Mapped[str] = mapped_column(String(64), index=True)
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    description: Mapped[str] = mapped_column(Text)
    factors_json: Mapped[str] = mapped_column(Text, default="[]")


class RiskForecastRecord(BaseModel):
    __tablename__ = "risk_forecasts"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    tenant_id: Mapped[str] = mapped_column(String(64), default="default-tenant", index=True)
    current_risk: Mapped[float] = mapped_column(Float, default=0.0)
    projected_7d_risk: Mapped[float] = mapped_column(Float, default=0.0)
    projected_30d_risk: Mapped[float] = mapped_column(Float, default=0.0)
    current_cpi: Mapped[float] = mapped_column(Float, default=100.0)
    projected_7d_cpi: Mapped[float] = mapped_column(Float, default=100.0)
    projected_30d_cpi: Mapped[float] = mapped_column(Float, default=100.0)
    trend: Mapped[str] = mapped_column(String(32), default="STABLE", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    contributors_json: Mapped[str] = mapped_column(Text, default="[]")
    recommended_actions_json: Mapped[str] = mapped_column(Text, default="[]")


class BlastRadiusAssessmentRecord(BaseModel):
    __tablename__ = "blast_radius_assessments"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    tenant_id: Mapped[str] = mapped_column(String(64), default="default-tenant", index=True)
    origin_node_id: Mapped[str] = mapped_column(String(255), index=True)
    blast_radius_score: Mapped[float] = mapped_column(Float, default=0.0)
    severity: Mapped[str] = mapped_column(String(20), default="LOW", index=True)
    affected_components_json: Mapped[str] = mapped_column(Text, default="[]")
    critical_components_json: Mapped[str] = mapped_column(Text, default="[]")
    reasoning_json: Mapped[str] = mapped_column(Text, default="[]")


class AnalystTaskRecord(BaseModel):
    __tablename__ = "analyst_tasks"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    tenant_id: Mapped[str] = mapped_column(String(64), default="default-tenant", index=True)
    category: Mapped[str] = mapped_column(String(64), index=True)
    title: Mapped[str] = mapped_column(String(512))
    reason: Mapped[str] = mapped_column(Text)
    asset_identifier: Mapped[str] = mapped_column(String(2048), index=True)
    finding_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    campaign_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    risk_score: Mapped[float] = mapped_column(Float, default=5.0, index=True)
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)
    recommended_action: Mapped[str] = mapped_column(Text, default="")


class AnalystFeedbackRecord(BaseModel):
    __tablename__ = "analyst_feedback"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    task_id: Mapped[str] = mapped_column(
        ForeignKey("analyst_tasks.id", ondelete="CASCADE"), index=True
    )
    analyst_id: Mapped[str] = mapped_column(String(128), index=True)
    action: Mapped[str] = mapped_column(String(64), index=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    previous_state: Mapped[str] = mapped_column(String(32))
    new_state: Mapped[str] = mapped_column(String(32))


class SecurityRelationship(BaseModel):
    __tablename__ = "security_relationships"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    source_type: Mapped[str] = mapped_column(String(50), index=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    target_type: Mapped[str] = mapped_column(String(50), index=True)
    target_id: Mapped[str] = mapped_column(String(64), index=True)
    relationship_type: Mapped[str] = mapped_column(String(50), index=True)
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    evidence_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    provenance_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(32), default="CONFIRMED", index=True)
    discovery_method: Mapped[str] = mapped_column(String(50), default="DIRECT_OBSERVATION", index=True)
    last_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    project: Mapped["Project"] = relationship(back_populates="security_relationships")


class AttackPath(BaseModel):
    __tablename__ = "attack_paths"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    session_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    entry_point: Mapped[str] = mapped_column(String(2048))
    target_impact: Mapped[str] = mapped_column(Text, default="")
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    status: Mapped[str] = mapped_column(String(30), default="CANDIDATE", index=True)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0, index=True)
    priority_rank: Mapped[int] = mapped_column(Integer, default=0, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    project: Mapped["Project"] = relationship(back_populates="attack_paths")
    nodes: Mapped[list["AttackPathNode"]] = relationship(
        back_populates="attack_path", cascade="all, delete-orphan", order_by="AttackPathNode.step_order"
    )
    edges: Mapped[list["AttackPathEdge"]] = relationship(
        back_populates="attack_path", cascade="all, delete-orphan", order_by="AttackPathEdge.step_order"
    )


class AttackPathNode(BaseModel):
    __tablename__ = "attack_path_nodes"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    path_id: Mapped[str] = mapped_column(
        ForeignKey("attack_paths.id", ondelete="CASCADE"), index=True
    )
    node_type: Mapped[str] = mapped_column(String(50), index=True)
    entity_id: Mapped[str] = mapped_column(String(64))
    label: Mapped[str] = mapped_column(String(255))
    step_order: Mapped[int] = mapped_column(Integer, default=0, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    attack_path: Mapped["AttackPath"] = relationship(back_populates="nodes")


class AttackPathEdge(BaseModel):
    __tablename__ = "attack_path_edges"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    path_id: Mapped[str] = mapped_column(
        ForeignKey("attack_paths.id", ondelete="CASCADE"), index=True
    )
    source_node_id: Mapped[str] = mapped_column(
        ForeignKey("attack_path_nodes.id", ondelete="CASCADE"), index=True
    )
    target_node_id: Mapped[str] = mapped_column(
        ForeignKey("attack_path_nodes.id", ondelete="CASCADE"), index=True
    )
    edge_type: Mapped[str] = mapped_column(String(50), index=True)
    evidence_provenance_json: Mapped[str] = mapped_column(Text, default="{}")
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    step_order: Mapped[int] = mapped_column(Integer, default=0, index=True)

    attack_path: Mapped["AttackPath"] = relationship(back_populates="edges")
    source_node: Mapped["AttackPathNode"] = relationship(foreign_keys=[source_node_id])
    target_node: Mapped["AttackPathNode"] = relationship(foreign_keys=[target_node_id])


class ConfidenceHistory(BaseModel):
    __tablename__ = "confidence_history"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    finding_id: Mapped[str] = mapped_column(
        ForeignKey("security_findings.id", ondelete="CASCADE"), index=True
    )
    previous_confidence: Mapped[str] = mapped_column(String(20))
    new_confidence: Mapped[str] = mapped_column(String(20))
    reason: Mapped[str] = mapped_column(Text)
    evidence_added_json: Mapped[str] = mapped_column(Text, default="[]")
    verification_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    finding: Mapped["SecurityFinding"] = relationship(back_populates="confidence_history")


class FindingVerificationHistory(BaseModel):
    __tablename__ = "finding_verification_history"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    finding_id: Mapped[str] = mapped_column(
        ForeignKey("security_findings.id", ondelete="CASCADE"), index=True
    )
    attempt_index: Mapped[int] = mapped_column(Integer, default=1)
    verification_plan_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    verification_type: Mapped[str] = mapped_column(String(50))
    outcome: Mapped[str] = mapped_column(String(30))
    evidence_summary: Mapped[str] = mapped_column(Text, default="")
    policy_version: Mapped[str] = mapped_column(String(32), default="1.0.0")
    rule_version: Mapped[str] = mapped_column(String(32), default="1.0.0")
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    finding: Mapped["SecurityFinding"] = relationship(back_populates="verification_history")


class AssessmentSession(BaseModel):
    __tablename__ = "assessment_sessions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    profile: Mapped[str] = mapped_column(String(32), default="STANDARD", index=True)
    trigger_type: Mapped[str] = mapped_column(String(32), default="MANUAL", index=True)
    status: Mapped[str] = mapped_column(String(32), default="CREATED", index=True)
    scope_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    configuration_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    tasks_created: Mapped[int] = mapped_column(Integer, default=0)
    tasks_completed: Mapped[int] = mapped_column(Integer, default=0)
    tasks_failed: Mapped[int] = mapped_column(Integer, default=0)
    findings_created: Mapped[int] = mapped_column(Integer, default=0)
    findings_updated: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship(back_populates="assessment_sessions")
    tasks: Mapped[list["AssessmentTask"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )
    workflow_runs: Mapped[list["WorkflowRun"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )
    snapshots: Mapped[list["SecuritySnapshot"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan"
    )


class AssessmentTask(BaseModel):
    __tablename__ = "assessment_tasks"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    assessment_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_sessions.id", ondelete="CASCADE"), index=True
    )
    task_type: Mapped[str] = mapped_column(String(32), index=True)
    priority: Mapped[int] = mapped_column(Integer, default=50, index=True)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    dependencies_json: Mapped[str] = mapped_column(Text, default="[]")
    resource_budget_json: Mapped[str] = mapped_column(Text, default="{}")
    input_data_json: Mapped[str] = mapped_column(Text, default="{}")
    result_data_json: Mapped[str] = mapped_column(Text, default="{}")
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    retries_count: Mapped[int] = mapped_column(Integer, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, default=3)
    worker_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped["Project"] = relationship(back_populates="assessment_tasks")
    assessment: Mapped["AssessmentSession"] = relationship(back_populates="tasks")


class WorkflowDefinition(BaseModel):
    __tablename__ = "workflow_definitions"

    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(128), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    is_template: Mapped[bool] = mapped_column(Boolean, default=False)
    steps_dag_json: Mapped[str] = mapped_column(Text, default="{}")
    validation_hash: Mapped[str] = mapped_column(String(64), default="")
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)

    project: Mapped["Project | None"] = relationship(back_populates="workflow_definitions")
    runs: Mapped[list["WorkflowRun"]] = relationship(
        back_populates="workflow", cascade="all, delete-orphan"
    )


class WorkflowRun(BaseModel):
    __tablename__ = "workflow_runs"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    workflow_id: Mapped[str] = mapped_column(
        ForeignKey("workflow_definitions.id", ondelete="CASCADE"), index=True
    )
    assessment_id: Mapped[str | None] = mapped_column(
        ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    current_step: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped["Project"] = relationship(back_populates="workflow_runs")
    workflow: Mapped["WorkflowDefinition"] = relationship(back_populates="runs")
    assessment: Mapped["AssessmentSession | None"] = relationship(back_populates="workflow_runs")
    steps: Mapped[list["WorkflowStep"]] = relationship(
        back_populates="workflow_run", cascade="all, delete-orphan"
    )


class WorkflowStep(BaseModel):
    __tablename__ = "workflow_steps"

    workflow_run_id: Mapped[str] = mapped_column(
        ForeignKey("workflow_runs.id", ondelete="CASCADE"), index=True
    )
    step_name: Mapped[str] = mapped_column(String(100), index=True)
    step_type: Mapped[str] = mapped_column(String(50))
    dependencies_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    input_json: Mapped[str] = mapped_column(Text, default="{}")
    output_json: Mapped[str] = mapped_column(Text, default="{}")
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    workflow_run: Mapped["WorkflowRun"] = relationship(back_populates="steps")


class WorkerHeartbeat(BaseModel):
    __tablename__ = "worker_heartbeats"

    worker_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    hostname: Mapped[str] = mapped_column(String(128), default="localhost")
    current_task_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    last_heartbeat: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class SecuritySnapshot(BaseModel):
    __tablename__ = "security_snapshots"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    assessment_id: Mapped[str | None] = mapped_column(
        ForeignKey("assessment_sessions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    trigger: Mapped[str] = mapped_column(String(64), default="MANUAL")
    assets_count: Mapped[int] = mapped_column(Integer, default=0)
    endpoints_count: Mapped[int] = mapped_column(Integer, default=0)
    parameters_count: Mapped[int] = mapped_column(Integer, default=0)
    findings_count: Mapped[int] = mapped_column(Integer, default=0)
    attack_paths_count: Mapped[int] = mapped_column(Integer, default=0)
    snapshot_data_json: Mapped[str] = mapped_column(Text, default="{}")
    fingerprint: Mapped[str] = mapped_column(String(64), default="", index=True)

    project: Mapped["Project"] = relationship(back_populates="security_snapshots")
    assessment: Mapped["AssessmentSession | None"] = relationship(back_populates="snapshots")


class SnapshotDiff(BaseModel):
    __tablename__ = "snapshot_diffs"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    previous_snapshot_id: Mapped[str] = mapped_column(
        ForeignKey("security_snapshots.id", ondelete="CASCADE"), index=True
    )
    current_snapshot_id: Mapped[str] = mapped_column(
        ForeignKey("security_snapshots.id", ondelete="CASCADE"), index=True
    )
    added_json: Mapped[str] = mapped_column(Text, default="{}")
    removed_json: Mapped[str] = mapped_column(Text, default="{}")
    changed_json: Mapped[str] = mapped_column(Text, default="{}")
    unchanged_json: Mapped[str] = mapped_column(Text, default="{}")
    exposure_delta_json: Mapped[str] = mapped_column(Text, default="{}")
    significance: Mapped[str] = mapped_column(String(32), default="LOW")

    project: Mapped["Project"] = relationship(back_populates="snapshot_diffs")


class ChangeEvent(BaseModel):
    __tablename__ = "change_events"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    assessment_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    entity_type: Mapped[str] = mapped_column(String(32), index=True)
    entity_id: Mapped[str] = mapped_column(String(64), index=True)
    change_type: Mapped[str] = mapped_column(String(32), index=True)
    significance: Mapped[str] = mapped_column(String(32), default="LOW", index=True)
    old_val_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_val_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    processed: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    project: Mapped["Project"] = relationship(back_populates="change_events")


class Notification(BaseModel):
    __tablename__ = "notifications"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    severity: Mapped[str] = mapped_column(String(20), default="INFO", index=True)
    title: Mapped[str] = mapped_column(String(255))
    message: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    deduplication_key: Mapped[str] = mapped_column(String(128), index=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)

    project: Mapped["Project"] = relationship(back_populates="notifications")
    deliveries: Mapped[list["NotificationDelivery"]] = relationship(
        back_populates="notification", cascade="all, delete-orphan"
    )


class NotificationDelivery(BaseModel):
    __tablename__ = "notification_deliveries"

    notification_id: Mapped[str] = mapped_column(
        ForeignKey("notifications.id", ondelete="CASCADE"), index=True
    )
    channel: Mapped[str] = mapped_column(String(32))
    destination: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    notification: Mapped["Notification"] = relationship(back_populates="deliveries")


class AnalystCase(BaseModel):
    __tablename__ = "analyst_cases"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    assigned_to: Mapped[str | None] = mapped_column(String(36), nullable=True)
    report_ready: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    findings_json: Mapped[str] = mapped_column(Text, default="[]")
    attack_paths_json: Mapped[str] = mapped_column(Text, default="[]")
    report_data_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship(back_populates="analyst_cases")


class AnalystNote(BaseModel):
    __tablename__ = "analyst_notes"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    target_entity_type: Mapped[str] = mapped_column(String(32), index=True)
    target_entity_id: Mapped[str] = mapped_column(String(64), index=True)
    author_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    content: Mapped[str] = mapped_column(Text)

    project: Mapped["Project"] = relationship(back_populates="analyst_notes")


class DeadLetterTask(BaseModel):
    __tablename__ = "dead_letter_tasks"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    task_id: Mapped[str] = mapped_column(String(36), index=True)
    task_type: Mapped[str] = mapped_column(String(32), default="GENERAL")
    failure_reason: Mapped[str] = mapped_column(Text, default="")
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    last_error: Mapped[str] = mapped_column(Text, default="")
    error_type: Mapped[str] = mapped_column(String(50), default="PERMANENT", index=True)
    worker_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    retry_history_json: Mapped[str] = mapped_column(Text, default="[]")

    project: Mapped["Project"] = relationship(back_populates="dead_letter_tasks")


# ===========================================================================
# Phase 7 — Advanced Security Intelligence & Analyst Copilot Models
# ===========================================================================


class SecurityInsight(BaseModel):
    __tablename__ = "security_insights"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    type: Mapped[str] = mapped_column(String(64), index=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    entities_json: Mapped[str] = mapped_column(Text, default="[]")
    relationships_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    severity: Mapped[str] = mapped_column(String(20), default="INFO", index=True)
    impact: Mapped[str] = mapped_column(Text, default="")
    reasoning_summary: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)

    project: Mapped["Project"] = relationship(back_populates="security_insights")


class SecurityHypothesis(BaseModel):
    __tablename__ = "security_hypotheses"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    hypothesis: Mapped[str] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(Text, default="")
    evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_entities_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    recommended_validation: Mapped[str] = mapped_column(Text, default="")
    required_approval: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    status: Mapped[str] = mapped_column(String(32), default="CREATED", index=True)
    target: Mapped[str] = mapped_column(String(1024), default="", index=True)
    hypothesis_type: Mapped[str] = mapped_column(String(100), default="GENERAL", index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    rationale: Mapped[str] = mapped_column(Text, default="")
    supporting_observations_json: Mapped[str] = mapped_column(Text, default="[]")
    contradicting_observations_json: Mapped[str] = mapped_column(Text, default="[]")
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    last_evaluated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    related_findings_json: Mapped[str] = mapped_column(Text, default="[]")
    related_tasks_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")

    project: Mapped["Project"] = relationship(back_populates="security_hypotheses")


class Investigation(BaseModel):
    __tablename__ = "investigations"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255))
    objective: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    created_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    hypothesis_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    plan_json: Mapped[str] = mapped_column(Text, default="{}")
    timeline_json: Mapped[str] = mapped_column(Text, default="[]")

    project: Mapped["Project"] = relationship(back_populates="investigations")
    entries: Mapped[list["InvestigationEntry"]] = relationship(
        back_populates="investigation", cascade="all, delete-orphan"
    )


class InvestigationEntry(BaseModel):
    __tablename__ = "investigation_entries"

    investigation_id: Mapped[str] = mapped_column(
        ForeignKey("investigations.id", ondelete="CASCADE"), index=True
    )
    entry_type: Mapped[str] = mapped_column(String(32), default="NOTE", index=True)
    content: Mapped[str] = mapped_column(Text)
    author: Mapped[str | None] = mapped_column(String(64), nullable=True)
    linked_entities_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")

    investigation: Mapped["Investigation"] = relationship(back_populates="entries")


class EvidenceReferenceRecord(BaseModel):
    __tablename__ = "evidence_references"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    source_type: Mapped[str] = mapped_column(String(32), index=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    excerpt: Mapped[str] = mapped_column(Text, default="")
    location: Mapped[str] = mapped_column(String(255), default="")
    hash: Mapped[str] = mapped_column(String(64), index=True)
    sanitization_status: Mapped[str] = mapped_column(String(32), default="SANITIZED", index=True)
    quality: Mapped[str] = mapped_column(String(20), default="MODERATE", index=True)

    project: Mapped["Project"] = relationship(back_populates="evidence_references")


class TechnologyIntelligence(BaseModel):
    __tablename__ = "technology_intelligence"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    technology: Mapped[str] = mapped_column(String(100), index=True)
    version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    source: Mapped[str] = mapped_column(String(100), default="observation")
    exposure: Mapped[str] = mapped_column(String(50), default="PUBLIC", index=True)
    asset_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    endpoint_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    known_behavior_patterns_json: Mapped[str] = mapped_column(Text, default="[]")
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)

    project: Mapped["Project"] = relationship(back_populates="technology_intelligence")


class EndpointIntelligence(BaseModel):
    __tablename__ = "endpoint_intelligence"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    endpoint_id: Mapped[str] = mapped_column(String(36), index=True)
    auth_required: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    content_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sensitive_functionality: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    public_exposure: Mapped[str] = mapped_column(String(50), default="PUBLIC", index=True)
    change_frequency: Mapped[str] = mapped_column(String(50), default="STATIC")
    response_behavior_json: Mapped[str] = mapped_column(Text, default="{}")

    project: Mapped["Project"] = relationship(back_populates="endpoint_intelligence")


class ParameterIntelligence(BaseModel):
    __tablename__ = "parameter_intelligence"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    endpoint_id: Mapped[str] = mapped_column(String(36), index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    location: Mapped[str] = mapped_column(String(32), default="QUERY", index=True)
    param_type: Mapped[str] = mapped_column(String(32), default="STRING")
    is_sensitive: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    observed_patterns_json: Mapped[str] = mapped_column(Text, default="[]")
    finding_relationships_json: Mapped[str] = mapped_column(Text, default="[]")

    project: Mapped["Project"] = relationship(back_populates="parameter_intelligence")


class AuthenticationContextRecord(BaseModel):
    __tablename__ = "authentication_contexts"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    context_type: Mapped[str] = mapped_column(String(32), default="UNAUTHENTICATED", index=True)
    role_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    endpoint_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    behavior_summary_json: Mapped[str] = mapped_column(Text, default="{}")

    project: Mapped["Project"] = relationship(back_populates="authentication_contexts")


class AIProviderRecord(BaseModel):
    __tablename__ = "ai_providers"

    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    provider_type: Mapped[str] = mapped_column(String(50), default="DETERMINISTIC", index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    config_json: Mapped[str] = mapped_column(Text, default="{}")

    models: Mapped[list["AIModelRecord"]] = relationship(
        back_populates="provider", cascade="all, delete-orphan"
    )


class AIModelRecord(BaseModel):
    __tablename__ = "ai_models"

    provider_id: Mapped[str] = mapped_column(
        ForeignKey("ai_providers.id", ondelete="CASCADE"), index=True
    )
    model_id: Mapped[str] = mapped_column(String(100), index=True)
    context_window: Mapped[int] = mapped_column(Integer, default=8192)
    max_tokens: Mapped[int] = mapped_column(Integer, default=2048)
    cost_per_1k_input: Mapped[float] = mapped_column(Float, default=0.0)
    cost_per_1k_output: Mapped[float] = mapped_column(Float, default=0.0)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    provider: Mapped["AIProviderRecord"] = relationship(back_populates="models")


class AIRequestRecord(BaseModel):
    __tablename__ = "ai_requests"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    provider: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(100))
    prompt_classification: Mapped[str] = mapped_column(String(50), default="GENERAL", index=True)
    redaction_applied: Mapped[bool] = mapped_column(Boolean, default=True)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost: Mapped[float] = mapped_column(Float, default=0.0)
    latency_ms: Mapped[float] = mapped_column(Float, default=0.0)
    validation_status: Mapped[str] = mapped_column(String(32), default="VALID", index=True)

    project: Mapped["Project"] = relationship(back_populates="ai_requests")


class AIUsageRecord(BaseModel):
    __tablename__ = "ai_usage"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    period_date: Mapped[str] = mapped_column(String(10), index=True)
    total_requests: Mapped[int] = mapped_column(Integer, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    total_cost: Mapped[float] = mapped_column(Float, default=0.0)

    project: Mapped["Project"] = relationship(back_populates="ai_usage")


class AIAuditEvent(BaseModel):
    __tablename__ = "ai_audit_events"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    actor_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    details_json: Mapped[str] = mapped_column(Text, default="{}")

    project: Mapped["Project"] = relationship(back_populates="ai_audit_events")


class SecurityQueryRecord(BaseModel):
    __tablename__ = "security_queries"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    natural_query: Mapped[str] = mapped_column(Text)
    structured_query_json: Mapped[str] = mapped_column(Text, default="{}")
    execution_status: Mapped[str] = mapped_column(String(32), default="SUCCESS", index=True)
    result_count: Mapped[int] = mapped_column(Integer, default=0)

    project: Mapped["Project"] = relationship(back_populates="security_queries")


class CopilotSession(BaseModel):
    __tablename__ = "copilot_sessions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(255), default="New Copilot Session")

    project: Mapped["Project"] = relationship(back_populates="copilot_sessions")
    messages: Mapped[list["CopilotMessage"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class CopilotMessage(BaseModel):
    __tablename__ = "copilot_messages"

    session_id: Mapped[str] = mapped_column(
        ForeignKey("copilot_sessions.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(20), default="user")
    content: Mapped[str] = mapped_column(Text)
    evidence_references_json: Mapped[str] = mapped_column(Text, default="[]")
    suggested_actions_json: Mapped[str] = mapped_column(Text, default="[]")
    tokens_used: Mapped[int] = mapped_column(Integer, default=0)

    session: Mapped["CopilotSession"] = relationship(back_populates="messages")


class ProgramPolicy(BaseModel):
    __tablename__ = "program_policies"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    policy_name: Mapped[str] = mapped_column(String(255))
    allowed_domains_json: Mapped[str] = mapped_column(Text, default="[]")
    excluded_domains_json: Mapped[str] = mapped_column(Text, default="[]")
    allowed_paths_json: Mapped[str] = mapped_column(Text, default="[]")
    excluded_paths_json: Mapped[str] = mapped_column(Text, default="[]")
    testing_methods_json: Mapped[str] = mapped_column(Text, default="[]")
    rate_limits_json: Mapped[str] = mapped_column(Text, default="{}")
    automation_rules_json: Mapped[str] = mapped_column(Text, default="{}")
    special_restrictions_json: Mapped[str] = mapped_column(Text, default="{}")
    allowed_assets_json: Mapped[str] = mapped_column(Text, default="[]")
    excluded_assets_json: Mapped[str] = mapped_column(Text, default="[]")
    allowed_methods_json: Mapped[str] = mapped_column(Text, default="[]")
    restricted_methods_json: Mapped[str] = mapped_column(Text, default="[]")
    automation_allowed: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_allowed: Mapped[bool] = mapped_column(Boolean, default=False)
    authentication_requirements_json: Mapped[str] = mapped_column(Text, default="{}")
    research_restrictions_json: Mapped[str] = mapped_column(Text, default="{}")
    data_handling_rules_json: Mapped[str] = mapped_column(Text, default="{}")
    reporting_requirements_json: Mapped[str] = mapped_column(Text, default="{}")
    special_conditions_json: Mapped[str] = mapped_column(Text, default="{}")
    rules_status: Mapped[str] = mapped_column(String(32), default="REQUIRES_REVIEW", index=True)

    project: Mapped["Project"] = relationship(back_populates="program_policies")


# ==============================================================================
# Phase 8: Bug Bounty Operations & Security Assessment Intelligence Models
# ==============================================================================


class Program(BaseModel):
    __tablename__ = "programs"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255), index=True)
    platform: Mapped[str] = mapped_column(String(100), default="BUG_BOUNTY", index=True)
    organization: Mapped[str] = mapped_column(String(255), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    policy_status: Mapped[str] = mapped_column(String(32), default="REQUIRES_REVIEW", index=True)
    scope_version: Mapped[int] = mapped_column(Integer, default=1)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Phase 23 Bug Bounty Extensions
    program_type: Mapped[str] = mapped_column(String(50), default="PUBLIC_BOUNTY", index=True)
    reward_currency: Mapped[str] = mapped_column(String(10), default="USD")
    minimum_reward: Mapped[float] = mapped_column(Float, default=0.0)
    maximum_reward: Mapped[float] = mapped_column(Float, default=0.0)
    response_expectation: Mapped[str] = mapped_column(String(255), default="")
    scope_policy_text: Mapped[str] = mapped_column(Text, default="")
    testing_policy_text: Mapped[str] = mapped_column(Text, default="")
    reporting_policy_text: Mapped[str] = mapped_column(Text, default="")
    safe_harbor: Mapped[bool] = mapped_column(Boolean, default=True)
    authorization_notes: Mapped[str] = mapped_column(Text, default="")
    program_url: Mapped[str] = mapped_column(String(1024), default="")
    policy_url: Mapped[str] = mapped_column(String(1024), default="")

    scope_versions: Mapped[list["ProgramScopeVersion"]] = relationship(
        back_populates="program", cascade="all, delete-orphan"
    )
    scope_rules: Mapped[list["ProgramScopeRule"]] = relationship(
        back_populates="program", cascade="all, delete-orphan"
    )
    campaigns: Mapped[list["SecurityCampaign"]] = relationship(
        back_populates="program", cascade="all, delete-orphan"
    )
    research_tasks: Mapped[list["ResearchTask"]] = relationship(
        back_populates="program", cascade="all, delete-orphan"
    )
    submissions: Mapped[list["Submission"]] = relationship(
        back_populates="program", cascade="all, delete-orphan"
    )


class ProgramScopeVersion(BaseModel):
    __tablename__ = "program_scope_versions"

    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, default=1, index=True)
    change_summary: Mapped[str] = mapped_column(Text, default="")
    changes_json: Mapped[str] = mapped_column(Text, default="{}")
    created_by: Mapped[str | None] = mapped_column(String(36), nullable=True)

    program: Mapped["Program"] = relationship(back_populates="scope_versions")
    rules: Mapped[list["ProgramScopeRule"]] = relationship(
        back_populates="version", cascade="all, delete-orphan"
    )


class ProgramScopeRule(BaseModel):
    __tablename__ = "program_scope_rules"

    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    version_id: Mapped[str | None] = mapped_column(
        ForeignKey("program_scope_versions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    target_type: Mapped[str] = mapped_column(String(50), default="DOMAIN", index=True)
    pattern: Mapped[str] = mapped_column(String(1024))
    normalized_pattern: Mapped[str] = mapped_column(String(1024), index=True)
    classification: Mapped[str] = mapped_column(String(32), default="IN_SCOPE", index=True)
    conditions_json: Mapped[str] = mapped_column(Text, default="{}")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    program: Mapped["Program"] = relationship(back_populates="scope_rules")
    version: Mapped["ProgramScopeVersion | None"] = relationship(back_populates="rules")


class SecurityCampaign(BaseModel):
    __tablename__ = "security_campaigns"

    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    campaign_type: Mapped[str] = mapped_column(String(64), default="ATTACK_SURFACE_REVIEW", index=True)
    objective: Mapped[str] = mapped_column(String(100), default="FOCUSED_INVESTIGATION", index=True)

    scope_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    authorization_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    policy_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")

    assessment_profile: Mapped[str] = mapped_column(String(50), default="BALANCED")
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    status: Mapped[str] = mapped_column(String(32), default="PLANNED", index=True)

    start_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    budget_id: Mapped[str | None] = mapped_column(
        ForeignKey("assessment_budgets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    resource_limits_json: Mapped[str] = mapped_column(Text, default="{}")

    assessment_count: Mapped[int] = mapped_column(Integer, default=0)
    finding_count: Mapped[int] = mapped_column(Integer, default=0)
    issue_count: Mapped[int] = mapped_column(Integer, default=0)
    validation_count: Mapped[int] = mapped_column(Integer, default=0)
    remediation_count: Mapped[int] = mapped_column(Integer, default=0)

    risk_before: Mapped[float] = mapped_column(Float, default=0.0)
    risk_current: Mapped[float] = mapped_column(Float, default=0.0)
    risk_reduced: Mapped[float] = mapped_column(Float, default=0.0)
    objective_progress: Mapped[float] = mapped_column(Float, default=0.0)

    owner: Mapped[str | None] = mapped_column(String(36), nullable=True)
    created_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    updated_by: Mapped[str | None] = mapped_column(String(64), nullable=True)

    program: Mapped["Program | None"] = relationship(back_populates="campaigns")
    tasks: Mapped[list["ResearchTask"]] = relationship(
        back_populates="campaign", cascade="all, delete-orphan"
    )


class ResearchTask(BaseModel):
    __tablename__ = "research_tasks"

    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    campaign_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_campaigns.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    objective: Mapped[str] = mapped_column(String(100), default="INVESTIGATION")
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    status: Mapped[str] = mapped_column(String(32), default="TODO", index=True)
    assignee: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    related_assets_json: Mapped[str] = mapped_column(Text, default="[]")
    related_findings_json: Mapped[str] = mapped_column(Text, default="[]")
    related_hypotheses_json: Mapped[str] = mapped_column(Text, default="[]")
    estimated_effort: Mapped[str] = mapped_column(String(32), default="MEDIUM")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    program: Mapped["Program"] = relationship(back_populates="research_tasks")
    campaign: Mapped["SecurityCampaign | None"] = relationship(back_populates="tasks")


class SubmissionReadinessRecord(BaseModel):
    __tablename__ = "finding_submission_readiness"

    finding_id: Mapped[str] = mapped_column(
        ForeignKey("security_findings.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="REQUIRES_REVIEW", index=True)
    checks_json: Mapped[str] = mapped_column(Text, default="{}")
    blocking_reasons_json: Mapped[str] = mapped_column(Text, default="[]")
    warnings_json: Mapped[str] = mapped_column(Text, default="[]")
    score: Mapped[float] = mapped_column(Float, default=0.0)
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class DuplicateRiskAssessmentRecord(BaseModel):
    __tablename__ = "duplicate_risk_assessments"

    finding_id: Mapped[str] = mapped_column(
        ForeignKey("security_findings.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    risk_level: Mapped[str] = mapped_column(String(20), default="UNKNOWN", index=True)
    similarity_score: Mapped[float] = mapped_column(Float, default=0.0)
    matched_finding_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    matched_submission_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    reasoning: Mapped[str] = mapped_column(Text, default="")
    assessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class Submission(BaseModel):
    __tablename__ = "submissions"

    finding_id: Mapped[str] = mapped_column(
        ForeignKey("security_findings.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    provider: Mapped[str] = mapped_column(String(50), default="MANUAL", index=True)
    external_reference: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)
    package_json: Mapped[str] = mapped_column(Text, default="{}")
    sanitized_report_json: Mapped[str] = mapped_column(Text, default="{}")
    response_summary: Mapped[str] = mapped_column(Text, default="")
    assigned_analyst: Mapped[str | None] = mapped_column(String(36), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    program: Mapped["Program"] = relationship(back_populates="submissions")
    events: Mapped[list["SubmissionEvent"]] = relationship(
        back_populates="submission", cascade="all, delete-orphan"
    )


class SubmissionEvent(BaseModel):
    __tablename__ = "submission_events"

    submission_id: Mapped[str] = mapped_column(
        ForeignKey("submissions.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    event_type: Mapped[str] = mapped_column(String(50), index=True)
    actor_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    details_json: Mapped[str] = mapped_column(Text, default="{}")

    submission: Mapped["Submission"] = relationship(back_populates="events")


class ResearchNote(BaseModel):
    __tablename__ = "research_notes"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    campaign_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    task_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    finding_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    author_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    title: Mapped[str] = mapped_column(String(255), default="Untitled Note")
    content: Mapped[str] = mapped_column(Text, default="")
    tags_json: Mapped[str] = mapped_column(Text, default="[]")


class ProgramAssignment(BaseModel):
    __tablename__ = "program_assignments"

    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    role: Mapped[str] = mapped_column(String(32), default="ANALYST")
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class ReviewRequest(BaseModel):
    __tablename__ = "review_requests"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    finding_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    submission_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    requester_id: Mapped[str] = mapped_column(String(36), index=True)
    reviewer_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    review_type: Mapped[str] = mapped_column(String(32), default="PEER_REVIEW", index=True)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ReportQualityAssessmentRecord(BaseModel):
    __tablename__ = "report_quality_assessments"

    finding_id: Mapped[str] = mapped_column(
        ForeignKey("security_findings.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    completeness_score: Mapped[float] = mapped_column(Float, default=0.0)
    missing_sections_json: Mapped[str] = mapped_column(Text, default="[]")
    issues_json: Mapped[str] = mapped_column(Text, default="[]")
    recommendations_json: Mapped[str] = mapped_column(Text, default="[]")
    assessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class CoverageSnapshotRecord(BaseModel):
    __tablename__ = "coverage_snapshots"

    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    assets_discovered: Mapped[int] = mapped_column(Integer, default=0)
    assets_assessed: Mapped[int] = mapped_column(Integer, default=0)
    endpoints_analyzed: Mapped[int] = mapped_column(Integer, default=0)
    parameters_analyzed: Mapped[int] = mapped_column(Integer, default=0)
    findings_count: Mapped[int] = mapped_column(Integer, default=0)
    verified_findings_count: Mapped[int] = mapped_column(Integer, default=0)
    coverage_data_json: Mapped[str] = mapped_column(Text, default="{}")
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


# ==============================================================================
# Phase 23: Bug Bounty Operating System Models
# ==============================================================================


class BugBountyTarget(BaseModel):
    __tablename__ = "bug_bounty_targets"

    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    asset_id: Mapped[str | None] = mapped_column(
        ForeignKey("assets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    target_type: Mapped[str] = mapped_column(String(50), default="DOMAIN", index=True)
    target_value: Mapped[str] = mapped_column(String(1024), index=True)
    classification: Mapped[str] = mapped_column(String(32), default="IN_SCOPE", index=True)
    opportunity_score: Mapped[float] = mapped_column(Float, default=0.0)
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    last_tested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class BugBountyOpportunity(BaseModel):
    __tablename__ = "bug_bounty_opportunities"

    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    target_id: Mapped[str | None] = mapped_column(
        ForeignKey("bug_bounty_targets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    target_value: Mapped[str] = mapped_column(String(1024), index=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    opportunity_score: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    related_intelligence_json: Mapped[str] = mapped_column(Text, default="{}")
    potential_vulnerability_classes_json: Mapped[str] = mapped_column(Text, default="[]")
    estimated_effort: Mapped[str] = mapped_column(String(32), default="MEDIUM")
    risk_level: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)
    last_investigated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class BugBountyResearchSession(BaseModel):
    __tablename__ = "bug_bounty_research_sessions"

    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    researcher_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    target: Mapped[str] = mapped_column(String(1024), index=True)
    objective: Mapped[str] = mapped_column(String(255), default="EXPLORE_ATTACK_SURFACE")
    status: Mapped[str] = mapped_column(String(32), default="PLANNED", index=True)
    start_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    actions_json: Mapped[str] = mapped_column(Text, default="[]")
    findings_json: Mapped[str] = mapped_column(Text, default="[]")
    hypotheses_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_json: Mapped[str] = mapped_column(Text, default="[]")


class BugBountyReportDraft(BaseModel):
    __tablename__ = "bug_bounty_report_drafts"

    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    finding_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_findings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    session_id: Mapped[str | None] = mapped_column(
        ForeignKey("bug_bounty_research_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), index=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    affected_asset: Mapped[str] = mapped_column(String(1024), default="")
    affected_endpoint: Mapped[str] = mapped_column(String(1024), default="")
    impact: Mapped[str] = mapped_column(Text, default="")
    steps_to_reproduce: Mapped[str] = mapped_column(Text, default="")
    observed_result: Mapped[str] = mapped_column(Text, default="")
    expected_result: Mapped[str] = mapped_column(Text, default="")
    evidence_text: Mapped[str] = mapped_column(Text, default="")
    security_impact: Mapped[str] = mapped_column(Text, default="")
    suggested_remediation: Mapped[str] = mapped_column(Text, default="")
    additional_context: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)
    platform: Mapped[str] = mapped_column(String(50), default="CUSTOM", index=True)
    duplicate_risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    quality_gate_passed: Mapped[bool] = mapped_column(Boolean, default=False)
    quality_gate_details_json: Mapped[str] = mapped_column(Text, default="{}")


class BugBountyTriageEvent(BaseModel):
    __tablename__ = "bug_bounty_triage_events"

    report_id: Mapped[str] = mapped_column(
        ForeignKey("bug_bounty_report_drafts.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    previous_status: Mapped[str] = mapped_column(String(32), default="SUBMITTED")
    new_status: Mapped[str] = mapped_column(String(32), index=True)
    reward_amount: Mapped[float] = mapped_column(Float, default=0.0)
    reward_currency: Mapped[str] = mapped_column(String(10), default="USD")
    comment: Mapped[str] = mapped_column(Text, default="")
    actor: Mapped[str] = mapped_column(String(100), default="ANALYST")
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class BugBountyWatchlist(BaseModel):
    __tablename__ = "bug_bounty_watchlists"

    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    notification_preferences_json: Mapped[str] = mapped_column(Text, default="{}")
    notes: Mapped[str] = mapped_column(Text, default="")
    last_alert_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class BugBountyProgramSnapshot(BaseModel):
    __tablename__ = "bug_bounty_program_snapshots"

    program_id: Mapped[str] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    snapshot_type: Mapped[str] = mapped_column(String(50), default="SCOPE_CHANGE", index=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    diff_json: Mapped[str] = mapped_column(Text, default="{}")
    snapshot_data_json: Mapped[str] = mapped_column(Text, default="{}")
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


# ==============================================================================
# Phase 24: Advanced Web & API Security Research Engine Models
# ==============================================================================


class ResearchObservation(BaseModel):
    __tablename__ = "research_observations"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    session_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    target: Mapped[str] = mapped_column(String(1024), index=True)
    endpoint: Mapped[str] = mapped_column(String(1024), index=True)
    method: Mapped[str] = mapped_column(String(16), default="GET", index=True)
    status_code: Mapped[int] = mapped_column(Integer, default=200, index=True)
    request_headers_json: Mapped[str] = mapped_column(Text, default="{}")
    request_body_snippet: Mapped[str] = mapped_column(Text, default="")
    response_headers_json: Mapped[str] = mapped_column(Text, default="{}")
    response_body_snippet: Mapped[str] = mapped_column(Text, default="")
    response_body_hash: Mapped[str] = mapped_column(String(64), default="", index=True)
    response_length: Mapped[int] = mapped_column(Integer, default=0)
    content_type: Mapped[str] = mapped_column(String(128), default="text/html", index=True)
    response_time_ms: Mapped[float] = mapped_column(Float, default=0.0)
    auth_state: Mapped[str] = mapped_column(String(32), default="UNAUTHENTICATED", index=True)
    principal_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    role: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    tenant_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    tags_json: Mapped[str] = mapped_column(Text, default="[]")


class ResearchBaseline(BaseModel):
    __tablename__ = "research_baselines"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    endpoint: Mapped[str] = mapped_column(String(1024), index=True)
    method: Mapped[str] = mapped_column(String(16), default="GET", index=True)
    auth_state: Mapped[str] = mapped_column(String(32), default="UNAUTHENTICATED", index=True)
    expected_status: Mapped[int] = mapped_column(Integer, default=200)
    expected_headers_json: Mapped[str] = mapped_column(Text, default="{}")
    structural_hash: Mapped[str] = mapped_column(String(64), default="")
    median_body_length: Mapped[int] = mapped_column(Integer, default=0)
    median_response_time_ms: Mapped[float] = mapped_column(Float, default=0.0)
    sample_count: Mapped[int] = mapped_column(Integer, default=1)
    last_verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class ResearchComparison(BaseModel):
    __tablename__ = "research_comparisons"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    baseline_id: Mapped[str | None] = mapped_column(
        ForeignKey("research_baselines.id", ondelete="SET NULL"), nullable=True, index=True
    )
    observation_id: Mapped[str | None] = mapped_column(
        ForeignKey("research_observations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    comparison_type: Mapped[str] = mapped_column(String(50), default="PARAMETER_MUTATION", index=True)
    status_changed: Mapped[bool] = mapped_column(Boolean, default=False)
    body_length_ratio: Mapped[float] = mapped_column(Float, default=1.0)
    content_type_changed: Mapped[bool] = mapped_column(Boolean, default=False)
    reflection_detected: Mapped[bool] = mapped_column(Boolean, default=False)
    error_signature_detected: Mapped[bool] = mapped_column(Boolean, default=False)
    auth_divergence: Mapped[str] = mapped_column(String(32), default="NONE", index=True)
    diff_summary: Mapped[str] = mapped_column(Text, default="")
    structural_diff_json: Mapped[str] = mapped_column(Text, default="[]")
    divergence_score: Mapped[float] = mapped_column(Float, default=0.0)


class ResearchParameter(BaseModel):
    __tablename__ = "research_parameters"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    endpoint: Mapped[str] = mapped_column(String(1024), index=True)
    method: Mapped[str] = mapped_column(String(16), default="GET", index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    location: Mapped[str] = mapped_column(String(32), default="QUERY", index=True)
    param_type: Mapped[str] = mapped_column(String(32), default="STRING")
    classification: Mapped[str] = mapped_column(String(64), default="GENERAL", index=True)
    observed_values_json: Mapped[str] = mapped_column(Text, default="[]")
    influences_response: Mapped[bool] = mapped_column(Boolean, default=False)
    influences_authz: Mapped[bool] = mapped_column(Boolean, default=False)
    influences_resource: Mapped[bool] = mapped_column(Boolean, default=False)
    influences_state: Mapped[bool] = mapped_column(Boolean, default=False)
    influences_redirect: Mapped[bool] = mapped_column(Boolean, default=False)
    influence_score: Mapped[float] = mapped_column(Float, default=0.0)


class ResearchAuthorizationState(BaseModel):
    __tablename__ = "research_authorization_states"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    principal_id: Mapped[str] = mapped_column(String(64), index=True)
    role: Mapped[str] = mapped_column(String(64), default="MEMBER", index=True)
    tenant_id: Mapped[str] = mapped_column(String(64), default="DEFAULT", index=True)
    resource_id: Mapped[str] = mapped_column(String(1024), index=True)
    resource_owner_principal_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    resource_owner_tenant_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    endpoint: Mapped[str] = mapped_column(String(1024), index=True)
    action: Mapped[str] = mapped_column(String(64), default="READ", index=True)
    access_result: Mapped[str] = mapped_column(String(32), default="UNKNOWN", index=True)
    is_cross_principal: Mapped[bool] = mapped_column(Boolean, default=False)
    is_cross_tenant: Mapped[bool] = mapped_column(Boolean, default=False)
    is_privilege_escalation: Mapped[bool] = mapped_column(Boolean, default=False)
    evidence_notes: Mapped[str] = mapped_column(Text, default="")


class ResearchStateTransition(BaseModel):
    __tablename__ = "research_state_transitions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    workflow_name: Mapped[str] = mapped_column(String(255), index=True)
    from_state: Mapped[str] = mapped_column(String(64), index=True)
    action: Mapped[str] = mapped_column(String(128), index=True)
    to_state: Mapped[str] = mapped_column(String(64), index=True)
    endpoint: Mapped[str] = mapped_column(String(1024), default="")
    is_allowed: Mapped[bool] = mapped_column(Boolean, default=True)
    is_expected: Mapped[bool] = mapped_column(Boolean, default=True)
    is_replayable: Mapped[bool] = mapped_column(Boolean, default=False)
    skipped_prerequisites_json: Mapped[str] = mapped_column(Text, default="[]")
    notes: Mapped[str] = mapped_column(Text, default="")


class ResearchValidationRun(BaseModel):
    __tablename__ = "research_validation_runs"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    hypothesis_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    finding_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    payload_id: Mapped[str] = mapped_column(String(64), index=True)
    target: Mapped[str] = mapped_column(String(1024), index=True)
    endpoint: Mapped[str] = mapped_column(String(1024), index=True)
    safety_checks_passed: Mapped[bool] = mapped_column(Boolean, default=False)
    execution_status: Mapped[str] = mapped_column(String(32), default="COMPLETED", index=True)
    confidence: Mapped[str] = mapped_column(String(20), default="LOW", index=True)
    is_false_positive: Mapped[bool] = mapped_column(Boolean, default=False)
    false_positive_reasons_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    executed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


# ==============================================================================
# Phase 25: Security Research Intelligence & Novelty Models
# ==============================================================================


class SecurityResearchInsight(BaseModel):
    __tablename__ = "security_research_insights"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    session_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    type: Mapped[str] = mapped_column(String(64), default="NOVEL_BEHAVIOR", index=True)
    title: Mapped[str] = mapped_column(String(512), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    subject_entities_json: Mapped[str] = mapped_column(Text, default="[]")
    related_entities_json: Mapped[str] = mapped_column(Text, default="[]")
    observation_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    hypothesis_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    novelty_score: Mapped[float] = mapped_column(Float, default=0.0)
    research_value_score: Mapped[float] = mapped_column(Float, default=0.0)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.5)
    chain_potential_score: Mapped[float] = mapped_column(Float, default=0.0)
    reproducibility_score: Mapped[float] = mapped_column(Float, default=1.0)
    status: Mapped[str] = mapped_column(String(32), default="DISCOVERED", index=True)
    last_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class SecurityInvariant(BaseModel):
    __tablename__ = "security_invariants"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    subject: Mapped[str] = mapped_column(String(255), index=True)
    predicate: Mapped[str] = mapped_column(String(128), index=True)
    expected_relation: Mapped[str] = mapped_column(Text)
    observed_relation: Mapped[str] = mapped_column(Text, default="")
    scope: Mapped[str] = mapped_column(String(255), default="GLOBAL", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    observation_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="PROPOSED", index=True)
    first_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    last_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class ResearchParameterInteraction(BaseModel):
    __tablename__ = "research_parameter_interactions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    endpoint: Mapped[str] = mapped_column(String(1024), index=True)
    method: Mapped[str] = mapped_column(String(16), default="GET", index=True)
    parameters_json: Mapped[str] = mapped_column(Text, default="[]")
    baseline_behavior: Mapped[str] = mapped_column(Text, default="")
    variant_behavior: Mapped[str] = mapped_column(Text, default="")
    interaction_type: Mapped[str] = mapped_column(String(64), default="PRECEDENCE", index=True)
    novelty_score: Mapped[float] = mapped_column(Float, default=0.0)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")


class ResearchAnomalyCluster(BaseModel):
    __tablename__ = "research_anomaly_clusters"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), index=True)
    representative_observation_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    observation_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    behavioral_signature: Mapped[str] = mapped_column(String(128), index=True)
    cluster_confidence: Mapped[float] = mapped_column(Float, default=0.7)
    novelty_score: Mapped[float] = mapped_column(Float, default=0.5)
    research_value: Mapped[float] = mapped_column(Float, default=0.5)
    member_count: Mapped[int] = mapped_column(Integer, default=1)


class ResearchGap(BaseModel):
    __tablename__ = "research_gaps"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    target: Mapped[str] = mapped_column(String(1024), index=True)
    gap_type: Mapped[str] = mapped_column(String(64), default="UNTESTED_SECURITY_BOUNDARY", index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)


class ResearchExperiment(BaseModel):
    __tablename__ = "research_experiments"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    session_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    objective: Mapped[str] = mapped_column(Text)
    hypothesis_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    target: Mapped[str] = mapped_column(String(1024), index=True)
    endpoint: Mapped[str] = mapped_column(String(1024), index=True)
    variables_json: Mapped[str] = mapped_column(Text, default="[]")
    mutations_json: Mapped[str] = mapped_column(Text, default="[]")
    expected_outcomes_json: Mapped[str] = mapped_column(Text, default="[]")
    stop_conditions_json: Mapped[str] = mapped_column(Text, default="[]")
    request_budget: Mapped[int] = mapped_column(Integer, default=10)
    requests_sent: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="DESIGNED", index=True)
    result_summary: Mapped[str] = mapped_column(Text, default="")
    reproducibility_data_json: Mapped[str] = mapped_column(Text, default="{}")


class ResearchChain(BaseModel):
    __tablename__ = "research_chains"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(512), index=True)
    target: Mapped[str] = mapped_column(String(1024), index=True)
    steps_json: Mapped[str] = mapped_column(Text, default="[]")
    chain_potential_score: Mapped[float] = mapped_column(Float, default=0.5)
    exploitability_assessment: Mapped[str] = mapped_column(String(32), default="MODERATE", index=True)
    status: Mapped[str] = mapped_column(String(32), default="HYPOTHETICAL", index=True)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")


class ResearchStrategyMetric(BaseModel):
    __tablename__ = "research_strategy_metrics"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    strategy_name: Mapped[str] = mapped_column(String(128), index=True)
    target_type: Mapped[str] = mapped_column(String(64), default="REST_API", index=True)
    experiments_count: Mapped[int] = mapped_column(Integer, default=0)
    useful_observations_count: Mapped[int] = mapped_column(Integer, default=0)
    validated_findings_count: Mapped[int] = mapped_column(Integer, default=0)
    false_positives_count: Mapped[int] = mapped_column(Integer, default=0)
    total_requests: Mapped[int] = mapped_column(Integer, default=0)
    strategy_value: Mapped[float] = mapped_column(Float, default=0.0)


class ResearchCorpusItem(BaseModel):
    __tablename__ = "research_corpus_items"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    pattern_type: Mapped[str] = mapped_column(String(64), index=True)
    technology_stack: Mapped[str] = mapped_column(String(128), default="GENERIC", index=True)
    behavior_summary: Mapped[str] = mapped_column(Text, default="")
    anonymized_payload_json: Mapped[str] = mapped_column(Text, default="{}")
    provenance: Mapped[str] = mapped_column(String(255), default="INTERNAL_RESEARCH")
    confidence: Mapped[float] = mapped_column(Float, default=0.7)


# ==============================================================================
# Phase 26: Security Agent & Bounded Autonomous Research Models
# ==============================================================================


class SecurityAgent(BaseModel):
    __tablename__ = "security_agents"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    agent_type: Mapped[str] = mapped_column(String(64), default="RESEARCH_AGENT", index=True)
    objective: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="IDLE", index=True)
    autonomy_level: Mapped[int] = mapped_column(Integer, default=1)
    scope_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    authorization_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    policy_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    resource_budget_json: Mapped[str] = mapped_column(Text, default="{}")
    request_budget: Mapped[int] = mapped_column(Integer, default=100)
    time_budget_minutes: Mapped[int] = mapped_column(Integer, default=30)
    created_by: Mapped[str] = mapped_column(String(64), default="system")


class SecurityAgentSession(BaseModel):
    __tablename__ = "security_agent_sessions"

    agent_id: Mapped[str] = mapped_column(
        ForeignKey("security_agents.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    objective: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="CREATED", index=True)
    initial_plan_json: Mapped[str] = mapped_column(Text, default="{}")
    current_plan_json: Mapped[str] = mapped_column(Text, default="{}")
    plan_revision: Mapped[int] = mapped_column(Integer, default=1)
    scope_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    authorization_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    policy_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    state_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    memory_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    action_count: Mapped[int] = mapped_column(Integer, default=0)
    observation_count: Mapped[int] = mapped_column(Integer, default=0)
    finding_count: Mapped[int] = mapped_column(Integer, default=0)
    budget_usage_json: Mapped[str] = mapped_column(Text, default="{}")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityAgentObjective(BaseModel):
    __tablename__ = "security_agent_objectives"

    session_id: Mapped[str] = mapped_column(
        ForeignKey("security_agent_sessions.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    objective_type: Mapped[str] = mapped_column(String(64), default="INVESTIGATE", index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    success_criteria_json: Mapped[str] = mapped_column(Text, default="[]")
    scope_json: Mapped[str] = mapped_column(Text, default="{}")
    constraints_json: Mapped[str] = mapped_column(Text, default="{}")
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    risk_tolerance: Mapped[str] = mapped_column(String(20), default="LOW")
    max_steps: Mapped[int] = mapped_column(Integer, default=50)
    max_requests: Mapped[int] = mapped_column(Integer, default=100)
    max_runtime_minutes: Mapped[int] = mapped_column(Integer, default=30)
    required_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    stop_conditions_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)


class SecurityAgentAction(BaseModel):
    __tablename__ = "security_agent_actions"

    session_id: Mapped[str] = mapped_column(
        ForeignKey("security_agent_sessions.id", ondelete="CASCADE"), index=True
    )
    action_type: Mapped[str] = mapped_column(String(64), default="OBSERVE", index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    target: Mapped[str] = mapped_column(String(1024), default="", index=True)
    endpoint: Mapped[str] = mapped_column(String(1024), default="", index=True)
    method: Mapped[str] = mapped_column(String(16), default="GET", index=True)
    input_reference: Mapped[str] = mapped_column(Text, default="")
    mutation_reference: Mapped[str] = mapped_column(Text, default="")
    required_capabilities_json: Mapped[str] = mapped_column(Text, default="[]")
    risk_level: Mapped[str] = mapped_column(String(32), default="LOW", index=True)
    scope_status: Mapped[str] = mapped_column(String(32), default="VERIFIED")
    authorization_status: Mapped[str] = mapped_column(String(32), default="VERIFIED")
    policy_status: Mapped[str] = mapped_column(String(32), default="VERIFIED")
    approval_status: Mapped[str] = mapped_column(String(32), default="NOT_REQUIRED")
    estimated_cost: Mapped[float] = mapped_column(Float, default=1.0)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    result_reference: Mapped[str] = mapped_column(Text, default="")
    execution_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityAgentMemory(BaseModel):
    __tablename__ = "security_agent_memories"

    session_id: Mapped[str] = mapped_column(
        ForeignKey("security_agent_sessions.id", ondelete="CASCADE"), index=True
    )
    memory_tier: Mapped[str] = mapped_column(String(32), default="WORKING", index=True)
    concept_type: Mapped[str] = mapped_column(String(64), default="OBSERVATION", index=True)
    content_json: Mapped[str] = mapped_column(Text, default="{}")
    source: Mapped[str] = mapped_column(String(255), default="")
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    scope: Mapped[str] = mapped_column(String(255), default="")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    validation_state: Mapped[str] = mapped_column(String(32), default="UNVERIFIED", index=True)


class SecurityAgentCheckpoint(BaseModel):
    __tablename__ = "security_agent_checkpoints"

    session_id: Mapped[str] = mapped_column(
        ForeignKey("security_agent_sessions.id", ondelete="CASCADE"), index=True
    )
    step_number: Mapped[int] = mapped_column(Integer, default=0, index=True)
    trigger_event: Mapped[str] = mapped_column(String(128), default="STEP_COMPLETED", index=True)
    state_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    plan_revision: Mapped[int] = mapped_column(Integer, default=1)
    budget_state_json: Mapped[str] = mapped_column(Text, default="{}")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    pending_actions_json: Mapped[str] = mapped_column(Text, default="[]")
    completed_actions_json: Mapped[str] = mapped_column(Text, default="[]")


class SecurityAgentScorecard(BaseModel):
    __tablename__ = "security_agent_scorecards"

    session_id: Mapped[str] = mapped_column(
        ForeignKey("security_agent_sessions.id", ondelete="CASCADE"), index=True
    )
    objective_progress: Mapped[float] = mapped_column(Float, default=0.0)
    useful_observations: Mapped[int] = mapped_column(Integer, default=0)
    research_value: Mapped[float] = mapped_column(Float, default=0.0)
    requests_used: Mapped[int] = mapped_column(Integer, default=0)
    time_used_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    budget_used_percent: Mapped[float] = mapped_column(Float, default=0.0)
    hypotheses_generated: Mapped[int] = mapped_column(Integer, default=0)
    hypotheses_disproven: Mapped[int] = mapped_column(Integer, default=0)
    hypotheses_validated: Mapped[int] = mapped_column(Integer, default=0)
    false_positives_avoided: Mapped[int] = mapped_column(Integer, default=0)
    findings_produced: Mapped[int] = mapped_column(Integer, default=0)
    evidence_quality_score: Mapped[float] = mapped_column(Float, default=1.0)
    reproducibility_score: Mapped[float] = mapped_column(Float, default=1.0)
    coverage_improvement: Mapped[float] = mapped_column(Float, default=0.0)
    scorecard_summary: Mapped[str] = mapped_column(Text, default="")


class SecurityAgentTemplate(BaseModel):
    __tablename__ = "security_agent_templates"

    template_name: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    agent_type: Mapped[str] = mapped_column(String(64), default="RESEARCH_AGENT", index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    objective_template: Mapped[str] = mapped_column(Text, default="")
    default_autonomy_level: Mapped[int] = mapped_column(Integer, default=1)
    default_budget_json: Mapped[str] = mapped_column(Text, default="{}")
    suggested_plan_dag_json: Mapped[str] = mapped_column(Text, default="[]")
    required_capabilities_json: Mapped[str] = mapped_column(Text, default="[]")
    constraints_json: Mapped[str] = mapped_column(Text, default="{}")
    is_builtin: Mapped[bool] = mapped_column(Boolean, default=True, index=True)


# ==============================================================================
# Phase 9: Distributed Security Platform, Integrations & Production Scale Models
# ==============================================================================


class Worker(BaseModel):
    __tablename__ = "workers"

    hostname: Mapped[str] = mapped_column(String(255), default="")
    process_id: Mapped[int] = mapped_column(Integer, default=0)
    version: Mapped[str] = mapped_column(String(50), default="0.1.0")
    status: Mapped[str] = mapped_column(String(32), default="STARTING", index=True)
    capabilities_json: Mapped[str] = mapped_column(Text, default="[]")
    current_task_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    last_heartbeat: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    resource_usage_json: Mapped[str] = mapped_column(Text, default="{}")
    auth_token_hash: Mapped[str] = mapped_column(String(128), default="")


class WorkerLease(BaseModel):
    __tablename__ = "worker_leases"

    task_id: Mapped[str] = mapped_column(String(36), index=True)
    worker_id: Mapped[str] = mapped_column(String(36), index=True)
    lease_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    lease_started: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    lease_expiry: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    attempt: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)


class DistributedEvent(BaseModel):
    __tablename__ = "distributed_events"

    event_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    event_type: Mapped[str] = mapped_column(String(100), index=True)
    aggregate_id: Mapped[str] = mapped_column(String(64), index=True)
    aggregate_version: Mapped[int] = mapped_column(Integer, default=1)
    sequence_number: Mapped[int] = mapped_column(Integer, default=1, index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    producer: Mapped[str] = mapped_column(String(100), default="horizon")
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class DistributedLock(BaseModel):
    __tablename__ = "distributed_locks"

    lock_key: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    owner_id: Mapped[str] = mapped_column(String(100))
    acquired_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Organization(BaseModel):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), index=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    settings_json: Mapped[str] = mapped_column(Text, default="{}")


class OrganizationMember(BaseModel):
    __tablename__ = "organization_members"

    org_id: Mapped[str] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[str] = mapped_column(String(32), default="ANALYST", index=True)


class CredentialReference(BaseModel):
    __tablename__ = "credential_references"

    name: Mapped[str] = mapped_column(String(255), index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    org_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    provider: Mapped[str] = mapped_column(String(100), default="LOCAL")
    scope: Mapped[str] = mapped_column(String(100), default="DEFAULT")
    key_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    rotated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityIncident(BaseModel):
    __tablename__ = "security_incidents"

    incident_type: Mapped[str] = mapped_column(String(100), index=True)
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    org_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    actor_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Integration(BaseModel):
    __tablename__ = "integrations"

    name: Mapped[str] = mapped_column(String(255), index=True)
    provider_type: Mapped[str] = mapped_column(String(50), index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    org_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    config_json: Mapped[str] = mapped_column(Text, default="{}")
    health_status: Mapped[str] = mapped_column(String(32), default="HEALTHY", index=True)
    last_health_check: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class WebhookDelivery(BaseModel):
    __tablename__ = "webhook_deliveries"

    integration_id: Mapped[str] = mapped_column(
        ForeignKey("integrations.id", ondelete="CASCADE"), index=True
    )
    event_id: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    attempt: Mapped[int] = mapped_column(Integer, default=1)
    response_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    response_body: Mapped[str] = mapped_column(Text, default="")
    delivered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class EvidenceBlob(BaseModel):
    __tablename__ = "evidence_blobs"

    evidence_id: Mapped[str] = mapped_column(
        ForeignKey("security_evidence.id", ondelete="CASCADE"), index=True
    )
    storage_backend: Mapped[str] = mapped_column(String(50), default="LOCAL")
    storage_path: Mapped[str] = mapped_column(String(1024))
    sha256_hash: Mapped[str] = mapped_column(String(64), index=True)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    content_type: Mapped[str] = mapped_column(String(100), default="application/octet-stream")
    lifecycle_state: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    retention_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ==============================================================================
# Phase 10: Autonomous Security Intelligence & Adaptive Bug-Bounty Engine Models
# ==============================================================================


class IntelligenceDecision(BaseModel):
    __tablename__ = "intelligence_decisions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    hypothesis_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_hypotheses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    target: Mapped[str] = mapped_column(String(1024), index=True)
    decision: Mapped[str] = mapped_column(String(50), default="INVESTIGATE", index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    expected_value: Mapped[str] = mapped_column(String(50), default="MEDIUM", index=True)
    estimated_cost: Mapped[str] = mapped_column(String(50), default="LOW", index=True)
    required_approval: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    policy_status: Mapped[str] = mapped_column(String(50), default="ALLOWED", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    executed: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    execution_details_json: Mapped[str] = mapped_column(Text, default="{}")


class OpportunityScore(BaseModel):
    __tablename__ = "opportunity_scores"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    hypothesis_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_hypotheses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    target: Mapped[str] = mapped_column(String(1024), index=True)
    relevance: Mapped[float] = mapped_column(Float, default=0.0)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    exposure: Mapped[float] = mapped_column(Float, default=0.0)
    impact_potential: Mapped[float] = mapped_column(Float, default=0.0)
    investigation_value: Mapped[float] = mapped_column(Float, default=0.0)
    novelty: Mapped[float] = mapped_column(Float, default=0.0)
    chain_potential: Mapped[float] = mapped_column(Float, default=0.0)
    regression_risk: Mapped[float] = mapped_column(Float, default=0.0)
    investigation_score: Mapped[float] = mapped_column(Float, default=0.0, index=True)
    reasons_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)


class IntelligenceObservation(BaseModel):
    __tablename__ = "intelligence_observations"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    hypothesis_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_hypotheses.id", ondelete="SET NULL"), nullable=True, index=True
    )
    observation_type: Mapped[str] = mapped_column(String(64), index=True)
    target: Mapped[str] = mapped_column(String(1024), index=True)
    endpoint: Mapped[str] = mapped_column(String(1024), default="", index=True)
    parameter: Mapped[str] = mapped_column(String(255), default="")
    context_json: Mapped[str] = mapped_column(Text, default="{}")
    evidence_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    impact_on_hypothesis: Mapped[str] = mapped_column(String(50), default="NEUTRAL", index=True)
    confidence_delta: Mapped[float] = mapped_column(Float, default=0.0)


class SecurityCase(BaseModel):
    __tablename__ = "security_cases"

    case_id: Mapped[str | None] = mapped_column(String(64), unique=True, index=True, nullable=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=True
    )
    program_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    title: Mapped[str] = mapped_column(String(255), index=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str] = mapped_column(Text, default="")
    objective: Mapped[str] = mapped_column(Text, default="")
    case_type: Mapped[str] = mapped_column(String(64), default="SECURITY_OBJECTIVE", index=True)

    scope: Mapped[str] = mapped_column(String(255), default="*")
    environment: Mapped[str] = mapped_column(String(64), default="production", index=True)
    version: Mapped[str] = mapped_column(String(64), default="1.0.0")
    authorization_reference: Mapped[str] = mapped_column(String(128), default="AUTHORIZED")

    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    conclusion: Mapped[str] = mapped_column(String(32), default="INCONCLUSIVE", index=True)
    support_level: Mapped[str] = mapped_column(String(32), default="NONE", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)

    assigned_to: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    owner: Mapped[str] = mapped_column(String(128), default="system")
    report_ready: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    duplicate_status: Mapped[str] = mapped_column(String(32), default="UNIQUE", index=True)

    hypothesis_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    findings_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_assets_json: Mapped[str] = mapped_column(Text, default="[]")
    attack_path_json: Mapped[str] = mapped_column(Text, default="{}")
    timeline_json: Mapped[str] = mapped_column(Text, default="[]")
    analyst_notes_json: Mapped[str] = mapped_column(Text, default="[]")

    claim_references_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_references_json: Mapped[str] = mapped_column(Text, default="[]")
    proof_references_json: Mapped[str] = mapped_column(Text, default="[]")
    supporting_arguments_json: Mapped[str] = mapped_column(Text, default="[]")
    contradicting_arguments_json: Mapped[str] = mapped_column(Text, default="[]")
    assumptions_json: Mapped[str] = mapped_column(Text, default="[]")
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    unknowns_json: Mapped[str] = mapped_column(Text, default="[]")
    coverage_json: Mapped[str] = mapped_column(Text, default="{}")
    gaps_json: Mapped[str] = mapped_column(Text, default="[]")
    dependencies_json: Mapped[str] = mapped_column(Text, default="[]")

    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityRegression(BaseModel):
    __tablename__ = "security_regressions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    target: Mapped[str] = mapped_column(String(1024), index=True)
    property_name: Mapped[str] = mapped_column(String(255), index=True)
    previous_state_json: Mapped[str] = mapped_column(Text, default="{}")
    current_state_json: Mapped[str] = mapped_column(Text, default="{}")
    significance: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    evidence_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    recommended_verification: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="DETECTED", index=True)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class StrategyStatistic(BaseModel):
    __tablename__ = "strategy_statistics"

    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    strategy_name: Mapped[str] = mapped_column(String(100), index=True)
    total_runs: Mapped[int] = mapped_column(Integer, default=0)
    success_count: Mapped[int] = mapped_column(Integer, default=0)
    failure_count: Mapped[int] = mapped_column(Integer, default=0)
    timeout_count: Mapped[int] = mapped_column(Integer, default=0)
    avg_duration_ms: Mapped[float] = mapped_column(Float, default=0.0)
    findings_produced: Mapped[int] = mapped_column(Integer, default=0)
    duplicates_produced: Mapped[int] = mapped_column(Integer, default=0)
    target_compatibility_json: Mapped[str] = mapped_column(Text, default="{}")
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class IntelligenceApproval(BaseModel):
    __tablename__ = "intelligence_approvals"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    requested_action: Mapped[str] = mapped_column(String(100), index=True)
    target: Mapped[str] = mapped_column(String(1024), index=True)
    rationale: Mapped[str] = mapped_column(Text, default="")
    policy_context_json: Mapped[str] = mapped_column(Text, default="{}")
    risk_level: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    evidence_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    requester_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    approver_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    rejection_reason: Mapped[str] = mapped_column(Text, default="")
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ==============================================================================
# Phase 11: Security Knowledge Graph, Campaign Intelligence & Learning Models
# ==============================================================================


class KnowledgeObject(BaseModel):
    __tablename__ = "knowledge_objects"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    knowledge_type: Mapped[str] = mapped_column(String(50), default="SECURITY", index=True)
    subject: Mapped[str] = mapped_column(String(1024), index=True)
    predicate: Mapped[str] = mapped_column(String(100), index=True)
    object: Mapped[str] = mapped_column(Text)
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    source: Mapped[str] = mapped_column(String(100), default="DISCOVERY", index=True)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    first_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    last_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    observation_count: Mapped[int] = mapped_column(Integer, default=1)
    validity_interval_sec: Mapped[int] = mapped_column(Integer, default=604800)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    provenance_json: Mapped[str] = mapped_column(Text, default="{}")

    project: Mapped["Project"] = relationship(back_populates="knowledge_objects")


class SecurityPattern(BaseModel):
    __tablename__ = "security_patterns"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    pattern_type: Mapped[str] = mapped_column(String(50), default="ENDPOINT_BEHAVIOR", index=True)
    indicators_json: Mapped[str] = mapped_column(Text, default="[]")
    occurrences_count: Mapped[int] = mapped_column(Integer, default=1)
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    affected_entities_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="OBSERVED", index=True)
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    # Phase 37 Adaptive Learning Extensions
    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    conditions_json: Mapped[str] = mapped_column(Text, default="[]")
    contradiction_count: Mapped[int] = mapped_column(Integer, default=0)
    support_count: Mapped[int] = mapped_column(Integer, default=1)
    verification_method: Mapped[str | None] = mapped_column(String(64), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    project: Mapped["Project"] = relationship(back_populates="security_patterns")


class KnowledgeConflict(BaseModel):
    __tablename__ = "knowledge_conflicts"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    knowledge_id_a: Mapped[str] = mapped_column(
        ForeignKey("knowledge_objects.id", ondelete="CASCADE"), index=True
    )
    knowledge_id_b: Mapped[str] = mapped_column(
        ForeignKey("knowledge_objects.id", ondelete="CASCADE"), index=True
    )
    conflict_type: Mapped[str] = mapped_column(String(50), default="PROPERTY_MISMATCH", index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="DETECTED", index=True)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project: Mapped["Project"] = relationship(back_populates="knowledge_conflicts")


class KnowledgeSnapshot(BaseModel):
    __tablename__ = "knowledge_snapshots"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255), index=True)
    snapshot_type: Mapped[str] = mapped_column(String(50), default="PERIODIC", index=True)
    entities_count: Mapped[int] = mapped_column(Integer, default=0)
    relationships_count: Mapped[int] = mapped_column(Integer, default=0)
    findings_count: Mapped[int] = mapped_column(Integer, default=0)
    hypotheses_count: Mapped[int] = mapped_column(Integer, default=0)
    stats_json: Mapped[str] = mapped_column(Text, default="{}")
    summary_json: Mapped[str] = mapped_column(Text, default="{}")

    project: Mapped["Project"] = relationship(back_populates="knowledge_snapshots")


class CampaignPlanRecord(BaseModel):
    __tablename__ = "campaign_plans"

    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("security_campaigns.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    version: Mapped[int] = mapped_column(Integer, default=1)
    plan_json: Mapped[str] = mapped_column(Text, default="{}")
    dag_json: Mapped[str] = mapped_column(Text, default="{}")
    milestones_json: Mapped[str] = mapped_column(Text, default="[]")
    stop_conditions_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)
    recommended_workflow: Mapped[str] = mapped_column(String(100), default="full_security_audit")
    estimated_cost: Mapped[str] = mapped_column(String(50), default="MEDIUM")
    expected_value: Mapped[str] = mapped_column(String(50), default="HIGH")
    approval_required: Mapped[bool] = mapped_column(Boolean, default=False)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    project: Mapped["Project"] = relationship(back_populates="campaign_plans")


# ==============================================================================
# Phase 12: Security Operations, Remediation Intelligence & Program Management
# ==============================================================================


class SecurityIssue(BaseModel):
    __tablename__ = "security_issues"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    finding_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_findings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    case_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_cases.id", ondelete="SET NULL"), nullable=True, index=True
    )
    asset_id: Mapped[str | None] = mapped_column(
        ForeignKey("assets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="DISCOVERED", index=True)
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    priority_score: Mapped[float] = mapped_column(Float, default=50.0, index=True)
    owner_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    owner_type: Mapped[str] = mapped_column(String(32), default="UNASSIGNED", index=True)
    team_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    service_name: Mapped[str] = mapped_column(String(100), default="", index=True)
    environment: Mapped[str] = mapped_column(String(32), default="PRODUCTION", index=True)
    business_criticality: Mapped[str] = mapped_column(String(20), default="HIGH", index=True)
    data_sensitivity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    remediation_guidance: Mapped[str] = mapped_column(Text, default="")
    affected_endpoints_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    tags_json: Mapped[str] = mapped_column(Text, default="[]")
    priority_factors_json: Mapped[str] = mapped_column(Text, default="{}")
    root_cause_cluster_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    sla_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    sla_status: Mapped[str] = mapped_column(String(32), default="RUNNING", index=True)
    reopened_count: Mapped[int] = mapped_column(Integer, default=0)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reopened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source: Mapped[str] = mapped_column(String(64), default="SCANNER", index=True)

    project: Mapped["Project"] = relationship(back_populates="security_issues")
    tasks: Mapped[list["RemediationTask"]] = relationship(
        back_populates="issue", cascade="all, delete-orphan"
    )
    assignments: Mapped[list["IssueAssignmentHistory"]] = relationship(
        back_populates="issue", cascade="all, delete-orphan"
    )
    comments: Mapped[list["IssueComment"]] = relationship(
        back_populates="issue", cascade="all, delete-orphan"
    )
    exceptions: Mapped[list["SecurityException"]] = relationship(
        back_populates="issue", cascade="all, delete-orphan"
    )


class IssueAssignmentHistory(BaseModel):
    __tablename__ = "issue_assignment_history"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    issue_id: Mapped[str] = mapped_column(
        ForeignKey("security_issues.id", ondelete="CASCADE"), index=True
    )
    previous_owner: Mapped[str | None] = mapped_column(String(64), nullable=True)
    new_owner: Mapped[str] = mapped_column(String(64), index=True)
    owner_type: Mapped[str] = mapped_column(String(32), default="USER")
    actor_id: Mapped[str] = mapped_column(String(64))
    reason: Mapped[str] = mapped_column(Text, default="")
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    issue: Mapped["SecurityIssue"] = relationship(back_populates="assignments")

    @property
    def owner_id(self) -> str:
        return self.new_owner


class AssetOwnership(BaseModel):
    __tablename__ = "asset_ownership"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    asset_id: Mapped[str] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), unique=True, index=True
    )
    owner_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    owner_team: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    service_name: Mapped[str] = mapped_column(String(100), default="", index=True)
    business_criticality: Mapped[str] = mapped_column(String(20), default="HIGH", index=True)
    environment: Mapped[str] = mapped_column(String(32), default="PRODUCTION", index=True)
    data_sensitivity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)

    project: Mapped["Project"] = relationship(back_populates="asset_ownerships")


class SLAPolicy(BaseModel):
    __tablename__ = "sla_policies"

    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(100), index=True)
    critical_hours: Mapped[int] = mapped_column(Integer, default=168)
    high_hours: Mapped[int] = mapped_column(Integer, default=336)
    medium_hours: Mapped[int] = mapped_column(Integer, default=720)
    low_hours: Mapped[int] = mapped_column(Integer, default=2160)
    reminder_pct: Mapped[float] = mapped_column(Float, default=75.0)
    escalation_pct: Mapped[float] = mapped_column(Float, default=90.0)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)

    project: Mapped["Project | None"] = relationship(back_populates="sla_policies")


class SLAInstance(BaseModel):
    __tablename__ = "sla_instances"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    issue_id: Mapped[str] = mapped_column(
        ForeignKey("security_issues.id", ondelete="CASCADE"), unique=True, index=True
    )
    policy_id: Mapped[str | None] = mapped_column(
        ForeignKey("sla_policies.id", ondelete="SET NULL"), nullable=True
    )
    start_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    total_paused_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    is_paused: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    is_breached: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    breached_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_within_sla: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    pauses: Mapped[list["SLAPauseRecord"]] = relationship(
        back_populates="sla_instance", cascade="all, delete-orphan"
    )


class SLAPauseRecord(BaseModel):
    __tablename__ = "sla_pause_records"

    sla_instance_id: Mapped[str] = mapped_column(
        ForeignKey("sla_instances.id", ondelete="CASCADE"), index=True
    )
    actor_id: Mapped[str] = mapped_column(String(64))
    reason: Mapped[str] = mapped_column(String(50))
    notes: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    sla_instance: Mapped["SLAInstance"] = relationship(back_populates="pauses")


class RemediationTask(BaseModel):
    __tablename__ = "remediation_tasks"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    issue_id: Mapped[str] = mapped_column(
        ForeignKey("security_issues.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    owner: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="TODO", index=True)
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    issue: Mapped["SecurityIssue"] = relationship(back_populates="tasks")
    project: Mapped["Project"] = relationship(back_populates="remediation_tasks")


class RemediationDependency(BaseModel):
    __tablename__ = "remediation_task_dependencies"

    task_id: Mapped[str] = mapped_column(
        ForeignKey("remediation_tasks.id", ondelete="CASCADE"), index=True
    )
    depends_on_task_id: Mapped[str] = mapped_column(
        ForeignKey("remediation_tasks.id", ondelete="CASCADE"), index=True
    )
    dependency_type: Mapped[str] = mapped_column(String(32), default="BLOCKS")


class SecurityException(BaseModel):
    __tablename__ = "security_exceptions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    issue_id: Mapped[str] = mapped_column(
        ForeignKey("security_issues.id", ondelete="CASCADE"), index=True
    )
    exception_type: Mapped[str] = mapped_column(String(50), default="ACCEPTED_RISK", index=True)
    reason: Mapped[str] = mapped_column(Text)
    business_justification: Mapped[str] = mapped_column(Text, default="")
    compensating_controls: Mapped[str] = mapped_column(Text, default="")
    requester_id: Mapped[str] = mapped_column(String(64), index=True)
    approver_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    expiration_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    review_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str] = mapped_column(Text, default="")

    issue: Mapped["SecurityIssue"] = relationship(back_populates="exceptions")
    project: Mapped["Project"] = relationship(back_populates="security_exceptions")


class IssueComment(BaseModel):
    __tablename__ = "issue_comments"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    issue_id: Mapped[str] = mapped_column(
        ForeignKey("security_issues.id", ondelete="CASCADE"), index=True
    )
    author_id: Mapped[str] = mapped_column(String(64), index=True)
    content: Mapped[str] = mapped_column(Text)
    comment_type: Mapped[str] = mapped_column(String(32), default="USER_COMMENT")

    issue: Mapped["SecurityIssue"] = relationship(back_populates="comments")


class RootCauseClusterRecord(BaseModel):
    __tablename__ = "root_cause_clusters"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), index=True)
    cluster_type: Mapped[str] = mapped_column(String(50), default="SHARED_ENDPOINT", index=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[str] = mapped_column(String(32), default="LIKELY", index=True)
    issue_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    recommendation: Mapped[str] = mapped_column(Text, default="")
    affected_service: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)


# ==============================================================================
# Phase 13: Continuous Security Validation & Detection Engineering Models
# ==============================================================================


class SecurityControl(BaseModel):
    __tablename__ = "security_controls"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    control_id: Mapped[str] = mapped_column(String(64), index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(64), default="CONFIGURATION", index=True)
    objective: Mapped[str] = mapped_column(Text, default="")
    expected_behavior: Mapped[str] = mapped_column(Text, default="")
    validation_level: Mapped[str] = mapped_column(String(32), default="STANDARD", index=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    criticality: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    scope: Mapped[str] = mapped_column(String(255), default="*")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    expectations: Mapped[list["ControlExpectation"]] = relationship(
        back_populates="control", cascade="all, delete-orphan"
    )


class ControlExpectation(BaseModel):
    __tablename__ = "control_expectations"

    control_id: Mapped[str] = mapped_column(
        ForeignKey("security_controls.id", ondelete="CASCADE"), index=True
    )
    expectation_id: Mapped[str] = mapped_column(String(64), index=True)
    target_type: Mapped[str] = mapped_column(String(50), default="ENDPOINT", index=True)
    target_reference: Mapped[str] = mapped_column(String(1024), default="*", index=True)
    expected_behavior: Mapped[str] = mapped_column(Text, default="")
    evaluation_logic: Mapped[str] = mapped_column(String(64), default="EQUALS")
    evidence_requirements_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence_threshold: Mapped[float] = mapped_column(Float, default=0.8)

    control: Mapped["SecurityControl"] = relationship(back_populates="expectations")


class ValidationObjective(BaseModel):
    __tablename__ = "validation_objectives"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    objective_id: Mapped[str] = mapped_column(String(64), index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(64), default="ACCESS_CONTROL", index=True)
    risk_level: Mapped[str] = mapped_column(String(20), default="LOW", index=True)
    required_authorization: Mapped[str] = mapped_column(String(50), default="OPERATOR")
    supported_profiles_json: Mapped[str] = mapped_column(Text, default="[]")
    validation_methods_json: Mapped[str] = mapped_column(Text, default="[]")


class ValidationPlan(BaseModel):
    """Actionable, dependency-aware security validation plan satisfying revalidation requirements."""

    __tablename__ = "validation_plans"

    # Core identification & scope
    plan_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    source_requirement_id: Mapped[str] = mapped_column(String(64), default="", index=True)

    # Phase 13 compatibility
    name: Mapped[str] = mapped_column(String(255), default="", index=True)
    objective_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    control_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    scope_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    configuration_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    authorization_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    profile: Mapped[str] = mapped_column(String(32), default="OBSERVE", index=True)
    approval_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    created_by: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Phase 49 target & validation specification
    target_type: Mapped[str] = mapped_column(String(64), default="SECURITY_CASE", index=True)
    target_id: Mapped[str] = mapped_column(String(255), default="", index=True)
    security_property: Mapped[str] = mapped_column(String(255), default="AUTHORIZATION", index=True)

    scope: Mapped[str] = mapped_column(String(255), default="*")
    environment: Mapped[str] = mapped_column(String(64), default="production", index=True)
    version: Mapped[str] = mapped_column(String(64), default="1.0.0", index=True)

    objective: Mapped[str] = mapped_column(Text, default="")
    validation_type: Mapped[str] = mapped_column(String(64), default="TARGETED_SECURITY_TEST", index=True)
    priority: Mapped[str] = mapped_column(String(32), default="HIGH", index=True)
    scheduling_class: Mapped[str] = mapped_column(String(32), default="STANDARD", index=True)
    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)

    plan_version: Mapped[int] = mapped_column(Integer, default=1)
    prerequisites_json: Mapped[str] = mapped_column(Text, default="[]")
    validation_steps_json: Mapped[str] = mapped_column(Text, default="[]")
    completion_conditions_json: Mapped[str] = mapped_column(Text, default="{}")
    evidence_requirements_json: Mapped[str] = mapped_column(Text, default="[]")
    authorization_context_json: Mapped[str] = mapped_column(Text, default="{}")

    reasons_json: Mapped[str] = mapped_column(Text, default="[]")
    caused_by_json: Mapped[str] = mapped_column(Text, default="[]")
    superseded_by_plan_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class ValidationScenario(BaseModel):
    __tablename__ = "validation_scenarios"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    scenario_id: Mapped[str] = mapped_column(String(64), index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    objective: Mapped[str] = mapped_column(String(255), default="")
    category: Mapped[str] = mapped_column(String(64), default="AUTHENTICATION", index=True)
    prerequisites_json: Mapped[str] = mapped_column(Text, default="[]")
    actions_json: Mapped[str] = mapped_column(Text, default="[]")
    expected_observations_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_requirements_json: Mapped[str] = mapped_column(Text, default="[]")
    safety_constraints_json: Mapped[str] = mapped_column(Text, default="{}")
    cleanup_requirements_json: Mapped[str] = mapped_column(Text, default="[]")
    timeout: Mapped[int] = mapped_column(Integer, default=30)


class ValidationEvidenceRecord(BaseModel):
    __tablename__ = "validation_evidence_records"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    validation_id: Mapped[str] = mapped_column(String(64), index=True)
    control_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    evidence_type: Mapped[str] = mapped_column(String(50), default="HTTP_RESPONSE", index=True)
    source: Mapped[str] = mapped_column(String(255))
    observation_json: Mapped[str] = mapped_column(Text, default="{}")
    expected_result: Mapped[str] = mapped_column(Text, default="")
    actual_result: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[float] = mapped_column(Float, default=0.9)
    integrity_hash: Mapped[str] = mapped_column(String(64), index=True)
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class ValidationResultRecord(BaseModel):
    __tablename__ = "validation_results"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    plan_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    validation_id: Mapped[str] = mapped_column(String(64), index=True)
    control_id: Mapped[str] = mapped_column(String(64), index=True)
    objective_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    target: Mapped[str] = mapped_column(String(1024), index=True)
    expected: Mapped[str] = mapped_column(Text, default="")
    observed: Mapped[str] = mapped_column(Text, default="")
    result: Mapped[str] = mapped_column(String(32), default="INCONCLUSIVE", index=True)
    evaluation_type: Mapped[str] = mapped_column(String(32), default="OBSERVATION", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    executed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class ControlGapRecord(BaseModel):
    __tablename__ = "control_gaps"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    gap_id: Mapped[str] = mapped_column(String(64), index=True)
    control_id: Mapped[str] = mapped_column(String(64), index=True)
    validation_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    issue_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_issues.id", ondelete="SET NULL"), nullable=True, index=True
    )
    target: Mapped[str] = mapped_column(String(1024), index=True)
    title: Mapped[str] = mapped_column(String(255), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    first_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)


class DetectionRule(BaseModel):
    __tablename__ = "detection_rules"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    rule_id: Mapped[str] = mapped_column(String(64), index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(64), default="NETWORK", index=True)
    expected_signal: Mapped[str] = mapped_column(Text, default="")
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    source: Mapped[str] = mapped_column(String(100), default="SIEM", index=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    conditions_json: Mapped[str] = mapped_column(Text, default="{}")


class DetectionCoverageRecord(BaseModel):
    __tablename__ = "detection_coverage"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    coverage_id: Mapped[str] = mapped_column(String(64), index=True)
    control_id: Mapped[str] = mapped_column(String(64), index=True)
    detection_rule_id: Mapped[str] = mapped_column(String(64), index=True)
    target: Mapped[str] = mapped_column(String(1024), index=True)
    expected_signal: Mapped[str] = mapped_column(Text, default="")
    observed_signal: Mapped[str] = mapped_column(Text, default="")
    coverage_status: Mapped[str] = mapped_column(String(32), default="UNKNOWN", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    assessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


# ==============================================================================
# Phase 14: Security Decision Intelligence, Risk Optimization & Adaptive Assessment
# ==============================================================================


class SecurityDecision(BaseModel):
    __tablename__ = "security_decisions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    decision_id: Mapped[str] = mapped_column(String(64), index=True)
    decision_type: Mapped[str] = mapped_column(String(32), default="INVESTIGATE", index=True)
    subject_type: Mapped[str] = mapped_column(String(50), default="ASSET", index=True)
    subject_id: Mapped[str] = mapped_column(String(64), index=True)
    target: Mapped[str] = mapped_column(String(1024), default="", index=True)
    recommendation: Mapped[str] = mapped_column(Text, default="")
    rationale: Mapped[str] = mapped_column(Text, default="")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    expected_value: Mapped[float] = mapped_column(Float, default=50.0)
    cost: Mapped[float] = mapped_column(Float, default=10.0)
    risk: Mapped[float] = mapped_column(Float, default=50.0, index=True)
    policy_constraints_json: Mapped[str] = mapped_column(Text, default="{}")
    approval_required: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    status: Mapped[str] = mapped_column(String(32), default="RECOMMENDED", index=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)


class DecisionFactorRecord(BaseModel):
    __tablename__ = "decision_factors"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    decision_id: Mapped[str] = mapped_column(
        ForeignKey("security_decisions.id", ondelete="CASCADE"), index=True
    )
    factor_name: Mapped[str] = mapped_column(String(100), index=True)
    factor_category: Mapped[str] = mapped_column(String(50), default="TECHNICAL", index=True)
    raw_value: Mapped[str] = mapped_column(String(255), default="")
    normalized_value: Mapped[float] = mapped_column(Float, default=0.5)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    source: Mapped[str] = mapped_column(String(100), default="SYSTEM")


class DecisionAlternativeRecord(BaseModel):
    __tablename__ = "decision_alternatives"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    decision_id: Mapped[str] = mapped_column(
        ForeignKey("security_decisions.id", ondelete="CASCADE"), index=True
    )
    action_name: Mapped[str] = mapped_column(String(100), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    cost: Mapped[float] = mapped_column(Float, default=10.0)
    expected_value: Mapped[float] = mapped_column(Float, default=50.0)
    risk: Mapped[float] = mapped_column(Float, default=20.0)
    approval_required: Mapped[bool] = mapped_column(Boolean, default=False)


class DecisionConflictRecord(BaseModel):
    __tablename__ = "decision_conflicts"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    decision_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_decisions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    conflict_type: Mapped[str] = mapped_column(String(64), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    conflicting_factors_json: Mapped[str] = mapped_column(Text, default="{}")
    recommended_resolution: Mapped[str] = mapped_column(Text, default="")
    required_human_input: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)


class DecisionOutcomeRecord(BaseModel):
    __tablename__ = "decision_outcomes"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    decision_id: Mapped[str] = mapped_column(
        ForeignKey("security_decisions.id", ondelete="CASCADE"), index=True
    )
    action_taken: Mapped[str] = mapped_column(String(100), index=True)
    result_status: Mapped[str] = mapped_column(String(32), default="COMPLETED", index=True)
    analyst_override: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    override_reason: Mapped[str] = mapped_column(Text, default="")
    feedback_notes: Mapped[str] = mapped_column(Text, default="")
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityRiskScenario(BaseModel):
    __tablename__ = "security_risk_scenarios"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    scenario_id: Mapped[str] = mapped_column(String(64), index=True)
    target: Mapped[str] = mapped_column(String(1024), index=True)
    asset_id: Mapped[str | None] = mapped_column(
        ForeignKey("assets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    threat_condition: Mapped[str] = mapped_column(Text, default="")
    security_weakness: Mapped[str] = mapped_column(Text, default="")
    possible_consequence: Mapped[str] = mapped_column(Text, default="")
    supporting_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence: Mapped[float] = mapped_column(Float, default=0.7)
    status: Mapped[str] = mapped_column(String(32), default="HYPOTHETICAL", index=True)


class RiskFactorRecord(BaseModel):
    __tablename__ = "risk_factors"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    subject_type: Mapped[str] = mapped_column(String(50), default="ASSET", index=True)
    subject_id: Mapped[str] = mapped_column(String(64), index=True)
    category: Mapped[str] = mapped_column(String(50), default="TECHNICAL", index=True)
    name: Mapped[str] = mapped_column(String(100), index=True)
    raw_value: Mapped[str] = mapped_column(String(255), default="")
    normalized_value: Mapped[float] = mapped_column(Float, default=0.5)
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    source: Mapped[str] = mapped_column(String(100), default="SYSTEM")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")


class RemediationOpportunityRecord(BaseModel):
    __tablename__ = "remediation_opportunities"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    opportunity_id: Mapped[str] = mapped_column(String(64), index=True)
    cluster_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    affected_issues_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_assets_json: Mapped[str] = mapped_column(Text, default="[]")
    current_risk: Mapped[float] = mapped_column(Float, default=50.0, index=True)
    potential_risk_reduction: Mapped[float] = mapped_column(Float, default=20.0)
    estimated_effort: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)
    regression_risk: Mapped[float] = mapped_column(Float, default=10.0)
    recommended_action: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)


class StrategyPerformanceRecord(BaseModel):
    __tablename__ = "strategy_performances"

    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    strategy_name: Mapped[str] = mapped_column(String(100), index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    successes: Mapped[int] = mapped_column(Integer, default=0)
    false_positives: Mapped[int] = mapped_column(Integer, default=0)
    inconclusive_count: Mapped[int] = mapped_column(Integer, default=0)
    avg_cost: Mapped[float] = mapped_column(Float, default=0.0)
    avg_info_gain: Mapped[float] = mapped_column(Float, default=0.0)
    avg_duration_ms: Mapped[float] = mapped_column(Float, default=0.0)
    last_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityPostureSnapshot(BaseModel):
    __tablename__ = "security_posture_snapshots"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    snapshot_id: Mapped[str] = mapped_column(String(64), index=True)
    exposure_score: Mapped[float] = mapped_column(Float, default=50.0)
    vulnerability_score: Mapped[float] = mapped_column(Float, default=50.0)
    control_effectiveness_score: Mapped[float] = mapped_column(Float, default=50.0)
    detection_coverage_score: Mapped[float] = mapped_column(Float, default=50.0)
    remediation_health_score: Mapped[float] = mapped_column(Float, default=50.0)
    regression_rate_score: Mapped[float] = mapped_column(Float, default=0.0)
    security_debt_score: Mapped[float] = mapped_column(Float, default=50.0)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.8)
    overall_posture_score: Mapped[float] = mapped_column(Float, default=50.0, index=True)
    metrics_json: Mapped[str] = mapped_column(Text, default="{}")
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


# ==============================================================================
# Phase 15: Threat Intelligence Fusion, External Security Context & Federation
# ==============================================================================


class IntelligenceSourceRecord(BaseModel):
    __tablename__ = "intelligence_sources"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(100), index=True)
    source_type: Mapped[str] = mapped_column(String(50), default="COMMUNITY_SOURCE", index=True)
    feed_format: Mapped[str] = mapped_column(String(32), default="JSON", index=True)
    endpoint_url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    auth_type: Mapped[str] = mapped_column(String(32), default="NONE")
    credential_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sync_interval_sec: Mapped[int] = mapped_column(Integer, default=86400)
    trust_tier: Mapped[str] = mapped_column(String(20), default="TIER_3", index=True)
    reliability_score: Mapped[float] = mapped_column(Float, default=0.7)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    objects_ingested_count: Mapped[int] = mapped_column(Integer, default=0)
    rate_limit_per_minute: Mapped[int] = mapped_column(Integer, default=60)
    config_json: Mapped[str] = mapped_column(Text, default="{}")

    objects: Mapped[list["IntelligenceObjectRecord"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )
    trust_evaluations: Mapped[list["SourceTrustRecord"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )
    performances: Mapped[list["SourcePerformanceRecord"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )


class SourceTrustRecord(BaseModel):
    __tablename__ = "source_trust_evaluations"

    source_id: Mapped[str] = mapped_column(
        ForeignKey("intelligence_sources.id", ondelete="CASCADE"), index=True
    )
    reliability_score: Mapped[float] = mapped_column(Float, default=0.7)
    historical_accuracy: Mapped[float] = mapped_column(Float, default=0.8)
    freshness_score: Mapped[float] = mapped_column(Float, default=0.9)
    completeness_score: Mapped[float] = mapped_column(Float, default=0.8)
    conflict_rate: Mapped[float] = mapped_column(Float, default=0.05)
    false_positive_rate: Mapped[float] = mapped_column(Float, default=0.05)
    utility_score: Mapped[float] = mapped_column(Float, default=0.7)
    evaluation_factors_json: Mapped[str] = mapped_column(Text, default="{}")
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    source: Mapped["IntelligenceSourceRecord"] = relationship(back_populates="trust_evaluations")


class IntelligenceObjectRecord(BaseModel):
    __tablename__ = "intelligence_objects"

    intelligence_id: Mapped[str] = mapped_column(String(64), index=True)
    source_id: Mapped[str] = mapped_column(
        ForeignKey("intelligence_sources.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    object_type: Mapped[str] = mapped_column(String(50), default="INDICATOR", index=True)
    original_value: Mapped[str] = mapped_column(String(2048))
    normalized_value: Mapped[str] = mapped_column(String(2048), index=True)
    normalization_method: Mapped[str] = mapped_column(String(64), default="CANONICAL")
    canonical_hash: Mapped[str] = mapped_column(String(64), index=True)
    title: Mapped[str] = mapped_column(String(255), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[float] = mapped_column(Float, default=0.7)
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    lifecycle_status: Mapped[str] = mapped_column(String(32), default="NORMALIZED", index=True)
    freshness_state: Mapped[str] = mapped_column(String(32), default="FRESH", index=True)
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    raw_payload_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    attributes_json: Mapped[str] = mapped_column(Text, default="{}")

    source: Mapped["IntelligenceSourceRecord"] = relationship(back_populates="objects")
    correlations: Mapped[list["IntelligenceCorrelationRecord"]] = relationship(
        back_populates="intelligence_object", cascade="all, delete-orphan"
    )
    risk_contributions: Mapped[list["ExternalRiskContributionRecord"]] = relationship(
        back_populates="intelligence_object", cascade="all, delete-orphan"
    )
    provenance_records: Mapped[list["IntelligenceProvenanceRecord"]] = relationship(
        back_populates="intelligence_object", cascade="all, delete-orphan"
    )


class RawIntelligencePayload(BaseModel):
    __tablename__ = "raw_intelligence_payloads"

    source_id: Mapped[str] = mapped_column(
        ForeignKey("intelligence_sources.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    payload_hash: Mapped[str] = mapped_column(String(64), index=True)
    content_type: Mapped[str] = mapped_column(String(64), default="application/json")
    raw_payload: Mapped[str] = mapped_column(Text)
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    retention_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)


class IntelligenceProvenanceRecord(BaseModel):
    __tablename__ = "intelligence_provenances"

    intelligence_object_id: Mapped[str] = mapped_column(
        ForeignKey("intelligence_objects.id", ondelete="CASCADE"), index=True
    )
    source_id: Mapped[str] = mapped_column(
        ForeignKey("intelligence_sources.id", ondelete="CASCADE"), index=True
    )
    provider: Mapped[str] = mapped_column(String(100), default="EXTERNAL")
    original_identifier: Mapped[str] = mapped_column(String(255), default="")
    collection_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    ingestion_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    transformation_steps_json: Mapped[str] = mapped_column(Text, default="[]")
    normalization_rule: Mapped[str] = mapped_column(String(100), default="STANDARD_CANONICAL")
    attribution_uncertainty: Mapped[float] = mapped_column(Float, default=0.2)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    intelligence_object: Mapped["IntelligenceObjectRecord"] = relationship(back_populates="provenance_records")


class IntelligenceCorrelationRecord(BaseModel):
    __tablename__ = "intelligence_correlations"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    intelligence_object_id: Mapped[str] = mapped_column(
        ForeignKey("intelligence_objects.id", ondelete="CASCADE"), index=True
    )
    internal_entity_type: Mapped[str] = mapped_column(String(50), index=True)
    internal_entity_id: Mapped[str] = mapped_column(String(64), index=True)
    target_value: Mapped[str] = mapped_column(String(1024), default="")
    correlation_type: Mapped[str] = mapped_column(String(50), default="EXTERNAL_SIGNAL_FOR", index=True)
    correlation_method: Mapped[str] = mapped_column(String(64), default="EXACT_MATCH", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    relevance_level: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    relevance_factors_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    analyst_override: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    analyst_notes: Mapped[str] = mapped_column(Text, default="")

    intelligence_object: Mapped["IntelligenceObjectRecord"] = relationship(back_populates="correlations")


class IntelligenceConflictRecord(BaseModel):
    __tablename__ = "intelligence_conflicts"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    conflict_id: Mapped[str] = mapped_column(String(64), index=True)
    subject: Mapped[str] = mapped_column(String(1024), index=True)
    object_id_a: Mapped[str] = mapped_column(
        ForeignKey("intelligence_objects.id", ondelete="CASCADE"), index=True
    )
    object_id_b: Mapped[str] = mapped_column(
        ForeignKey("intelligence_objects.id", ondelete="CASCADE"), index=True
    )
    source_id_a: Mapped[str] = mapped_column(String(36), index=True)
    source_id_b: Mapped[str] = mapped_column(String(36), index=True)
    claim_a: Mapped[str] = mapped_column(Text, default="")
    claim_b: Mapped[str] = mapped_column(Text, default="")
    conflict_type: Mapped[str] = mapped_column(String(64), default="STATUS_CONTRADICTION", index=True)
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    resolution_status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)
    resolution_notes: Mapped[str] = mapped_column(Text, default="")
    resolved_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ExternalRiskContributionRecord(BaseModel):
    __tablename__ = "external_risk_contributions"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    contribution_id: Mapped[str] = mapped_column(String(64), index=True)
    subject_type: Mapped[str] = mapped_column(String(50), default="ASSET", index=True)
    subject_id: Mapped[str] = mapped_column(String(64), index=True)
    source_id: Mapped[str] = mapped_column(String(36), index=True)
    intelligence_object_id: Mapped[str] = mapped_column(
        ForeignKey("intelligence_objects.id", ondelete="CASCADE"), index=True
    )
    factor_name: Mapped[str] = mapped_column(String(100), index=True)
    initial_value: Mapped[float] = mapped_column(Float, default=10.0)
    current_decayed_value: Mapped[float] = mapped_column(Float, default=10.0)
    half_life_days: Mapped[float] = mapped_column(Float, default=14.0)
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)

    intelligence_object: Mapped["IntelligenceObjectRecord"] = relationship(back_populates="risk_contributions")


class ThreatActivityRecord(BaseModel):
    __tablename__ = "threat_activities"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    activity_id: Mapped[str] = mapped_column(String(64), index=True)
    source: Mapped[str] = mapped_column(String(100), index=True)
    category: Mapped[str] = mapped_column(String(50), default="EMERGING_THREAT", index=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[float] = mapped_column(Float, default=0.75)
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    affected_technologies_json: Mapped[str] = mapped_column(Text, default="[]")
    related_indicators_json: Mapped[str] = mapped_column(Text, default="[]")


class IntelligenceGapRecord(BaseModel):
    __tablename__ = "intelligence_gaps"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    gap_id: Mapped[str] = mapped_column(String(64), index=True)
    gap_type: Mapped[str] = mapped_column(String(64), index=True)
    subject_type: Mapped[str] = mapped_column(String(50), index=True)
    subject_id: Mapped[str] = mapped_column(String(64), index=True)
    target: Mapped[str] = mapped_column(String(1024), default="")
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    recommended_action: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)


class SourcePerformanceRecord(BaseModel):
    __tablename__ = "source_performances"

    source_id: Mapped[str] = mapped_column(
        ForeignKey("intelligence_sources.id", ondelete="CASCADE"), index=True
    )
    sync_count: Mapped[int] = mapped_column(Integer, default=0)
    objects_imported: Mapped[int] = mapped_column(Integer, default=0)
    correlations_formed: Mapped[int] = mapped_column(Integer, default=0)
    conflicts_generated: Mapped[int] = mapped_column(Integer, default=0)
    false_positives_flagged: Mapped[int] = mapped_column(Integer, default=0)
    successful_validations_prompted: Mapped[int] = mapped_column(Integer, default=0)
    last_evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    source: Mapped["IntelligenceSourceRecord"] = relationship(back_populates="performances")


# ============================================================================
# HORIZON PHASE 16: CONTINUOUS EXPOSURE MANAGEMENT & ATTACK SURFACE INTELLIGENCE
# ============================================================================


class ExposureRecord(BaseModel):
    __tablename__ = "exposures"

    organization_id: Mapped[str] = mapped_column(String(36), index=True, default="default")
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    asset_id: Mapped[str | None] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), nullable=True, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(50), index=True, default="ASSET")
    entity_id: Mapped[str] = mapped_column(String(64), index=True)

    exposure_type: Mapped[str] = mapped_column(String(50), index=True)
    exposure_state: Mapped[str] = mapped_column(String(30), default="DISCOVERED", index=True)
    exposure_status: Mapped[str] = mapped_column(String(30), default="OBSERVED", index=True)

    canonical_identifier: Mapped[str] = mapped_column(String(512), index=True)
    canonical_hash: Mapped[str] = mapped_column(String(64), index=True)

    first_observed: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    last_observed: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    last_changed: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    source: Mapped[str] = mapped_column(String(100), default="INTERNAL_DISCOVERY")
    discovery_method: Mapped[str] = mapped_column(String(50), default="PASSIVE_INVENTORY")
    confidence: Mapped[float] = mapped_column(Float, default=0.75)

    internet_exposed: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    externally_reachable: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    authenticated: Mapped[bool] = mapped_column(Boolean, default=False)
    authorization_boundary: Mapped[str] = mapped_column(String(100), default="PUBLIC")
    production: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    business_criticality: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    data_sensitivity: Mapped[str] = mapped_column(String(20), default="INTERNAL")

    technical_severity: Mapped[str] = mapped_column(String(20), default="INFO")
    exploitability: Mapped[float] = mapped_column(Float, default=0.0)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0, index=True)

    attack_path_relevance: Mapped[float] = mapped_column(Float, default=0.0)
    blast_radius: Mapped[str] = mapped_column(String(30), default="LOCAL")
    control_coverage: Mapped[str] = mapped_column(String(30), default="UNKNOWN")
    detection_coverage: Mapped[str] = mapped_column(String(30), default="UNKNOWN")

    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    knowledge_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    intelligence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    risk_breakdown_json: Mapped[str] = mapped_column(Text, default="{}")


class ExposureObservationRecord(BaseModel):
    __tablename__ = "exposure_observations"

    exposure_id: Mapped[str] = mapped_column(
        ForeignKey("exposures.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    source: Mapped[str] = mapped_column(String(100))
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    observation_type: Mapped[str] = mapped_column(String(50))
    raw_reference: Mapped[str] = mapped_column(Text, default="")
    normalized_value: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    collector: Mapped[str] = mapped_column(String(100), default="reconx_scanner")
    collection_method: Mapped[str] = mapped_column(String(50), default="AUTOMATED")
    integrity_hash: Mapped[str] = mapped_column(String(64), index=True)


class ExposureCorrelationRecord(BaseModel):
    __tablename__ = "exposure_correlations"

    exposure_id: Mapped[str] = mapped_column(
        ForeignKey("exposures.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    target_type: Mapped[str] = mapped_column(String(50), index=True)
    target_id: Mapped[str] = mapped_column(String(64), index=True)
    correlation_type: Mapped[str] = mapped_column(String(50), default="DIRECT_MAPPING")
    confidence: Mapped[float] = mapped_column(Float, default=0.9)
    reason: Mapped[str] = mapped_column(Text, default="")


class ExposureRiskFactorRecord(BaseModel):
    __tablename__ = "exposure_risk_factors"

    exposure_id: Mapped[str] = mapped_column(
        ForeignKey("exposures.id", ondelete="CASCADE"), index=True
    )
    factor_name: Mapped[str] = mapped_column(String(100))
    factor_type: Mapped[str] = mapped_column(String(20))  # CONTRIBUTOR or MITIGATION
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    score_impact: Mapped[float] = mapped_column(Float, default=0.0)
    justification: Mapped[str] = mapped_column(Text, default="")


class ExposureCombinationRecord(BaseModel):
    __tablename__ = "exposure_combinations"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255))
    combination_type: Mapped[str] = mapped_column(String(50), index=True)
    severity: Mapped[str] = mapped_column(String(20), default="HIGH", index=True)
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    confidence: Mapped[float] = mapped_column(Float, default=0.85)
    component_exposure_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_summary: Mapped[str] = mapped_column(Text, default="")
    attack_path_relevance: Mapped[float] = mapped_column(Float, default=0.0)
    investigation_value: Mapped[float] = mapped_column(Float, default=0.0)
    recommended_action: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE", index=True)


class ExposureBlastRadiusRecord(BaseModel):
    __tablename__ = "exposure_blast_radius"

    exposure_id: Mapped[str] = mapped_column(
        ForeignKey("exposures.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    impact_tier: Mapped[str] = mapped_column(String(30), default="LOCAL", index=True)
    directly_affected_assets_json: Mapped[str] = mapped_column(Text, default="[]")
    dependent_services_json: Mapped[str] = mapped_column(Text, default="[]")
    related_accounts_json: Mapped[str] = mapped_column(Text, default="[]")
    reachable_resources_json: Mapped[str] = mapped_column(Text, default="[]")
    related_data_json: Mapped[str] = mapped_column(Text, default="[]")
    attack_path_nodes_json: Mapped[str] = mapped_column(Text, default="[]")
    organizational_impact_score: Mapped[float] = mapped_column(Float, default=0.0)
    rationale: Mapped[str] = mapped_column(Text, default="")


class ExposureBaselineRecord(BaseModel):
    __tablename__ = "exposure_baselines"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255))
    version: Mapped[int] = mapped_column(Integer, default=1)
    scope_type: Mapped[str] = mapped_column(String(30), default="PROJECT")
    scope_id: Mapped[str] = mapped_column(String(64), default="")
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE")
    expected_domains_json: Mapped[str] = mapped_column(Text, default="[]")
    expected_services_json: Mapped[str] = mapped_column(Text, default="[]")
    expected_ports_json: Mapped[str] = mapped_column(Text, default="[]")
    expected_endpoints_json: Mapped[str] = mapped_column(Text, default="[]")
    expected_technologies_json: Mapped[str] = mapped_column(Text, default="[]")
    expected_auth_surfaces_json: Mapped[str] = mapped_column(Text, default="[]")
    expected_environments_json: Mapped[str] = mapped_column(Text, default="[]")


class ExposureBaselineRuleRecord(BaseModel):
    __tablename__ = "exposure_baseline_rules"

    baseline_id: Mapped[str] = mapped_column(
        ForeignKey("exposure_baselines.id", ondelete="CASCADE"), index=True
    )
    rule_type: Mapped[str] = mapped_column(String(50))
    pattern: Mapped[str] = mapped_column(String(255))
    is_allowed: Mapped[bool] = mapped_column(Boolean, default=True)
    description: Mapped[str] = mapped_column(Text, default="")


class ExposurePolicyRecord(BaseModel):
    __tablename__ = "exposure_policies"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255))
    policy_type: Mapped[str] = mapped_column(String(50), default="SECURITY_BOUNDARY")
    description: Mapped[str] = mapped_column(Text, default="")
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    allowed_exposure_types_json: Mapped[str] = mapped_column(Text, default="[]")
    restricted_ports_json: Mapped[str] = mapped_column(Text, default="[]")
    restricted_services_json: Mapped[str] = mapped_column(Text, default="[]")
    restricted_environments_json: Mapped[str] = mapped_column(Text, default="[]")
    internet_exposure_rules_json: Mapped[str] = mapped_column(Text, default="{}")
    auth_requirements_json: Mapped[str] = mapped_column(Text, default="{}")
    required_controls_json: Mapped[str] = mapped_column(Text, default="[]")
    required_detection_json: Mapped[str] = mapped_column(Text, default="[]")


class ExposurePolicyViolationRecord(BaseModel):
    __tablename__ = "exposure_policy_violations"

    policy_id: Mapped[str] = mapped_column(
        ForeignKey("exposure_policies.id", ondelete="CASCADE"), index=True
    )
    exposure_id: Mapped[str] = mapped_column(
        ForeignKey("exposures.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    violation_type: Mapped[str] = mapped_column(String(50), index=True)
    severity: Mapped[str] = mapped_column(String(20), default="HIGH")
    message: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(30), default="OPEN", index=True)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class ExposureSnapshotRecord(BaseModel):
    __tablename__ = "exposure_snapshots"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    snapshot_label: Mapped[str] = mapped_column(String(255))
    total_exposures: Mapped[int] = mapped_column(Integer, default=0)
    internet_facing_count: Mapped[int] = mapped_column(Integer, default=0)
    high_risk_count: Mapped[int] = mapped_column(Integer, default=0)
    unexpected_count: Mapped[int] = mapped_column(Integer, default=0)
    policy_violation_count: Mapped[int] = mapped_column(Integer, default=0)
    unprotected_count: Mapped[int] = mapped_column(Integer, default=0)
    overall_exposure_risk: Mapped[float] = mapped_column(Float, default=0.0)
    summary_json: Mapped[str] = mapped_column(Text, default="{}")


class ExposureSnapshotItemRecord(BaseModel):
    __tablename__ = "exposure_snapshot_items"

    snapshot_id: Mapped[str] = mapped_column(
        ForeignKey("exposure_snapshots.id", ondelete="CASCADE"), index=True
    )
    exposure_id: Mapped[str] = mapped_column(String(36), index=True)
    canonical_identifier: Mapped[str] = mapped_column(String(512))
    exposure_type: Mapped[str] = mapped_column(String(50))
    exposure_state: Mapped[str] = mapped_column(String(30))
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    internet_exposed: Mapped[bool] = mapped_column(Boolean, default=False)


class ExposureDiffRecord(BaseModel):
    __tablename__ = "exposure_diffs"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    base_snapshot_id: Mapped[str] = mapped_column(
        ForeignKey("exposure_snapshots.id", ondelete="CASCADE"), index=True
    )
    target_snapshot_id: Mapped[str] = mapped_column(
        ForeignKey("exposure_snapshots.id", ondelete="CASCADE"), index=True
    )
    diff_type: Mapped[str] = mapped_column(String(30), index=True)
    exposure_id: Mapped[str] = mapped_column(String(36), index=True)
    previous_risk: Mapped[float] = mapped_column(Float, default=0.0)
    current_risk: Mapped[float] = mapped_column(Float, default=0.0)
    risk_delta: Mapped[float] = mapped_column(Float, default=0.0)
    explanation: Mapped[str] = mapped_column(Text, default="")


class ExposureRegressionRecord(BaseModel):
    __tablename__ = "exposure_regressions"

    exposure_id: Mapped[str] = mapped_column(
        ForeignKey("exposures.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    previous_resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    reappeared_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    previous_state: Mapped[str] = mapped_column(String(30), default="RESOLVED")
    current_state: Mapped[str] = mapped_column(String(30), default="REGRESSED")
    risk_delta: Mapped[float] = mapped_column(Float, default=0.0)
    difference_summary: Mapped[str] = mapped_column(Text, default="")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence: Mapped[float] = mapped_column(Float, default=0.9)
    status: Mapped[str] = mapped_column(String(30), default="ACTIVE", index=True)


class ExposureRemediationOpportunityRecord(BaseModel):
    __tablename__ = "exposure_remediation_opportunities"

    exposure_id: Mapped[str] = mapped_column(
        ForeignKey("exposures.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255))
    action_type: Mapped[str] = mapped_column(String(50))
    remediation_priority: Mapped[int] = mapped_column(Integer, default=1)
    expected_risk_reduction: Mapped[float] = mapped_column(Float, default=0.0)
    remediation_complexity: Mapped[str] = mapped_column(String(20), default="LOW")
    business_disruption: Mapped[str] = mapped_column(String(20), default="NONE")
    regression_risk: Mapped[float] = mapped_column(Float, default=0.1)
    dependency_count: Mapped[int] = mapped_column(Integer, default=0)
    rationale: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(30), default="PROPOSED", index=True)


class ExposureDebtRecord(BaseModel):
    __tablename__ = "exposure_debts"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    unresolved_exposure_count: Mapped[int] = mapped_column(Integer, default=0)
    average_exposure_age_days: Mapped[float] = mapped_column(Float, default=0.0)
    recurring_exposure_count: Mapped[int] = mapped_column(Integer, default=0)
    accepted_exposure_count: Mapped[int] = mapped_column(Integer, default=0)
    policy_violation_count: Mapped[int] = mapped_column(Integer, default=0)
    missing_control_count: Mapped[int] = mapped_column(Integer, default=0)
    missing_detection_count: Mapped[int] = mapped_column(Integer, default=0)
    stale_validation_count: Mapped[int] = mapped_column(Integer, default=0)
    overdue_remediation_count: Mapped[int] = mapped_column(Integer, default=0)
    total_debt_score: Mapped[float] = mapped_column(Float, default=0.0)
    resolution_rate: Mapped[float] = mapped_column(Float, default=0.0)
    regression_rate: Mapped[float] = mapped_column(Float, default=0.0)
    reduction_velocity: Mapped[float] = mapped_column(Float, default=0.0)
    snapshot_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class ExposureSuppressionRecord(BaseModel):
    __tablename__ = "exposure_suppressions"

    exposure_id: Mapped[str] = mapped_column(
        ForeignKey("exposures.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    suppression_type: Mapped[str] = mapped_column(String(20), default="TEMPORARY")
    reason: Mapped[str] = mapped_column(Text)
    actor_id: Mapped[str] = mapped_column(String(36))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", index=True)


# ==============================================================================
# Phase 17: Adaptive Attack Surface Optimization & Security Assessment Planning
# ==============================================================================


class AssessmentOpportunityRecord(BaseModel):
    __tablename__ = "assessment_opportunities"

    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True
    )

    entity_type: Mapped[str] = mapped_column(String(64), index=True)  # EXPOSURE, ASSET, ENDPOINT, SERVICE, ATTACK_PATH, CONTROL
    entity_id: Mapped[str] = mapped_column(String(64), index=True)
    opportunity_type: Mapped[str] = mapped_column(String(50), index=True)  # DISCOVERY, EXPOSURE_REVIEW, API_ANALYSIS, AUTHENTICATION_ANALYSIS, etc.

    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    uncertainty_score: Mapped[float] = mapped_column(Float, default=0.5)
    investigation_value: Mapped[float] = mapped_column(Float, default=0.0)
    expected_risk_reduction: Mapped[float] = mapped_column(Float, default=0.0)
    expected_information_gain: Mapped[float] = mapped_column(Float, default=0.0)

    attack_path_relevance: Mapped[float] = mapped_column(Float, default=0.0)
    exposure_relevance: Mapped[float] = mapped_column(Float, default=0.0)
    business_relevance: Mapped[float] = mapped_column(Float, default=0.0)

    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    evidence_quality: Mapped[float] = mapped_column(Float, default=0.5)
    freshness: Mapped[float] = mapped_column(Float, default=1.0)

    estimated_cost: Mapped[float] = mapped_column(Float, default=10.0)
    estimated_duration: Mapped[float] = mapped_column(Float, default=60.0)
    estimated_requests: Mapped[int] = mapped_column(Integer, default=50)
    estimated_resources_json: Mapped[str] = mapped_column(Text, default="{}")

    operational_risk: Mapped[float] = mapped_column(Float, default=0.0)
    recommended_strategy: Mapped[str] = mapped_column(String(64), default="PASSIVE_RECONNAISSANCE", index=True)
    required_approval: Mapped[bool] = mapped_column(Boolean, default=False, index=True)

    priority: Mapped[int] = mapped_column(Integer, default=50, index=True)
    status: Mapped[str] = mapped_column(String(32), default="IDENTIFIED", index=True)  # IDENTIFIED, EVALUATING, RECOMMENDED, QUEUED, etc.
    deduplication_key: Mapped[str] = mapped_column(String(64), index=True)
    rationale: Mapped[str] = mapped_column(Text, default="")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AssessmentOpportunityFactorRecord(BaseModel):
    __tablename__ = "assessment_opportunity_factors"

    opportunity_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_opportunities.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    factor_type: Mapped[str] = mapped_column(String(50), index=True)  # RISK, EXPOSURE, UNCERTAINTY, INFO_GAIN, ATTACK_PATH, REGRESSION, COST, OPERATIONAL_RISK
    factor_name: Mapped[str] = mapped_column(String(100), index=True)
    contribution: Mapped[float] = mapped_column(Float, default=0.0)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    description: Mapped[str] = mapped_column(Text, default="")


class AssessmentBudgetRecord(BaseModel):
    __tablename__ = "assessment_budgets"

    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    scope_level: Mapped[str] = mapped_column(String(32), default="PROJECT", index=True)  # ORGANIZATION, PROJECT, PROGRAM, ASSESSMENT, TASK
    name: Mapped[str] = mapped_column(String(128), default="Default Budget")

    max_runtime: Mapped[int] = mapped_column(Integer, default=3600)  # seconds
    max_requests: Mapped[int] = mapped_column(Integer, default=500)
    max_concurrent_tasks: Mapped[int] = mapped_column(Integer, default=5)
    max_workers: Mapped[int] = mapped_column(Integer, default=3)
    max_network_cost: Mapped[float] = mapped_column(Float, default=50.0)
    max_storage: Mapped[float] = mapped_column(Float, default=1024.0)  # MB
    max_cpu: Mapped[float] = mapped_column(Float, default=2.0)
    max_memory: Mapped[float] = mapped_column(Float, default=2048.0)  # MB
    max_depth: Mapped[int] = mapped_column(Integer, default=4)
    max_graph_traversal: Mapped[int] = mapped_column(Integer, default=100)
    max_verification_steps: Mapped[int] = mapped_column(Integer, default=10)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)


class AssessmentPlanRecord(BaseModel):
    __tablename__ = "assessment_plans"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    program_id: Mapped[str | None] = mapped_column(
        ForeignKey("programs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    opportunity_id: Mapped[str | None] = mapped_column(
        ForeignKey("assessment_opportunities.id", ondelete="SET NULL"), nullable=True, index=True
    )

    version: Mapped[int] = mapped_column(Integer, default=1)
    objective: Mapped[str] = mapped_column(Text, default="")
    scope_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    authorization_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    policy_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")

    strategy: Mapped[str] = mapped_column(String(64), default="PASSIVE_RECONNAISSANCE", index=True)
    priority: Mapped[int] = mapped_column(Integer, default=50, index=True)
    budget_id: Mapped[str | None] = mapped_column(
        ForeignKey("assessment_budgets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    budget_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    stop_conditions_json: Mapped[str] = mapped_column(Text, default="[]")

    expected_value_score: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_cost: Mapped[float] = mapped_column(Float, default=0.0)
    approval_requirements_json: Mapped[str] = mapped_column(Text, default="{}")
    approval_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)  # DRAFT, PENDING_APPROVAL, APPROVED, EXECUTING, COMPLETED, STOPPED, DEFERRED, CANCELLED, FAILED
    stop_reason: Mapped[str | None] = mapped_column(String(100), nullable=True)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AssessmentPlanTaskRecord(BaseModel):
    __tablename__ = "assessment_plan_tasks"

    plan_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_plans.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    task_type: Mapped[str] = mapped_column(String(64), index=True)
    target: Mapped[str] = mapped_column(String(1024), default="")
    sequence_order: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)  # PENDING, READY, RUNNING, COMPLETED, SKIPPED, FAILED, BLOCKED

    parameters_json: Mapped[str] = mapped_column(Text, default="{}")
    result_summary: Mapped[str] = mapped_column(Text, default="")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    info_gain_produced: Mapped[float] = mapped_column(Float, default=0.0)
    cost_consumed: Mapped[float] = mapped_column(Float, default=0.0)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AssessmentPlanDependencyRecord(BaseModel):
    __tablename__ = "assessment_plan_dependencies"

    plan_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_plans.id", ondelete="CASCADE"), index=True
    )
    task_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_plan_tasks.id", ondelete="CASCADE"), index=True
    )
    depends_on_task_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_plan_tasks.id", ondelete="CASCADE"), index=True
    )
    dependency_type: Mapped[str] = mapped_column(String(32), default="FINISH_TO_START")


class AssessmentPlanRevisionRecord(BaseModel):
    __tablename__ = "assessment_plan_revisions"

    plan_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_plans.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    revision_number: Mapped[int] = mapped_column(Integer, default=1)
    previous_plan_json: Mapped[str] = mapped_column(Text, default="{}")
    new_plan_json: Mapped[str] = mapped_column(Text, default="{}")
    reason: Mapped[str] = mapped_column(Text, default="")
    evidence_json: Mapped[str] = mapped_column(Text, default="{}")
    actor_id: Mapped[str] = mapped_column(String(36), default="SYSTEM")


class AssessmentPlanEventRecord(BaseModel):
    __tablename__ = "assessment_plan_events"

    plan_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_plans.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    actor_id: Mapped[str | None] = mapped_column(String(36), nullable=True)


class AssessmentStrategyStatisticRecord(BaseModel):
    __tablename__ = "assessment_strategy_statistics"

    strategy: Mapped[str] = mapped_column(String(64), index=True)
    target_type: Mapped[str] = mapped_column(String(64), default="ASSET", index=True)
    technology: Mapped[str] = mapped_column(String(64), default="GENERIC", index=True)

    executions_count: Mapped[int] = mapped_column(Integer, default=0)
    success_count: Mapped[int] = mapped_column(Integer, default=0)
    total_information_gain: Mapped[float] = mapped_column(Float, default=0.0)
    total_cost: Mapped[float] = mapped_column(Float, default=0.0)
    total_runtime_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    false_positive_count: Mapped[int] = mapped_column(Integer, default=0)
    validation_success_count: Mapped[int] = mapped_column(Integer, default=0)
    regression_detection_count: Mapped[int] = mapped_column(Integer, default=0)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AssessmentOptimizationObjectiveRecord(BaseModel):
    __tablename__ = "assessment_objectives"

    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    campaign_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    objective_type: Mapped[str] = mapped_column(String(64), default="RISK_REDUCTION", index=True)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    priority: Mapped[int] = mapped_column(Integer, default=50)
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    success_conditions_json: Mapped[str] = mapped_column(Text, default="{}")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)


class AssessmentResourceReservationRecord(BaseModel):
    __tablename__ = "assessment_resource_reservations"

    plan_id: Mapped[str] = mapped_column(
        ForeignKey("assessment_plans.id", ondelete="CASCADE"), index=True
    )
    target_key: Mapped[str] = mapped_column(String(255), index=True)
    reserved_workers: Mapped[int] = mapped_column(Integer, default=1)
    reserved_requests_per_sec: Mapped[float] = mapped_column(Float, default=5.0)
    lease_token: Mapped[str] = mapped_column(String(64), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)


# ==============================================================================
# Phase 18: Security Campaign Orchestration & Objective-Driven Assessment
# ==============================================================================


class CampaignObjectiveRecord(BaseModel):
    __tablename__ = "campaign_objectives"

    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("security_campaigns.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    objective_type: Mapped[str] = mapped_column(String(64), default="REDUCE_EXPOSURE", index=True)
    priority: Mapped[int] = mapped_column(Integer, default=50, index=True)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    success_criteria_json: Mapped[str] = mapped_column(Text, default="{}")
    target_scope_json: Mapped[str] = mapped_column(Text, default="[]")
    risk_threshold: Mapped[float] = mapped_column(Float, default=0.0)
    required_confidence: Mapped[float] = mapped_column(Float, default=0.7)
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    eval_details_json: Mapped[str] = mapped_column(Text, default="{}")


class CampaignObjectiveDependencyRecord(BaseModel):
    __tablename__ = "campaign_objective_dependencies"

    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("security_campaigns.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    objective_id: Mapped[str] = mapped_column(
        ForeignKey("campaign_objectives.id", ondelete="CASCADE"), index=True
    )
    depends_on_objective_id: Mapped[str] = mapped_column(
        ForeignKey("campaign_objectives.id", ondelete="CASCADE"), index=True
    )
    dependency_type: Mapped[str] = mapped_column(String(32), default="DEPENDS_ON", index=True)


class CampaignPlanRevisionRecord(BaseModel):
    __tablename__ = "campaign_plan_revisions"

    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("security_campaigns.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    plan_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    revision_number: Mapped[int] = mapped_column(Integer, default=1)
    trigger: Mapped[str] = mapped_column(String(128))
    reason: Mapped[str] = mapped_column(Text)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    previous_plan_json: Mapped[str] = mapped_column(Text, default="{}")
    new_plan_json: Mapped[str] = mapped_column(Text, default="{}")
    actor: Mapped[str] = mapped_column(String(64), default="SYSTEM")


class CampaignMilestoneRecord(BaseModel):
    __tablename__ = "campaign_milestones"

    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("security_campaigns.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    milestone_type: Mapped[str] = mapped_column(String(64), index=True)
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    reached_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")


class CampaignCheckpointRecord(BaseModel):
    __tablename__ = "campaign_checkpoints"

    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("security_campaigns.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    checkpoint_type: Mapped[str] = mapped_column(String(64), default="PERIODIC", index=True)
    checkpoint_name: Mapped[str] = mapped_column(String(128))
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    exposure_count: Mapped[int] = mapped_column(Integer, default=0)
    objectives_satisfied: Mapped[int] = mapped_column(Integer, default=0)
    open_issues_count: Mapped[int] = mapped_column(Integer, default=0)
    control_coverage: Mapped[float] = mapped_column(Float, default=0.0)
    detection_coverage: Mapped[float] = mapped_column(Float, default=0.0)
    resource_usage_json: Mapped[str] = mapped_column(Text, default="{}")
    evidence_quality: Mapped[float] = mapped_column(Float, default=1.0)
    metrics_json: Mapped[str] = mapped_column(Text, default="{}")


class CampaignBlockerRecord(BaseModel):
    __tablename__ = "campaign_blockers"

    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("security_campaigns.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    objective_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    blocker_type: Mapped[str] = mapped_column(String(64), index=True)
    reason: Mapped[str] = mapped_column(Text)
    impact: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    required_action: Mapped[str] = mapped_column(Text, default="")
    owner: Mapped[str | None] = mapped_column(String(64), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CampaignResourceAllocationRecord(BaseModel):
    __tablename__ = "campaign_resource_allocations"

    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("security_campaigns.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    objective_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    budget_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    allocated_requests: Mapped[int] = mapped_column(Integer, default=500)
    allocated_runtime_sec: Mapped[int] = mapped_column(Integer, default=3600)
    allocated_workers: Mapped[int] = mapped_column(Integer, default=2)
    allocated_cost: Mapped[float] = mapped_column(Float, default=20.0)
    used_requests: Mapped[int] = mapped_column(Integer, default=0)
    used_runtime_sec: Mapped[int] = mapped_column(Integer, default=0)
    used_cost: Mapped[float] = mapped_column(Float, default=0.0)


class CampaignObjectiveEvaluationRecord(BaseModel):
    __tablename__ = "campaign_objective_evaluations"

    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("security_campaigns.id", ondelete="CASCADE"), index=True
    )
    objective_id: Mapped[str] = mapped_column(
        ForeignKey("campaign_objectives.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    evaluation_result: Mapped[str] = mapped_column(String(32), default="NOT_SATISFIED", index=True)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    evidence_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    rationale: Mapped[str] = mapped_column(Text, default="")
    evaluated_by: Mapped[str] = mapped_column(String(64), default="SYSTEM")


class CampaignSnapshotRecord(BaseModel):
    __tablename__ = "campaign_snapshots"

    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("security_campaigns.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    snapshot_type: Mapped[str] = mapped_column(String(32), default="CURRENT", index=True)
    state_json: Mapped[str] = mapped_column(Text, default="{}")
    risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    exposure_count: Mapped[int] = mapped_column(Integer, default=0)
    findings_count: Mapped[int] = mapped_column(Integer, default=0)
    issues_count: Mapped[int] = mapped_column(Integer, default=0)


class CampaignDiffRecord(BaseModel):
    __tablename__ = "campaign_diffs"

    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("security_campaigns.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    base_snapshot_id: Mapped[str] = mapped_column(
        ForeignKey("campaign_snapshots.id", ondelete="CASCADE"), index=True
    )
    target_snapshot_id: Mapped[str] = mapped_column(
        ForeignKey("campaign_snapshots.id", ondelete="CASCADE"), index=True
    )
    diff_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    risk_delta: Mapped[float] = mapped_column(Float, default=0.0)
    exposure_delta: Mapped[int] = mapped_column(Integer, default=0)
    resolved_issues_count: Mapped[int] = mapped_column(Integer, default=0)
    new_findings_count: Mapped[int] = mapped_column(Integer, default=0)


class CampaignEventRecord(BaseModel):
    __tablename__ = "campaign_events"

    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("security_campaigns.id", ondelete="CASCADE"), index=True
    )
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    correlation_id: Mapped[str] = mapped_column(String(64), index=True)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    actor: Mapped[str] = mapped_column(String(64), default="SYSTEM")


# ==============================================================================
# Phase 19: Security Portfolio Intelligence & Enterprise Security Optimization
# ==============================================================================


class SecurityPortfolioRecord(BaseModel):
    __tablename__ = "security_portfolios"

    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    strategy_json: Mapped[str] = mapped_column(Text, default="{}")
    risk_tolerance: Mapped[str] = mapped_column(String(32), default="MEDIUM")
    business_context_json: Mapped[str] = mapped_column(Text, default="{}")
    budget_cost: Mapped[float] = mapped_column(Float, default=0.0)
    resource_limits_json: Mapped[str] = mapped_column(Text, default="{}")
    created_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    updated_by: Mapped[str | None] = mapped_column(String(64), nullable=True)


class PortfolioObjectiveRecord(BaseModel):
    __tablename__ = "portfolio_objectives"

    portfolio_id: Mapped[str] = mapped_column(
        ForeignKey("security_portfolios.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    objective_type: Mapped[str] = mapped_column(String(64), index=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    target_metric: Mapped[str] = mapped_column(String(64))
    target_value: Mapped[float] = mapped_column(Float, default=0.0)
    current_value: Mapped[float] = mapped_column(Float, default=0.0)
    baseline_value: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(32), default="ON_TRACK", index=True)
    deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    criteria_json: Mapped[str] = mapped_column(Text, default="{}")


class PortfolioStrategyRecord(BaseModel):
    __tablename__ = "portfolio_strategies"

    portfolio_id: Mapped[str] = mapped_column(
        ForeignKey("security_portfolios.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    name: Mapped[str] = mapped_column(String(255))
    time_horizon_days: Mapped[int] = mapped_column(Integer, default=90)
    risk_tolerance: Mapped[str] = mapped_column(String(32), default="MEDIUM")
    priority_areas_json: Mapped[str] = mapped_column(Text, default="[]")
    resource_constraints_json: Mapped[str] = mapped_column(Text, default="{}")
    security_targets_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)


class PortfolioRiskSnapshotRecord(BaseModel):
    __tablename__ = "portfolio_risk_snapshots"

    portfolio_id: Mapped[str] = mapped_column(
        ForeignKey("security_portfolios.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    overall_risk: Mapped[float] = mapped_column(Float, default=0.0)
    inherent_risk: Mapped[float] = mapped_column(Float, default=0.0)
    current_risk: Mapped[float] = mapped_column(Float, default=0.0)
    residual_risk: Mapped[float] = mapped_column(Float, default=0.0)
    uncertainty: Mapped[float] = mapped_column(Float, default=0.0)
    risk_trend: Mapped[str] = mapped_column(String(32), default="STABLE")
    risk_factors_json: Mapped[str] = mapped_column(Text, default="{}")
    concentration_data_json: Mapped[str] = mapped_column(Text, default="{}")
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class PortfolioOpportunityRecord(BaseModel):
    __tablename__ = "portfolio_opportunities"

    portfolio_id: Mapped[str] = mapped_column(
        ForeignKey("security_portfolios.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    opportunity_type: Mapped[str] = mapped_column(String(64), index=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    risk_reduction: Mapped[float] = mapped_column(Float, default=0.0)
    exposure_reduction: Mapped[int] = mapped_column(Integer, default=0)
    control_improvement: Mapped[float] = mapped_column(Float, default=0.0)
    detection_improvement: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_cost: Mapped[float] = mapped_column(Float, default=0.0)
    operational_risk: Mapped[float] = mapped_column(Float, default=0.0)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    expected_value: Mapped[float] = mapped_column(Float, default=0.0)
    dependencies_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="IDENTIFIED", index=True)
    priority_score: Mapped[float] = mapped_column(Float, default=0.0)
    target_entity_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    target_entity_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    aligned_objectives_json: Mapped[str] = mapped_column(Text, default="[]")
    roadmap_phase: Mapped[str] = mapped_column(String(32), default="NOW", index=True)
    horizon: Mapped[str] = mapped_column(String(32), default="IMMEDIATE")


class PortfolioAllocationRecord(BaseModel):
    __tablename__ = "portfolio_allocations"

    portfolio_id: Mapped[str] = mapped_column(
        ForeignKey("security_portfolios.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    resource_type: Mapped[str] = mapped_column(String(64), index=True)
    total_capacity: Mapped[float] = mapped_column(Float, default=0.0)
    allocated_capacity: Mapped[float] = mapped_column(Float, default=0.0)
    used_capacity: Mapped[float] = mapped_column(Float, default=0.0)
    unit: Mapped[str] = mapped_column(String(32), default="HOURS")
    allocation_breakdown_json: Mapped[str] = mapped_column(Text, default="{}")
    period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PortfolioBottleneckRecord(BaseModel):
    __tablename__ = "portfolio_bottlenecks"

    portfolio_id: Mapped[str] = mapped_column(
        ForeignKey("security_portfolios.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    bottleneck_type: Mapped[str] = mapped_column(String(64), index=True)
    cause: Mapped[str] = mapped_column(Text)
    impact: Mapped[str] = mapped_column(Text, default="")
    waiting_time_hours: Mapped[float] = mapped_column(Float, default=0.0)
    affected_entities_json: Mapped[str] = mapped_column(Text, default="[]")
    owner: Mapped[str | None] = mapped_column(String(64), nullable=True)
    recommended_mitigation: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PortfolioScenarioRecord(BaseModel):
    __tablename__ = "portfolio_scenarios"

    portfolio_id: Mapped[str] = mapped_column(
        ForeignKey("security_portfolios.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    name: Mapped[str] = mapped_column(String(255))
    scenario_type: Mapped[str] = mapped_column(String(64), index=True)
    parameters_json: Mapped[str] = mapped_column(Text, default="{}")
    simulated_risk_delta: Mapped[float] = mapped_column(Float, default=0.0)
    simulated_exposure_delta: Mapped[int] = mapped_column(Integer, default=0)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    assumptions_json: Mapped[str] = mapped_column(Text, default="[]")
    result_json: Mapped[str] = mapped_column(Text, default="{}")
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True)


class PortfolioForecastRecord(BaseModel):
    __tablename__ = "portfolio_forecasts"

    portfolio_id: Mapped[str] = mapped_column(
        ForeignKey("security_portfolios.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    forecast_type: Mapped[str] = mapped_column(String(64), index=True)
    horizon_days: Mapped[int] = mapped_column(Integer, default=90)
    historical_window_days: Mapped[int] = mapped_column(Integer, default=90)
    trajectory_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    assumptions_json: Mapped[str] = mapped_column(Text, default="[]")
    uncertainty_range_json: Mapped[str] = mapped_column(Text, default="{}")
    is_forecast: Mapped[bool] = mapped_column(Boolean, default=True)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class PortfolioDataQualityRecord(BaseModel):
    __tablename__ = "portfolio_data_quality_records"

    portfolio_id: Mapped[str] = mapped_column(
        ForeignKey("security_portfolios.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    freshness_score: Mapped[float] = mapped_column(Float, default=1.0)
    completeness_score: Mapped[float] = mapped_column(Float, default=1.0)
    stale_assets_count: Mapped[int] = mapped_column(Integer, default=0)
    stale_findings_count: Mapped[int] = mapped_column(Integer, default=0)
    missing_ownership_count: Mapped[int] = mapped_column(Integer, default=0)
    missing_criticality_count: Mapped[int] = mapped_column(Integer, default=0)
    missing_evidence_count: Mapped[int] = mapped_column(Integer, default=0)
    data_quality_issues_json: Mapped[str] = mapped_column(Text, default="[]")
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class PortfolioEventRecord(BaseModel):
    __tablename__ = "portfolio_events"

    portfolio_id: Mapped[str] = mapped_column(
        ForeignKey("security_portfolios.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    correlation_id: Mapped[str] = mapped_column(String(64), index=True)
    actor: Mapped[str] = mapped_column(String(64), default="SYSTEM")
    payload_json: Mapped[str] = mapped_column(Text, default="{}")


# ==============================================================================
# Phase 20: Security Assurance, Outcome Measurement & Continuous Security Optimization
# ==============================================================================


class SecurityOutcomeRecord(BaseModel):
    __tablename__ = "security_outcomes"

    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    portfolio_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    objective_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    outcome_type: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(32), default="PLANNED", index=True)
    baseline_snapshot_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    target_snapshot_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    current_snapshot_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    baseline_value: Mapped[float] = mapped_column(Float, default=0.0)
    target_value: Mapped[float] = mapped_column(Float, default=0.0)
    current_value: Mapped[float] = mapped_column(Float, default=0.0)
    unit: Mapped[str] = mapped_column(String(32), default="count")
    direction: Mapped[str] = mapped_column(String(32), default="LOWER_IS_BETTER")
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    evidence_quality: Mapped[float] = mapped_column(Float, default=1.0)
    durability_score: Mapped[float] = mapped_column(Float, default=1.0)
    regression_count: Mapped[int] = mapped_column(Integer, default=0)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityMetricDefinitionRecord(BaseModel):
    __tablename__ = "security_metric_definitions"

    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(64), index=True)
    formula: Mapped[str] = mapped_column(Text, default="")
    unit: Mapped[str] = mapped_column(String(32), default="count")
    direction: Mapped[str] = mapped_column(String(32), default="LOWER_IS_BETTER")
    aggregation_method: Mapped[str] = mapped_column(String(64), default="SUM")
    minimum_data_requirements_json: Mapped[str] = mapped_column(Text, default="{}")
    freshness_requirement_hours: Mapped[int] = mapped_column(Integer, default=24)


class SecurityMetricObservationRecord(BaseModel):
    __tablename__ = "security_metric_observations"

    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    metric_id: Mapped[str] = mapped_column(
        ForeignKey("security_metric_definitions.id", ondelete="CASCADE"), index=True
    )
    metric_name: Mapped[str] = mapped_column(String(255), index=True)
    value: Mapped[float] = mapped_column(Float, default=0.0)
    scope_type: Mapped[str] = mapped_column(String(64), default="PROJECT")
    scope_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    source: Mapped[str] = mapped_column(String(100), default="SCAN")
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    freshness_hours: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityOutcomeContributionRecord(BaseModel):
    __tablename__ = "security_outcome_contributions"

    outcome_id: Mapped[str] = mapped_column(
        ForeignKey("security_outcomes.id", ondelete="CASCADE"), index=True
    )
    contributor_type: Mapped[str] = mapped_column(String(64), index=True)
    contributor_id: Mapped[str] = mapped_column(String(64), index=True)
    attribution_level: Mapped[str] = mapped_column(String(32), index=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    contribution_details_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityAssuranceClaimRecord(BaseModel):
    __tablename__ = "security_assurance_claims"

    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    scope: Mapped[str] = mapped_column(String(255))
    statement: Mapped[str] = mapped_column(Text)
    claim_type: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)
    assurance_level: Mapped[str] = mapped_column(String(32), default="LEVEL_1", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    validation_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    outcome_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    freshness_hours: Mapped[float] = mapped_column(Float, default=0.0)
    last_validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityAssuranceReviewRecord(BaseModel):
    __tablename__ = "security_assurance_reviews"

    claim_id: Mapped[str] = mapped_column(
        ForeignKey("security_assurance_claims.id", ondelete="CASCADE"), index=True
    )
    reviewer_id: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(32))
    decision: Mapped[str] = mapped_column(String(64))
    reason: Mapped[str] = mapped_column(Text, default="")
    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class SecurityAssurancePolicyRecord(BaseModel):
    __tablename__ = "security_assurance_policies"

    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    scope_type: Mapped[str] = mapped_column(String(32), default="ORGANIZATION")
    scope_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    policy_rules_json: Mapped[str] = mapped_column(Text, default="{}")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class SecurityAssuranceExpirationRecord(BaseModel):
    __tablename__ = "security_assurance_expirations"

    claim_id: Mapped[str] = mapped_column(
        ForeignKey("security_assurance_claims.id", ondelete="CASCADE"), index=True
    )
    reason: Mapped[str] = mapped_column(String(64))
    details: Mapped[str] = mapped_column(Text, default="")
    expired_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class SecurityAssuranceSnapshotRecord(BaseModel):
    __tablename__ = "security_assurance_snapshots"

    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    captured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    posture_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    claims_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    outcomes_summary_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityOutcomeEvaluationRecord(BaseModel):
    __tablename__ = "security_outcome_evaluations"

    outcome_id: Mapped[str] = mapped_column(
        ForeignKey("security_outcomes.id", ondelete="CASCADE"), index=True
    )
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    previous_status: Mapped[str] = mapped_column(String(32))
    new_status: Mapped[str] = mapped_column(String(32))
    measured_delta: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_score: Mapped[float] = mapped_column(Float, default=1.0)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    reason: Mapped[str] = mapped_column(Text, default="")


# ==============================================================================
# Phase 27: Secure Ecosystem, Plugin Framework & Security Integrations Models
# ==============================================================================


class SecurityPlugin(BaseModel):
    __tablename__ = "security_plugins"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(128), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    version: Mapped[str] = mapped_column(String(32), default="1.0.0")
    author: Mapped[str] = mapped_column(String(128), default="")
    plugin_type: Mapped[str] = mapped_column(String(64), default="CUSTOM", index=True)
    manifest_json: Mapped[str] = mapped_column(Text, default="{}")
    capabilities_json: Mapped[str] = mapped_column(Text, default="[]")
    permissions_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="DISCOVERED", index=True)
    trust_level: Mapped[str] = mapped_column(String(32), default="UNTRUSTED", index=True)
    installation_source: Mapped[str] = mapped_column(String(255), default="LOCAL")
    package_hash: Mapped[str] = mapped_column(String(128), default="")
    signature: Mapped[str] = mapped_column(Text, default="")
    signing_identity: Mapped[str] = mapped_column(String(255), default="")
    signature_algorithm: Mapped[str] = mapped_column(String(64), default="sha256_rsa")
    verification_status: Mapped[str] = mapped_column(String(32), default="UNVERIFIED")
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityPluginExecution(BaseModel):
    __tablename__ = "security_plugin_executions"

    plugin_id: Mapped[str] = mapped_column(
        ForeignKey("security_plugins.id", ondelete="CASCADE"), index=True
    )
    version: Mapped[str] = mapped_column(String(32), default="1.0.0")
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    trigger: Mapped[str] = mapped_column(String(64), default="MANUAL", index=True)
    input_reference: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="QUEUED", index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resource_usage_json: Mapped[str] = mapped_column(Text, default="{}")
    output_reference: Mapped[str] = mapped_column(Text, default="")
    error_reference: Mapped[str] = mapped_column(Text, default="")


class SecurityPluginQuarantine(BaseModel):
    __tablename__ = "security_plugin_quarantines"

    plugin_id: Mapped[str] = mapped_column(
        ForeignKey("security_plugins.id", ondelete="CASCADE"), index=True
    )
    reason: Mapped[str] = mapped_column(String(255))
    violation_details_json: Mapped[str] = mapped_column(Text, default="{}")
    quarantined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    reviewed_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)


class SecurityIntegration(BaseModel):
    __tablename__ = "security_integrations"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    integration_type: Mapped[str] = mapped_column(String(64), default="CUSTOM", index=True)
    name: Mapped[str] = mapped_column(String(128), index=True)
    provider: Mapped[str] = mapped_column(String(64), default="GENERIC", index=True)
    configuration_reference: Mapped[str] = mapped_column(String(128), default="")
    status: Mapped[str] = mapped_column(String(32), default="CONFIGURING", index=True)
    health_status: Mapped[str] = mapped_column(String(32), default="HEALTHY", index=True)
    permissions_json: Mapped[str] = mapped_column(Text, default="[]")
    mappings_json: Mapped[str] = mapped_column(Text, default="{}")
    rate_limit_config_json: Mapped[str] = mapped_column(Text, default="{}")
    last_health_check_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_successful_connection_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, default="")


class SecurityIntegrationEvent(BaseModel):
    __tablename__ = "security_integration_events"

    integration_id: Mapped[str] = mapped_column(
        ForeignKey("security_integrations.id", ondelete="CASCADE"), index=True
    )
    event_type: Mapped[str] = mapped_column(String(128), index=True)
    source: Mapped[str] = mapped_column(String(128), default="horizon")
    direction: Mapped[str] = mapped_column(String(32), default="OUTBOUND", index=True)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(32), default="QUEUED", index=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, default="")


class SecurityWebhook(BaseModel):
    __tablename__ = "security_webhooks"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    direction: Mapped[str] = mapped_column(String(32), default="OUTBOUND", index=True)
    name: Mapped[str] = mapped_column(String(128), index=True)
    target_url: Mapped[str] = mapped_column(String(512))
    secret_hash: Mapped[str] = mapped_column(String(128), default="")
    events_json: Mapped[str] = mapped_column(Text, default="[]")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    rate_limit_per_minute: Mapped[int] = mapped_column(Integer, default=60)
    last_triggered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failure_count: Mapped[int] = mapped_column(Integer, default=0)


class SecurityWebhookDelivery(BaseModel):
    __tablename__ = "security_webhook_deliveries"

    webhook_id: Mapped[str] = mapped_column(
        ForeignKey("security_webhooks.id", ondelete="CASCADE"), index=True
    )
    event_id: Mapped[str] = mapped_column(String(128), index=True)
    event_type: Mapped[str] = mapped_column(String(128), index=True)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    response_status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    response_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    execution_duration_ms: Mapped[float] = mapped_column(Float, default=0.0)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str] = mapped_column(Text, default="")
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# ==============================================================================
# Phase 28: Distributed Execution, Scheduling & Control Plane Models
# ==============================================================================


class ExecutionWorkload(BaseModel):
    __tablename__ = "execution_workloads"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    campaign_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    agent_session_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    workload_type: Mapped[str] = mapped_column(String(64), default="SCAN", index=True)
    source: Mapped[str] = mapped_column(String(128), default="manual")
    priority: Mapped[str] = mapped_column(String(32), default="NORMAL", index=True)
    status: Mapped[str] = mapped_column(String(32), default="CREATED", index=True)
    resource_class: Mapped[str] = mapped_column(String(32), default="STANDARD", index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    scope_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    authorization_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    policy_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    resource_budget_json: Mapped[str] = mapped_column(Text, default="{}")
    configuration_json: Mapped[str] = mapped_column(Text, default="{}")
    checkpoint_json: Mapped[str] = mapped_column(Text, default="{}")
    fencing_token: Mapped[int] = mapped_column(Integer, default=0, index=True)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    current_attempt: Mapped[int] = mapped_column(Integer, default=0)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, default="")
    result_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    assigned_worker_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)


class ExecutionAttempt(BaseModel):
    __tablename__ = "execution_attempts"

    workload_id: Mapped[str] = mapped_column(
        ForeignKey("execution_workloads.id", ondelete="CASCADE"), index=True
    )
    worker_id: Mapped[str] = mapped_column(String(64), index=True)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1)
    fencing_token: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="RUNNING", index=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    failure_reason: Mapped[str] = mapped_column(Text, default="")
    resource_usage_json: Mapped[str] = mapped_column(Text, default="{}")
    worker_version: Mapped[str] = mapped_column(String(50), default="0.1.0")


class ExecutionWorker(BaseModel):
    __tablename__ = "execution_workers"

    worker_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    hostname: Mapped[str] = mapped_column(String(255), default="")
    process_id: Mapped[int] = mapped_column(Integer, default=0)
    version: Mapped[str] = mapped_column(String(50), default="0.1.0")
    worker_type: Mapped[str] = mapped_column(String(64), default="STANDARD")
    capabilities_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="STARTING", index=True)
    health: Mapped[str] = mapped_column(String(32), default="HEALTHY", index=True)
    cpu_capacity: Mapped[float] = mapped_column(Float, default=1.0)
    memory_capacity: Mapped[float] = mapped_column(Float, default=1024.0)
    active_workloads: Mapped[int] = mapped_column(Integer, default=0)
    last_heartbeat: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    resource_usage_json: Mapped[str] = mapped_column(Text, default="{}")
    auth_token_hash: Mapped[str] = mapped_column(String(128), default="")


class ExecutionLease(BaseModel):
    __tablename__ = "execution_leases"

    workload_id: Mapped[str] = mapped_column(
        ForeignKey("execution_workloads.id", ondelete="CASCADE"), index=True
    )
    worker_id: Mapped[str] = mapped_column(String(64), index=True)
    lease_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    fencing_token: Mapped[int] = mapped_column(Integer, default=0)
    lease_started: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    lease_expiry: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    attempt: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)


class ExecutionCheckpoint(BaseModel):
    __tablename__ = "execution_checkpoints"

    workload_id: Mapped[str] = mapped_column(
        ForeignKey("execution_workloads.id", ondelete="CASCADE"), index=True
    )
    attempt_number: Mapped[int] = mapped_column(Integer, default=1)
    stage: Mapped[str] = mapped_column(String(64), default="EXECUTION")
    step_index: Mapped[int] = mapped_column(Integer, default=0)
    state_json: Mapped[str] = mapped_column(Text, default="{}")
    evidence_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    resource_usage_json: Mapped[str] = mapped_column(Text, default="{}")
    checkpointed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class ExecutionDependency(BaseModel):
    __tablename__ = "execution_dependencies"

    parent_workload_id: Mapped[str] = mapped_column(
        ForeignKey("execution_workloads.id", ondelete="CASCADE"), index=True
    )
    child_workload_id: Mapped[str] = mapped_column(
        ForeignKey("execution_workloads.id", ondelete="CASCADE"), index=True
    )
    dependency_type: Mapped[str] = mapped_column(String(64), default="COMPLETION")
    on_failure_action: Mapped[str] = mapped_column(String(32), default="BLOCK", index=True)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)


class ExecutionSchedule(BaseModel):
    __tablename__ = "execution_schedules"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(128), index=True)
    cron_expression: Mapped[str] = mapped_column(String(64), default="0 0 * * *")
    workload_type: Mapped[str] = mapped_column(String(64), default="SCAN")
    priority: Mapped[str] = mapped_column(String(32), default="NORMAL")
    resource_class: Mapped[str] = mapped_column(String(32), default="STANDARD")
    payload_template_json: Mapped[str] = mapped_column(Text, default="{}")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0)


class ExecutionQuota(BaseModel):
    __tablename__ = "execution_quotas"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    max_concurrent_workloads: Mapped[int] = mapped_column(Integer, default=10)
    max_requests_per_minute: Mapped[int] = mapped_column(Integer, default=600)
    max_cpu_cores: Mapped[float] = mapped_column(Float, default=4.0)
    max_memory_mb: Mapped[float] = mapped_column(Float, default=4096.0)
    max_runtime_minutes: Mapped[int] = mapped_column(Integer, default=60)
    current_concurrent: Mapped[int] = mapped_column(Integer, default=0)
    current_requests_this_minute: Mapped[int] = mapped_column(Integer, default=0)


class ExecutionDeadLetter(BaseModel):
    __tablename__ = "execution_dead_letters"

    workload_id: Mapped[str] = mapped_column(String(36), index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    workload_type: Mapped[str] = mapped_column(String(64), default="SCAN", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    error_type: Mapped[str] = mapped_column(String(64), default="TRANSIENT", index=True)
    last_error: Mapped[str] = mapped_column(Text, default="")
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    worker_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    retry_history_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="DEAD", index=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ExecutionStateTransition(BaseModel):
    __tablename__ = "execution_state_transitions"

    workload_id: Mapped[str] = mapped_column(
        ForeignKey("execution_workloads.id", ondelete="CASCADE"), index=True
    )
    previous_state: Mapped[str] = mapped_column(String(32), index=True)
    new_state: Mapped[str] = mapped_column(String(32), index=True)
    actor: Mapped[str] = mapped_column(String(128), default="system")
    reason: Mapped[str] = mapped_column(String(255), default="")
    correlation_id: Mapped[str] = mapped_column(String(64), default="", index=True)
    transitioned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


# ==============================================================================
# Phase 29: Security Data Plane, Evidence Lake & Analytical Intelligence Models
# ==============================================================================


class SecurityObservation(BaseModel):
    __tablename__ = "security_observations"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    campaign_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    workload_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    attempt_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    observation_type: Mapped[str] = mapped_column(String(64), default="HTTP", index=True)
    source: Mapped[str] = mapped_column(String(100), default="collector", index=True)
    collector: Mapped[str] = mapped_column(String(100), default="recon_worker")
    target_reference: Mapped[str] = mapped_column(String(1024), default="", index=True)
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    ingested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    freshness_state: Mapped[str] = mapped_column(String(32), default="CURRENT", index=True)
    classification: Mapped[str] = mapped_column(String(32), default="INTERNAL", index=True)
    confidence: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    raw_content_json: Mapped[str] = mapped_column(Text, default="{}")
    normalized_content_json: Mapped[str] = mapped_column(Text, default="{}")
    provenance_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityArtifact(BaseModel):
    __tablename__ = "security_artifacts"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    artifact_type: Mapped[str] = mapped_column(String(64), default="HTTP_RESPONSE", index=True)
    content_type: Mapped[str] = mapped_column(String(100), default="application/json")
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    storage_backend: Mapped[str] = mapped_column(String(32), default="LOCAL")
    storage_reference: Mapped[str] = mapped_column(String(1024))
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    classification: Mapped[str] = mapped_column(String(32), default="SENSITIVE", index=True)
    encryption_state: Mapped[str] = mapped_column(String(32), default="NONE")
    signature: Mapped[str | None] = mapped_column(String(256), nullable=True)
    retention_policy_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)


class SecurityEvidenceRecord(BaseModel):
    __tablename__ = "security_evidence_records"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    evidence_type: Mapped[str] = mapped_column(String(64), default="HTTP_TRANSACTION", index=True)
    source: Mapped[str] = mapped_column(String(100), default="validation_engine")
    artifact_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_artifacts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    observation_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_observations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    finding_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    workload_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    attempt_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    title: Mapped[str] = mapped_column(String(255), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    sanitized_content: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[str] = mapped_column(String(20), default="HIGH", index=True)
    classification: Mapped[str] = mapped_column(String(32), default="SECURITY_SENSITIVE", index=True)
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    provenance_json: Mapped[str] = mapped_column(Text, default="{}")
    lineage_refs_json: Mapped[str] = mapped_column(Text, default="[]")


class SecurityLineageEdge(BaseModel):
    __tablename__ = "security_lineage_edges"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    from_entity_type: Mapped[str] = mapped_column(String(64), index=True)
    from_entity_id: Mapped[str] = mapped_column(String(64), index=True)
    to_entity_type: Mapped[str] = mapped_column(String(64), index=True)
    to_entity_id: Mapped[str] = mapped_column(String(64), index=True)
    relationship_type: Mapped[str] = mapped_column(String(64), default="PRODUCES", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class DataRetentionPolicy(BaseModel):
    __tablename__ = "data_retention_policies"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), default="Default Policy")
    data_type: Mapped[str] = mapped_column(String(64), index=True)
    classification: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    retention_days: Mapped[int] = mapped_column(Integer, default=90)
    action: Mapped[str] = mapped_column(String(32), default="RETAIN", index=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, index=True)


class RetentionHold(BaseModel):
    __tablename__ = "retention_holds"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    scope_pattern: Mapped[str] = mapped_column(String(255), default="*")
    created_by: Mapped[str] = mapped_column(String(128), default="system")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)


class DataPlaneSnapshot(BaseModel):
    __tablename__ = "data_plane_snapshots"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    snapshot_type: Mapped[str] = mapped_column(String(64), default="ATTACK_SURFACE", index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    entity_count: Mapped[int] = mapped_column(Integer, default=0)
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    data_json: Mapped[str] = mapped_column(Text, default="{}")


class DataChangeEvent(BaseModel):
    __tablename__ = "data_change_events"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    entity_type: Mapped[str] = mapped_column(String(64), index=True)
    entity_id: Mapped[str] = mapped_column(String(64), index=True)
    change_type: Mapped[str] = mapped_column(String(32), default="UPDATED", index=True)
    before_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    after_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    source: Mapped[str] = mapped_column(String(100), default="change_detector")
    confidence: Mapped[str] = mapped_column(String(20), default="HIGH")


class DataQualityRecord(BaseModel):
    __tablename__ = "data_quality_records"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    check_type: Mapped[str] = mapped_column(String(64), index=True)
    entity_type: Mapped[str] = mapped_column(String(64), index=True)
    entity_id: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(32), default="WARNING", index=True)
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DataExportJob(BaseModel):
    __tablename__ = "data_export_jobs"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    format: Mapped[str] = mapped_column(String(32), default="JSON", index=True)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    query_filters_json: Mapped[str] = mapped_column(Text, default="{}")
    artifact_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_artifacts.id", ondelete="SET NULL"), nullable=True
    )
    workload_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    download_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


# ============================================================================
# PHASE 30: SECURITY CORRELATION, DETECTION INTELLIGENCE & ATTACK-PATH ANALYSIS
# ============================================================================


class SecurityCorrelation(BaseModel):
    """Master record for an explainable security correlation linking multiple entities/signals."""

    __tablename__ = "security_correlations"

    correlation_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    correlation_type: Mapped[str] = mapped_column(String(64), index=True)
    source_objects_json: Mapped[str] = mapped_column(Text, default="[]")
    derived_relationships_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.5)
    risk_relevance: Mapped[float] = mapped_column(Float, default=0.0)
    reason: Mapped[str] = mapped_column(Text, default="")
    explanation_json: Mapped[str] = mapped_column(Text, default="{}")
    evidence_references_json: Mapped[str] = mapped_column(Text, default="[]")
    rule_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    is_suppressed: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    suppression_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    sources: Mapped[list["CorrelationSource"]] = relationship(
        back_populates="correlation", cascade="all, delete-orphan"
    )
    feedback: Mapped[list["CorrelationFeedback"]] = relationship(
        back_populates="correlation", cascade="all, delete-orphan"
    )


class CorrelationSource(BaseModel):
    """Individual provenance-tracked source contributing to a security correlation."""

    __tablename__ = "correlation_sources"

    correlation_id: Mapped[str] = mapped_column(
        ForeignKey("security_correlations.id", ondelete="CASCADE"), index=True
    )
    source_type: Mapped[str] = mapped_column(String(64), index=True)
    source_id: Mapped[str] = mapped_column(String(128), index=True)
    signal_type: Mapped[str] = mapped_column(String(64), default="DIRECT", index=True)
    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM")
    confidence_score: Mapped[float] = mapped_column(Float, default=0.5)
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    provenance_json: Mapped[str] = mapped_column(Text, default="{}")

    correlation: Mapped["SecurityCorrelation"] = relationship(back_populates="sources")


class CorrelationRule(BaseModel):
    """Declarative correlation rule defined at SYSTEM, ORGANIZATION, or PROJECT scope."""

    __tablename__ = "correlation_rules"

    rule_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    scope_level: Mapped[str] = mapped_column(String(32), default="SYSTEM", index=True)
    organization_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    priority: Mapped[int] = mapped_column(Integer, default=100, index=True)
    inputs_json: Mapped[str] = mapped_column(Text, default="[]")
    conditions_json: Mapped[str] = mapped_column(Text, default="{}")
    output_relationship: Mapped[str] = mapped_column(String(64), index=True)
    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM")
    explanation_template: Mapped[str] = mapped_column(Text, default="")
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    version: Mapped[str] = mapped_column(String(32), default="1.0.0")


class CorrelationFeedback(BaseModel):
    """Audited human analyst feedback on a security correlation or hypothesis."""

    __tablename__ = "correlation_feedback"

    correlation_id: Mapped[str] = mapped_column(
        ForeignKey("security_correlations.id", ondelete="CASCADE"), index=True
    )
    analyst_id: Mapped[str] = mapped_column(String(64), default="analyst-system", index=True)
    action: Mapped[str] = mapped_column(String(32), index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    feedback_metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    correlation: Mapped["SecurityCorrelation"] = relationship(back_populates="feedback")


class AttackPathCondition(BaseModel):
    """Preconditions, requirements, or security controls governing an attack path edge."""

    __tablename__ = "attack_path_conditions"

    path_id: Mapped[str] = mapped_column(
        ForeignKey("attack_paths.id", ondelete="CASCADE"), index=True
    )
    edge_id: Mapped[str | None] = mapped_column(
        ForeignKey("attack_path_edges.id", ondelete="CASCADE"), nullable=True, index=True
    )
    condition_type: Mapped[str] = mapped_column(String(64), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    control_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    control_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    observed_effectiveness: Mapped[str] = mapped_column(String(32), default="UNKNOWN", index=True)
    validation_state: Mapped[str] = mapped_column(String(32), default="UNVALIDATED", index=True)
    evidence_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class AttackPathValidation(BaseModel):
    """Validation candidate execution bridge connecting attack paths to Phase 28 distributed execution."""

    __tablename__ = "attack_path_validations"

    path_id: Mapped[str] = mapped_column(
        ForeignKey("attack_paths.id", ondelete="CASCADE"), index=True
    )
    workload_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    validation_type: Mapped[str] = mapped_column(String(64), default="CONTROLLED_VALIDATION", index=True)
    target_entity_id: Mapped[str] = mapped_column(String(128), index=True)
    status: Mapped[str] = mapped_column(String(32), default="REQUESTED", index=True)
    result_summary: Mapped[str] = mapped_column(Text, default="")
    evidence_references_json: Mapped[str] = mapped_column(Text, default="[]")
    requested_by: Mapped[str] = mapped_column(String(64), default="system", index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecuritySignalConflict(BaseModel):
    """Tracked contradiction between two independent security observations or data sources."""

    __tablename__ = "security_signal_conflicts"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    entity_type: Mapped[str] = mapped_column(String(64), index=True)
    entity_id: Mapped[str] = mapped_column(String(128), index=True)
    property_name: Mapped[str] = mapped_column(String(128), index=True)
    source_a_json: Mapped[str] = mapped_column(Text, default="{}")
    source_b_json: Mapped[str] = mapped_column(Text, default="{}")
    conflict_reason: Mapped[str] = mapped_column(Text, default="")
    resolution_state: Mapped[str] = mapped_column(String(32), default="UNRESOLVED", index=True)
    resolution_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SignalSuppression(BaseModel):
    """Temporary or permanent suppression rule preventing specific signals from generating noise."""

    __tablename__ = "signal_suppressions"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    scope_pattern: Mapped[str] = mapped_column(String(255), index=True)
    suppression_type: Mapped[str] = mapped_column(String(32), default="CORRELATION", index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[str] = mapped_column(String(64), default="analyst", index=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)


# ==============================================================================
# Phase 31: Continuous Risk, Prioritization & Security Decision Engine
# ==============================================================================


class SecurityRisk(BaseModel):
    """Core continuous security risk entity tracking multi-dimensional factors, scores, state, and versioning."""

    __tablename__ = "security_risks"

    risk_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    subject_type: Mapped[str] = mapped_column(String(50), default="FINDING", index=True)  # FINDING, ASSET, ENDPOINT, PATH
    subject_id: Mapped[str] = mapped_column(String(128), index=True)
    target: Mapped[str] = mapped_column(String(1024), default="", index=True)

    # Risk Dimensions
    severity: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)  # INFO, LOW, MEDIUM, HIGH, CRITICAL
    likelihood: Mapped[float] = mapped_column(Float, default=0.5)
    likelihood_label: Mapped[str] = mapped_column(String(20), default="MEDIUM")  # LOW, MEDIUM, HIGH, CERTAIN
    impact: Mapped[float] = mapped_column(Float, default=0.5)
    impact_label: Mapped[str] = mapped_column(String(20), default="MEDIUM")  # LOW, MEDIUM, HIGH, CRITICAL
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    confidence_tier: Mapped[str] = mapped_column(String(20), default="HIGH", index=True)  # VERY_LOW..VERY_HIGH

    # Contextual Dimensions
    exposure: Mapped[str] = mapped_column(String(32), default="UNKNOWN", index=True)  # INTERNET, EXTERNAL, PARTNER, INTERNAL, RESTRICTED, ISOLATED, UNKNOWN
    asset_criticality: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)  # CRITICAL, HIGH, MEDIUM, LOW, UNKNOWN
    control_effectiveness: Mapped[str] = mapped_column(String(20), default="UNKNOWN", index=True)  # EFFECTIVE, PARTIAL, INEFFECTIVE, UNKNOWN
    threat_relevance: Mapped[str] = mapped_column(String(20), default="NONE", index=True)  # NONE, LOW, MEDIUM, HIGH, ACTIVE, UNKNOWN
    attack_path_relevance: Mapped[str] = mapped_column(String(20), default="NONE", index=True)  # NONE, LOW, MEDIUM, HIGH, CRITICAL
    business_context: Mapped[str] = mapped_column(String(64), default="production", index=True)  # production, staging, development, customer-facing, etc.

    # Calculated Outputs
    risk_score: Mapped[float] = mapped_column(Float, default=50.0, index=True)  # [0.0, 100.0]
    priority: Mapped[str] = mapped_column(String(10), default="P2", index=True)  # P0, P1, P2, P3, P4
    urgency: Mapped[str] = mapped_column(String(20), default="NORMAL", index=True)  # IMMEDIATE, URGENT, HIGH, NORMAL, LOW
    risk_state: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)  # NEW, ACTIVE, IN_REVIEW, MITIGATION_PENDING, MITIGATED, ACCEPTED, FALSE_POSITIVE, STALE, EXPIRED, REOPENED
    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    model_version: Mapped[str] = mapped_column(String(32), default="v3.1.0")
    rule_version: Mapped[str] = mapped_column(String(32), default="v1.0.0")

    # Detailed Decomposed Explanations
    explanation_json: Mapped[str] = mapped_column(Text, default="{}")
    factor_scores_json: Mapped[str] = mapped_column(Text, default="{}")
    evidence_references_json: Mapped[str] = mapped_column(Text, default="[]")


class SecurityPriorityItem(BaseModel):
    """Prioritization queue item mapping risks to ranked action workflows."""

    __tablename__ = "security_priority_items"

    risk_id: Mapped[str] = mapped_column(
        ForeignKey("security_risks.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    priority_level: Mapped[str] = mapped_column(String(10), default="P2", index=True)  # P0..P4
    urgency: Mapped[str] = mapped_column(String(20), default="NORMAL", index=True)
    recommended_action: Mapped[str] = mapped_column(String(50), default="INVESTIGATE", index=True)  # VALIDATE, INVESTIGATE, REMEDIATE, MONITOR, RETEST, ACCEPT_RISK, DISMISS
    rank_score: Mapped[float] = mapped_column(Float, default=50.0, index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="QUEUED", index=True)  # QUEUED, IN_PROGRESS, ACTIONED, DEFERRED, DISMISSED
    assigned_to: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RiskAcceptance(BaseModel):
    """Formal, auditable, and expiring risk acceptance record."""

    __tablename__ = "risk_acceptances"

    risk_id: Mapped[str] = mapped_column(
        ForeignKey("security_risks.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    reason: Mapped[str] = mapped_column(Text, default="")
    scope: Mapped[str] = mapped_column(String(255), default="SINGLE_RISK")  # SINGLE_RISK, ASSET, PROJECT
    approver_id: Mapped[str] = mapped_column(String(64), index=True)
    approver_role: Mapped[str] = mapped_column(String(64), default="SECURITY_LEAD")
    approved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    review_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    reassessment_notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class RiskPolicy(BaseModel):
    """Declarative organizational and project policies establishing risk and priority guardrails."""

    __tablename__ = "risk_policies"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(128), index=True)
    scope_level: Mapped[str] = mapped_column(String(32), default="ORGANIZATION", index=True)  # SYSTEM, ORGANIZATION, PROJECT
    priority_order: Mapped[int] = mapped_column(Integer, default=100, index=True)
    policy_definition_json: Mapped[str] = mapped_column(Text, default="{}")
    description: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)


class RiskAssessmentHistory(BaseModel):
    """Immutable audit ledger tracking risk/priority deltas, previous/current scores, and triggering events."""

    __tablename__ = "risk_assessment_history"

    risk_id: Mapped[str] = mapped_column(
        ForeignKey("security_risks.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    risk_score_previous: Mapped[float] = mapped_column(Float, default=0.0)
    risk_score_current: Mapped[float] = mapped_column(Float, default=0.0)
    priority_previous: Mapped[str] = mapped_column(String(10), default="P2")
    priority_current: Mapped[str] = mapped_column(String(10), default="P2")
    delta: Mapped[float] = mapped_column(Float, default=0.0)
    change_reason: Mapped[str] = mapped_column(Text, default="")
    trigger_event: Mapped[str] = mapped_column(String(64), default="MANUAL_CALCULATION", index=True)
    model_version: Mapped[str] = mapped_column(String(32), default="v3.1.0")
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class SystemicRiskCandidate(BaseModel):
    """Analytical hypothesis identifying risk concentration across assets, technologies, or shared root causes."""

    __tablename__ = "systemic_risk_candidates"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(255), index=True)
    common_factor_type: Mapped[str] = mapped_column(String(50), index=True)  # TECHNOLOGY, ARCHITECTURE, ROOT_CAUSE, SHARED_DEPENDENCY
    common_factor_value: Mapped[str] = mapped_column(String(255), index=True)
    affected_entities_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_risks_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence: Mapped[float] = mapped_column(Float, default=0.7)
    aggregate_risk_score: Mapped[float] = mapped_column(Float, default=60.0)
    status: Mapped[str] = mapped_column(String(32), default="CANDIDATE", index=True)  # CANDIDATE, CONFIRMED, DISMISSED
    rationale: Mapped[str] = mapped_column(Text, default="")


class RiskPropagationEvent(BaseModel):
    """Bounded risk propagation log tracing cascaded risk along dependency or attack-path graph edges."""

    __tablename__ = "risk_propagation_events"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    source_entity_id: Mapped[str] = mapped_column(String(128), index=True)
    target_entity_id: Mapped[str] = mapped_column(String(128), index=True)
    depth: Mapped[int] = mapped_column(Integer, default=1)
    hop_risk_delta: Mapped[float] = mapped_column(Float, default=0.0)
    propagation_reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


# =============================================================================
# PHASE 32: CONTINUOUS SECURITY OPERATIONS & CLOSED-LOOP REMEDIATION
# =============================================================================


class SecurityOperation(BaseModel):
    """First-class operational container executing controlled, auditable security workflows."""

    __tablename__ = "security_operations"

    operation_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    operation_type: Mapped[str] = mapped_column(String(32), index=True)  # INVESTIGATION, VALIDATION, RETEST, REMEDIATION, MONITORING, etc.
    subject_type: Mapped[str] = mapped_column(String(64), index=True)  # FINDING, RISK, ASSET, ATTACK_PATH, CORRELATION, etc.
    subject_id: Mapped[str] = mapped_column(String(128), index=True)

    priority: Mapped[str] = mapped_column(String(16), default="P2", index=True)  # P0, P1, P2, P3, P4
    risk_reference: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    decision_reference: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)

    status: Mapped[str] = mapped_column(String(32), default="REQUESTED", index=True)  # REQUESTED, PLANNED, APPROVAL_REQUIRED, APPROVED, QUEUED, RUNNING, PAUSED, BLOCKED, WAITING, COMPLETED, PARTIALLY_COMPLETED, FAILED, CANCELLED, EXPIRED
    automation_level: Mapped[int] = mapped_column(Integer, default=1)  # 0: OBSERVE, 1: RECOMMEND (Default), 2: PREPARE, 3: EXECUTE_LOW_RISK, 4: CONTROLLED, 5: CONTINUOUS
    objective: Mapped[str] = mapped_column(Text, nullable=False)

    scope_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    authorization_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    policy_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")

    requested_by: Mapped[str] = mapped_column(String(128), default="system", index=True)
    approved_by: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)

    conclusion: Mapped[str] = mapped_column(String(32), default="INCONCLUSIVE", index=True)  # SUPPORTED, NOT_SUPPORTED, PARTIALLY_SUPPORTED, INCONCLUSIVE, BLOCKED
    conclusion_rationale: Mapped[str] = mapped_column(Text, default="")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class OperationPlanRecord(BaseModel):
    """Planned workflow DAG execution sequence with prerequisites, resource estimates, and approvals."""

    __tablename__ = "operation_plans"

    operation_id: Mapped[str] = mapped_column(
        ForeignKey("security_operations.id", ondelete="CASCADE"), index=True
    )
    plan_revision: Mapped[int] = mapped_column(Integer, default=1)
    workflow_template_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    plan_explanation: Mapped[str] = mapped_column(Text, default="")
    steps_dag_json: Mapped[str] = mapped_column(Text, default="[]")
    prerequisites_json: Mapped[str] = mapped_column(Text, default="[]")
    required_approvals_json: Mapped[str] = mapped_column(Text, default="[]")
    estimated_resources_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class OperationActionRecord(BaseModel):
    """Discrete executable action unit with side-effect classification and strict idempotency."""

    __tablename__ = "operation_actions"

    operation_id: Mapped[str] = mapped_column(
        ForeignKey("security_operations.id", ondelete="CASCADE"), index=True
    )
    action_id: Mapped[str] = mapped_column(String(64), index=True)
    action_type: Mapped[str] = mapped_column(String(64), index=True)
    side_effect_level: Mapped[str] = mapped_column(String(32), default="READ_ONLY", index=True)  # READ_ONLY, ANALYTICAL, CONTROLLED_TEST, STATE_CHANGE, EXTERNAL_SIDE_EFFECT
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)  # PENDING, QUEUED, RUNNING, COMPLETED, BLOCKED, FAILED, SKIPPED
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    execution_attempt: Mapped[int] = mapped_column(Integer, default=1)
    target: Mapped[str] = mapped_column(String(255), default="")
    input_payload_json: Mapped[str] = mapped_column(Text, default="{}")
    output_payload_json: Mapped[str] = mapped_column(Text, default="{}")
    evidence_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    error_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class OperationCheckpointRecord(BaseModel):
    """Durable state snapshot enabling graceful pause/resume and crash recovery."""

    __tablename__ = "operation_checkpoints"

    operation_id: Mapped[str] = mapped_column(
        ForeignKey("security_operations.id", ondelete="CASCADE"), index=True
    )
    checkpoint_seq: Mapped[int] = mapped_column(Integer, default=1)
    operation_state: Mapped[str] = mapped_column(String(32), index=True)
    completed_action_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    pending_action_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_references_json: Mapped[str] = mapped_column(Text, default="[]")
    resource_usage_json: Mapped[str] = mapped_column(Text, default="{}")
    policy_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    approval_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class OperationBlockerRecord(BaseModel):
    """Operational bottleneck diagnostics detailing why an operation is blocked and how to unblock it."""

    __tablename__ = "operation_blockers"

    operation_id: Mapped[str] = mapped_column(
        ForeignKey("security_operations.id", ondelete="CASCADE"), index=True
    )
    blocker_type: Mapped[str] = mapped_column(String(64), index=True)  # AUTHORIZATION_EXPIRED, APPROVAL_MISSING, SCOPE_CONFLICT, TARGET_UNHEALTHY, RESOURCE_UNAVAILABLE, INTEGRATION_FAILURE, POLICY_CONFLICT
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    required_resolution: Mapped[str] = mapped_column(Text, default="")
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class RemediationPackageRecord(BaseModel):
    """Structured remediation package tracking root cause, fix recipes, developer status, and Horizon validation status."""

    __tablename__ = "remediation_packages"

    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    issue_id: Mapped[str] = mapped_column(String(128), index=True)
    title: Mapped[str] = mapped_column(String(255), index=True)
    root_cause_hypothesis: Mapped[str] = mapped_column(Text, default="")
    recommended_fix: Mapped[str] = mapped_column(Text, default="")
    affected_assets_json: Mapped[str] = mapped_column(Text, default="[]")
    validation_criteria_json: Mapped[str] = mapped_column(Text, default="[]")
    rollback_considerations: Mapped[str] = mapped_column(Text, default="")
    developer_status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)  # OPEN, IN_PROGRESS, PR_SUBMITTED, DONE
    horizon_validation_status: Mapped[str] = mapped_column(String(32), default="UNVERIFIED", index=True)  # UNVERIFIED, RETESTING, VALIDATED_FIXED, PARTIALLY_FIXED, NOT_FIXED, REGRESSED, INCONCLUSIVE
    retest_operation_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    is_regression: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class OperationEvidenceBundle(BaseModel):
    """Holistic evidence bundle linking actions, observations, validation results, and cryptographic hash."""

    __tablename__ = "operation_evidence_bundles"

    operation_id: Mapped[str] = mapped_column(
        ForeignKey("security_operations.id", ondelete="CASCADE"), index=True
    )
    bundle_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    objective: Mapped[str] = mapped_column(Text, default="")
    scope_json: Mapped[str] = mapped_column(Text, default="{}")
    authorization_json: Mapped[str] = mapped_column(Text, default="{}")
    actions_summary_json: Mapped[str] = mapped_column(Text, default="[]")
    observations_summary_json: Mapped[str] = mapped_column(Text, default="[]")
    validation_results_json: Mapped[str] = mapped_column(Text, default="{}")
    conclusion: Mapped[str] = mapped_column(String(32), default="INCONCLUSIVE", index=True)
    limitations: Mapped[str] = mapped_column(Text, default="")
    integrity_hash_sha256: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


# =============================================================================
# PHASE 33: UNIFIED SECURITY RESPONSE & EXPOSURE MANAGEMENT
# =============================================================================


class SecurityResponse(BaseModel):
    """First-class operational security response container coordinating cases, operations, and exposure reduction."""

    __tablename__ = "security_responses"

    response_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    title: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")

    response_type: Mapped[str] = mapped_column(String(64), default="SECURITY_INCIDENT", index=True)
    severity: Mapped[str] = mapped_column(String(16), default="MEDIUM", index=True)
    priority: Mapped[str] = mapped_column(String(16), default="P2", index=True)

    status: Mapped[str] = mapped_column(String(32), default="DETECTED", index=True)

    source_type: Mapped[str] = mapped_column(String(64), default="MANUAL", index=True)
    source_reference: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)

    case_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    primary_asset_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    primary_finding_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    primary_issue_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)

    impact_summary: Mapped[str] = mapped_column(Text, default="")
    exposure_summary: Mapped[str] = mapped_column(Text, default="")

    response_objective: Mapped[str] = mapped_column(String(64), default="UNDERSTAND_IMPACT")

    risk_reference: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    decision_reference: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)

    scope_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    authorization_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    policy_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")

    owner_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    coordinator_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)

    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    evidence_completeness: Mapped[float] = mapped_column(Float, default=0.0)

    data_classification: Mapped[str] = mapped_column(String(32), default="CONFIDENTIAL", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityResponseCluster(BaseModel):
    """Correlated security entities and provenance associated with a security response."""

    __tablename__ = "security_response_clusters"

    response_id: Mapped[str] = mapped_column(
        ForeignKey("security_responses.id", ondelete="CASCADE"), index=True
    )
    cluster_id: Mapped[str] = mapped_column(String(64), index=True)
    entity_type: Mapped[str] = mapped_column(String(64), index=True)
    entity_id: Mapped[str] = mapped_column(String(128), index=True)
    relationship: Mapped[str] = mapped_column(String(64), default="RELATED_TO", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    evidence_reference: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    provenance_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityResponseImpact(BaseModel):
    """Multi-dimensional impact evaluation and blast radius boundaries for a security response."""

    __tablename__ = "security_response_impacts"

    response_id: Mapped[str] = mapped_column(
        ForeignKey("security_responses.id", ondelete="CASCADE"), index=True
    )
    impact_dimension: Mapped[str] = mapped_column(String(64), index=True)
    impact_value: Mapped[float] = mapped_column(Float, default=0.0)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    blast_radius_level: Mapped[str] = mapped_column(String(32), default="DIRECT", index=True)
    affected_entities_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_json: Mapped[str] = mapped_column(Text, default="{}")
    source: Mapped[str] = mapped_column(String(128), default="system", index=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityResponseExposure(BaseModel):
    """Empirical before/after exposure tracking and attack path reachability deltas."""

    __tablename__ = "security_response_exposure"

    response_id: Mapped[str] = mapped_column(
        ForeignKey("security_responses.id", ondelete="CASCADE"), index=True
    )
    exposure_state: Mapped[str] = mapped_column(String(32), default="EXPOSED", index=True)
    initial_exposure_score: Mapped[float] = mapped_column(Float, default=0.0)
    current_exposure_score: Mapped[float] = mapped_column(Float, default=0.0)
    remaining_exposure_score: Mapped[float] = mapped_column(Float, default=0.0)
    exposure_reduction_pct: Mapped[float] = mapped_column(Float, default=0.0)
    is_measurable: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    attack_path_delta_json: Mapped[str] = mapped_column(Text, default="{}")
    affected_assets_delta_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityResponsePlaybook(BaseModel):
    """Declarative response playbook template with stages, safety gating, and automated checks."""

    __tablename__ = "security_response_playbooks"

    playbook_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    response_type: Mapped[str] = mapped_column(String(64), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    trigger_conditions_json: Mapped[str] = mapped_column(Text, default="{}")
    stages_json: Mapped[str] = mapped_column(Text, default="[]")
    safety_level: Mapped[int] = mapped_column(Integer, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityResponsePlaybookRun(BaseModel):
    """Active execution instance of a playbook against a target security response."""

    __tablename__ = "security_response_playbook_runs"

    run_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    playbook_id: Mapped[str] = mapped_column(
        ForeignKey("security_response_playbooks.id", ondelete="CASCADE"), index=True
    )
    response_id: Mapped[str] = mapped_column(
        ForeignKey("security_responses.id", ondelete="CASCADE"), index=True
    )
    current_stage: Mapped[str] = mapped_column(String(64), default="INIT", index=True)
    status: Mapped[str] = mapped_column(String(32), default="RUNNING", index=True)
    stage_results_json: Mapped[str] = mapped_column(Text, default="[]")
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityResponseEscalation(BaseModel):
    """Formal multi-tier escalation event triggered by SLA breaches, retest failures, or risk expansion."""

    __tablename__ = "security_response_escalations"

    response_id: Mapped[str] = mapped_column(
        ForeignKey("security_responses.id", ondelete="CASCADE"), index=True
    )
    escalation_tier: Mapped[str] = mapped_column(String(32), index=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    sla_breach_type: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    triggered_by: Mapped[str] = mapped_column(String(128), default="system", index=True)
    acknowledged_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="TRIGGERED", index=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityResponseConflict(BaseModel):
    """Preserves authoritative ground truth when external systems or evidence contradict Horizon states."""

    __tablename__ = "security_response_conflicts"

    response_id: Mapped[str] = mapped_column(
        ForeignKey("security_responses.id", ondelete="CASCADE"), index=True
    )
    conflict_type: Mapped[str] = mapped_column(String(64), index=True)
    external_system: Mapped[str] = mapped_column(String(64), index=True)
    external_id: Mapped[str] = mapped_column(String(128), default="", index=True)
    horizon_state: Mapped[str] = mapped_column(String(64), default="")
    external_state: Mapped[str] = mapped_column(String(64), default="")
    resolution_status: Mapped[str] = mapped_column(String(32), default="UNRESOLVED", index=True)
    resolution_notes: Mapped[str] = mapped_column(Text, default="")
    resolved_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


# ==============================================================================
# PHASE 34: Security Resilience, Recovery Intelligence & Crisis Readiness Models
# ==============================================================================


class SecurityResilienceProfile(BaseModel):
    """Core security resilience profile evaluating an asset, service, or system's disruption tolerance."""

    __tablename__ = "security_resilience_profiles"

    resilience_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")

    scope: Mapped[str] = mapped_column(String(255), default="*")
    criticality: Mapped[str] = mapped_column(String(20), default="MEDIUM", index=True)  # CRITICAL, HIGH, MEDIUM, LOW

    resilience_level: Mapped[str] = mapped_column(String(32), default="UNKNOWN", index=True)  # UNKNOWN, INITIAL, DEVELOPING, DEFINED, VALIDATED, RESILIENT, HIGHLY_RESILIENT
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)  # ACTIVE, ARCHIVED, DRAFT, UNDER_REVIEW

    owner_id: Mapped[str | None] = mapped_column(String(128), nullable=True)

    domain_scores_json: Mapped[str] = mapped_column(Text, default="{}")
    configuration_json: Mapped[str] = mapped_column(Text, default="{}")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityResilienceScenario(BaseModel):
    """Controlled failure or disruption template and execution record."""

    __tablename__ = "security_resilience_scenarios"

    scenario_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    profile_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_resilience_profiles.id", ondelete="SET NULL"), nullable=True, index=True
    )

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")

    scenario_type: Mapped[str] = mapped_column(String(64), default="SECURITY_CONTROL_FAILURE", index=True)
    mode: Mapped[str] = mapped_column(String(32), default="SIMULATION", index=True)  # SIMULATION, TABLETOP, PASSIVE_VALIDATION, CONTROLLED_VALIDATION, CONTROLLED_FAILURE, RECOVERY_VALIDATION, CONTINUOUS_MONITORING
    risk_level: Mapped[str] = mapped_column(String(20), default="LOW", index=True)  # LOW, MEDIUM, HIGH, CRITICAL

    scope: Mapped[str] = mapped_column(String(255), default="*")
    authorization_status: Mapped[str] = mapped_column(String(32), default="AUTHORIZED", index=True)
    policy_rules_json: Mapped[str] = mapped_column(Text, default="{}")
    expected_side_effects: Mapped[str] = mapped_column(Text, default="")

    preconditions_json: Mapped[str] = mapped_column(Text, default="[]")
    actions_json: Mapped[str] = mapped_column(Text, default="[]")
    stop_conditions_json: Mapped[str] = mapped_column(Text, default="[]")
    recovery_steps_json: Mapped[str] = mapped_column(Text, default="[]")
    validation_requirements_json: Mapped[str] = mapped_column(Text, default="[]")
    cleanup_plan_json: Mapped[str] = mapped_column(Text, default="{}")

    status: Mapped[str] = mapped_column(String(32), default="READY", index=True)  # READY, RUNNING, COMPLETED, BLOCKED, FAILED, ABORTED
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityResilienceAssessment(BaseModel):
    """Concrete evaluation of disruption tolerance, recovery integrity, and resilience maturity."""

    __tablename__ = "security_resilience_assessments"

    assessment_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    profile_id: Mapped[str] = mapped_column(
        ForeignKey("security_resilience_profiles.id", ondelete="CASCADE"), index=True
    )
    scenario_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_resilience_scenarios.id", ondelete="SET NULL"), nullable=True, index=True
    )

    scope: Mapped[str] = mapped_column(String(255), default="*")
    objective: Mapped[str] = mapped_column(String(64), default="VALIDATE_RECOVERY", index=True)
    mode: Mapped[str] = mapped_column(String(32), default="SIMULATION", index=True)

    baseline_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    failure_observations_json: Mapped[str] = mapped_column(Text, default="{}")
    recovery_observations_json: Mapped[str] = mapped_column(Text, default="{}")
    impact_json: Mapped[str] = mapped_column(Text, default="{}")

    recovery_time_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    recovery_state: Mapped[str] = mapped_column(String(32), default="NOT_STARTED", index=True)  # NOT_STARTED, DETECTED, ASSESSING, PLANNED, APPROVAL_REQUIRED, RECOVERING, PARTIALLY_RECOVERED, RECOVERED, VALIDATING, VALIDATED, FAILED, REGRESSED, ABANDONED
    integrity_status: Mapped[str] = mapped_column(String(32), default="INTACT", index=True)  # INTACT, PARTIALLY_INTACT, DEGRADED, COMPROMISED, UNKNOWN

    validation_results_json: Mapped[str] = mapped_column(Text, default="{}")
    scorecard_json: Mapped[str] = mapped_column(Text, default="{}")
    resilience_score: Mapped[float] = mapped_column(Float, default=0.0)
    maturity_level: Mapped[str] = mapped_column(String(32), default="UNKNOWN", index=True)

    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    limitations: Mapped[str] = mapped_column(Text, default="")
    conclusion: Mapped[str] = mapped_column(String(32), default="INCONCLUSIVE", index=True)  # RESILIENT, PARTIALLY_RESILIENT, NOT_RESILIENT, FAILED, INCONCLUSIVE, BLOCKED
    assessed_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityRecoveryObjective(BaseModel):
    """Operational resilience targets (RTO, RPO, MTTR, MTTD, MTTA, MTRV)."""

    __tablename__ = "security_recovery_objectives"

    objective_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    profile_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_resilience_profiles.id", ondelete="SET NULL"), nullable=True, index=True
    )

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")

    rto_seconds: Mapped[float] = mapped_column(Float, default=1800.0)  # Recovery Time Objective (30m)
    rpo_seconds: Mapped[float] = mapped_column(Float, default=900.0)   # Recovery Point Objective (15m)
    mttd_seconds: Mapped[float] = mapped_column(Float, default=300.0)  # Mean Time To Detect (5m)
    mtta_seconds: Mapped[float] = mapped_column(Float, default=600.0)  # Mean Time To Acknowledge (10m)
    mttr_seconds: Mapped[float] = mapped_column(Float, default=1800.0) # Mean Time To Recovery
    mtrv_seconds: Mapped[float] = mapped_column(Float, default=900.0)  # Mean Time To Revalidate

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityRecoveryTarget(BaseModel):
    """Concrete target state definitions per asset, service, or control defining what recovered means."""

    __tablename__ = "security_recovery_targets"

    target_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    profile_id: Mapped[str] = mapped_column(
        ForeignKey("security_resilience_profiles.id", ondelete="CASCADE"), index=True
    )

    asset_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    service_name: Mapped[str] = mapped_column(String(128), index=True)
    control_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    target_state: Mapped[str] = mapped_column(String(64), default="RESTORED_SECURE", index=True)
    target_time_seconds: Mapped[float] = mapped_column(Float, default=1800.0)
    validation_requirements_json: Mapped[str] = mapped_column(Text, default="[]")
    owner_id: Mapped[str | None] = mapped_column(String(128), nullable=True)

    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)  # ACTIVE, MET, BREACHED, RETIRED
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityResilienceGap(BaseModel):
    """Defines concrete deficiencies in disruption tolerance, recovery, or control redundancy."""

    __tablename__ = "security_resilience_gaps"

    gap_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    profile_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_resilience_profiles.id", ondelete="SET NULL"), nullable=True, index=True
    )

    title: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    gap_type: Mapped[str] = mapped_column(String(64), default="NO_RECOVERY_PATH", index=True)  # NO_RECOVERY_PATH, NO_VALIDATION, SINGLE_POINT_OF_FAILURE, UNTESTED_RECOVERY, RECOVERY_TOO_SLOW, CONTROL_LOSS, MONITORING_GAP, EVIDENCE_GAP, DEPENDENCY_GAP, AUTHORIZATION_GAP, BACKUP_GAP, RESTORE_GAP, REGRESSION_RISK, UNKNOWN
    severity: Mapped[str] = mapped_column(String(20), default="HIGH", index=True)  # CRITICAL, HIGH, MEDIUM, LOW

    affected_entities_json: Mapped[str] = mapped_column(Text, default="[]")
    recommended_action: Mapped[str] = mapped_column(String(64), default="ADD_REDUNDANCY", index=True)
    portfolio_priority: Mapped[str] = mapped_column(String(16), default="NEXT", index=True)  # NOW, NEXT, LATER

    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)  # OPEN, IN_PROGRESS, MITIGATED, RESOLVED, ACCEPTED_RISK
    response_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecuritySinglePointOfFailure(BaseModel):
    """Critical security dependency lacking viable redundancy or fallback path."""

    __tablename__ = "security_single_points_of_failure"

    spof_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    profile_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_resilience_profiles.id", ondelete="SET NULL"), nullable=True, index=True
    )

    entity_type: Mapped[str] = mapped_column(String(64), index=True)  # AUTH_PROVIDER, IDENTITY, MONITORING, CA, ADMIN, BACKUP, REMEDIATION_PATH, EXTERNAL_INTEGRATION
    entity_id: Mapped[str] = mapped_column(String(128), index=True)
    dependency_name: Mapped[str] = mapped_column(String(255), index=True)
    criticality: Mapped[str] = mapped_column(String(20), default="HIGH", index=True)

    failure_impact: Mapped[str] = mapped_column(Text, default="")
    recovery_path: Mapped[str] = mapped_column(Text, default="")
    redundancy_status: Mapped[str] = mapped_column(String(32), default="NONE", index=True)  # NONE, PARTIAL, PLANNED, REDUNDANT
    confidence: Mapped[float] = mapped_column(Float, default=1.0)

    evidence_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)  # ACTIVE, RESOLVED, ACCEPTED
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityControlResilience(BaseModel):
    """Measures behavior, survivability, and defense-in-depth depth of a security control under failure."""

    __tablename__ = "security_control_resilience"

    control_resilience_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    control_id: Mapped[str] = mapped_column(String(64), index=True)
    profile_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_resilience_profiles.id", ondelete="SET NULL"), nullable=True, index=True
    )

    normal_state: Mapped[str] = mapped_column(String(64), default="ENFORCING")
    failure_mode: Mapped[str] = mapped_column(String(64), default="FAIL_OPEN")
    detection_mechanism: Mapped[str] = mapped_column(String(255), default="HEALTH_CHECK")
    fallback_mechanism: Mapped[str] = mapped_column(String(255), default="NONE")
    recovery_mechanism: Mapped[str] = mapped_column(String(255), default="RESTART")

    survivability_classification: Mapped[str] = mapped_column(String(32), default="UNKNOWN", index=True)  # SURVIVES, DEGRADES, FAILS, UNKNOWN
    defense_in_depth_depth: Mapped[int] = mapped_column(Integer, default=1)
    is_single_line_of_defense: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


# =============================================================================
# Phase 35: Predictive Security Resilience, Preparedness & Adaptive Readiness
# =============================================================================


class SecurityPreparednessProfile(BaseModel):
    """Defines preparedness target, scope, maturity level, and domain scores."""

    __tablename__ = "security_preparedness_profiles"

    preparedness_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    scope: Mapped[str] = mapped_column(String(255), default="*")
    criticality: Mapped[str] = mapped_column(String(20), default="HIGH", index=True)

    preparedness_level: Mapped[str] = mapped_column(String(32), default="UNKNOWN", index=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    owner_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    domain_scores_json: Mapped[str] = mapped_column(Text, default="{}")
    readiness_matrix_json: Mapped[str] = mapped_column(Text, default="{}")
    configuration_json: Mapped[str] = mapped_column(Text, default="{}")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityPreparednessAssessment(BaseModel):
    """Objective-driven assessment of preparedness across security capabilities."""

    __tablename__ = "security_preparedness_assessments"

    assessment_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    profile_id: Mapped[str] = mapped_column(
        ForeignKey("security_preparedness_profiles.id", ondelete="CASCADE"), index=True
    )

    objective: Mapped[str] = mapped_column(String(64), default="ANTICIPATE_EXPOSURE", index=True)
    scope: Mapped[str] = mapped_column(String(255), default="*")

    current_state_json: Mapped[str] = mapped_column(Text, default="{}")
    predicted_signals_json: Mapped[str] = mapped_column(Text, default="[]")
    preparedness_gaps_json: Mapped[str] = mapped_column(Text, default="[]")
    readiness_matrix_json: Mapped[str] = mapped_column(Text, default="{}")
    existing_controls_json: Mapped[str] = mapped_column(Text, default="[]")
    recommendations_json: Mapped[str] = mapped_column(Text, default="[]")
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")

    conclusion: Mapped[str] = mapped_column(String(32), default="INCONCLUSIVE", index=True)
    evidence_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityPredictiveSignal(BaseModel):
    """Explicitly labeled predictive signal anticipating security failure or regression."""

    __tablename__ = "security_predictive_signals"

    signal_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    profile_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_preparedness_profiles.id", ondelete="SET NULL"), nullable=True, index=True
    )

    signal_type: Mapped[str] = mapped_column(String(64), index=True)
    subject_type: Mapped[str] = mapped_column(String(64), index=True)
    subject_id: Mapped[str] = mapped_column(String(255), index=True)

    prediction: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    confidence_label: Mapped[str] = mapped_column(String(32), default="MODERATE", index=True)
    confidence_interval_json: Mapped[str] = mapped_column(Text, default="[]")

    time_horizon: Mapped[str] = mapped_column(String(32), default="SHORT_TERM", index=True)
    model_type: Mapped[str] = mapped_column(String(32), default="DETERMINISTIC", index=True)
    model_version: Mapped[str] = mapped_column(String(64), default="v1.0.0")

    supporting_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    historical_references_json: Mapped[str] = mapped_column(Text, default="[]")
    current_state_json: Mapped[str] = mapped_column(Text, default="{}")
    change_factors_json: Mapped[str] = mapped_column(Text, default="[]")
    dependencies_json: Mapped[str] = mapped_column(Text, default="[]")
    competing_hypotheses_json: Mapped[str] = mapped_column(Text, default="[]")
    data_quality_json: Mapped[str] = mapped_column(Text, default="{}")

    status: Mapped[str] = mapped_column(String(32), default="GENERATED", index=True)
    is_early_warning: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    is_prediction: Mapped[bool] = mapped_column(Boolean, default=True)

    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityPreparednessGap(BaseModel):
    """Identified deficit in readiness, response plan, or recovery validation."""

    __tablename__ = "security_preparedness_gaps"

    gap_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    profile_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_preparedness_profiles.id", ondelete="SET NULL"), nullable=True, index=True
    )
    signal_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_predictive_signals.id", ondelete="SET NULL"), nullable=True, index=True
    )

    gap_type: Mapped[str] = mapped_column(String(64), index=True)
    severity: Mapped[str] = mapped_column(String(20), default="HIGH", index=True)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    recommended_action: Mapped[str] = mapped_column(Text, default="")

    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityPredictionOutcome(BaseModel):
    """Measured outcome of a predictive signal creating an auditable feedback loop."""

    __tablename__ = "security_prediction_outcomes"

    outcome_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    signal_id: Mapped[str] = mapped_column(
        ForeignKey("security_predictive_signals.id", ondelete="CASCADE"), index=True
    )

    actual_outcome: Mapped[str] = mapped_column(String(32), default="CONFIRMED", index=True)
    lead_time_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    observation_window_json: Mapped[str] = mapped_column(Text, default="{}")
    evidence_json: Mapped[str] = mapped_column(Text, default="{}")
    prevented_outcome_type: Mapped[str] = mapped_column(String(32), default="UNATTRIBUTABLE", index=True)

    evaluated_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityEarlyWarning(BaseModel):
    """Critical predictive early warning alert for high-confidence security risks."""

    __tablename__ = "security_early_warnings"

    warning_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    signal_id: Mapped[str] = mapped_column(
        ForeignKey("security_predictive_signals.id", ondelete="CASCADE"), index=True
    )

    severity: Mapped[str] = mapped_column(String(20), default="HIGH", index=True)
    title: Mapped[str] = mapped_column(String(255))
    summary: Mapped[str] = mapped_column(Text, default="")
    recommended_preparation: Mapped[str] = mapped_column(Text, default="")

    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    acknowledged_by: Mapped[str | None] = mapped_column(String(64), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityPredictionModelRecord(BaseModel):
    """Model registry entry tracking version, validation metrics, and degradation status."""

    __tablename__ = "security_prediction_models"

    model_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)

    name: Mapped[str] = mapped_column(String(255), index=True)
    version: Mapped[str] = mapped_column(String(64), default="v1.0.0", index=True)
    model_type: Mapped[str] = mapped_column(String(32), default="DETERMINISTIC", index=True)
    purpose: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(32), default="PRODUCTION", index=True)

    input_schema_json: Mapped[str] = mapped_column(Text, default="{}")
    output_schema_json: Mapped[str] = mapped_column(Text, default="{}")
    evaluation_metrics_json: Mapped[str] = mapped_column(Text, default="{}")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), index=True
    )


# =============================================================================
# Phase 36: Continuous Security Assurance, Adaptive Validation & Verification
# =============================================================================


class SecurityAssertion(BaseModel):
    """Represents a discrete security property or claim Horizon actively believes to be true."""

    __tablename__ = "security_assertions"

    assertion_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    subject_type: Mapped[str] = mapped_column(String(64), index=True)
    subject_id: Mapped[str] = mapped_column(String(255), index=True)
    assertion_type: Mapped[str] = mapped_column(String(64), index=True)

    statement: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="UNVERIFIED", index=True)

    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    valid_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    next_verification_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    verification_method: Mapped[str] = mapped_column(String(64), default="PASSIVE_OBSERVATION")
    supporting_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    contradicting_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    dependencies_json: Mapped[str] = mapped_column(Text, default="[]")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityVerificationRequirement(BaseModel):
    """Specification of when, how, and why a security assertion or subject must be verified."""

    __tablename__ = "security_verification_requirements"

    requirement_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    assertion_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_assertions.id", ondelete="SET NULL"), nullable=True, index=True
    )

    subject_type: Mapped[str] = mapped_column(String(64), index=True)
    subject_id: Mapped[str] = mapped_column(String(255), index=True)
    objective: Mapped[str] = mapped_column(String(64), index=True)

    verification_method: Mapped[str] = mapped_column(String(64), default="PASSIVE_OBSERVATION")
    scope: Mapped[str] = mapped_column(String(255), default="*")
    frequency: Mapped[str] = mapped_column(String(32), default="ADAPTIVE")
    frequency_seconds: Mapped[float] = mapped_column(Float, default=86400.0)

    trigger: Mapped[str] = mapped_column(String(32), default="SCHEDULED")
    priority: Mapped[str] = mapped_column(String(10), default="NORMAL", index=True)

    evidence_required_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityVerificationPlan(BaseModel):
    """Structured plan coordinating verification requirements, triggers, and approval guardrails."""

    __tablename__ = "security_verification_plans"

    plan_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    name: Mapped[str] = mapped_column(String(255), index=True)
    scope: Mapped[str] = mapped_column(String(255), default="*")
    objectives_json: Mapped[str] = mapped_column(Text, default="[]")
    requirements_json: Mapped[str] = mapped_column(Text, default="[]")
    verification_methods_json: Mapped[str] = mapped_column(Text, default="[]")
    schedule_json: Mapped[str] = mapped_column(Text, default="{}")
    triggers_json: Mapped[str] = mapped_column(Text, default="[]")
    approval_policy_json: Mapped[str] = mapped_column(Text, default="{}")
    safety_policy_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityVerificationRequest(BaseModel):
    """Concrete execution request to verify an assertion or requirement."""

    __tablename__ = "security_verification_requests"

    request_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    assertion_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_assertions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    requirement_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_verification_requirements.id", ondelete="SET NULL"), nullable=True, index=True
    )
    plan_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_verification_plans.id", ondelete="SET NULL"), nullable=True, index=True
    )

    subject_type: Mapped[str] = mapped_column(String(64), index=True)
    subject_id: Mapped[str] = mapped_column(String(255), index=True)
    objective: Mapped[str] = mapped_column(String(64), index=True)
    verification_method: Mapped[str] = mapped_column(String(64), default="PASSIVE_OBSERVATION")
    scope: Mapped[str] = mapped_column(String(255), default="*")
    priority: Mapped[str] = mapped_column(String(10), default="NORMAL", index=True)
    trigger: Mapped[str] = mapped_column(String(32), default="SCHEDULED")

    status: Mapped[str] = mapped_column(String(32), default="REQUESTED", index=True)
    approval_required: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    approved_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    requested_by: Mapped[str] = mapped_column(String(64), default="system")
    parameters_json: Mapped[str] = mapped_column(Text, default="{}")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityVerificationResult(BaseModel):
    """Empirical verification result recording expected vs observed state, deviations, and evidence."""

    __tablename__ = "security_verification_results"

    result_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    request_id: Mapped[str] = mapped_column(
        ForeignKey("security_verification_requests.id", ondelete="CASCADE"), index=True
    )
    assertion_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_assertions.id", ondelete="SET NULL"), nullable=True, index=True
    )

    subject_type: Mapped[str] = mapped_column(String(64), index=True)
    subject_id: Mapped[str] = mapped_column(String(255), index=True)
    objective: Mapped[str] = mapped_column(String(64), index=True)

    status: Mapped[str] = mapped_column(String(32), default="CONFIRMED", index=True)
    observed_state_json: Mapped[str] = mapped_column(Text, default="{}")
    expected_state_json: Mapped[str] = mapped_column(Text, default="{}")
    evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    deviations_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    has_conflicts: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    explanation: Mapped[str] = mapped_column(Text, default="")

    verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityVerificationEvidence(BaseModel):
    """Verifiable artifact proving or disproving a security assertion."""

    __tablename__ = "security_verification_evidence"

    evidence_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    result_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_verification_results.id", ondelete="CASCADE"), nullable=True, index=True
    )
    assertion_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_assertions.id", ondelete="SET NULL"), nullable=True, index=True
    )

    evidence_type: Mapped[str] = mapped_column(String(64), index=True)
    source: Mapped[str] = mapped_column(String(255))
    collector: Mapped[str] = mapped_column(String(64), default="system")
    integrity_hash: Mapped[str] = mapped_column(String(64), index=True)
    raw_data_json: Mapped[str] = mapped_column(Text, default="{}")
    freshness_status: Mapped[str] = mapped_column(String(32), default="FRESH", index=True)

    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityVerificationReview(BaseModel):
    """Formal human analyst peer review, approval, or challenge of a verification result."""

    __tablename__ = "security_verification_reviews"

    review_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    assertion_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_assertions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    result_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_verification_results.id", ondelete="SET NULL"), nullable=True, index=True
    )

    reviewer_id: Mapped[str] = mapped_column(String(64), index=True)
    review_status: Mapped[str] = mapped_column(String(32), default="APPROVED", index=True)
    rationale: Mapped[str] = mapped_column(Text, default="")
    challenge_details_json: Mapped[str] = mapped_column(Text, default="{}")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


# ==============================================================================
# Phase 37: Security Knowledge Learning, Pattern Correlation & Adaptive Intelligence
# ==============================================================================


class SecurityKnowledge(BaseModel):
    """Structured, explainable, versioned, tenant-isolated security knowledge."""

    __tablename__ = "security_knowledge"

    knowledge_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    knowledge_type: Mapped[str] = mapped_column(String(50), default="PATTERN", index=True)
    subject_type: Mapped[str] = mapped_column(String(50), index=True)
    subject_id: Mapped[str] = mapped_column(String(255), index=True)

    statement: Mapped[str] = mapped_column(String(1024), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    reasoning_summary: Mapped[str] = mapped_column(Text, default="")

    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)
    source_count: Mapped[int] = mapped_column(Integer, default=1)
    support_count: Mapped[int] = mapped_column(Integer, default=1)
    contradiction_count: Mapped[int] = mapped_column(Integer, default=0)
    source_diversity_score: Mapped[float] = mapped_column(Float, default=1.0)
    quality_score: Mapped[float] = mapped_column(Float, default=0.7)

    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    supporting_observations_json: Mapped[str] = mapped_column(Text, default="[]")
    contradicting_observations_json: Mapped[str] = mapped_column(Text, default="[]")

    first_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    last_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    valid_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    freshness_status: Mapped[str] = mapped_column(String(32), default="CURRENT", index=True)
    status: Mapped[str] = mapped_column(String(32), default="ACCEPTED", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    accepted_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityKnowledgeCandidate(BaseModel):
    """Candidate security knowledge hypothesis generated from observations or AI before review."""

    __tablename__ = "security_knowledge_candidates"

    candidate_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    candidate_type: Mapped[str] = mapped_column(String(50), default="PATTERN", index=True)
    subject_type: Mapped[str] = mapped_column(String(50), index=True)
    subject_id: Mapped[str] = mapped_column(String(255), index=True)

    proposed_statement: Mapped[str] = mapped_column(String(1024), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    reasoning_summary: Mapped[str] = mapped_column(Text, default="")

    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)
    support_count: Mapped[int] = mapped_column(Integer, default=1)
    contradiction_count: Mapped[int] = mapped_column(Integer, default=0)
    source_diversity_score: Mapped[float] = mapped_column(Float, default=1.0)

    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    supporting_observations_json: Mapped[str] = mapped_column(Text, default="[]")
    contradicting_observations_json: Mapped[str] = mapped_column(Text, default="[]")

    status: Mapped[str] = mapped_column(String(32), default="DETECTED", index=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_notes: Mapped[str] = mapped_column(Text, default="")
    accepted_knowledge_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityKnowledgeRelationship(BaseModel):
    """Discovered correlation or temporal relationship between knowledge subjects."""

    __tablename__ = "security_knowledge_relationships"

    relationship_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    source_knowledge_id: Mapped[str] = mapped_column(String(64), index=True)
    target_knowledge_id: Mapped[str] = mapped_column(String(64), index=True)
    relationship_type: Mapped[str] = mapped_column(String(50), default="CORRELATES_WITH", index=True)

    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)
    support_count: Mapped[int] = mapped_column(Integer, default=1)
    contradiction_count: Mapped[int] = mapped_column(Integer, default=0)
    sample_size: Mapped[int] = mapped_column(Integer, default=1)
    temporal_interval_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)

    first_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    last_observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    causal_statement: Mapped[str] = mapped_column(String(1024), default="Observed correlation without proven causality")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityKnowledgeVersion(BaseModel):
    """Historical version log capturing state evolutions and explanatory diffs."""

    __tablename__ = "security_knowledge_versions"

    version_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    knowledge_id: Mapped[str] = mapped_column(
        ForeignKey("security_knowledge.id", ondelete="CASCADE"), index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, index=True)

    statement: Mapped[str] = mapped_column(String(1024))
    description: Mapped[str] = mapped_column(Text, default="")
    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM")
    status: Mapped[str] = mapped_column(String(32), default="ACCEPTED")
    diff_summary: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityPatternObservation(BaseModel):
    """Individual empirical observation event mapped to a security pattern."""

    __tablename__ = "security_pattern_observations"

    observation_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    pattern_id: Mapped[str] = mapped_column(
        ForeignKey("security_patterns.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    source_event_type: Mapped[str] = mapped_column(String(64), index=True)
    source_event_id: Mapped[str] = mapped_column(String(64), index=True)
    affected_entity_id: Mapped[str] = mapped_column(String(255), index=True)
    observation_data_json: Mapped[str] = mapped_column(Text, default="{}")
    is_contradiction: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )


class SecurityLearningRun(BaseModel):
    """Audit log of executed continuous learning pipelines, metrics, and outcomes."""

    __tablename__ = "security_learning_runs"

    run_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    run_type: Mapped[str] = mapped_column(String(50), default="FULL_CYCLE", index=True)
    status: Mapped[str] = mapped_column(String(32), default="COMPLETED", index=True)

    events_processed: Mapped[int] = mapped_column(Integer, default=0)
    candidates_generated: Mapped[int] = mapped_column(Integer, default=0)
    patterns_detected: Mapped[int] = mapped_column(Integer, default=0)
    knowledge_updated: Mapped[int] = mapped_column(Integer, default=0)
    contradictions_detected: Mapped[int] = mapped_column(Integer, default=0)

    duration_ms: Mapped[float] = mapped_column(Float, default=0.0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    checkpoint_event_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    metrics_json: Mapped[str] = mapped_column(Text, default="{}")
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityLearningCheckpoint(BaseModel):
    """Incremental learning checkpoint state to resume without re-processing."""

    __tablename__ = "security_learning_checkpoints"

    checkpoint_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    checkpoint_type: Mapped[str] = mapped_column(String(50), default="EVENT_STREAM", index=True)
    last_processed_event_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_processed_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    knowledge_version: Mapped[int] = mapped_column(Integer, default=1)
    pattern_version: Mapped[int] = mapped_column(Integer, default=1)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


# ==============================================================================
# Phase 38: Adaptive Security Strategy & Continuous Optimization Models
# ==============================================================================


class SecurityStrategy(BaseModel):
    """Authoritative security strategy defining approach, utility, and objectives."""

    __tablename__ = "security_strategies"

    strategy_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    objective: Mapped[str] = mapped_column(String(64), index=True)
    scope: Mapped[str] = mapped_column(String(64), default="PROJECT")
    strategy_type: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(32), default="PROPOSED", index=True)
    priority: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)
    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM")

    utility_score: Mapped[float] = mapped_column(Float, default=0.0)
    expected_value: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_cost: Mapped[float] = mapped_column(Float, default=0.0)
    operational_risk: Mapped[float] = mapped_column(Float, default=0.0)

    evidence_basis_json: Mapped[str] = mapped_column(Text, default="[]")
    knowledge_references_json: Mapped[str] = mapped_column(Text, default="[]")
    decision_references_json: Mapped[str] = mapped_column(Text, default="[]")
    preconditions_json: Mapped[str] = mapped_column(Text, default="[]")
    stop_conditions_json: Mapped[str] = mapped_column(Text, default="[]")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    version: Mapped[int] = mapped_column(Integer, default=1)
    valid_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_evaluated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityStrategyRecommendation(BaseModel):
    """Actionable recommendation linking learned intelligence with strategy options."""

    __tablename__ = "security_strategy_recommendations"

    recommendation_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    strategy_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_strategies.id", ondelete="CASCADE"), nullable=True, index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    subject: Mapped[str] = mapped_column(String(255), index=True)
    objective: Mapped[str] = mapped_column(String(64), index=True)
    recommendation_type: Mapped[str] = mapped_column(String(64), index=True)
    reason: Mapped[str] = mapped_column(Text, default="")

    supporting_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    knowledge_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    pattern_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    prediction_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    verification_refs_json: Mapped[str] = mapped_column(Text, default="[]")

    expected_value: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_cost: Mapped[float] = mapped_column(Float, default=0.0)
    risk_reduction_estimate: Mapped[float] = mapped_column(Float, default=0.0)
    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM")

    alternatives_json: Mapped[str] = mapped_column(Text, default="[]")
    constraints_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(32), default="GENERATED", index=True)
    decision_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityStrategyVersion(BaseModel):
    """Immutable audit version and diff history for security strategies."""

    __tablename__ = "security_strategy_versions"

    version_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    strategy_id: Mapped[str] = mapped_column(
        ForeignKey("security_strategies.id", ondelete="CASCADE"), index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, index=True)

    name: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(32))
    objective: Mapped[str] = mapped_column(String(64))
    diff_summary: Mapped[str] = mapped_column(Text, default="")
    changed_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    snapshot_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityStrategyOutcome(BaseModel):
    """Empirical post-execution outcome evaluation for adaptive strategy learning."""

    __tablename__ = "security_strategy_outcomes"

    outcome_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    strategy_id: Mapped[str] = mapped_column(
        ForeignKey("security_strategies.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    objective: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(32), default="SUCCESSFUL", index=True)
    expected_result: Mapped[str] = mapped_column(Text, default="")
    actual_result: Mapped[str] = mapped_column(Text, default="")

    security_value_delivered: Mapped[float] = mapped_column(Float, default=0.0)
    cost_incurred: Mapped[float] = mapped_column(Float, default=0.0)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM")

    is_degraded: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    feedback_logged_to_knowledge: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


# ==============================================================================
# Phase 39: Closed-Loop Security Optimization & Self-Tuning Assessment Models
# ==============================================================================


class SecurityOptimizationProfile(BaseModel):
    """Governing optimization profile defining scope, mode, and thresholds."""

    __tablename__ = "security_optimization_profiles"

    optimization_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    objective: Mapped[str] = mapped_column(String(64), index=True)
    scope: Mapped[str] = mapped_column(String(64), default="PROJECT")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    optimization_mode: Mapped[str] = mapped_column(String(32), default="OBSERVE", index=True)

    baseline_period: Mapped[str] = mapped_column(String(32), default="30d")
    evaluation_period: Mapped[str] = mapped_column(String(32), default="7d")

    metrics_json: Mapped[str] = mapped_column(Text, default="[]")
    thresholds_json: Mapped[str] = mapped_column(Text, default="{}")
    current_state_json: Mapped[str] = mapped_column(Text, default="{}")
    target_state_json: Mapped[str] = mapped_column(Text, default="{}")
    owner: Mapped[str | None] = mapped_column(String(128), nullable=True)
    configuration_json: Mapped[str] = mapped_column(Text, default="{}")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    valid_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityPerformanceMetric(BaseModel):
    """Unified performance metric tracking security yields, costs, and efficiencies."""

    __tablename__ = "security_performance_metrics"

    metric_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(64), index=True)
    definition: Mapped[str] = mapped_column(Text, default="")
    formula: Mapped[str] = mapped_column(Text, default="")

    unit: Mapped[str] = mapped_column(String(32), default="ratio")
    direction: Mapped[str] = mapped_column(String(32), default="HIGHER_IS_BETTER")

    baseline: Mapped[float] = mapped_column(Float, default=0.0)
    current_value: Mapped[float] = mapped_column(Float, default=0.0)
    target_value: Mapped[float] = mapped_column(Float, default=0.0)

    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM")
    data_quality: Mapped[float] = mapped_column(Float, default=1.0)
    source_references_json: Mapped[str] = mapped_column(Text, default="[]")

    period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityStrategyPerformance(BaseModel):
    """Evaluates expected vs. actual strategy performance and tracks strategic drift."""

    __tablename__ = "security_strategy_performances"

    performance_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    strategy_id: Mapped[str] = mapped_column(
        ForeignKey("security_strategies.id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    evaluation_period: Mapped[str] = mapped_column(String(64), default="ALL_TIME")
    expected_value: Mapped[float] = mapped_column(Float, default=0.0)
    actual_value: Mapped[float] = mapped_column(Float, default=0.0)
    expected_cost: Mapped[float] = mapped_column(Float, default=0.0)
    actual_cost: Mapped[float] = mapped_column(Float, default=0.0)
    expected_outcome: Mapped[str] = mapped_column(Text, default="")
    actual_outcome: Mapped[str] = mapped_column(Text, default="")

    effectiveness_score: Mapped[float] = mapped_column(Float, default=0.0)
    efficiency_score: Mapped[float] = mapped_column(Float, default=0.0)
    security_value: Mapped[float] = mapped_column(Float, default=0.0)
    operational_cost: Mapped[float] = mapped_column(Float, default=0.0)

    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM")
    data_quality: Mapped[float] = mapped_column(Float, default=1.0)
    failure_reasons_json: Mapped[str] = mapped_column(Text, default="[]")
    success_factors_json: Mapped[str] = mapped_column(Text, default="[]")
    drift_state: Mapped[str] = mapped_column(String(32), default="STABLE", index=True)
    recommendation_summary: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityOptimizationOpportunity(BaseModel):
    """Advisory recommendation for tuning security strategy, assessment, or cadence."""

    __tablename__ = "security_optimization_opportunities"

    opportunity_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    subject: Mapped[str] = mapped_column(String(255), index=True)
    objective: Mapped[str] = mapped_column(String(64), index=True)
    problem: Mapped[str] = mapped_column(Text, default="")
    observed_gap: Mapped[str] = mapped_column(Text, default="")

    supporting_metrics_json: Mapped[str] = mapped_column(Text, default="[]")
    supporting_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    historical_references_json: Mapped[str] = mapped_column(Text, default="[]")

    expected_value: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_cost: Mapped[float] = mapped_column(Float, default=0.0)
    operational_risk: Mapped[float] = mapped_column(Float, default=0.0)

    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM")
    data_quality: Mapped[float] = mapped_column(Float, default=1.0)

    alternatives_json: Mapped[str] = mapped_column(Text, default="[]")
    constraints_json: Mapped[str] = mapped_column(Text, default="{}")
    dependencies_json: Mapped[str] = mapped_column(Text, default="[]")
    recommended_action: Mapped[str] = mapped_column(Text, default="")

    status: Mapped[str] = mapped_column(String(32), default="IDENTIFIED", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SecurityOptimizationBottleneck(BaseModel):
    """Tracks operational, verification, and analyst bottlenecks across the lifecycle."""

    __tablename__ = "security_optimization_bottlenecks"

    bottleneck_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    bottleneck_type: Mapped[str] = mapped_column(String(64), index=True)
    severity: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)
    duration_hours: Mapped[float] = mapped_column(Float, default=0.0)
    affected_scope: Mapped[str] = mapped_column(String(255), default="")

    evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    impact_summary: Mapped[str] = mapped_column(Text, default="")
    root_cause_hypothesis: Mapped[str] = mapped_column(Text, default="")
    recommended_next_step: Mapped[str] = mapped_column(Text, default="")

    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityOptimizationOutcome(BaseModel):
    """Empirical post-optimization outcome evaluation with Before/After attribution."""

    __tablename__ = "security_optimization_outcomes"

    outcome_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    optimization_id: Mapped[str] = mapped_column(String(64), index=True)
    strategy_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    objective: Mapped[str] = mapped_column(String(64), index=True)
    expected_result: Mapped[str] = mapped_column(Text, default="")
    actual_result: Mapped[str] = mapped_column(Text, default="")

    security_value: Mapped[float] = mapped_column(Float, default=0.0)
    cost: Mapped[float] = mapped_column(Float, default=0.0)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    risk_change: Mapped[float] = mapped_column(Float, default=0.0)
    coverage_change: Mapped[float] = mapped_column(Float, default=0.0)

    evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM")
    data_quality: Mapped[float] = mapped_column(Float, default=1.0)
    status: Mapped[str] = mapped_column(String(32), default="SUCCESSFUL", index=True)
    attribution_level: Mapped[str] = mapped_column(String(64), default="OBSERVED_IMPROVEMENT")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityOptimizationExperiment(BaseModel):
    """A/B and comparative benchmarking experiment for strategy and assessment profiles."""

    __tablename__ = "security_optimization_experiments"

    experiment_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    variant_a_json: Mapped[str] = mapped_column(Text, default="{}")
    variant_b_json: Mapped[str] = mapped_column(Text, default="{}")
    metrics_evaluated_json: Mapped[str] = mapped_column(Text, default="[]")

    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)
    start_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    winner_variant: Mapped[str | None] = mapped_column(String(32), nullable=True)

    evaluation_summary: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


# =============================================================================
# PHASE 40: ADAPTIVE AUTONOMY GOVERNANCE & HUMAN OVERSIGHT
# =============================================================================


class SecurityAutonomyProfile(BaseModel):
    """Core autonomy governance profile determining the allowed operating parameters for a subject."""

    __tablename__ = "security_autonomy_profiles"

    autonomy_profile_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")

    scope: Mapped[str] = mapped_column(String(255), default="*")
    subject_type: Mapped[str] = mapped_column(String(64), index=True)  # AGENT, OPERATION, CAMPAIGN, PLUGIN, INTEGRATION
    subject_id: Mapped[str] = mapped_column(String(128), index=True)

    requested_level: Mapped[int] = mapped_column(Integer, default=1)  # 0..5
    approved_level: Mapped[int] = mapped_column(Integer, default=1)   # 0..5
    effective_level: Mapped[int] = mapped_column(Integer, default=1, index=True)  # min(approved, policy_max, risk_capped)

    risk_class: Mapped[str] = mapped_column(String(32), default="LOW", index=True)      # READ_ONLY, LOW, MODERATE, HIGH, CRITICAL
    trust_class: Mapped[str] = mapped_column(String(32), default="UNASSESSED", index=True) # UNASSESSED, LOW_TRUST, LIMITED_TRUST, TRUSTED, HIGH_TRUST, DEGRADED, SUSPENDED, REVOKED
    reliability_class: Mapped[str] = mapped_column(String(32), default="MEDIUM")

    authorization_reference: Mapped[str] = mapped_column(String(128), default="")
    policy_reference: Mapped[str] = mapped_column(String(128), default="")

    required_approval_level: Mapped[str] = mapped_column(String(64), default="NONE")
    required_human_oversight: Mapped[str] = mapped_column(String(64), default="PRE_ACTION_APPROVAL", index=True)

    constraints_json: Mapped[str] = mapped_column(Text, default="{}")
    owner: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)  # ACTIVE, RESTRICTED, SUSPENDED, REVOKED, EXPIRED
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    valid_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)


class SecurityAutonomyPolicy(BaseModel):
    """Hierarchical policy establishing maximum and default autonomy bounds and action restrictions."""

    __tablename__ = "security_autonomy_policies"

    policy_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    hierarchy_tier: Mapped[str] = mapped_column(String(32), default="PROJECT", index=True)  # GLOBAL, ORGANIZATION, PROJECT, PROGRAM, CAMPAIGN, OPERATION, AGENT, ACTION
    priority: Mapped[int] = mapped_column(Integer, default=100)

    subject_type: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    subject_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)

    maximum_autonomy: Mapped[int] = mapped_column(Integer, default=2)  # Cap on allowed autonomy
    default_autonomy: Mapped[int] = mapped_column(Integer, default=1)  # Default fallback level

    allowed_actions_json: Mapped[str] = mapped_column(Text, default="[]")
    denied_actions_json: Mapped[str] = mapped_column(Text, default="[]")
    approval_requirements_json: Mapped[str] = mapped_column(Text, default="{}")

    resource_limits_json: Mapped[str] = mapped_column(Text, default="{}")
    rate_limits_json: Mapped[str] = mapped_column(Text, default="{}")
    scope_constraints_json: Mapped[str] = mapped_column(Text, default="{}")
    environment_constraints_json: Mapped[str] = mapped_column(Text, default="{}")
    target_constraints_json: Mapped[str] = mapped_column(Text, default="{}")
    time_constraints_json: Mapped[str] = mapped_column(Text, default="{}")
    human_oversight_requirements_json: Mapped[str] = mapped_column(Text, default="{}")
    emergency_stop_requirements_json: Mapped[str] = mapped_column(Text, default="{}")

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityAutonomyAssessment(BaseModel):
    """Deterministic evaluation computing eligible and recommended autonomy levels with supporting rationale."""

    __tablename__ = "security_autonomy_assessments"

    assessment_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    autonomy_profile_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_autonomy_profiles.id", ondelete="CASCADE"), nullable=True, index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    subject_type: Mapped[str] = mapped_column(String(64), index=True)
    subject_id: Mapped[str] = mapped_column(String(128), index=True)

    eligible_level: Mapped[int] = mapped_column(Integer, default=1)
    recommended_level: Mapped[int] = mapped_column(Integer, default=1)
    maximum_allowed_level: Mapped[int] = mapped_column(Integer, default=2)

    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    reasons_json: Mapped[str] = mapped_column(Text, default="[]")
    constraints_json: Mapped[str] = mapped_column(Text, default="[]")
    required_approvals_json: Mapped[str] = mapped_column(Text, default="[]")
    required_oversight: Mapped[str] = mapped_column(String(64), default="PRE_ACTION_APPROVAL")

    evaluated_factors_json: Mapped[str] = mapped_column(Text, default="{}")
    is_authoritative: Mapped[bool] = mapped_column(Boolean, default=False)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityAutomationTrust(BaseModel):
    """Multi-dimensional trust evaluation tracking component reliability, accuracy, and safety compliance."""

    __tablename__ = "security_automation_trust"

    trust_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )

    subject_type: Mapped[str] = mapped_column(String(64), index=True)
    subject_id: Mapped[str] = mapped_column(String(128), index=True)

    overall_trust_state: Mapped[str] = mapped_column(String(32), default="UNASSESSED", index=True)  # UNASSESSED, LOW_TRUST, LIMITED_TRUST, TRUSTED, HIGH_TRUST, DEGRADED, SUSPENDED, REVOKED
    composite_trust_score: Mapped[float] = mapped_column(Float, default=50.0)

    # 10 Dimensions of Trust
    reliability_score: Mapped[float] = mapped_column(Float, default=50.0)
    security_score: Mapped[float] = mapped_column(Float, default=50.0)
    accuracy_score: Mapped[float] = mapped_column(Float, default=50.0)
    reproducibility_score: Mapped[float] = mapped_column(Float, default=50.0)
    failure_history_score: Mapped[float] = mapped_column(Float, default=50.0)
    scope_discipline_score: Mapped[float] = mapped_column(Float, default=50.0)
    policy_compliance_score: Mapped[float] = mapped_column(Float, default=50.0)
    evidence_quality_score: Mapped[float] = mapped_column(Float, default=50.0)
    recovery_behavior_score: Mapped[float] = mapped_column(Float, default=50.0)
    audit_completeness_score: Mapped[float] = mapped_column(Float, default=50.0)

    dimension_metrics_json: Mapped[str] = mapped_column(Text, default="{}")
    violation_history_json: Mapped[str] = mapped_column(Text, default="[]")
    degradation_reasons_json: Mapped[str] = mapped_column(Text, default="[]")
    restoration_criteria_json: Mapped[str] = mapped_column(Text, default="[]")

    last_assessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityAutonomyChangeProposal(BaseModel):
    """Formal audit ledger for autonomy elevation or downgrade proposals with mandatory review gates."""

    __tablename__ = "security_autonomy_change_proposals"

    proposal_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    autonomy_profile_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_autonomy_profiles.id", ondelete="CASCADE"), nullable=True, index=True
    )

    subject_type: Mapped[str] = mapped_column(String(64), index=True)
    subject_id: Mapped[str] = mapped_column(String(128), index=True)

    current_level: Mapped[int] = mapped_column(Integer, default=1)
    proposed_level: Mapped[int] = mapped_column(Integer, default=2)

    reason: Mapped[str] = mapped_column(Text, default="")
    supporting_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    reliability_history_json: Mapped[str] = mapped_column(Text, default="{}")
    risk_analysis_json: Mapped[str] = mapped_column(Text, default="{}")
    policy_basis: Mapped[str] = mapped_column(Text, default="")

    expected_benefit: Mapped[str] = mapped_column(Text, default="")
    expected_risk: Mapped[str] = mapped_column(Text, default="")

    required_approval: Mapped[str] = mapped_column(String(64), default="OPERATOR_SIGN_OFF")
    oversight: Mapped[str] = mapped_column(String(64), default="PRE_ACTION_APPROVAL")

    valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    status: Mapped[str] = mapped_column(String(32), default="PROPOSED", index=True)  # PROPOSED, REVIEW_REQUIRED, APPROVED, REJECTED, ACTIVE, EXPIRED, REVOKED
    reviewed_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    review_notes: Mapped[str] = mapped_column(Text, default="")
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityAutonomyBudget(BaseModel):
    """Bounded operational budgets (actions, duration, resources, concurrency, risk)."""

    __tablename__ = "security_autonomy_budgets"

    budget_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    autonomy_profile_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_autonomy_profiles.id", ondelete="CASCADE"), nullable=True, index=True
    )

    max_action_count: Mapped[int] = mapped_column(Integer, default=50)
    current_action_count: Mapped[int] = mapped_column(Integer, default=0)

    max_duration_seconds: Mapped[float] = mapped_column(Float, default=1800.0)
    elapsed_duration_seconds: Mapped[float] = mapped_column(Float, default=0.0)

    max_resource_credits: Mapped[float] = mapped_column(Float, default=100.0)
    consumed_resource_credits: Mapped[float] = mapped_column(Float, default=0.0)

    max_concurrency: Mapped[int] = mapped_column(Integer, default=2)
    max_risk_score: Mapped[float] = mapped_column(Float, default=50.0)
    max_external_effects: Mapped[int] = mapped_column(Integer, default=5)
    current_external_effects: Mapped[int] = mapped_column(Integer, default=0)

    is_exhausted: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    stop_conditions_json: Mapped[str] = mapped_column(Text, default="[]")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityAutonomyEmergencyStop(BaseModel):
    """Central fail-closed emergency stop state tracking kill switches across all system scopes."""

    __tablename__ = "security_autonomy_emergency_stops"

    stop_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )

    scope: Mapped[str] = mapped_column(String(32), index=True)  # GLOBAL, ORG, PROJECT, PROGRAM, CAMPAIGN, OPERATION, AGENT, PLUGIN, INTEGRATION
    scope_target_id: Mapped[str] = mapped_column(String(128), default="*", index=True)

    reason: Mapped[str] = mapped_column(Text, nullable=False)
    triggered_by: Mapped[str] = mapped_column(String(128), default="operator", index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)

    actions_halted_count: Mapped[int] = mapped_column(Integer, default=0)
    evidence_preserved_ref: Mapped[str] = mapped_column(String(128), default="")

    recovered_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    recovered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    recovery_justification: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


# =============================================================================
# Phase 41: Unified Security Coordination, Multi-Agent Collaboration & Governed Collective Operations
# =============================================================================


class SecurityCoordinationSession(BaseModel):
    """Governed multi-participant coordination session working toward a security objective."""

    __tablename__ = "security_coordination_sessions"

    session_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )

    objective_id: Mapped[str] = mapped_column(String(64), index=True)
    objective_type: Mapped[str] = mapped_column(String(64), index=True)
    mode: Mapped[str] = mapped_column(String(32), default="HYBRID", index=True)
    state: Mapped[str] = mapped_column(String(32), default="INITIALIZING", index=True)

    lead_participant_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    max_participants: Mapped[int] = mapped_column(Integer, default=10)
    resource_budget_json: Mapped[str] = mapped_column(Text, default="{}")
    timeout_minutes: Mapped[int] = mapped_column(Integer, default=120)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    success_criteria_json: Mapped[str] = mapped_column(Text, default="{}")
    stop_conditions_json: Mapped[str] = mapped_column(Text, default="[]")
    context_summary: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityCoordinationParticipant(BaseModel):
    """Registered participant (human, agent, tool, etc.) in a coordination session."""

    __tablename__ = "security_coordination_participants"

    participant_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)

    participant_type: Mapped[str] = mapped_column(String(32), index=True)
    identity: Mapped[str] = mapped_column(String(128), index=True)
    role: Mapped[str] = mapped_column(String(32), default="SPECIALIST_RESEARCHER", index=True)

    autonomy_level: Mapped[int] = mapped_column(Integer, default=1)
    trust_score: Mapped[float] = mapped_column(Float, default=1.0)
    status: Mapped[str] = mapped_column(String(32), default="IDLE", index=True)

    assigned_work_items_count: Mapped[int] = mapped_column(Integer, default=0)
    completed_work_items_count: Mapped[int] = mapped_column(Integer, default=0)
    capabilities_json: Mapped[str] = mapped_column(Text, default="[]")
    scope_boundary_json: Mapped[str] = mapped_column(Text, default="{}")

    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityCoordinationWorkItem(BaseModel):
    """Discrete atomic work item executed by a participant within a coordination session."""

    __tablename__ = "security_coordination_work_items"

    work_item_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)

    title: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    work_type: Mapped[str] = mapped_column(String(32), default="RESEARCH", index=True)
    state: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    priority: Mapped[int] = mapped_column(Integer, default=50, index=True)

    assigned_to: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    target_asset_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    target_scope: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    risk_level: Mapped[str] = mapped_column(String(32), default="LOW", index=True)

    required_autonomy_level: Mapped[int] = mapped_column(Integer, default=1)
    required_human_oversight: Mapped[str] = mapped_column(String(32), default="PERIODIC_REVIEW")
    claim_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    max_retries: Mapped[int] = mapped_column(Integer, default=3)

    execution_payload_json: Mapped[str] = mapped_column(Text, default="{}")
    result_evidence_json: Mapped[str] = mapped_column(Text, default="{}")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    deduplication_ref_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityCoordinationDependency(BaseModel):
    """Typed dependency edge between coordination work items."""

    __tablename__ = "security_coordination_dependencies"

    dependency_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), index=True
    )

    source_work_item_id: Mapped[str] = mapped_column(
        ForeignKey("security_coordination_work_items.work_item_id", ondelete="CASCADE"), index=True
    )
    target_work_item_id: Mapped[str] = mapped_column(
        ForeignKey("security_coordination_work_items.work_item_id", ondelete="CASCADE"), index=True
    )

    dependency_type: Mapped[str] = mapped_column(String(32), default="DEPENDS_ON", index=True)
    condition_json: Mapped[str] = mapped_column(Text, default="{}")
    is_satisfied: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityCoordinationMessage(BaseModel):
    """Structured, sanitized collaboration message between coordination participants."""

    __tablename__ = "security_coordination_messages"

    message_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)

    sender_id: Mapped[str] = mapped_column(String(64), index=True)
    recipient_id: Mapped[str] = mapped_column(String(64), default="*", index=True)
    message_type: Mapped[str] = mapped_column(String(32), default="STATUS_UPDATE", index=True)

    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    correlation_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    guard_passed: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    guard_notes: Mapped[str] = mapped_column(Text, default="")

    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityCoordinationConflict(BaseModel):
    """Detected operational, resource, or evidence conflict between participants."""

    __tablename__ = "security_coordination_conflicts"

    conflict_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)

    conflict_type: Mapped[str] = mapped_column(String(32), index=True)
    severity: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)

    involved_participants_json: Mapped[str] = mapped_column(Text, default="[]")
    involved_work_items_json: Mapped[str] = mapped_column(Text, default="[]")
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="DETECTED", index=True)

    resolution_strategy: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resolved_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_notes: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityCoordinationHandoff(BaseModel):
    """Structured handoff between participants preserving context without transferring authority."""

    __tablename__ = "security_coordination_handoffs"

    handoff_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), index=True
    )
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)

    source_participant_id: Mapped[str] = mapped_column(String(64), index=True)
    target_participant_id: Mapped[str] = mapped_column(String(64), index=True)
    work_item_id: Mapped[str] = mapped_column(
        ForeignKey("security_coordination_work_items.work_item_id", ondelete="CASCADE"), index=True
    )

    reason: Mapped[str] = mapped_column(Text, default="")
    context_summary: Mapped[str] = mapped_column(Text, default="")
    artifacts_json: Mapped[str] = mapped_column(Text, default="{}")
    required_action: Mapped[str] = mapped_column(String(64), default="REVIEW_AND_EXECUTE")

    status: Mapped[str] = mapped_column(String(32), default="OFFERED", index=True)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityCoordinationHealth(BaseModel):
    """Continuous health, throughput, and bottleneck diagnostics for coordination sessions."""

    __tablename__ = "security_coordination_health"

    health_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    session_id: Mapped[str] = mapped_column(
        ForeignKey("security_coordination_sessions.session_id", ondelete="CASCADE"), index=True
    )

    health_status: Mapped[str] = mapped_column(String(32), default="HEALTHY", index=True)
    throughput_items_per_hour: Mapped[float] = mapped_column(Float, default=0.0)
    active_work_items_count: Mapped[int] = mapped_column(Integer, default=0)
    blocked_work_items_count: Mapped[int] = mapped_column(Integer, default=0)
    conflict_count: Mapped[int] = mapped_column(Integer, default=0)
    deduplication_count: Mapped[int] = mapped_column(Integer, default=0)
    avg_handoff_latency_seconds: Mapped[float] = mapped_column(Float, default=0.0)

    bottleneck_diagnosis_json: Mapped[str] = mapped_column(Text, default="[]")
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


# =============================================================================
# Phase 42: Collective Security Intelligence & Mission Control Models
# =============================================================================


class SecurityMission(BaseModel):
    """High-level, outcome-oriented collective security intelligence mission."""

    __tablename__ = "security_missions"

    mission_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    objective: Mapped[str] = mapped_column(Text)
    mission_type: Mapped[str] = mapped_column(String(64), default="SECURITY_ASSESSMENT", index=True)

    scope_json: Mapped[str] = mapped_column(Text, default="{}")
    criticality: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)

    decision_reference: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    strategy_reference: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    coordination_reference: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    campaign_reference: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)

    success_criteria_json: Mapped[str] = mapped_column(Text, default="[]")
    failure_criteria_json: Mapped[str] = mapped_column(Text, default="[]")
    baseline_state_json: Mapped[str] = mapped_column(Text, default="{}")
    target_state_json: Mapped[str] = mapped_column(Text, default="{}")

    owner: Mapped[str] = mapped_column(String(128), default="system")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    objectives: Mapped[list["SecurityMissionObjective"]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    outcomes: Mapped[list["SecurityMissionOutcome"]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    unknowns: Mapped[list["SecurityMissionUnknown"]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    contradictions: Mapped[list["SecurityMissionContradiction"]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    metrics: Mapped[list["SecurityMissionMetric"]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    reviews: Mapped[list["SecurityMissionReview"]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )


class SecurityMissionObjective(BaseModel):
    """Decomposed measurable security objective within a mission."""

    __tablename__ = "security_mission_objectives"

    objective_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    mission_id: Mapped[str] = mapped_column(
        ForeignKey("security_missions.mission_id", ondelete="CASCADE"), index=True
    )
    parent_objective_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    description: Mapped[str] = mapped_column(Text)
    success_criteria_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="NOT_STARTED", index=True)
    priority: Mapped[int] = mapped_column(Integer, default=50)

    dependencies_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_refs_json: Mapped[str] = mapped_column(Text, default="[]")
    coverage_json: Mapped[str] = mapped_column(Text, default="{}")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    mission: Mapped["SecurityMission"] = relationship(back_populates="objectives")


class SecurityMissionOutcome(BaseModel):
    """Rigorous outcome evaluation and evidence attribution for a security mission."""

    __tablename__ = "security_mission_outcomes"

    outcome_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    mission_id: Mapped[str] = mapped_column(
        ForeignKey("security_missions.mission_id", ondelete="CASCADE"), index=True
    )

    status: Mapped[str] = mapped_column(String(32), default="INCONCLUSIVE", index=True)
    expected_result: Mapped[str] = mapped_column(Text, default="")
    actual_result: Mapped[str] = mapped_column(Text, default="")
    evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    coverage_json: Mapped[str] = mapped_column(Text, default="{}")
    confidence: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.5)
    data_quality: Mapped[float] = mapped_column(Float, default=1.0)
    security_impact: Mapped[str] = mapped_column(Text, default="")
    lessons_learned: Mapped[str] = mapped_column(Text, default="")
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    mission: Mapped["SecurityMission"] = relationship(back_populates="outcomes")


class SecurityMissionUnknown(BaseModel):
    """Explicit tracking of what Horizon does not know (unknowns never become safe)."""

    __tablename__ = "security_mission_unknowns"

    unknown_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    mission_id: Mapped[str] = mapped_column(
        ForeignKey("security_missions.mission_id", ondelete="CASCADE"), index=True
    )

    unknown_type: Mapped[str] = mapped_column(String(64), index=True)
    description: Mapped[str] = mapped_column(Text)
    impact: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)
    affected_scope: Mapped[str] = mapped_column(String(255), default="*")
    reason: Mapped[str] = mapped_column(Text, default="")
    evidence_needed: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    mission: Mapped["SecurityMission"] = relationship(back_populates="unknowns")


class SecurityMissionContradiction(BaseModel):
    """Detected contradictions and conflicting evidence across participants/systems."""

    __tablename__ = "security_mission_contradictions"

    contradiction_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    mission_id: Mapped[str] = mapped_column(
        ForeignKey("security_missions.mission_id", ondelete="CASCADE"), index=True
    )

    claim: Mapped[str] = mapped_column(Text)
    supporting_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    contradicting_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    source: Mapped[str] = mapped_column(String(128), default="SYSTEM")
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)
    resolution_notes: Mapped[str] = mapped_column(Text, default="")
    resolved_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    mission: Mapped["SecurityMission"] = relationship(back_populates="contradictions")


class SecurityMissionMetric(BaseModel):
    """Multidimensional progress, diagnostic health, and drift telemetry for missions."""

    __tablename__ = "security_mission_metrics"

    metric_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    mission_id: Mapped[str] = mapped_column(
        ForeignKey("security_missions.mission_id", ondelete="CASCADE"), index=True
    )

    task_progress: Mapped[float] = mapped_column(Float, default=0.0)
    objective_progress: Mapped[float] = mapped_column(Float, default=0.0)
    coverage_progress: Mapped[float] = mapped_column(Float, default=0.0)
    evidence_progress: Mapped[float] = mapped_column(Float, default=0.0)
    validation_progress: Mapped[float] = mapped_column(Float, default=0.0)
    remediation_progress: Mapped[float] = mapped_column(Float, default=0.0)
    assurance_progress: Mapped[float] = mapped_column(Float, default=0.0)

    health_status: Mapped[str] = mapped_column(String(32), default="HEALTHY", index=True)
    health_dimensions_json: Mapped[str] = mapped_column(Text, default="{}")
    operational_vs_security_discrepancy: Mapped[float] = mapped_column(Float, default=0.0)

    blind_spots_json: Mapped[str] = mapped_column(Text, default="[]")
    bottlenecks_json: Mapped[str] = mapped_column(Text, default="[]")
    drift_indicators_json: Mapped[str] = mapped_column(Text, default="{}")

    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    mission: Mapped["SecurityMission"] = relationship(back_populates="metrics")


class SecurityMissionReview(BaseModel):
    """Auditable review, challenge, and request records for a mission."""

    __tablename__ = "security_mission_reviews"

    review_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    mission_id: Mapped[str] = mapped_column(
        ForeignKey("security_missions.mission_id", ondelete="CASCADE"), index=True
    )

    reviewer: Mapped[str] = mapped_column(String(128))
    review_type: Mapped[str] = mapped_column(String(32), index=True)
    comments: Mapped[str] = mapped_column(Text)
    decision: Mapped[str] = mapped_column(String(32), default="ACKNOWLEDGED", index=True)
    action_items_json: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    mission: Mapped["SecurityMission"] = relationship(back_populates="reviews")


# =============================================================================
# Phase 43: Continuous Mission Assurance, Outcome Verification & Security Proof
# =============================================================================


class SecurityMissionAssuranceProfile(BaseModel):
    """Profile establishing continuous security assurance policies and objectives post-mission."""

    __tablename__ = "security_mission_assurance_profiles"

    assurance_profile_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    mission_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_missions.mission_id", ondelete="SET NULL"), nullable=True, index=True
    )

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    objective: Mapped[str] = mapped_column(String(64), default="AUTHORIZATION_BOUNDARY", index=True)
    scope: Mapped[str] = mapped_column(String(255), default="*")
    assurance_level: Mapped[str] = mapped_column(String(32), default="LEVEL_1_OBSERVED", index=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)

    assurance_requirements_json: Mapped[str] = mapped_column(Text, default="{}")
    validation_requirements_json: Mapped[str] = mapped_column(Text, default="{}")
    evidence_requirements_json: Mapped[str] = mapped_column(Text, default="{}")
    freshness_policy_json: Mapped[str] = mapped_column(Text, default="{}")
    revalidation_policy_json: Mapped[str] = mapped_column(Text, default="{}")
    owner: Mapped[str] = mapped_column(String(128), default="system")

    valid_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityProofBundle(BaseModel):
    """Auditable, reproducible empirical proof bundle for a security claim or control."""

    __tablename__ = "security_proof_bundles"

    bundle_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    profile_id: Mapped[str | None] = mapped_column(
        ForeignKey("security_mission_assurance_profiles.assurance_profile_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    claim_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    mission_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    objective: Mapped[str] = mapped_column(String(64), index=True)
    claim: Mapped[str] = mapped_column(Text)
    scope: Mapped[str] = mapped_column(String(255))
    authorization: Mapped[str] = mapped_column(Text, default="")
    method: Mapped[str] = mapped_column(String(64), default="VERIFICATION")

    baseline_json: Mapped[str] = mapped_column(Text, default="{}")
    actions_json: Mapped[str] = mapped_column(Text, default="[]")
    observations_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    validation_json: Mapped[str] = mapped_column(Text, default="{}")
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    contradictions_json: Mapped[str] = mapped_column(Text, default="[]")

    conclusion: Mapped[str] = mapped_column(String(32), default="VALIDATED", index=True)
    proof_quality: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)

    timestamps_json: Mapped[str] = mapped_column(Text, default="{}")
    tool_versions_json: Mapped[str] = mapped_column(Text, default="{}")
    configuration_refs_json: Mapped[str] = mapped_column(Text, default="{}")
    model_ruleset_refs_json: Mapped[str] = mapped_column(Text, default="{}")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    @property
    def reproducibility_hash(self) -> str:
        """Computes deterministic cryptographic hash of empirical proof bundle components."""
        content = f"{self.actions_json}|{self.observations_json}|{self.evidence_json}|{self.validation_json}"
        return hashlib.sha256(content.encode("utf-8")).hexdigest()


class SecurityAssuranceWatch(BaseModel):
    """Passive continuous watcher monitoring claims, evidence freshness, and material changes."""

    __tablename__ = "security_assurance_watches"

    watch_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    profile_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    claim_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    subject: Mapped[str] = mapped_column(String(255), index=True)
    claim: Mapped[str] = mapped_column(Text, default="")
    freshness_state: Mapped[str] = mapped_column(String(32), default="FRESH", index=True)
    status: Mapped[str] = mapped_column(String(32), default="WATCHING", index=True)

    last_checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    next_check_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    changes_detected_json: Mapped[str] = mapped_column(Text, default="[]")
    new_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    contradictions_json: Mapped[str] = mapped_column(Text, default="[]")
    revalidation_status: Mapped[str] = mapped_column(String(32), default="NONE", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityRevalidationRequest(BaseModel):
    """Governed revalidation request enforcing zero privilege escalation."""

    __tablename__ = "security_revalidation_requests"

    request_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    profile_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    claim_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    mission_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    reason: Mapped[str] = mapped_column(Text, default="")
    trigger: Mapped[str] = mapped_column(String(32), default="MANUAL", index=True)
    scope: Mapped[str] = mapped_column(String(255), default="*")
    authorization_reference: Mapped[str] = mapped_column(String(128), default="DEFAULT")
    policy_reference: Mapped[str] = mapped_column(String(128), default="")
    required_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    priority_reference: Mapped[str] = mapped_column(String(32), default="NORMAL", index=True)

    status: Mapped[str] = mapped_column(String(32), default="REQUESTED", index=True)
    requested_by: Mapped[str] = mapped_column(String(128), default="system")
    approved_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")

    @property
    def reviewed_by(self) -> str | None:
        """Alias for approved_by for review audit trails."""
        return self.approved_by


class SecurityAssuranceDependency(BaseModel):
    """Explicit dependency relation between assurance claims."""

    __tablename__ = "security_assurance_dependencies"

    dependency_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    claim_id: Mapped[str] = mapped_column(String(64), index=True)
    depends_on_claim_id: Mapped[str] = mapped_column(String(64), index=True)

    dependency_type: Mapped[str] = mapped_column(String(64), default="PREREQUISITE", index=True)
    propagation_policy: Mapped[str] = mapped_column(String(32), default="AT_RISK", index=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityAssuranceGap(BaseModel):
    """Explicit tracking of gaps, stale validations, and coverage blind spots in assurance."""

    __tablename__ = "security_assurance_gaps"

    gap_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    profile_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    claim_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    gap_type: Mapped[str] = mapped_column(String(64), default="MISSING_VALIDATION", index=True)
    severity: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)
    description: Mapped[str] = mapped_column(Text)
    affected_scope: Mapped[str] = mapped_column(String(255), default="*")
    remediation_suggestion: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityAssuranceFreshness(BaseModel):
    """Detailed telemetry on evidence decay, time elapsed, and change factors."""

    __tablename__ = "security_assurance_freshness"

    freshness_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    claim_id: Mapped[str] = mapped_column(String(64), index=True)

    state: Mapped[str] = mapped_column(String(32), default="FRESH", index=True)
    last_validated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    time_since_validation_hours: Mapped[float] = mapped_column(Float, default=0.0)
    decay_score: Mapped[float] = mapped_column(Float, default=1.0)
    material_changes_count: Mapped[int] = mapped_column(Integer, default=0)
    factors_json: Mapped[str] = mapped_column(Text, default="{}")
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


# ==============================================================================
# Phase 44: Security Evidence Federation, Provenance & Verifiable Proof Exchange
# ==============================================================================


class SecurityEvidenceReference(BaseModel):
    """Universal federated evidence reference unifying local, remote, and imported evidence."""

    __tablename__ = "security_evidence_references"

    evidence_reference_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    source_type: Mapped[str] = mapped_column(String(64), default="LOCAL", index=True)
    source_id: Mapped[str] = mapped_column(String(128), index=True)
    source_system: Mapped[str] = mapped_column(String(128), default="horizon")
    source_instance: Mapped[str] = mapped_column(String(128), default="default")

    evidence_type: Mapped[str] = mapped_column(String(64), index=True)
    evidence_classification: Mapped[str] = mapped_column(String(32), default="INTERNAL", index=True)

    content_reference: Mapped[str] = mapped_column(String(512), default="")
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    content_hash_algorithm: Mapped[str] = mapped_column(String(32), default="SHA-256")

    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    producer: Mapped[str] = mapped_column(String(128), default="system")
    producer_type: Mapped[str] = mapped_column(String(64), default="AGENT")

    scope_reference: Mapped[str] = mapped_column(String(255), default="*")
    authorization_reference: Mapped[str] = mapped_column(String(128), default="AUTHORIZED")
    environment_reference: Mapped[str] = mapped_column(String(64), default="production")

    asset_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    service_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    endpoint_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    version_reference: Mapped[str | None] = mapped_column(String(64), nullable=True)
    configuration_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)

    provenance_reference: Mapped[str | None] = mapped_column(String(64), nullable=True)

    integrity_status: Mapped[str] = mapped_column(String(32), default="UNVERIFIED", index=True)
    applicability_status: Mapped[str] = mapped_column(String(32), default="APPLICABLE", index=True)
    freshness_status: Mapped[str] = mapped_column(String(32), default="FRESH", index=True)
    authorization_status: Mapped[str] = mapped_column(String(32), default="AUTHORIZED", index=True)

    retention_policy_json: Mapped[str] = mapped_column(Text, default="{}")
    sharing_policy_json: Mapped[str] = mapped_column(Text, default="{}")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityEvidenceProvenance(BaseModel):
    """Forensic provenance record answering who, what, when, where, scope, config, and lineage."""

    __tablename__ = "security_evidence_provenance"

    provenance_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    evidence_reference_id: Mapped[str] = mapped_column(String(64), index=True)

    producer_type: Mapped[str] = mapped_column(String(64), default="AGENT")
    producer_id: Mapped[str] = mapped_column(String(128), default="horizon_agent")

    source_system: Mapped[str] = mapped_column(String(128), default="horizon")
    source_instance: Mapped[str] = mapped_column(String(128), default="default")

    tool_name: Mapped[str] = mapped_column(String(128), default="horizon")
    tool_version: Mapped[str] = mapped_column(String(64), default="phase_44")
    ruleset_version: Mapped[str] = mapped_column(String(64), default="v1.0")
    model_version: Mapped[str] = mapped_column(String(64), default="default")

    environment: Mapped[str] = mapped_column(String(64), default="production")
    target_reference: Mapped[str] = mapped_column(String(255), default="*")
    asset_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    endpoint_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)

    scope_reference: Mapped[str] = mapped_column(String(255), default="*")
    authorization_reference: Mapped[str] = mapped_column(String(128), default="AUTHORIZED")
    configuration_reference: Mapped[str] = mapped_column(String(128), default="")
    execution_reference: Mapped[str] = mapped_column(String(128), default="")

    parent_evidence_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    derived_from_json: Mapped[str] = mapped_column(Text, default="[]")
    provenance_chain_json: Mapped[str] = mapped_column(Text, default="[]")

    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityEvidenceSource(BaseModel):
    """Federation evidence source registry tracking source reliability, trust, and capabilities."""

    __tablename__ = "security_evidence_sources"

    source_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    name: Mapped[str] = mapped_column(String(128), index=True)
    source_type: Mapped[str] = mapped_column(String(64), default="INTEGRATION", index=True)
    integration_reference: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    trust_level: Mapped[str] = mapped_column(String(32), default="LIMITED", index=True)
    authentication_method: Mapped[str] = mapped_column(String(64), default="API_KEY")

    provenance_capability: Mapped[bool] = mapped_column(Boolean, default=True)
    integrity_capability: Mapped[bool] = mapped_column(Boolean, default=True)
    timestamp_reliability: Mapped[float] = mapped_column(Float, default=0.9)
    scope_reliability: Mapped[float] = mapped_column(Float, default=0.9)
    authorization_reliability: Mapped[float] = mapped_column(Float, default=0.9)
    historical_reliability: Mapped[float] = mapped_column(Float, default=0.9)

    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityEvidencePackage(BaseModel):
    """Machine-readable, cryptographically sealed export/import package with manifest."""

    __tablename__ = "security_evidence_packages"

    package_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    package_version: Mapped[str] = mapped_column(String(32), default="1.0")

    purpose: Mapped[str] = mapped_column(Text)
    producer: Mapped[str] = mapped_column(String(128))
    consumer: Mapped[str] = mapped_column(String(128), default="*")
    scope: Mapped[str] = mapped_column(String(255), default="*")
    authorization: Mapped[str] = mapped_column(String(128), default="AUTHORIZED")
    classification: Mapped[str] = mapped_column(String(32), default="CONFIDENTIAL", index=True)

    evidence_references_json: Mapped[str] = mapped_column(Text, default="[]")
    proof_references_json: Mapped[str] = mapped_column(Text, default="[]")
    provenance_manifest_json: Mapped[str] = mapped_column(Text, default="{}")
    integrity_manifest_json: Mapped[str] = mapped_column(Text, default="{}")
    redaction_manifest_json: Mapped[str] = mapped_column(Text, default="{}")
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    sharing_policy_json: Mapped[str] = mapped_column(Text, default="{}")
    signature_json: Mapped[str] = mapped_column(Text, default="{}")

    status: Mapped[str] = mapped_column(String(32), default="CREATED", index=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityEvidenceShare(BaseModel):
    """Explicit, time-bounded, revocable cross-tenant/project evidence sharing."""

    __tablename__ = "security_evidence_shares"

    share_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    evidence_reference_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    package_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    shared_by: Mapped[str] = mapped_column(String(128))
    shared_with_org: Mapped[str] = mapped_column(String(36), index=True)
    shared_with_project: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    purpose: Mapped[str] = mapped_column(Text, default="")
    permissions_json: Mapped[str] = mapped_column(Text, default="[\"VIEW\", \"VERIFY\"]")
    classification: Mapped[str] = mapped_column(String(32), default="CONFIDENTIAL")

    valid_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)

    revocation_reason: Mapped[str] = mapped_column(Text, default="")
    revoked_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityProofExchange(BaseModel):
    """Controlled exchange lifecycle for Phase 43 proof bundles, enforcing zero authority transfer."""

    __tablename__ = "security_proof_exchanges"

    exchange_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    source_organization: Mapped[str] = mapped_column(String(36), index=True)
    source_project: Mapped[str | None] = mapped_column(String(36), nullable=True)
    source_program: Mapped[str | None] = mapped_column(String(36), nullable=True)

    consumer_organization: Mapped[str] = mapped_column(String(36), index=True)
    consumer_project: Mapped[str | None] = mapped_column(String(36), nullable=True)
    consumer_program: Mapped[str | None] = mapped_column(String(36), nullable=True)

    proof_reference: Mapped[str] = mapped_column(String(64), index=True)
    purpose: Mapped[str] = mapped_column(Text)
    scope: Mapped[str] = mapped_column(String(255), default="*")
    authorization: Mapped[str] = mapped_column(String(128), default="DEFAULT")
    classification: Mapped[str] = mapped_column(String(32), default="CONFIDENTIAL")

    sharing_policy_json: Mapped[str] = mapped_column(Text, default="{}")
    verification_requirements_json: Mapped[str] = mapped_column(Text, default="{}")

    status: Mapped[str] = mapped_column(String(32), default="REQUESTED", index=True)
    reviewed_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_comments: Mapped[str] = mapped_column(Text, default="")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityEvidenceConflict(BaseModel):
    """Evidence-tier conflict and discrepancy detection across multiple sources."""

    __tablename__ = "security_evidence_conflicts"

    conflict_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    subject: Mapped[str] = mapped_column(String(255), index=True)
    evidence_references_json: Mapped[str] = mapped_column(Text, default="[]")

    conflict_type: Mapped[str] = mapped_column(String(64), default="CONTRADICTORY_OBSERVATION", index=True)
    observed_difference: Mapped[str] = mapped_column(Text, default="")
    scope: Mapped[str] = mapped_column(String(255), default="*")
    methodology: Mapped[str] = mapped_column(String(128), default="EMPIRICAL")

    resolution_status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)
    resolution_reference: Mapped[str] = mapped_column(String(128), default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


# ==============================================================================
# Phase 45: Security Evidence Synthesis, Claim Correlation & Security Conclusions
# ==============================================================================


class SecurityClaim(BaseModel):
    """Structured security proposition with explicit subject, predicate, scope, and support."""

    __tablename__ = "security_claims"

    claim_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    claim_type: Mapped[str] = mapped_column(String(64), default="BEHAVIORAL", index=True)
    subject: Mapped[str] = mapped_column(String(255), index=True)
    predicate: Mapped[str] = mapped_column(Text)
    conditions_json: Mapped[str] = mapped_column(Text, default="{}")
    statement: Mapped[str] = mapped_column(Text)

    scope: Mapped[str] = mapped_column(String(255), default="*")
    environment: Mapped[str] = mapped_column(String(64), default="production", index=True)
    version: Mapped[str | None] = mapped_column(String(64), nullable=True)

    asset_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    endpoint_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    service_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    identity_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)
    role_reference: Mapped[str | None] = mapped_column(String(128), nullable=True)

    time_window_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    time_window_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    authorization_reference: Mapped[str] = mapped_column(String(128), default="AUTHORIZED")

    status: Mapped[str] = mapped_column(String(32), default="PROPOSED", index=True)
    support_level: Mapped[str] = mapped_column(String(32), default="NONE", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)

    evidence_references_json: Mapped[str] = mapped_column(Text, default="[]")
    proof_references_json: Mapped[str] = mapped_column(Text, default="[]")
    contradiction_references_json: Mapped[str] = mapped_column(Text, default="[]")
    gap_references_json: Mapped[str] = mapped_column(Text, default="[]")
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    assumptions_json: Mapped[str] = mapped_column(Text, default="[]")
    provenance_json: Mapped[str] = mapped_column(Text, default="{}")

    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    validated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    superseded_by_claim_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityClaimEvidenceRelation(BaseModel):
    """Fine-grained link connecting evidence to a claim with independence and contribution metrics."""

    __tablename__ = "security_claim_evidence_relations"

    relation_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    claim_id: Mapped[str] = mapped_column(String(64), index=True)
    evidence_reference_id: Mapped[str] = mapped_column(String(64), index=True)

    relation_type: Mapped[str] = mapped_column(String(64), default="DIRECTLY_SUPPORTS", index=True)
    independence: Mapped[str] = mapped_column(String(32), default="INDEPENDENT", index=True)
    directness: Mapped[float] = mapped_column(Float, default=1.0)
    relevance: Mapped[float] = mapped_column(Float, default=1.0)

    freshness_status: Mapped[str] = mapped_column(String(32), default="FRESH", index=True)
    applicability_status: Mapped[str] = mapped_column(String(32), default="APPLICABLE", index=True)
    integrity_status: Mapped[str] = mapped_column(String(32), default="VERIFIED", index=True)

    provenance_quality: Mapped[float] = mapped_column(Float, default=1.0)
    methodology_quality: Mapped[float] = mapped_column(Float, default=1.0)
    coverage_scope: Mapped[str] = mapped_column(String(255), default="*")

    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    notes: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityClaimEvaluation(BaseModel):
    """Immutable, reproducible evaluation record capturing synthesis logic, lineage, and explainability."""

    __tablename__ = "security_claim_evaluations"

    evaluation_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    claim_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)

    evaluation_version: Mapped[str] = mapped_column(String(32), default="v1.0")
    ruleset_version: Mapped[str] = mapped_column(String(32), default="v1.0")
    evaluator_id: Mapped[str] = mapped_column(String(128), default="system")

    support_level: Mapped[str] = mapped_column(String(32), default="NONE", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    conclusion: Mapped[str] = mapped_column(String(32), default="INSUFFICIENT_EVIDENCE", index=True)

    supporting_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    contradicting_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    contextual_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_gaps_json: Mapped[str] = mapped_column(Text, default="[]")
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    assumptions_json: Mapped[str] = mapped_column(Text, default="[]")

    scope_evaluation_json: Mapped[str] = mapped_column(Text, default="{}")
    explainability_json: Mapped[str] = mapped_column(Text, default="{}")
    lineage_json: Mapped[str] = mapped_column(Text, default="{}")
    recommended_next_step: Mapped[str] = mapped_column(Text, default="")

    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityClaimEvidenceGap(BaseModel):
    """Identified missing evidence, untested environments/scopes, or absent independent confirmations."""

    __tablename__ = "security_claim_gaps"

    gap_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    claim_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)

    gap_type: Mapped[str] = mapped_column(String(64), default="MISSING_SCOPE", index=True)
    description: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(32), default="MEDIUM", index=True)
    uncovered_scope: Mapped[str] = mapped_column(String(255), default="*")
    resolution_recommendation: Mapped[str] = mapped_column(Text, default="")
    resolution_system: Mapped[str] = mapped_column(String(64), default="VERIFICATION")
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityClaimConflict(BaseModel):
    """Forensic contradiction record classifying true conflicts vs context divergence."""

    __tablename__ = "security_claim_conflicts"

    conflict_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    claim_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)

    conflict_category: Mapped[str] = mapped_column(String(64), default="TRUE_CONFLICT", index=True)
    primary_evidence_id: Mapped[str] = mapped_column(String(64), index=True)
    conflicting_evidence_id: Mapped[str] = mapped_column(String(64), index=True)

    observed_discrepancy: Mapped[str] = mapped_column(Text, default="")
    analysis_json: Mapped[str] = mapped_column(Text, default="{}")
    is_genuine_contradiction: Mapped[bool] = mapped_column(Boolean, default=True)

    resolution_status: Mapped[str] = mapped_column(String(32), default="UNRESOLVED", index=True)
    resolution_notes: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityClaimReview(BaseModel):
    """Auditable record of analyst interactions, challenges, revalidations, and status reviews."""

    __tablename__ = "security_claim_reviews"

    review_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    claim_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)

    action: Mapped[str] = mapped_column(String(64), default="REVIEW", index=True)
    reviewer: Mapped[str] = mapped_column(String(128))
    reason: Mapped[str] = mapped_column(Text, default="")
    previous_status: Mapped[str] = mapped_column(String(32), default="PROPOSED")
    new_status: Mapped[str] = mapped_column(String(32), default="UNDER_REVIEW")
    details_json: Mapped[str] = mapped_column(Text, default="{}")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityClaimDependency(BaseModel):
    """Explicit dependency link between claims (compound composition, prerequisite, supersession)."""

    __tablename__ = "security_claim_dependencies"

    dependency_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(36), default="org-default", index=True)
    parent_claim_id: Mapped[str] = mapped_column(String(64), index=True)
    dependent_claim_id: Mapped[str] = mapped_column(String(64), index=True)
    dependency_type: Mapped[str] = mapped_column(String(64), default="SUPPORTS", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


# ==============================================================================
# Phase 46: Security Assurance Composition & Security Case Synthesis Models
# ==============================================================================


class SecurityCaseClaim(BaseModel):
    """Junction table linking SecurityClaims to a SecurityCase with necessity and weighting."""

    __tablename__ = "security_case_claims"

    case_id: Mapped[str] = mapped_column(String(64), index=True)
    claim_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    necessity: Mapped[str] = mapped_column(String(32), default="REQUIRED", index=True)  # REQUIRED, IMPORTANT, SUPPORTING, CONTEXTUAL
    status_at_addition: Mapped[str] = mapped_column(String(32), default="PROPOSED")
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    notes: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityCaseArgument(BaseModel):
    """Inspectable argument structure linking claims, premises, and evidence."""

    __tablename__ = "security_case_arguments"

    argument_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    case_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    claim_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    premises_json: Mapped[str] = mapped_column(Text, default="[]")
    supporting_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    supporting_claims_json: Mapped[str] = mapped_column(Text, default="[]")
    counter_evidence_json: Mapped[str] = mapped_column(Text, default="[]")
    counter_claims_json: Mapped[str] = mapped_column(Text, default="[]")
    assumptions_json: Mapped[str] = mapped_column(Text, default="[]")
    conditions_json: Mapped[str] = mapped_column(Text, default="[]")
    reasoning_method: Mapped[str] = mapped_column(String(64), default="DEDUCTIVE")
    conclusion: Mapped[str] = mapped_column(String(64), default="SUPPORTED")
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityCaseEvaluation(BaseModel):
    """Deterministic, immutable evaluation record of a SecurityCase at a point in time."""

    __tablename__ = "security_case_evaluations"

    evaluation_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    case_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    evaluation_version: Mapped[str] = mapped_column(String(32), default="v1.0")
    ruleset_version: Mapped[str] = mapped_column(String(32), default="v46.core")
    conclusion: Mapped[str] = mapped_column(String(32), index=True)
    support_level: Mapped[str] = mapped_column(String(32), index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)

    required_claim_status_json: Mapped[str] = mapped_column(Text, default="{}")
    supporting_claims_json: Mapped[str] = mapped_column(Text, default="[]")
    contradicting_claims_json: Mapped[str] = mapped_column(Text, default="[]")
    coverage_json: Mapped[str] = mapped_column(Text, default="{}")
    gaps_json: Mapped[str] = mapped_column(Text, default="[]")
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    assumptions_json: Mapped[str] = mapped_column(Text, default="[]")
    independence_breakdown_json: Mapped[str] = mapped_column(Text, default="{}")
    freshness_json: Mapped[str] = mapped_column(Text, default="{}")
    explainability_json: Mapped[str] = mapped_column(Text, default="{}")
    recommended_next_steps: Mapped[str] = mapped_column(Text, default="")
    evaluated_by: Mapped[str] = mapped_column(String(128), default="system")
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityCaseGap(BaseModel):
    """Explicit gap or missing element identified in a SecurityCase."""

    __tablename__ = "security_case_gaps"

    gap_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    case_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    gap_type: Mapped[str] = mapped_column(String(64), index=True)  # 17 types from Section 18
    target_dimension: Mapped[str] = mapped_column(String(64), default="SCOPE")
    description: Mapped[str] = mapped_column(Text, default="")
    impact_on_case: Mapped[str] = mapped_column(String(64), default="MEDIUM")
    remediation_guidance: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityCaseReview(BaseModel):
    """Auditable log of analyst reviews and status transitions on a SecurityCase."""

    __tablename__ = "security_case_reviews"

    review_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    case_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    reviewer: Mapped[str] = mapped_column(String(128))
    action: Mapped[str] = mapped_column(String(64), index=True)  # APPROVE, CHALLENGE, REQUEST_EVIDENCE, INVALIDATE, SUPERSEDE
    previous_status: Mapped[str] = mapped_column(String(32), default="DRAFT")
    new_status: Mapped[str] = mapped_column(String(32), default="UNDER_REVIEW")
    notes: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityCaseDependency(BaseModel):
    """Hierarchical parent-child subcase or prerequisite relationship."""

    __tablename__ = "security_case_dependencies"

    dependency_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    parent_case_id: Mapped[str] = mapped_column(String(64), index=True)
    child_case_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    dependency_type: Mapped[str] = mapped_column(String(64), default="SUBCASE", index=True)  # SUBCASE, PREREQUISITE, CONTEXTUAL
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    notes: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


# ==============================================================================
# Phase 47: Cross-Case Security Assurance Synthesis & Posture Reasoning
# ==============================================================================


class SecuritySynthesis(BaseModel):
    """A bounded, evidence-backed interpretation of multiple Security Cases against an objective."""

    __tablename__ = "security_syntheses"

    synthesis_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=True
    )
    program_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    name: Mapped[str] = mapped_column(String(255), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    objective: Mapped[str] = mapped_column(Text, default="")
    synthesis_type: Mapped[str] = mapped_column(String(64), default="SECURITY_OBJECTIVE", index=True)

    scope: Mapped[str] = mapped_column(String(255), default="*")
    environment: Mapped[str] = mapped_column(String(64), default="production", index=True)
    versions: Mapped[str] = mapped_column(String(128), default="1.0.0")
    authorization_reference: Mapped[str] = mapped_column(String(128), default="AUTHORIZED")

    status: Mapped[str] = mapped_column(String(32), default="DRAFT", index=True)
    conclusion: Mapped[str] = mapped_column(String(32), default="INCONCLUSIVE", index=True)
    support_level: Mapped[str] = mapped_column(String(32), default="NONE", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)

    case_references_json: Mapped[str] = mapped_column(Text, default="[]")
    claim_references_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_references_json: Mapped[str] = mapped_column(Text, default="[]")
    assurance_references_json: Mapped[str] = mapped_column(Text, default="[]")

    supporting_cases_json: Mapped[str] = mapped_column(Text, default="[]")
    contradicting_cases_json: Mapped[str] = mapped_column(Text, default="[]")
    dependencies_json: Mapped[str] = mapped_column(Text, default="[]")

    coverage_json: Mapped[str] = mapped_column(Text, default="{}")
    gaps_json: Mapped[str] = mapped_column(Text, default="[]")
    unknowns_json: Mapped[str] = mapped_column(Text, default="[]")
    assumptions_json: Mapped[str] = mapped_column(Text, default="[]")
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    freshness_json: Mapped[str] = mapped_column(Text, default="{}")

    owner: Mapped[str] = mapped_column(String(128), default="system")
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    evaluated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecuritySynthesisCase(BaseModel):
    """Junction linking SecurityCase instances to a SecuritySynthesis with necessity and applicability."""

    __tablename__ = "security_synthesis_cases"

    synthesis_id: Mapped[str] = mapped_column(String(64), index=True)
    case_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    necessity: Mapped[str] = mapped_column(String(32), default="REQUIRED", index=True)  # REQUIRED, IMPORTANT, SUPPORTING, CONTEXTUAL
    applicability_state: Mapped[str] = mapped_column(String(32), default="DIRECTLY_APPLICABLE", index=True)  # DIRECTLY_APPLICABLE, CONDITIONALLY_APPLICABLE, etc.
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    applicability_notes: Mapped[str] = mapped_column(Text, default="")
    conditions_json: Mapped[str] = mapped_column(Text, default="[]")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecuritySynthesisEvaluation(BaseModel):
    """Deterministic, immutable record of the 18-step cross-case synthesis evaluation pipeline."""

    __tablename__ = "security_synthesis_evaluations"

    evaluation_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    synthesis_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    evaluation_version: Mapped[str] = mapped_column(String(32), default="v1.0")
    ruleset_version: Mapped[str] = mapped_column(String(32), default="v47.core")
    conclusion: Mapped[str] = mapped_column(String(32), index=True)
    support_level: Mapped[str] = mapped_column(String(32), index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)

    step_audit_trail_json: Mapped[str] = mapped_column(Text, default="[]")
    case_evaluation_summary_json: Mapped[str] = mapped_column(Text, default="{}")
    contradictions_json: Mapped[str] = mapped_column(Text, default="[]")
    coverage_json: Mapped[str] = mapped_column(Text, default="{}")
    gaps_json: Mapped[str] = mapped_column(Text, default="[]")
    unknowns_json: Mapped[str] = mapped_column(Text, default="[]")
    assumptions_json: Mapped[str] = mapped_column(Text, default="[]")
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    independence_breakdown_json: Mapped[str] = mapped_column(Text, default="{}")
    freshness_json: Mapped[str] = mapped_column(Text, default="{}")
    explanation_json: Mapped[str] = mapped_column(Text, default="{}")
    recommended_actions_json: Mapped[str] = mapped_column(Text, default="[]")
    evaluated_by: Mapped[str] = mapped_column(String(128), default="system")
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecuritySynthesisGap(BaseModel):
    """Explicit gap or missing boundary item identified across security cases."""

    __tablename__ = "security_synthesis_gaps"

    gap_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    synthesis_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    gap_type: Mapped[str] = mapped_column(String(64), index=True)  # 18 types from Section 20
    target_dimension: Mapped[str] = mapped_column(String(64), default="SCOPE")
    description: Mapped[str] = mapped_column(Text, default="")
    impact_on_synthesis: Mapped[str] = mapped_column(String(64), default="MEDIUM")
    remediation_guidance: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="OPEN", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecuritySynthesisReview(BaseModel):
    """Auditable log of human analyst reviews and certifications on a SecuritySynthesis."""

    __tablename__ = "security_synthesis_reviews"

    review_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    synthesis_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    reviewer: Mapped[str] = mapped_column(String(128))
    action: Mapped[str] = mapped_column(String(64), index=True)  # CONFIRM, CHALLENGE, REQUEST_EVIDENCE, REVALIDATE, INVALIDATE, SUPERSEDE
    previous_status: Mapped[str] = mapped_column(String(32), default="DRAFT")
    new_status: Mapped[str] = mapped_column(String(32), default="REVIEW_REQUIRED")
    notes: Mapped[str] = mapped_column(Text, default="")
    is_automated: Mapped[bool] = mapped_column(Boolean, default=False)  # Human review mandate guard
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecuritySynthesisSnapshot(BaseModel):
    """Bounded, evidence-backed qualitative security posture snapshot at a point in time."""

    __tablename__ = "security_synthesis_snapshots"

    snapshot_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    synthesis_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=True
    )
    program_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    scope: Mapped[str] = mapped_column(String(255), default="*")
    environment: Mapped[str] = mapped_column(String(64), default="production", index=True)
    version: Mapped[str] = mapped_column(String(64), default="1.0.0")
    as_of: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    source_syntheses_json: Mapped[str] = mapped_column(Text, default="[]")
    objective_states_json: Mapped[str] = mapped_column(Text, default="{}")
    supported_cases_json: Mapped[str] = mapped_column(Text, default="[]")
    contradicting_cases_json: Mapped[str] = mapped_column(Text, default="[]")
    coverage_json: Mapped[str] = mapped_column(Text, default="{}")
    gaps_json: Mapped[str] = mapped_column(Text, default="[]")
    unknowns_json: Mapped[str] = mapped_column(Text, default="[]")
    freshness_json: Mapped[str] = mapped_column(Text, default="{}")
    assurance_json: Mapped[str] = mapped_column(Text, default="{}")
    limitations_json: Mapped[str] = mapped_column(Text, default="[]")
    assumptions_json: Mapped[str] = mapped_column(Text, default="[]")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


# ==============================================================================
# Phase 48: Continuous Security Posture Monitoring & Revalidation Orchestration
# ==============================================================================


class SecurityChange(BaseModel):
    """A detected or declared change that may affect one or more security conclusions."""

    __tablename__ = "security_changes"

    change_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=True
    )
    program_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    change_type: Mapped[str] = mapped_column(String(64), default="NEW_DEPLOYMENT", index=True)
    source: Mapped[str] = mapped_column(String(64), default="CICD", index=True)
    source_reference: Mapped[str] = mapped_column(String(255), default="")
    target_type: Mapped[str] = mapped_column(String(64), default="ENDPOINT", index=True)
    target_id: Mapped[str] = mapped_column(String(255), index=True)

    description: Mapped[str] = mapped_column(Text, default="")
    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    effective_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )

    previous_state_json: Mapped[str] = mapped_column(Text, default="{}")
    new_state_json: Mapped[str] = mapped_column(Text, default="{}")
    change_scope: Mapped[str] = mapped_column(String(255), default="*")
    authorization_reference: Mapped[str] = mapped_column(String(128), default="AUTHORIZED")

    impact_status: Mapped[str] = mapped_column(String(32), default="DETECTED", index=True)
    impact_level: Mapped[str] = mapped_column(String(32), default="NONE", index=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)

    affected_assets_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_endpoints_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_controls_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_cases_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_claims_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_syntheses_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_assurance_json: Mapped[str] = mapped_column(Text, default="[]")
    affected_decisions_json: Mapped[str] = mapped_column(Text, default="[]")

    fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    provenance_json: Mapped[str] = mapped_column(Text, default="{}")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityChangeGroup(BaseModel):
    """Coalesces multiple correlated changes from a single deployment, commit batch, or release tag."""

    __tablename__ = "security_change_groups"

    group_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=True
    )

    name: Mapped[str] = mapped_column(String(255), index=True)
    group_type: Mapped[str] = mapped_column(String(64), default="DEPLOYMENT_BATCH", index=True)
    change_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    status: Mapped[str] = mapped_column(String(32), default="ANALYZED", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityChangeImpact(BaseModel):
    """Immutable record of an evaluated change-to-target impact analysis."""

    __tablename__ = "security_change_impacts"

    impact_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    change_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    target_type: Mapped[str] = mapped_column(String(64), index=True)
    target_id: Mapped[str] = mapped_column(String(255), index=True)
    impact_type: Mapped[str] = mapped_column(String(64), default="CASE_IMPACT", index=True)
    impact_level: Mapped[str] = mapped_column(String(32), default="MODERATE", index=True)
    materiality: Mapped[str] = mapped_column(String(32), default="MATERIAL", index=True)
    blast_radius_category: Mapped[str] = mapped_column(String(32), default="DIRECT", index=True)

    reason: Mapped[str] = mapped_column(Text, default="")
    dependency_path_json: Mapped[str] = mapped_column(Text, default="[]")
    analysis_version: Mapped[str] = mapped_column(String(32), default="v48.1")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class RevalidationRequirement(BaseModel):
    """Smallest sufficient validation capable of restoring confidence after a security change."""

    __tablename__ = "revalidation_requirements"

    requirement_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    source_change_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=True
    )
    program_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    target_type: Mapped[str] = mapped_column(String(64), default="SECURITY_CASE", index=True)
    target_id: Mapped[str] = mapped_column(String(255), index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    affected_security_property: Mapped[str] = mapped_column(String(255), default="AUTHORIZATION")

    required_scope: Mapped[str] = mapped_column(String(255), default="*")
    required_environment: Mapped[str] = mapped_column(String(64), default="production", index=True)
    required_version: Mapped[str] = mapped_column(String(64), default="1.0.0")
    required_validation_type: Mapped[str] = mapped_column(String(64), default="TARGETED_SECURITY_TEST", index=True)

    priority: Mapped[str] = mapped_column(String(32), default="HIGH", index=True)
    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)

    dependencies_json: Mapped[str] = mapped_column(Text, default="[]")
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class RevalidationDependency(BaseModel):
    """Prerequisite relationship between revalidation requirements."""

    __tablename__ = "revalidation_dependencies"

    upstream_requirement_id: Mapped[str] = mapped_column(String(64), index=True)
    downstream_requirement_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    dependency_type: Mapped[str] = mapped_column(String(32), default="PREREQUISITE")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class RevalidationEvent(BaseModel):
    """Audit log of lifecycle state transitions on a revalidation requirement."""

    __tablename__ = "revalidation_events"

    event_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    requirement_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    event_type: Mapped[str] = mapped_column(String(64), default="STATUS_CHANGED", index=True)
    previous_status: Mapped[str] = mapped_column(String(32), default="PENDING")
    new_status: Mapped[str] = mapped_column(String(32), default="SCHEDULED")
    actor: Mapped[str] = mapped_column(String(128), default="system")
    notes: Mapped[str] = mapped_column(Text, default="")
    evidence_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


# ============================================================================
# Phase 49 — Continuous Validation Orchestration & Security Verification Scheduling
# ============================================================================


class ValidationPlanStep(BaseModel):
    """Discrete verification step within a ValidationPlan DAG."""

    __tablename__ = "validation_plan_steps"

    step_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    plan_id: Mapped[str] = mapped_column(String(64), index=True)
    plan_version: Mapped[int] = mapped_column(Integer, default=1)
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    name: Mapped[str] = mapped_column(String(128))
    step_type: Mapped[str] = mapped_column(String(64), default="SECURITY_TEST", index=True)
    objective: Mapped[str] = mapped_column(Text, default="")
    input_json: Mapped[str] = mapped_column(Text, default="{}")
    required_capability: Mapped[str] = mapped_column(String(128), default="targeted_probe")
    scope: Mapped[str] = mapped_column(String(255), default="*")
    environment: Mapped[str] = mapped_column(String(64), default="production")

    dependencies_json: Mapped[str] = mapped_column(Text, default="[]")
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=300)
    retry_policy_json: Mapped[str] = mapped_column(Text, default="{}")
    evidence_output_json: Mapped[str] = mapped_column(Text, default="{}")
    completion_condition_json: Mapped[str] = mapped_column(Text, default="{}")

    status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class ValidationPlanDependency(BaseModel):
    """Dependency link between validation plans."""

    __tablename__ = "validation_plan_dependencies"

    upstream_plan_id: Mapped[str] = mapped_column(String(64), index=True)
    downstream_plan_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    dependency_type: Mapped[str] = mapped_column(String(32), default="PREREQUISITE")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class ValidationPlanVersion(BaseModel):
    """Immutable historical snapshot of a ValidationPlan version."""

    __tablename__ = "validation_plan_versions"

    version_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    plan_id: Mapped[str] = mapped_column(String(64), index=True)
    plan_version: Mapped[int] = mapped_column(Integer, default=1)
    snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    reason: Mapped[str] = mapped_column(Text, default="")
    actor: Mapped[str] = mapped_column(String(128), default="system")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class ValidationExecution(BaseModel):
    """Execution instance of a ValidationPlan with strict separation of execution vs security success."""

    __tablename__ = "validation_executions"

    execution_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    plan_id: Mapped[str] = mapped_column(String(64), index=True)
    plan_version: Mapped[int] = mapped_column(Integer, default=1)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=True
    )

    target_type: Mapped[str] = mapped_column(String(64), default="SECURITY_CASE")
    target_id: Mapped[str] = mapped_column(String(255), index=True)
    target_version: Mapped[str] = mapped_column(String(64), default="1.0.0")
    scope_snapshot: Mapped[str] = mapped_column(String(255), default="*")
    environment: Mapped[str] = mapped_column(String(64), default="production")

    worker_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    execution_context_json: Mapped[str] = mapped_column(Text, default="{}")

    execution_status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    validation_result: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    evidence_status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    case_update_status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True)
    overall_status: Mapped[str] = mapped_column(String(32), default="RUNNING", index=True)

    evidence_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    output_json: Mapped[str] = mapped_column(Text, default="{}")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class ValidationExecutionEvent(BaseModel):
    """Audit event for execution transitions and safety gate evaluations."""

    __tablename__ = "validation_execution_events"

    event_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    execution_id: Mapped[str] = mapped_column(String(64), index=True)
    plan_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    event_type: Mapped[str] = mapped_column(String(64), index=True)
    actor: Mapped[str] = mapped_column(String(128), default="system")
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


# ==============================================================================
# Phase 50: Security Assurance, Confidence & Continuous Trust Layer Models
# ==============================================================================


class SecurityAssuranceAssessment(BaseModel):
    """Contextual security assurance assessment evaluating evidentiary support across 8 dimensions."""

    __tablename__ = "security_assurance_assessments"

    assurance_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    program_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    subject_type: Mapped[str] = mapped_column(String(64), default="SECURITY_CASE", index=True)
    subject_id: Mapped[str] = mapped_column(String(255), default="", index=True)
    security_property: Mapped[str] = mapped_column(String(255), default="AUTHORIZATION", index=True)

    scope: Mapped[str] = mapped_column(String(255), default="*")
    environment: Mapped[str] = mapped_column(String(64), default="production", index=True)
    version: Mapped[str] = mapped_column(String(64), default="1.0.0", index=True)

    assurance_level: Mapped[str] = mapped_column(String(32), default="UNKNOWN", index=True)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)
    assurance_state: Mapped[str] = mapped_column(String(32), default="UNKNOWN", index=True)
    status: Mapped[str] = mapped_column(String(32), default="ACTIVE", index=True)

    # 8 Independent Dimensions
    evidence_quality: Mapped[str] = mapped_column(String(32), default="UNKNOWN", index=True)
    evidence_freshness: Mapped[str] = mapped_column(String(32), default="UNKNOWN", index=True)
    coverage_score: Mapped[float] = mapped_column(Float, default=0.0)
    validation_strength: Mapped[str] = mapped_column(String(32), default="NOT_VALIDATED", index=True)
    consistency_state: Mapped[str] = mapped_column(String(32), default="CONSISTENT", index=True)
    contradiction_state: Mapped[str] = mapped_column(String(32), default="NONE", index=True)
    dependency_state: Mapped[str] = mapped_column(String(32), default="HEALTHY", index=True)
    change_exposure: Mapped[str] = mapped_column(String(32), default="NO_MATERIAL_CHANGE", index=True)

    # Structured Supporting Context
    supporting_evidence_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    weakening_evidence_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    validated_scope_json: Mapped[str] = mapped_column(Text, default="[]")
    unvalidated_scope_json: Mapped[str] = mapped_column(Text, default="[]")
    dependencies_json: Mapped[str] = mapped_column(Text, default="[]")
    lineage_json: Mapped[str] = mapped_column(Text, default="{}")
    explanation_json: Mapped[str] = mapped_column(Text, default="{}")

    # Human Review & Overrides
    review_required: Mapped[bool] = mapped_column(Boolean, default=False)
    review_reasons_json: Mapped[str] = mapped_column(Text, default="[]")
    analyst_annotations_json: Mapped[str] = mapped_column(Text, default="[]")
    is_overridden: Mapped[bool] = mapped_column(Boolean, default=False)
    override_details_json: Mapped[str] = mapped_column(Text, default="{}")

    # Timestamps & Lineage
    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    model_version: Mapped[str] = mapped_column(String(32), default="v1.0.0")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


class SecurityAssuranceHistoryRecord(BaseModel):
    """Immutable chronological ledger of assurance calculations, transitions, and overrides."""

    __tablename__ = "security_assurance_history"

    history_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    assurance_id: Mapped[str] = mapped_column(String(64), index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)

    previous_level: Mapped[str] = mapped_column(String(32), default="UNKNOWN")
    new_level: Mapped[str] = mapped_column(String(32), default="UNKNOWN")
    previous_state: Mapped[str] = mapped_column(String(32), default="UNKNOWN")
    new_state: Mapped[str] = mapped_column(String(32), default="UNKNOWN")

    trigger_event: Mapped[str] = mapped_column(String(64), default="EVALUATION", index=True)
    trigger_reference_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)

    inputs_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    assessment_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    reason: Mapped[str] = mapped_column(Text, default="")
    model_version: Mapped[str] = mapped_column(String(32), default="v1.0.0")
    actor: Mapped[str] = mapped_column(String(128), default="system")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class SecurityAssurancePolicyThreshold(BaseModel):
    """Configurable assurance policy thresholds defining minimum requirements and decay rates."""

    __tablename__ = "security_assurance_policy_thresholds"

    policy_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    organization_id: Mapped[str] = mapped_column(String(64), default="org-default", index=True)
    project_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)

    security_property: Mapped[str] = mapped_column(String(255), default="*", index=True)
    environment: Mapped[str] = mapped_column(String(64), default="*", index=True)

    minimum_acceptable_level: Mapped[str] = mapped_column(String(32), default="HIGH", index=True)
    warning_level: Mapped[str] = mapped_column(String(32), default="MODERATE")
    critical_level: Mapped[str] = mapped_column(String(32), default="LOW")

    max_evidence_age_hours: Mapped[int] = mapped_column(Integer, default=720)
    require_direct_validation: Mapped[bool] = mapped_column(Boolean, default=True)
    auto_trigger_revalidation: Mapped[bool] = mapped_column(Boolean, default=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")


