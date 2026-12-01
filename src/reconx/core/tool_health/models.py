"""
ReconX Stage 42 — External Tool Health, Compatibility, Version & Update Intelligence Models.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, Field


def _uid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ToolCategory(str, Enum):
    DOMAIN_DISCOVERY = "domain_discovery"
    DNS_INTELLIGENCE = "dns_intelligence"
    IP_ASN_NETWORK = "ip_asn_network"
    PORT_SCANNING = "port_scanning"
    SERVICE_IDENTIFICATION = "service_identification"
    TLS_CERTIFICATE = "tls_certificate"
    HTTP_WEB = "http_web"
    CRAWLING_URL = "crawling_url"
    CONTENT_DISCOVERY = "content_discovery"
    JS_FRONTEND = "js_frontend"
    API_SCHEMA = "api_schema"
    TECH_FINGERPRINTING = "tech_fingerprinting"
    WAF_CDN_HOSTING = "waf_cdn_hosting"
    EXTERNAL_PROVIDER = "external_provider"
    REPOSITORY_METADATA = "repository_metadata"
    REPORTING_EVIDENCE = "reporting_evidence"
    SUPPORTING_UTILITY = "supporting_utility"


class ToolType(str, Enum):
    EXTERNAL_BINARY = "external_binary"
    PYTHON_CLI = "python_cli"
    EXTERNAL_PROVIDER = "external_provider"
    NATIVE_BUILTIN = "native_builtin"
    SUPPORTING_UTILITY = "supporting_utility"
    RETIRED_TOOL = "retired_tool"


class ToolHealthState(str, Enum):
    HEALTHY = "healthy"
    INSTALLED = "installed"
    AVAILABLE_NOT_VERIFIED = "available_not_verified"
    MISSING = "missing"
    NOT_EXECUTABLE = "not_executable"
    PERMISSION_DENIED = "permission_denied"
    VERSION_DETECTION_FAILED = "version_detection_failed"
    INCOMPATIBLE_VERSION = "incompatible_version"
    UNSUPPORTED_VERSION = "unsupported_version"
    OUTDATED = "outdated"
    DEPENDENCY_MISSING = "dependency_missing"
    CONFIG_INVALID = "config_invalid"
    ADAPTER_UNAVAILABLE = "adapter_unavailable"
    PROVIDER_UNAVAILABLE = "provider_unavailable"
    AUTH_REQUIRED = "auth_required"
    AUTH_FAILED = "auth_failed"
    RATE_LIMITED = "rate_limited"
    TEMPORARILY_UNAVAILABLE = "temporarily_unavailable"
    EXECUTION_FAILED = "execution_failed"
    DISABLED_BY_USER = "disabled_by_user"
    DISABLED_BY_POLICY = "disabled_by_policy"
    UNKNOWN = "unknown"


class HealthDimensionName(str, Enum):
    INSTALLATION = "installation"
    EXECUTABLE = "executable"
    VERSION_DETECTION = "version_detection"
    VERSION_COMPATIBILITY = "version_compatibility"
    DEPENDENCY = "dependency"
    CONFIGURATION = "configuration"
    ADAPTER = "adapter"
    PROVIDER_CONNECTIVITY = "provider_connectivity"
    AUTHENTICATION = "authentication"
    EXECUTION = "execution"
    LIFECYCLE = "lifecycle"
    USER_ENABLED = "user_enabled"


class CompatibilityState(str, Enum):
    FULLY_COMPATIBLE_TESTED = "fully_compatible_tested"
    COMPATIBLE_UNTESTED_RECENT = "compatible_untested_recent"
    PARTIALLY_COMPATIBLE = "partially_compatible"
    COMPATIBILITY_UNKNOWN = "compatibility_unknown"
    INCOMPATIBLE = "incompatible"
    UNSUPPORTED = "unsupported"
    DEPRECATED_ADAPTER = "deprecated_adapter"


class UpdateAvailabilityState(str, Enum):
    UP_TO_DATE = "up_to_date"
    UPDATE_AVAILABLE = "update_available"
    MAJOR_UPDATE_AVAILABLE = "major_update_available"
    SECURITY_MAINTAINED_AVAILABLE = "security_maintained_available"
    LATEST_UNAVAILABLE = "latest_unavailable"
    UPDATE_CHECK_FAILED = "update_check_failed"
    VERSION_UNKNOWN = "version_unknown"
    UNSUPPORTED_RELEASE = "unsupported_release"
    CONFLICTING_UPDATE_INFO = "conflicting_update_info"


class HealthChangeType(str, Enum):
    TOOL_NEWLY_DISCOVERED = "tool_newly_discovered"
    TOOL_NO_LOWER_DISCOVERABLE = "tool_no_longer_discoverable"
    EXECUTABLE_PATH_CHANGED = "executable_path_changed"
    VERSION_CHANGED = "version_changed"
    VERSION_DETECTION_FAILED = "version_detection_failed"
    BECAME_INCOMPATIBLE = "became_incompatible"
    BECAME_COMPATIBLE = "became_compatible"
    DEPENDENCY_UNAVAILABLE = "dependency_unavailable"
    CONFIGURATION_CHANGED = "configuration_changed"
    ADAPTER_REGISTRATION_CHANGED = "adapter_registration_changed"
    PROVIDER_UNAVAILABLE = "provider_unavailable"
    AUTH_STATE_CHANGED = "auth_state_changed"
    UPDATE_AVAILABLE = "update_available"
    BECAME_UNSUPPORTED = "became_unsupported"
    HEALTH_CHECK_CHANGED = "health_check_changed"


class ConfigValueSource(str, Enum):
    NOT_PROVIDED = "not_provided"
    EXPLICITLY_OFF = "explicitly_off"
    EXPLICITLY_ON = "explicitly_on"
    INHERITED_DEFAULT = "inherited_default"


class ResolvedConfigFlag(BaseModel):
    param_id: str
    value: Any
    source: ConfigValueSource
    note: Optional[str] = None


class ToolCatalogEntry(BaseModel):
    tool_id: str
    display_name: str
    category: ToolCategory
    tool_type: ToolType
    vendor: str
    official_website: str = ""
    documentation_url: str = ""
    source_repo: Optional[str] = None
    install_method: str = "manual"
    install_guidance: str = ""
    executable_name: Optional[str] = None
    expected_paths: List[str] = Field(default_factory=list)
    version_flags: List[str] = Field(default_factory=lambda: ["--version"])
    version_regex: str = r"(\d+\.\d+(?:\.\d+)?)"
    identity_marker: Optional[str] = None
    not_identity_marker: Optional[str] = None
    version_detection_method: str = "cli_version_flag"
    diagnostic_args: List[str] = Field(default_factory=lambda: ["--help"])
    adapter_id: Optional[str] = None
    adapter_implemented: bool = False
    parameter_registry_id: Optional[str] = None
    required_dependencies: List[str] = Field(default_factory=list)
    optional_dependencies: List[str] = Field(default_factory=list)
    supported_platforms: List[str] = Field(default_factory=lambda: ["linux", "darwin", "windows"])
    supported_capabilities: List[str] = Field(default_factory=list)
    min_supported_version: Optional[str] = None
    max_tested_version: Optional[str] = None
    known_incompatible_versions: List[str] = Field(default_factory=list)
    deprecated_args: Dict[str, str] = Field(default_factory=dict)
    changed_args: Dict[str, str] = Field(default_factory=dict)
    changed_output_notes: Optional[str] = None
    release_source_type: Optional[str] = None
    release_identifier: Optional[str] = None
    lifecycle_product_id: Optional[str] = None
    retired: bool = False
    policy_disabled_reason: Optional[str] = None
    registration_status: str = "registered"


class CandidateExecutableRecord(BaseModel):
    cand_id: str = Field(default_factory=lambda: _uid("cand"))
    session_id: str = ""
    tool_id: str
    binary_name: str
    resolved_path: str
    symlink_target: Optional[str] = None
    discovery_method: str
    exists_flag: bool = True
    is_regular_file: bool = True
    permissions_octal: Optional[str] = None
    executable_flag: bool = False
    file_size_bytes: Optional[int] = None
    sha256_prefix: Optional[str] = None
    mtime_iso: Optional[str] = None
    is_selected: bool = False
    identity_verified: bool = True
    rejection_reason: Optional[str] = None
    discovered_at: datetime = Field(default_factory=_now)


class ToolVersionObservation(BaseModel):
    obs_id: str = Field(default_factory=lambda: _uid("ver"))
    session_id: str = ""
    tool_id: str
    executable_path: Optional[str] = None
    detection_method: str
    raw_output: Optional[str] = None
    normalized_version: Optional[str] = None
    version_scheme: str = "unknown"
    major: Optional[int] = None
    minor: Optional[int] = None
    patch: Optional[int] = None
    build_id: Optional[str] = None
    release_channel: str = "unknown"
    confidence: float = 0.0
    identity_verified: bool = True
    error_output: Optional[str] = None
    detected_at: datetime = Field(default_factory=_now)


class HealthDimensionRecord(BaseModel):
    dim_id: str = Field(default_factory=lambda: _uid("dim"))
    session_id: str = ""
    tool_id: str
    dimension_name: HealthDimensionName
    status: str
    passed: bool = False
    severity: str = "info"
    summary: str
    details: Dict[str, Any] = Field(default_factory=dict)
    evaluated_at: datetime = Field(default_factory=_now)


class FunctionalHealthCheckRecord(BaseModel):
    check_id: str = Field(default_factory=lambda: _uid("chk"))
    session_id: str = ""
    tool_id: str
    check_category: str
    command_or_op: str
    args: List[str] = Field(default_factory=list)
    timeout_seconds: float = 2.5
    expected_exit_code: Optional[int] = 0
    actual_exit_code: Optional[int] = None
    passed: bool = False
    status: str = "fail"
    duration_ms: float = 0.0
    error_details: Optional[str] = None
    evidence_ref: Optional[str] = None
    executed_at: datetime = Field(default_factory=_now)


class ParameterCompatIssue(BaseModel):
    param_id: str
    issue_kind: str
    message: str
    min_version: Optional[str] = None
    max_version: Optional[str] = None


class CompatibilityPolicyRecord(BaseModel):
    policy_id: str = Field(default_factory=lambda: _uid("cpol"))
    tool_id: str
    adapter_id: Optional[str] = None
    adapter_version: str = "4.2.0"
    min_supported_version: Optional[str] = None
    max_tested_version: Optional[str] = None
    known_incompatible_versions: List[str] = Field(default_factory=list)
    deprecated_args: Dict[str, str] = Field(default_factory=dict)
    changed_args: Dict[str, str] = Field(default_factory=dict)
    release_notes_ref: Optional[str] = None


class AdapterCompatibilityReport(BaseModel):
    compat_id: str = Field(default_factory=lambda: _uid("cmp"))
    session_id: str = ""
    tool_id: str
    adapter_id: Optional[str] = None
    installed_version: Optional[str] = None
    compatibility_state: CompatibilityState = CompatibilityState.COMPATIBILITY_UNKNOWN
    incompatible_args: List[ParameterCompatIssue] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    explanation: str = ""
    checked_at: datetime = Field(default_factory=_now)


class CapabilityStateRecord(BaseModel):
    cap_rec_id: str = Field(default_factory=lambda: _uid("cap"))
    session_id: str = ""
    tool_id: str
    capability_id: str
    tool_supports: bool = True
    adapter_implements: bool = False
    registered: bool = True
    configured: bool = False
    tested: bool = False
    currently_executable: bool = False
    min_version: Optional[str] = None
    notes: Optional[str] = None


class DependencyHealthRecord(BaseModel):
    dep_rec_id: str = Field(default_factory=lambda: _uid("dep"))
    session_id: str = ""
    dep_id: str
    name: str
    dep_type: str
    required_flag: bool = True
    expected_version: Optional[str] = None
    detected_version: Optional[str] = None
    compatibility_state: str = "unknown"
    detection_method: str = "python_importlib"
    related_tools: List[str] = Field(default_factory=list)
    remediation_guidance: Optional[str] = None
    docs_url: Optional[str] = None
    checked_at: datetime = Field(default_factory=_now)


class UpdateAdvisoryRecord(BaseModel):
    upd_id: str = Field(default_factory=lambda: _uid("upd"))
    session_id: str = ""
    tool_id: str
    installed_version: Optional[str] = None
    latest_known_version: Optional[str] = None
    latest_stable_version: Optional[str] = None
    latest_supported_version: Optional[str] = None
    release_channel: str = "stable"
    update_state: UpdateAvailabilityState = UpdateAvailabilityState.LATEST_UNAVAILABLE
    lifecycle_status: str = "unknown"
    source_name: Optional[str] = None
    release_url: Optional[str] = None
    release_date: Optional[str] = None
    advisory_summary: Optional[str] = None
    breaking_changes: Optional[str] = None
    manual_guidance: Optional[str] = None
    target_vuln_assessed: bool = False
    checked_at: datetime = Field(default_factory=_now)


class ProviderHealthRecord(BaseModel):
    prov_rec_id: str = Field(default_factory=lambda: _uid("prvh"))
    session_id: str = ""
    provider_id: str
    display_name: str
    category: str
    base_url: Optional[str] = None
    enabled: bool = True
    connectivity_state: str = "unknown"
    auth_state: str = "not_required"
    rate_limit_state: str = "ok"
    quota_remaining: Optional[int] = None
    latency_ms: Optional[float] = None
    api_version: Optional[str] = None
    error_category: Optional[str] = None
    retry_eligible: bool = True
    last_success_at: Optional[str] = None
    last_failure_at: Optional[str] = None
    checked_at: datetime = Field(default_factory=_now)


class HealthChangeRecord(BaseModel):
    change_id: str = Field(default_factory=lambda: _uid("hchg"))
    baseline_session_id: str
    current_session_id: str
    tool_id: str
    change_type: HealthChangeType
    field_changed: str
    before_summary: Optional[str] = None
    after_summary: Optional[str] = None
    distinction_note: Optional[str] = None
    detected_at: datetime = Field(default_factory=_now)


class DiagnosticEvidenceRecord(BaseModel):
    ev_id: str = Field(default_factory=lambda: _uid("ev"))
    session_id: str = ""
    tool_id: str
    evidence_kind: str
    truncated_flag: bool = False
    redacted_flag: bool = True
    byte_length: int = 0
    content_excerpt: str = ""
    sha256_hex: str
    captured_at: datetime = Field(default_factory=_now)


class ToolHealthSummaryRecord(BaseModel):
    record_id: str = Field(default_factory=lambda: _uid("thr"))
    session_id: str = ""
    tool_id: str
    display_name: str
    category: ToolCategory
    tool_type: ToolType
    vendor: str
    overall_health: ToolHealthState
    execution_readiness: str
    compatibility_state: CompatibilityState
    update_state: UpdateAvailabilityState
    lifecycle_status: str = "unknown"
    selected_executable_path: Optional[str] = None
    candidate_count: int = 0
    detected_version: Optional[str] = None
    latest_known_version: Optional[str] = None
    user_enabled: bool = True
    retired: bool = False
    explanation: str = ""
    remediation_guidance: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    checked_at: datetime = Field(default_factory=_now)


class ToolHealthConfig(BaseModel):
    profile: str = "quick_local_health"
    enable_tool_health: bool = True
    include_binary_tools: bool = True
    include_network_utilities: bool = True
    include_supporting_utilities: bool = True
    include_external_providers: bool = True
    include_retired_tools: bool = True
    enable_multi_version_discovery: bool = True
    prefer_custom_then_path: bool = True
    require_executable_identity: bool = True
    allow_ambiguous_executable: bool = False
    enable_version_detection: bool = True
    enable_functional_checks: bool = True
    enable_adapter_compatibility: bool = True
    enable_parameter_version_checks: bool = True
    enable_capability_matrix: bool = True
    enable_dependency_audit: bool = True
    enable_provider_health_check: bool = True
    probe_external_provider_live: bool = False
    enable_update_intelligence: bool = False
    confirm_external_release_lookup: bool = False
    enable_advisory_collection: bool = True
    enable_lifecycle_context: bool = True
    enable_history_tracking: bool = True
    preserve_temporary_failures: bool = True
    strict_compatibility_gate: bool = False
    block_incompatible_execution: bool = True
    respect_check_cache: bool = True
    enable_cancellation: bool = True
    # Locked Mandatory Stage 42 Safety Guards
    forbid_auto_update_or_install: bool = True
    forbid_arbitrary_command_exec: bool = True
    validate_executable_paths: bool = True
    redact_credentials_and_env: bool = True
    validate_provider_urls_ssrf: bool = True
    # Exports
    output_json: bool = True
    output_markdown: bool = True
    output_html: bool = True
    include_remediation: bool = True
    include_evidence: bool = True
    # Non-boolean filters & operational bounds
    selected_tool_ids: Optional[str] = None
    selected_categories: Optional[str] = None
    platform_filter: Optional[str] = None
    release_channel_filter: str = "stable"
    dependency_policy: str = "warn_optional_block_required"
    custom_discovery_paths: Optional[str] = None
    path_resolution_policy: str = "configured_then_go_then_path"
    check_timeout_seconds: float = 3.0
    check_interval_seconds: int = 3600
    cache_retention_seconds: int = 3600
    max_concurrency: int = 4
    retry_count: int = 1
    max_output_bytes: int = 16384
    resolved_flags: Dict[str, ResolvedConfigFlag] = Field(default_factory=dict)


class ToolHealthDiffReport(BaseModel):
    baseline_session_id: str
    current_session_id: str
    total_changes: int = 0
    newly_discovered_count: int = 0
    no_longer_discoverable_count: int = 0
    version_changed_count: int = 0
    compatibility_changed_count: int = 0
    update_available_count: int = 0
    changes: List[HealthChangeRecord] = Field(default_factory=list)


class ToolHealthSession(BaseModel):
    session_id: str = Field(default_factory=lambda: _uid("th"))
    profile: str = "quick_local_health"
    status: str = "completed"
    cancelled: bool = False
    dry_run: bool = False
    config: ToolHealthConfig = Field(default_factory=ToolHealthConfig)
    tools: List[ToolHealthSummaryRecord] = Field(default_factory=list)
    candidates: List[CandidateExecutableRecord] = Field(default_factory=list)
    versions: List[ToolVersionObservation] = Field(default_factory=list)
    dimensions: List[HealthDimensionRecord] = Field(default_factory=list)
    checks: List[FunctionalHealthCheckRecord] = Field(default_factory=list)
    compatibility_reports: List[AdapterCompatibilityReport] = Field(default_factory=list)
    capabilities: List[CapabilityStateRecord] = Field(default_factory=list)
    dependencies: List[DependencyHealthRecord] = Field(default_factory=list)
    updates: List[UpdateAdvisoryRecord] = Field(default_factory=list)
    providers: List[ProviderHealthRecord] = Field(default_factory=list)
    changes: List[HealthChangeRecord] = Field(default_factory=list)
    evidence: List[DiagnosticEvidenceRecord] = Field(default_factory=list)
    metrics: Dict[str, Any] = Field(default_factory=dict)
    warnings: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_now)
    completed_at: Optional[datetime] = Field(default_factory=_now)
