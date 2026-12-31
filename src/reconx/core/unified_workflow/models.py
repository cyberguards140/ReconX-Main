"""
ReconX Stage 49 — Explicit Workflow, Evidence, Local AI, Synthesis & Unified Reporting Data Contracts.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, Field

STAGE49_VERSION = "49.1.0"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_uid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


class UnifiedWorkflowStatus(str, Enum):
    DRAFT = "draft"
    VALIDATING = "validating"
    READY = "ready"
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    CANCELLING = "cancelling"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    COMPLETED_WITH_WARNINGS = "completed_with_warnings"
    PARTIALLY_COMPLETED = "partially_completed"
    FAILED = "failed"
    BLOCKED = "blocked"


class UnifiedStepStatus(str, Enum):
    PENDING = "pending"
    QUEUED = "queued"
    READY = "ready"
    RUNNING = "running"
    REUSED = "reused"
    COMPLETED = "completed"
    COMPLETED_WITH_WARNINGS = "completed_with_warnings"
    FAILED = "failed"
    SKIPPED = "skipped"
    BLOCKED_DEPENDENCY = "blocked_dependency"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"


class ConfigOrigin(str, Enum):
    OMITTED = "omitted"
    INHERITED = "inherited"
    DEFAULT = "default"
    EXPLICIT_ON = "explicit_on"
    EXPLICIT_OFF = "explicit_off"
    EXPLICIT_VALUE = "explicit_value"
    INVALID = "invalid"


class EvidenceFreshnessState(str, Enum):
    REUSED_EXISTING = "reused_existing"
    NEWLY_COLLECTED = "newly_collected"
    PARTIALLY_REFRESHED = "partially_refreshed"
    FAILED_REFRESH = "failed_refresh"
    NOT_REFRESHED = "not_refreshed"
    EXPIRED_STALE = "expired_stale"


class EvidenceCategory(str, Enum):
    RAW_TOOL_OUTPUT = "raw_tool_output"
    NORMALIZED_OBSERVATION = "normalized_observation"
    HTTP_RESPONSE_METADATA = "http_response_metadata"
    DNS_RECORD = "dns_record"
    NETWORK_SERVICE_OBSERVATION = "network_service_observation"
    TLS_CERTIFICATE = "tls_certificate"
    CRAWLED_PAGE_METADATA = "crawled_page_metadata"
    JS_EXTRACTION_RESULT = "js_extraction_result"
    API_INVENTORY_EVIDENCE = "api_inventory_evidence"
    TECH_FINGERPRINT_EVIDENCE = "tech_fingerprint_evidence"
    EXTERNAL_PROVIDER_RESPONSE = "external_provider_response"
    HISTORICAL_SNAPSHOT = "historical_snapshot"
    SCREENSHOT = "screenshot"
    VISUAL_FINGERPRINT = "visual_fingerprint"
    OCR_EXTRACTION = "ocr_extraction"
    REPOSITORY_METADATA = "repository_metadata"
    CORRELATION_ASSESSMENT = "correlation_assessment"
    AI_ASSESSMENT = "ai_assessment"
    REPORT_ARTIFACT = "report_artifact"


class IntegrityState(str, Enum):
    VERIFIED = "verified"
    HASH_MISMATCH = "hash_mismatch"
    MISSING = "missing"
    UNREADABLE = "unreadable"
    UNVERIFIED = "unverified"


class RedactionState(str, Enum):
    NOT_REQUIRED = "not_required"
    REDACTED = "redacted"
    UNREDACTED_RESTRICTED = "unredacted_restricted"
    FAILED = "failed"


class ReportType(str, Enum):
    EXECUTIVE_INTELLIGENCE = "executive_intelligence"
    TECHNICAL_RECONNAISSANCE = "technical_reconnaissance"
    INFRASTRUCTURE_INTELLIGENCE = "infrastructure_intelligence"
    WEB_APPLICATION_INTELLIGENCE = "web_application_intelligence"
    API_INTELLIGENCE = "api_intelligence"
    REPOSITORY_METADATA = "repository_metadata"
    HISTORICAL_CHANGE = "historical_change"
    EVIDENCE_AUDIT = "evidence_audit"
    WORKFLOW_EXECUTION = "workflow_execution"


class ReportFormat(str, Enum):
    JSON = "json"
    MARKDOWN = "markdown"
    HTML = "html"
    CSV = "csv"
    BURP_XML = "burp_xml"


class AiTaskType(str, Enum):
    INTELLIGENCE_SUMMARIZATION = "intelligence_summarization"
    DOMAIN_INFRA_EXPLANATION = "domain_infra_explanation"
    TECH_INVENTORY_EXPLANATION = "tech_inventory_explanation"
    HISTORICAL_CHANGE_SUMMARY = "historical_change_summary"
    API_INVENTORY_SUMMARY = "api_inventory_summary"
    VISUAL_INTEL_SUMMARY = "visual_intel_summary"
    REPO_METADATA_SUMMARY = "repo_metadata_summary"
    EVIDENCE_REPORT_DRAFTING = "evidence_report_drafting"
    DUPLICATE_CANDIDATE_REVIEW = "duplicate_candidate_review"
    CORRELATION_EXPLANATION = "correlation_explanation"
    INVESTIGATION_PRIORITIZATION = "investigation_prioritization"
    WORKFLOW_CONFIG_ASSISTANCE = "workflow_config_assistance"
    NATURAL_LANGUAGE_SEARCH = "natural_language_search"
    SUGGESTED_NEXT_STEPS = "suggested_next_steps"


class ResolvedParameterEntry(BaseModel):
    key: str
    value: Any
    origin: ConfigOrigin
    locked: bool = False
    source_layer: str = "system_default"
    reason: str = ""


class UnifiedWorkflowConfig(BaseModel):
    profile: str = "balanced_passive_orchestration"
    enable_domain_discovery: bool = True
    enable_subdomain_enum: bool = True
    enable_dns_intel: bool = True
    enable_ip_asn_intel: bool = True
    enable_certificate_intel: bool = True
    enable_port_discovery: bool = False
    enable_service_detection: bool = False
    enable_tls_inspection: bool = True
    enable_http_probing: bool = True
    enable_crawling: bool = False
    enable_content_discovery: bool = False
    enable_js_analysis: bool = True
    enable_api_discovery: bool = True
    enable_parameter_intel: bool = True
    enable_tech_fingerprinting: bool = True
    enable_waf_cdn_hosting: bool = True
    enable_external_providers: bool = False
    require_external_provider_consent: bool = True
    enable_tech_lifecycle: bool = True
    enable_tool_health_preflight: bool = True
    enable_deduplication: bool = True
    enable_correlation: bool = True
    enable_historical_comparison: bool = True
    enable_graph_projection: bool = True
    enable_repo_intel: bool = True
    enable_visual_intel: bool = True
    enable_ocr: bool = False
    enable_intelligence_synthesis: bool = True
    enable_evidence_indexing: bool = True
    verify_evidence_hashes: bool = True
    enable_local_ai: bool = False
    ai_deterministic_fallback: bool = True
    enable_nl_assistant: bool = True
    ai_require_citation_validation: bool = True
    ai_strip_prompt_injection: bool = True
    auto_generate_report: bool = True
    enable_checkpointing: bool = True
    allow_step_reuse: bool = True
    allow_partial_completion: bool = True
    allow_retry_transient: bool = True
    allow_retry_billable_external: bool = False
    allow_local_harness: bool = False
    dry_run: bool = False
    strict_scope_isolation: bool = True
    audit_all_operations: bool = True
    redact_secrets_and_pii: bool = True
    redact_report_exports: bool = True
    # 5 Locked mandatory safety guards
    forbid_arbitrary_command_exec: bool = True
    enforce_authorized_scope_guard: bool = True
    forbid_cloud_ai_upload_by_default: bool = True
    forbid_unconfirmed_ai_execution: bool = True
    forbid_unverified_vuln_claims: bool = True
    # Resource budgets & numeric settings
    max_concurrent_workflows: int = 2
    max_concurrent_steps: int = 4
    per_tool_concurrency: int = 2
    per_target_concurrency: int = 2
    network_request_budget: int = 250
    request_rate_limit_rps: float = 5.0
    execution_timeout_seconds: int = 1800
    step_timeout_seconds: int = 300
    storage_budget_mb: int = 512
    screenshot_budget: int = 25
    ocr_budget: int = 25
    ai_inference_budget: int = 20
    ai_context_max_tokens: int = 2048
    ai_output_max_tokens: int = 512
    ai_timeout_seconds: int = 15
    external_provider_quota_budget: int = 50
    freshness_ttl_seconds: int = 3600
    retry_backoff_seconds: float = 1.5
    max_retries: int = 2
    local_ai_endpoint: str = "http://127.0.0.1:11434"
    local_ai_model: str = "auto"
    default_report_format: str = "json"
    default_report_type: str = "executive_intelligence"
    resolved_entries: Dict[str, ResolvedParameterEntry] = Field(default_factory=dict)


class RetryPolicySpec(BaseModel):
    max_retries: int = 1
    backoff_seconds: float = 1.0
    externally_billable: bool = False
    allow_retry_billable: bool = False


class WorkflowStepContract(BaseModel):
    step_id: str
    name: str
    capability_id: str
    tool_id: str
    mandatory: bool = False
    enabled: bool = True
    required_inputs: List[str] = Field(default_factory=list)
    optional_inputs: List[str] = Field(default_factory=list)
    required_upstream_outputs: List[str] = Field(default_factory=list)
    depends_on: List[str] = Field(default_factory=list)
    config: Dict[str, Any] = Field(default_factory=dict)
    resource_budget: Dict[str, Any] = Field(default_factory=dict)
    timeout_seconds: int = 300
    retry_policy: RetryPolicySpec = Field(default_factory=RetryPolicySpec)
    failure_policy: str = "continue"  # stop | continue | optional | skip_dependents
    freshness_ttl_seconds: Optional[int] = None
    output_refs: List[str] = Field(default_factory=list)
    evidence_requirements: List[str] = Field(default_factory=list)
    completion_criteria: str = "Step returns valid status and indexed evidence."


class WorkflowTemplateContract(BaseModel):
    template_id: str
    name: str
    description: str
    version: str = STAGE49_VERSION
    category: str
    cloned_from: Optional[str] = None
    is_builtin: bool = True
    supported_target_types: List[str] = Field(default_factory=lambda: ["domain", "ip", "url"])
    steps: List[WorkflowStepContract] = Field(default_factory=list)
    default_config: Dict[str, Any] = Field(default_factory=dict)


class ExecutionPlanWave(BaseModel):
    wave_index: int
    step_ids: List[str]
    parallelizable: bool


class PlannedStepDecision(BaseModel):
    step_id: str
    capability_id: str
    tool_id: str
    scheduled: bool
    reason: str
    freshness_state: EvidenceFreshnessState = EvidenceFreshnessState.NOT_REFRESHED
    depends_on: List[str] = Field(default_factory=list)
    resolved_config: Dict[str, Any] = Field(default_factory=dict)
    reused_evidence_ids: List[str] = Field(default_factory=list)


class WorkflowPlanContract(BaseModel):
    workflow_id: str
    template_id: Optional[str] = None
    target_scope: str
    valid: bool = True
    validation_errors: List[str] = Field(default_factory=list)
    waves: List[ExecutionPlanWave] = Field(default_factory=list)
    step_decisions: List[PlannedStepDecision] = Field(default_factory=list)
    dependency_graph: Dict[str, List[str]] = Field(default_factory=dict)


class WorkflowDefinitionContract(BaseModel):
    workflow_id: str = Field(default_factory=lambda: new_uid("wf49"))
    name: str
    description: str = ""
    version: str = STAGE49_VERSION
    template_id: Optional[str] = None
    workspace_id: str = "default"
    target_scope: str
    config_ref: Optional[str] = None
    priority: int = 5
    resource_budget: Dict[str, Any] = Field(default_factory=dict)
    steps: List[WorkflowStepContract] = Field(default_factory=list)
    execution_plan: Optional[WorkflowPlanContract] = None
    dependency_graph: Dict[str, List[str]] = Field(default_factory=dict)
    selected_capabilities: List[str] = Field(default_factory=list)
    selected_tools: List[str] = Field(default_factory=list)
    status: UnifiedWorkflowStatus = UnifiedWorkflowStatus.DRAFT
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class StepRunContract(BaseModel):
    step_id: str
    capability_id: str
    tool_id: str
    status: UnifiedStepStatus = UnifiedStepStatus.PENDING
    freshness_state: EvidenceFreshnessState = EvidenceFreshnessState.NOT_REFRESHED
    attempts: int = 0
    schedule_reason: str = ""
    skip_or_block_reason: str = ""
    output_refs: Dict[str, Any] = Field(default_factory=dict)
    evidence_ids: List[str] = Field(default_factory=list)
    error_message: Optional[str] = None
    duration_ms: float = 0.0
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class WorkflowCheckpointContract(BaseModel):
    checkpoint_id: str = Field(default_factory=lambda: new_uid("chk"))
    execution_id: str
    workspace_id: str = "default"
    sequence_no: int = 1
    workflow_status: UnifiedWorkflowStatus = UnifiedWorkflowStatus.PAUSED
    completed_step_ids: List[str] = Field(default_factory=list)
    pending_step_ids: List[str] = Field(default_factory=list)
    failed_step_ids: List[str] = Field(default_factory=list)
    accumulated_outputs: Dict[str, Any] = Field(default_factory=dict)
    accumulated_evidence_ids: List[str] = Field(default_factory=list)
    resource_usage: Dict[str, Any] = Field(default_factory=dict)
    saved_at: datetime = Field(default_factory=utc_now)


class WorkflowRunContract(BaseModel):
    execution_id: str = Field(default_factory=lambda: new_uid("wfrun"))
    workflow_id: str
    workflow_name: str
    template_id: Optional[str] = None
    workspace_id: str = "default"
    target_scope: str
    status: UnifiedWorkflowStatus = UnifiedWorkflowStatus.DRAFT
    progress_pct: float = 0.0
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    cancellation_requested: bool = False
    cancellation_confirmed: bool = False
    is_paused: bool = False
    resume_checkpoint_id: Optional[str] = None
    steps: Dict[str, StepRunContract] = Field(default_factory=dict)
    result_refs: Dict[str, Any] = Field(default_factory=dict)
    evidence_ids: List[str] = Field(default_factory=list)
    report_ids: List[str] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    audit_history: List[Dict[str, Any]] = Field(default_factory=list)
    resource_usage: Dict[str, Any] = Field(default_factory=dict)


class UnifiedEvidenceRecord(BaseModel):
    evidence_id: str = Field(default_factory=lambda: new_uid("ev49"))
    workspace_id: str = "default"
    evidence_type: EvidenceCategory
    target_scope: str
    canonical_entity_ref: Optional[str] = None
    observation_ref: Optional[str] = None
    workflow_id: Optional[str] = None
    execution_id: Optional[str] = None
    step_id: Optional[str] = None
    source_tool: str
    source_version: Optional[str] = None
    config_snapshot: Dict[str, Any] = Field(default_factory=dict)
    collected_at: datetime = Field(default_factory=utc_now)
    processed_at: datetime = Field(default_factory=utc_now)
    content_sha256: str
    storage_location: Optional[str] = None
    content_type: str = "application/json"
    size_bytes: int = 0
    provenance: Dict[str, Any] = Field(default_factory=dict)
    provenance_complete: bool = True
    confidence: float = 0.8
    redaction_state: RedactionState = RedactionState.REDACTED
    redactions_applied: int = 0
    integrity_state: IntegrityState = IntegrityState.VERIFIED
    retention_state: str = "active"
    freshness_state: EvidenceFreshnessState = EvidenceFreshnessState.NEWLY_COLLECTED
    related_evidence_ids: List[str] = Field(default_factory=list)
    summary_text: str = ""


class EvidenceTransformationRecord(BaseModel):
    tx_id: str = Field(default_factory=lambda: new_uid("etx"))
    evidence_id: str
    workspace_id: str = "default"
    operation: str
    actor: str = "system"
    before_sha256: Optional[str] = None
    after_sha256: Optional[str] = None
    redactions_applied: int = 0
    detail: str = ""
    recorded_at: datetime = Field(default_factory=utc_now)


class AiProviderStatusContract(BaseModel):
    provider_id: str = "local_ollama"
    provider_type: str = "local_http_and_cli"
    endpoint: str = "http://127.0.0.1:11434"
    available: bool = False
    local_only: bool = True
    models: List[str] = Field(default_factory=list)
    selected_model: Optional[str] = None
    model_version: str = "unavailable"
    context_capacity: int = 0
    supported_inputs: List[str] = Field(default_factory=lambda: ["structured_json", "text"])
    error_state: Optional[str] = None
    detected_at: datetime = Field(default_factory=utc_now)


class AiAssessmentContract(BaseModel):
    assessment_id: str = Field(default_factory=lambda: new_uid("aia"))
    workspace_id: str = "default"
    target_scope: str
    task_type: AiTaskType
    input_entity_ids: List[str] = Field(default_factory=list)
    input_observation_ids: List[str] = Field(default_factory=list)
    input_evidence_ids: List[str] = Field(default_factory=list)
    model_name: str
    model_version: str = "49.1.0"
    prompt_version: str = "49.1.0"
    generated_at: datetime = Field(default_factory=utc_now)
    summary: str = ""
    suggested_relationships: List[Dict[str, Any]] = Field(default_factory=list)
    suggested_classifications: List[Dict[str, Any]] = Field(default_factory=list)
    suggested_next_steps: List[str] = Field(default_factory=list)
    confidence: float = 0.65
    limitations: str = ""
    supporting_evidence_ids: List[str] = Field(default_factory=list)
    rejected_hallucinated_refs: List[str] = Field(default_factory=list)
    prompt_injection_detected: bool = False
    ai_generated: bool = True
    reviewed_state: str = "unreviewed"


class SynthesisBundleContract(BaseModel):
    synthesis_id: str = Field(default_factory=lambda: new_uid("syn"))
    workspace_id: str = "default"
    target_scope: str
    generated_at: datetime = Field(default_factory=utc_now)
    domains_summary: Dict[str, Any] = Field(default_factory=dict)
    infrastructure_summary: Dict[str, Any] = Field(default_factory=dict)
    web_apps_summary: Dict[str, Any] = Field(default_factory=dict)
    api_summary: Dict[str, Any] = Field(default_factory=dict)
    technology_summary: Dict[str, Any] = Field(default_factory=dict)
    hosting_cdn_summary: Dict[str, Any] = Field(default_factory=dict)
    repository_summary: Dict[str, Any] = Field(default_factory=dict)
    visual_summary: Dict[str, Any] = Field(default_factory=dict)
    historical_changes_summary: Dict[str, Any] = Field(default_factory=dict)
    relationship_summary: Dict[str, Any] = Field(default_factory=dict)
    evidence_coverage: Dict[str, Any] = Field(default_factory=dict)
    limitations: List[str] = Field(default_factory=list)
    data_quality: Dict[str, Any] = Field(default_factory=dict)
    conflicts: List[Dict[str, Any]] = Field(default_factory=list)
    stale_items: List[str] = Field(default_factory=list)


class ReportCustomizationContract(BaseModel):
    report_type: ReportType = ReportType.EXECUTIVE_INTELLIGENCE
    output_format: ReportFormat = ReportFormat.JSON
    title: Optional[str] = None
    workspace_id: str = "default"
    target_scope: str = "*"
    workflow_execution_id: Optional[str] = None
    snapshot_id: Optional[str] = None
    include_sections: List[str] = Field(default_factory=list)
    exclude_sections: List[str] = Field(default_factory=list)
    include_screenshots: bool = True
    include_raw_evidence: bool = False
    include_ai_summaries: bool = True
    redaction_profile: str = "strict"
    max_artifact_bytes: int = 5_242_880
    budget_items: int = 500


class UnifiedReportRecord(BaseModel):
    report_id: str = Field(default_factory=lambda: new_uid("rep49"))
    workspace_id: str = "default"
    target_scope: str
    report_type: ReportType
    output_format: ReportFormat
    report_version: str = STAGE49_VERSION
    template_id: Optional[str] = None
    workflow_execution_id: Optional[str] = None
    generated_at: datetime = Field(default_factory=utc_now)
    file_rel_path: str
    content_sha256: str
    size_bytes: int = 0
    included_sections: List[str] = Field(default_factory=list)
    excluded_sections: List[str] = Field(default_factory=list)
    evidence_ids: List[str] = Field(default_factory=list)
    evidence_coverage_pct: float = 100.0
    redacted: bool = True
    integrity_status: IntegrityState = IntegrityState.VERIFIED
    limitations: List[str] = Field(default_factory=list)
