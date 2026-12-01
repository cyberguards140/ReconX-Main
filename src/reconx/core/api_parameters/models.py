"""
ReconX Stage 36 — Canonical Parameter Taxonomy, Provenance & Intelligence Models.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
import hashlib
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class ParameterLocation(str, Enum):
    PATH = "PATH"
    QUERY = "QUERY"
    HEADER = "HEADER"
    COOKIE = "COOKIE"
    REQUEST_BODY = "REQUEST_BODY"
    RESPONSE_BODY = "RESPONSE_BODY"
    FORM_FIELD = "FORM_FIELD"
    GRAPHQL_ARGUMENT = "GRAPHQL_ARGUMENT"
    GRAPHQL_VARIABLE = "GRAPHQL_VARIABLE"
    WEBSOCKET_REFERENCE = "WEBSOCKET_REFERENCE"
    UNKNOWN = "UNKNOWN"


class ParameterStructuralType(str, Enum):
    STRING = "string"
    INTEGER = "integer"
    NUMBER = "number"
    BOOLEAN = "boolean"
    ARRAY = "array"
    OBJECT = "object"
    FILE_BINARY = "file/binary"
    DATE = "date"
    DATE_TIME = "date-time"
    UUID = "uuid"
    URI_URL = "URI/URL"
    EMAIL = "email"
    ENUM = "enum"
    UNKNOWN = "unknown"


class ParameterEvidenceType(str, Enum):
    EXPLICITLY_DOCUMENTED = "explicitly_documented"
    EXPLICITLY_REFERENCED_IN_JS = "explicitly_referenced_in_js"
    EXPLICITLY_PRESENT_IN_URL = "explicitly_present_in_url"
    EXPLICITLY_OBSERVED_IN_HTTP = "explicitly_observed_in_http"
    EXTRACTED_FROM_HTML_FORM = "extracted_from_html_form"
    EXTRACTED_FROM_REQUEST_BODY = "extracted_from_request_body"
    INFERRED_FROM_PATTERN = "inferred_from_pattern"
    IMPORTED_MANUALLY = "imported_manually"
    HISTORICAL_ONLY = "historical_only"
    UNKNOWN_PROVENANCE = "unknown_provenance"


class ParameterRequiredness(str, Enum):
    EXPLICITLY_REQUIRED = "explicitly_required"
    EXPLICITLY_OPTIONAL = "explicitly_optional"
    REQUIRED_BY_INHERITANCE = "required_by_inheritance"
    INFERRED_REQUIRED = "inferred_required"
    INFERRED_OPTIONAL = "inferred_optional"
    UNKNOWN = "unknown"


class SensitivityLabel(str, Enum):
    POTENTIALLY_SENSITIVE = "potentially_sensitive"
    PERSONAL_DATA_CANDIDATE = "personal_data_candidate"
    AUTHENTICATION_RELATED = "authentication_related"
    SESSION_RELATED = "session_related"
    INTERNAL_METADATA_CANDIDATE = "internal_metadata_candidate"
    NO_SENSITIVITY_SIGNAL = "no_sensitivity_signal"
    UNKNOWN = "unknown"


class SemanticCategory(str, Enum):
    PAGINATION = "pagination"
    SORTING = "sorting"
    FILTERING = "filtering"
    SEARCH = "search"
    LOCALE_TIMEZONE = "locale_timezone"
    VERSIONING = "versioning"
    CURSOR_CONTINUATION = "cursor_continuation"
    AUTHENTICATION = "authentication"
    SESSION = "session"
    IDENTIFIER = "identifier"
    CUSTOM = "custom"
    UNKNOWN = "unknown"


class HeaderCookieCategory(str, Enum):
    STANDARD_HTTP = "standard_http"
    APPLICATION_SPECIFIC = "application_specific"
    AUTHENTICATION = "authentication"
    SESSION = "session"
    CONTENT_NEGOTIATION = "content_negotiation"
    CACHING = "caching"
    PROXY = "proxy"
    CUSTOM = "custom"
    UNKNOWN = "unknown"


class ParameterCorrelationClass(str, Enum):
    EXACT_MATCH = "exact_match"
    STRONG_NORMALIZED_MATCH = "strong_normalized_match"
    STRUCTURAL_PATH_MATCH = "structural_path_match"
    ENDPOINT_LEVEL_MATCH = "endpoint_level_match"
    NAME_ONLY_MATCH = "name_only_match"
    TYPE_CONFLICT = "type_conflict"
    LOCATION_CONFLICT = "location_conflict"
    METHOD_CONFLICT = "method_conflict"
    AMBIGUOUS_MATCH = "ambiguous_match"
    NO_MATCH = "no_match"


class ParameterConflictKind(str, Enum):
    DOCUMENTED_UNOBSERVED = "documented_unobserved"
    OBSERVED_UNDOCUMENTED = "observed_undocumented"
    JS_ABSENT_FROM_SPEC = "js_absent_from_spec"
    URL_ABSENT_FROM_JS = "url_absent_from_js"
    TYPE_CONFLICT = "type_conflict"
    REQUIREDNESS_CONFLICT = "requiredness_conflict"
    LOCATION_CONFLICT = "location_conflict"
    HISTORICAL_ONLY = "historical_only"


class ParameterChangeType(str, Enum):
    ADDED = "added"
    REMOVED_FROM_CURRENT_EVIDENCE = "removed_from_current_evidence"
    MODIFIED = "modified"
    RENAMED_CANDIDATE = "renamed_candidate"
    RECLASSIFIED = "reclassified"
    DEPRECATED_IN_DOCS = "deprecated_in_docs"
    NO_LONGER_OBSERVED = "no_longer_observed"
    UNKNOWN_IMPACT = "unknown_impact"


class QueryDecodingPolicy(str, Enum):
    SAFE_UTF8 = "safe_utf8"
    STRICT_SINGLE_PASS = "strict_single_pass"
    RAW_PRESERVE = "raw_preserve"


class UnicodeNormalizationPolicy(str, Enum):
    NFC = "NFC"
    NFKC = "NFKC"
    NONE = "none"


class CaseComparisonPolicy(str, Enum):
    CASE_INSENSITIVE_KEY = "case_insensitive_key"
    CASE_SENSITIVE = "case_sensitive"


class DuplicateHandlingPolicy(str, Enum):
    PRESERVE_ALL_OCCURRENCES = "preserve_all_occurrences"
    FLAG_REPEATED = "flag_repeated"
    DEDUP_IDENTICAL = "dedup_identical"


class ConfigValueSource(str, Enum):
    NOT_PROVIDED = "not_provided"
    EXPLICITLY_OFF = "explicitly_off"
    EXPLICITLY_ON = "explicitly_on"
    INHERITED_DEFAULT = "inherited_default"


class ResolvedFlag(BaseModel):
    model_config = ConfigDict(extra="ignore")

    param_id: str
    value: bool
    source: ConfigValueSource


class ParameterOccurrence(BaseModel):
    model_config = ConfigDict(extra="ignore")

    occurrence_id: str = Field(default_factory=lambda: f"pocc-{uuid.uuid4().hex[:12]}")
    param_key_id: str = ""
    session_id: str = ""
    source_stage: str  # stage34, stage35, stage33, stage25, stage27, stage30, stage24, manual
    source_type: ParameterEvidenceType
    source_location: str
    source_line: Optional[int] = None
    expression_context: Optional[str] = None
    original_encoded_name: str
    decoded_name: str
    has_empty_value: bool = False
    occurrence_index: int = 0
    value_redacted_summary: Optional[str] = None
    confidence: float = 0.7
    observed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ParameterRecord(BaseModel):
    """Canonical parameter record anchored to (application/host, endpoint, method, location, path, name)."""

    model_config = ConfigDict(extra="ignore")

    param_key_id: str = Field(default_factory=lambda: f"prec-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    application: str
    host: str
    endpoint_id: Optional[str] = None
    endpoint_path: str
    http_method: str = "ANY"
    original_name: str
    normalized_name: str
    structural_path: str
    location: ParameterLocation
    original_location: str
    structural_type: ParameterStructuralType = ParameterStructuralType.UNKNOWN
    declared_type: Optional[str] = None
    declared_format: Optional[str] = None
    requiredness: ParameterRequiredness = ParameterRequiredness.UNKNOWN
    evidence_types: List[ParameterEvidenceType] = Field(default_factory=list)
    primary_evidence: ParameterEvidenceType = ParameterEvidenceType.UNKNOWN_PROVENANCE
    confidence: float = 0.5
    sensitivity_label: SensitivityLabel = SensitivityLabel.NO_SENSITIVITY_SIGNAL
    sensitivity_reasons: List[str] = Field(default_factory=list)
    semantic_category: SemanticCategory = SemanticCategory.UNKNOWN
    enum_values: List[Any] = Field(default_factory=list)
    constraints: Dict[str, Any] = Field(default_factory=dict)
    default_value_redacted: Optional[str] = None
    occurrence_count: int = 1
    is_redacted: bool = True
    is_deprecated: bool = False
    api_group: Optional[str] = None
    occurrences: List[ParameterOccurrence] = Field(default_factory=list)
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class QueryStringStructure(BaseModel):
    model_config = ConfigDict(extra="ignore")

    qs_id: str = Field(default_factory=lambda: f"qs-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    param_key_id: str = ""
    endpoint_path: str
    source_url_redacted: str
    raw_encoded_key: str
    normalized_key: str
    notation_style: str = "plain"  # plain, array_brackets, bracket_nested, dot_nested
    separator_used: str = "&"
    occurrence_position: int = 0
    duplicate_count: int = 1
    has_empty_value: bool = False
    associated_page: Optional[str] = None
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class BodyPropertyRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    prop_id: str = Field(default_factory=lambda: f"bodyp-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    param_key_id: str = ""
    spec_id: Optional[str] = None
    operation_id: Optional[str] = None
    content_type: str = "application/json"
    parent_schema: Optional[str] = None
    parent_path: Optional[str] = None
    property_name: str
    structural_path: str
    array_depth: int = 0
    is_additional_properties: bool = False
    composition_origin: str = "direct"  # direct, allOf, oneOf, anyOf, $ref
    declared_type: Optional[str] = None
    declared_format: Optional[str] = None
    requiredness: ParameterRequiredness = ParameterRequiredness.UNKNOWN
    schema_version: Optional[str] = None


class HeaderCookieRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    hc_id: str = Field(default_factory=lambda: f"hc-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    param_key_id: str = ""
    kind: str  # header or cookie
    original_name: str
    normalized_name: str
    category: HeaderCookieCategory = HeaderCookieCategory.UNKNOWN
    cookie_secure: Optional[bool] = None
    cookie_http_only: Optional[bool] = None
    cookie_same_site: Optional[str] = None
    cookie_domain: Optional[str] = None
    cookie_path: Optional[str] = None
    is_redacted: bool = True
    observed_count: int = 1


class GraphQLParamRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    gql_param_id: str = Field(default_factory=lambda: f"gqlp-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    param_key_id: str = ""
    endpoint_url: Optional[str] = None
    operation_type: str = "unknown"
    operation_name: Optional[str] = None
    param_kind: str  # variable or argument
    param_name: str
    declared_type: Optional[str] = None
    is_required: bool = False
    has_default: bool = False
    default_value_redacted: Optional[str] = None
    source_script_url: Optional[str] = None
    source_line: Optional[int] = None


class ParameterCorrelationRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    correlation_id: str = Field(default_factory=lambda: f"pcor-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    endpoint_path: str
    http_method: str
    param_name: str
    classification: ParameterCorrelationClass
    confidence: float = 0.0
    source_stages: List[str] = Field(default_factory=list)
    doc_present: bool = False
    js_present: bool = False
    url_present: bool = False
    http_present: bool = False
    historical_present: bool = False
    candidate_ids: List[str] = Field(default_factory=list)
    reasons: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ParameterConflictRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    conflict_id: str = Field(default_factory=lambda: f"pconf-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    endpoint_path: str
    http_method: str
    param_name: str
    conflict_kind: ParameterConflictKind
    source_a: str
    source_b: str
    detail_a: Optional[str] = None
    detail_b: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SharedParameterGroup(BaseModel):
    model_config = ConfigDict(extra="ignore")

    group_id: str = Field(default_factory=lambda: f"sgrp-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    normalized_name: str
    semantic_category: SemanticCategory = SemanticCategory.CUSTOM
    endpoint_count: int = 1
    application_count: int = 1
    endpoints: List[str] = Field(default_factory=list)
    api_groups: List[str] = Field(default_factory=list)
    locations: List[str] = Field(default_factory=list)
    evidence_confidence: float = 0.7


class ParameterSourceRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    source_id: str = Field(default_factory=lambda: f"psrc-{uuid.uuid4().hex[:12]}")
    session_id: str = ""
    source_stage: str
    source_ref: str
    records_extracted: int = 0
    status: str = "ingested"
    error_message: Optional[str] = None
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ParameterSnapshot(BaseModel):
    model_config = ConfigDict(extra="ignore")

    snapshot_id: str = Field(default_factory=lambda: f"psnap-{uuid.uuid4().hex[:12]}")
    session_id: str
    target: str
    canonical_key: str
    content_sha256: str
    total_parameters: int = 0
    digest: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ParameterChangeRecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    change_id: str = Field(default_factory=lambda: f"pchg-{uuid.uuid4().hex[:12]}")
    baseline_snapshot_id: str
    current_snapshot_id: str
    target: str
    param_identity: str
    change_type: ParameterChangeType
    field_changed: str
    before_summary: Optional[str] = None
    after_summary: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ParameterDiffReport(BaseModel):
    model_config = ConfigDict(extra="ignore")

    baseline_snapshot_id: str
    current_snapshot_id: str
    target: str
    total_changes: int = 0
    added_count: int = 0
    no_longer_observed_count: int = 0
    modified_count: int = 0
    renamed_candidate_count: int = 0
    reclassified_count: int = 0
    deprecated_count: int = 0
    changes: List[ParameterChangeRecord] = Field(default_factory=list)
    computed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ParameterConfig(BaseModel):
    """Tri-state Stage 36 configuration with mandatory redaction safeguards."""

    model_config = ConfigDict(extra="ignore")

    profile: str = "passive_standard"
    # Boolean parameters (None -> profile / default)
    enable_parameter_intelligence: Optional[bool] = None
    enable_query_string_extraction: Optional[bool] = None
    enable_js_parameter_extraction: Optional[bool] = None
    enable_spec_parameter_extraction: Optional[bool] = None
    enable_html_form_extraction: Optional[bool] = None
    enable_http_metadata_correlation: Optional[bool] = None
    enable_graphql_extraction: Optional[bool] = None
    enable_historical_ingestion: Optional[bool] = None
    enable_array_notation: Optional[bool] = None
    enable_nested_key_notation: Optional[bool] = None
    enable_sensitivity_classification: Optional[bool] = None
    enable_type_normalization: Optional[bool] = None
    enable_requiredness_inference: Optional[bool] = None
    enable_unknown_classification: Optional[bool] = None
    enable_method_matching: Optional[bool] = None
    enable_location_matching: Optional[bool] = None
    enable_structural_path_matching: Optional[bool] = None
    enable_type_conflict_detection: Optional[bool] = None
    enable_ambiguity_preservation: Optional[bool] = None
    enable_history_comparison: Optional[bool] = None
    enable_snapshot_creation: Optional[bool] = None
    enable_renamed_candidate_detection: Optional[bool] = None
    # Output toggles (never control mandatory secret redaction)
    include_provenance: Optional[bool] = None
    include_source_locations: Optional[bool] = None
    include_confidence: Optional[bool] = None
    include_change_history: Optional[bool] = None
    # Non-overridable mandatory security invariant flags
    redact_query_values: Optional[bool] = None
    redact_header_values: Optional[bool] = None
    redact_cookie_values: Optional[bool] = None
    redact_example_values: Optional[bool] = None
    redact_body_examples: Optional[bool] = None
    # Policies & Scalar Bounds
    query_decoding_policy: QueryDecodingPolicy = QueryDecodingPolicy.SAFE_UTF8
    unicode_normalization_policy: UnicodeNormalizationPolicy = UnicodeNormalizationPolicy.NFC
    case_comparison_policy: CaseComparisonPolicy = CaseComparisonPolicy.CASE_INSENSITIVE_KEY
    duplicate_handling_policy: DuplicateHandlingPolicy = DuplicateHandlingPolicy.PRESERVE_ALL_OCCURRENCES
    max_structural_path_depth: int = Field(default=16, ge=2, le=64)
    max_parameters_per_endpoint: int = Field(default=250, ge=10, le=5000)
    max_occurrences_per_document: int = Field(default=5000, ge=50, le=50000)
    min_confidence_threshold: float = Field(default=0.25, ge=0.0, le=1.0)
    history_retention_limit: int = Field(default=50, ge=1, le=1000)
    custom_sensitive_names: List[str] = Field(default_factory=list)
    resolved_flags: Dict[str, ResolvedFlag] = Field(default_factory=dict)


class ParameterSession(BaseModel):
    model_config = ConfigDict(extra="ignore")

    session_id: str = Field(default_factory=lambda: f"psess-{hashlib.sha256(uuid.uuid4().bytes).hexdigest()[:12]}")
    target: str
    profile: str = "passive_standard"
    status: str = "completed"
    parameters: List[ParameterRecord] = Field(default_factory=list)
    query_structures: List[QueryStringStructure] = Field(default_factory=list)
    body_properties: List[BodyPropertyRecord] = Field(default_factory=list)
    header_cookies: List[HeaderCookieRecord] = Field(default_factory=list)
    graphql_params: List[GraphQLParamRecord] = Field(default_factory=list)
    correlations: List[ParameterCorrelationRecord] = Field(default_factory=list)
    conflicts: List[ParameterConflictRecord] = Field(default_factory=list)
    shared_groups: List[SharedParameterGroup] = Field(default_factory=list)
    sources: List[ParameterSourceRecord] = Field(default_factory=list)
    snapshots: List[ParameterSnapshot] = Field(default_factory=list)
    config: ParameterConfig = Field(default_factory=ParameterConfig)
    warnings: List[str] = Field(default_factory=list)
    cancelled: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = Field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def summary_counts(self) -> Dict[str, int]:
        return {
            "total_parameters": len(self.parameters),
            "total_occurrences": sum(p.occurrence_count for p in self.parameters),
            "query_string_count": len(self.query_structures),
            "body_property_count": len(self.body_properties),
            "header_cookie_count": len(self.header_cookies),
            "graphql_param_count": len(self.graphql_params),
            "sensitive_candidates_count": sum(
                1 for p in self.parameters
                if p.sensitivity_label not in (SensitivityLabel.NO_SENSITIVITY_SIGNAL, SensitivityLabel.UNKNOWN)
            ),
            "conflict_count": len(self.conflicts),
            "shared_group_count": len(self.shared_groups),
        }
