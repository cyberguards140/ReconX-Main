"""
ReconX Stage 48 — Visual Intelligence, Screenshot Analysis, Brand & Content Classification Models.

Strictly separates:
1. VisualArtifact (content-addressed image binary metadata & integrity hash)
2. VisualCaptureRecord (URL, scope, snapshot/app context, rendering engine & status)
3. VisualFingerprint (pHash/dHash/aHash, histogram, palette & structural layout vector)
4. PageClassificationResult (25+ categories, supporting/contradictory evidence, alternatives)
5. OcrExtractionResult (optional OCR vs DOM-text fallback vs unavailable, redacted)
6. BrandIndicatorResult (conservative unverified indicator, never claims ownership alone)
7. VisualSimilarityCluster (explainable grouped captures keeping canonical identities distinct)
8. VisualComparisonResult & Change Events (Stage 45 temporal comparison & env mismatch guards)
9. VisualCorrelationOrAiRecord (deterministic Stage 43/44/46 links vs clearly labeled optional local AI)
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, Field

VISUAL_INTEL_VERSION = "48.1.0"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_uid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


class CaptureStatus(str, Enum):
    CAPTURED = "captured"
    DEDUP_REUSED = "dedup_reused"
    TIMEOUT = "timeout"
    BLOCKED_SCOPE = "blocked_scope"
    BLOCKED_SSRF = "blocked_ssrf"
    REDIRECT_BLOCKED = "redirect_blocked"
    RENDER_ERROR = "render_error"
    CANCELLED = "cancelled"
    BUDGET_EXCEEDED = "budget_exceeded"
    UNSUPPORTED_CONTENT = "unsupported_content"


class CaptureMode(str, Enum):
    VIEWPORT = "viewport"
    FULL_PAGE = "full_page"
    FIXTURE_IMAGE = "fixture_image"
    HTML_RENDER = "html_render"


class WaitStrategy(str, Enum):
    LOAD = "load"
    DOMCONTENTLOADED = "domcontentloaded"
    NETWORKIDLE = "networkidle"


class SimilarityLevel(str, Enum):
    EXACT_MATCH = "exact_match"
    VERY_HIGH_SIMILARITY = "very_high_similarity"
    HIGH_SIMILARITY = "high_similarity"
    MODERATE_SIMILARITY = "moderate_similarity"
    LOW_SIMILARITY = "low_similarity"
    SIGNIFICANT_DIFFERENCE = "significant_difference"
    NOT_COMPARABLE = "not_comparable"


class VisualChangeType(str, Enum):
    UNCHANGED = "unchanged"
    MINOR_VISUAL_CHANGE = "minor_visual_change"
    SIGNIFICANT_VISUAL_CHANGE = "significant_visual_change"
    LAYOUT_CHANGE = "layout_change"
    VISIBLE_TEXT_CHANGE = "visible_text_change"
    RENDERING_ENVIRONMENT_DIFF = "rendering_environment_diff"
    INCOMPLETE_CAPTURE = "incomplete_capture"
    NOT_COMPARABLE = "not_comparable"
    NO_LONGER_OBSERVED = "no_longer_observed"
    REAPPEARED = "reappeared"


class PageCategory(str, Enum):
    LANDING_PAGE = "landing_page"
    CORPORATE_WEBSITE = "corporate_website"
    PRODUCT_WEBSITE = "product_website"
    LOGIN_PAGE = "login_page"
    REGISTRATION_PAGE = "registration_page"
    AUTHENTICATION_PORTAL = "authentication_portal"
    ADMINISTRATIVE_INTERFACE = "administrative_interface"
    DASHBOARD = "dashboard"
    DOCUMENTATION = "documentation"
    API_DOCUMENTATION = "api_documentation"
    DEVELOPER_PORTAL = "developer_portal"
    SUPPORT_PORTAL = "support_portal"
    BLOG = "blog"
    ECOMMERCE_PAGE = "ecommerce_page"
    SEARCH_PAGE = "search_page"
    STATUS_PAGE = "status_page"
    ERROR_PAGE = "error_page"
    MAINTENANCE_PAGE = "maintenance_page"
    DEFAULT_SERVER_PAGE = "default_server_page"
    WEBMAIL_INTERFACE = "webmail_interface"
    VPN_PORTAL = "vpn_portal"
    REMOTE_ACCESS_PORTAL = "remote_access_portal"
    NETWORK_APPLIANCE_INTERFACE = "network_appliance_interface"
    CLOUD_MANAGEMENT_INTERFACE = "cloud_management_interface"
    UNKNOWN = "unknown"


class InterfaceSubtype(str, Enum):
    NONE = "none"
    LOGIN_INTERFACE = "login_interface"
    REGISTRATION_INTERFACE = "registration_interface"
    PASSWORD_RESET_INTERFACE = "password_reset_interface"
    MFA_INTERFACE = "mfa_interface"
    ADMIN_DASHBOARD = "admin_dashboard"
    USER_DASHBOARD = "user_dashboard"
    CLOUD_CONTROL_PANEL = "cloud_control_panel"
    NETWORK_MANAGEMENT_PORTAL = "network_management_portal"
    WEBMAIL = "webmail"
    REMOTE_ACCESS_PORTAL = "remote_access_portal"


class EvidenceKind(str, Enum):
    DIRECTLY_OBSERVED = "directly_observed"
    DERIVED = "derived"
    INFERRED = "inferred"
    AI_SUGGESTED = "ai_suggested"
    CONFLICTING = "conflicting"


class VisualArtifact(BaseModel):
    artifact_id: str = Field(default_factory=lambda: new_uid("vart"))
    workspace_id: str = "default"
    content_sha256: str
    storage_rel_path: str
    thumb_rel_path: Optional[str] = None
    image_format: str = "png"
    width: int = 0
    height: int = 0
    file_size_bytes: int = 0
    is_valid: bool = True
    integrity_status: str = "verified"
    created_at: datetime = Field(default_factory=utc_now)


class VisualCaptureRecord(BaseModel):
    capture_id: str = Field(default_factory=lambda: new_uid("vcap"))
    workspace_id: str = "default"
    target_scope: str = "default"
    canonical_page_id: Optional[str] = None
    application_id: Optional[str] = None
    snapshot_id: Optional[str] = None
    execution_id: Optional[str] = None
    url: str
    final_url: Optional[str] = None
    artifact_id: Optional[str] = None
    capture_status: CaptureStatus = CaptureStatus.CAPTURED
    capture_mode: CaptureMode = CaptureMode.VIEWPORT
    rendering_engine: str = "chromium_headless"
    engine_version: Optional[str] = None
    viewport_width: int = 1280
    viewport_height: int = 720
    device_scale_factor: float = 1.0
    full_page: bool = False
    http_status: Optional[int] = None
    page_title: Optional[str] = None
    error_message: Optional[str] = None
    evidence_ref: Optional[str] = None
    provenance: Dict[str, Any] = Field(default_factory=dict)
    captured_at: datetime = Field(default_factory=utc_now)


class VisualFingerprint(BaseModel):
    fp_id: str = Field(default_factory=lambda: new_uid("vfp"))
    capture_id: str
    artifact_id: str
    workspace_id: str = "default"
    algorithm_name: str = "reconx_perceptual_v1"
    algorithm_version: str = VISUAL_INTEL_VERSION
    phash_hex: str
    dhash_hex: str
    ahash_hex: str
    histogram: List[float] = Field(default_factory=list)
    dominant_colors: List[str] = Field(default_factory=list)
    layout_signature: Dict[str, Any] = Field(default_factory=dict)
    params: Dict[str, Any] = Field(default_factory=dict)
    generation_ms: float = 0.0
    created_at: datetime = Field(default_factory=utc_now)


class PageClassificationResult(BaseModel):
    cls_id: str = Field(default_factory=lambda: new_uid("vcls"))
    capture_id: str
    workspace_id: str = "default"
    target_scope: str = "default"
    primary_category: PageCategory = PageCategory.UNKNOWN
    interface_subtype: InterfaceSubtype = InterfaceSubtype.NONE
    alternatives: List[Dict[str, Any]] = Field(default_factory=list)
    supporting_signals: List[str] = Field(default_factory=list)
    contradictory_signals: List[str] = Field(default_factory=list)
    rules_matched: List[str] = Field(default_factory=list)
    confidence_score: float = 0.5
    rule_version: str = VISUAL_INTEL_VERSION
    review_state: str = "unreviewed"
    evidence_refs: List[str] = Field(default_factory=list)
    classified_at: datetime = Field(default_factory=utc_now)


class OcrExtractionResult(BaseModel):
    ocr_id: str = Field(default_factory=lambda: new_uid("vocr"))
    capture_id: str
    workspace_id: str = "default"
    engine_name: str = "none"
    engine_version: Optional[str] = None
    source_mode: str = "unavailable"  # ocr | dom_text_fallback | unavailable
    extracted_text_redacted: str = ""
    boxes: List[Dict[str, Any]] = Field(default_factory=list)
    detected_language: Optional[str] = None
    confidence_score: float = 0.0
    truncated: bool = False
    redactions_applied: int = 0
    extracted_at: datetime = Field(default_factory=utc_now)


class BrandIndicatorResult(BaseModel):
    brand_id: str = Field(default_factory=lambda: new_uid("vbrd"))
    capture_id: str
    workspace_id: str = "default"
    target_scope: str = "default"
    brand_name: str
    product_family: Optional[str] = None
    indicator_kind: str
    evidence_signals: List[str] = Field(default_factory=list)
    competing_candidates: List[str] = Field(default_factory=list)
    confidence_score: float = 0.65
    verification_status: str = "unverified_indicator"
    ownership_claimed: bool = False
    rule_version: str = VISUAL_INTEL_VERSION
    detected_at: datetime = Field(default_factory=utc_now)


class VisualSimilarityCluster(BaseModel):
    cluster_id: str = Field(default_factory=lambda: new_uid("vscl"))
    workspace_id: str = "default"
    target_scope: str = "default"
    cluster_label: str
    similarity_level: SimilarityLevel = SimilarityLevel.HIGH_SIMILARITY
    threshold_used: float = 0.80
    member_capture_ids: List[str] = Field(default_factory=list)
    member_hosts: List[str] = Field(default_factory=list)
    feature_explanation: str = ""
    review_state: str = "unreviewed"
    created_at: datetime = Field(default_factory=utc_now)


class VisualComparisonResult(BaseModel):
    cmp_id: str = Field(default_factory=lambda: new_uid("vcmp"))
    workspace_id: str = "default"
    target_scope: str = "default"
    baseline_capture_id: str
    current_capture_id: str
    snapshot_baseline_id: Optional[str] = None
    snapshot_current_id: Optional[str] = None
    similarity_score: float = 0.0
    phash_distance: int = 64
    dhash_distance: int = 64
    histogram_similarity: float = 0.0
    pixel_diff_ratio: float = 1.0
    change_classification: VisualChangeType = VisualChangeType.NOT_COMPARABLE
    diff_rel_path: Optional[str] = None
    changed_regions: List[Dict[str, int]] = Field(default_factory=list)
    environment_diff_notes: str = ""
    comparable: bool = True
    evidence_summary: str = ""
    compared_at: datetime = Field(default_factory=utc_now)


class VisualCorrelationOrAiRecord(BaseModel):
    vc_id: str = Field(default_factory=lambda: new_uid("vrel"))
    workspace_id: str = "default"
    target_scope: str = "default"
    capture_id: str
    record_kind: str = "correlation"  # correlation | ai_assessment
    entity_canonical_id: str
    entity_type: str
    relationship_type: str
    evidence_kind: EvidenceKind = EvidenceKind.DERIVED
    model_name: Optional[str] = None
    model_version: Optional[str] = None
    prompt_version: Optional[str] = None
    ai_generated: bool = False
    confidence_score: float = 0.70
    explanation: str = ""
    reviewed_state: str = "unreviewed"
    created_at: datetime = Field(default_factory=utc_now)


class ResolvedVisualFlag(BaseModel):
    key: str
    value: Any
    source: str
    locked: bool = False


class VisualIntelConfig(BaseModel):
    profile: str = "safe_headless_baseline"
    # Boolean parameters (including 5 locked mandatory guards)
    enable_chromium_capture: bool = True
    full_page: bool = False
    hide_scrollbars: bool = True
    enable_fingerprint_phash: bool = True
    enable_fingerprint_dhash: bool = True
    enable_fingerprint_ahash: bool = True
    enable_histogram_analysis: bool = True
    enable_layout_features: bool = True
    enable_thumbnail_generation: bool = True
    deduplicate_artifact_blobs: bool = True
    enable_content_classification: bool = True
    enable_login_portal_classifier: bool = True
    enable_dashboard_classifier: bool = True
    enable_brand_indicators: bool = True
    enable_false_positive_filter: bool = True
    enable_ocr: bool = False
    enable_dom_text_fallback: bool = True
    enable_ocr_redaction: bool = True
    enable_similarity_clustering: bool = True
    enable_historical_comparison: bool = True
    generate_diff_overlay: bool = True
    enable_technical_correlation: bool = True
    enable_graph_projection: bool = True
    enable_local_ai: bool = False
    ai_deterministic_fallback: bool = True
    allow_authenticated_capture: bool = False
    allow_local_harness: bool = False
    strict_scope_isolation: bool = True
    validate_redirects: bool = True
    dry_run: bool = False
    output_json: bool = True
    output_markdown: bool = True
    output_csv: bool = True
    output_html: bool = True
    audit_operations: bool = True
    # 5 Locked mandatory safety guards
    forbid_form_submission_or_login: bool = True
    enforce_ssrf_and_scope_guard: bool = True
    forbid_cloud_ai_upload: bool = True
    forbid_ownership_claim_from_visual: bool = True
    redact_secrets_and_pii_in_visual_text: bool = True
    # Non-boolean tuning parameters
    viewport_width: int = 1280
    viewport_height: int = 720
    device_scale_factor: float = 1.0
    wait_strategy: str = "networkidle"
    screenshot_format: str = "png"
    image_quality: int = 85
    page_load_timeout_seconds: int = 15
    navigation_timeout_seconds: int = 10
    virtual_time_budget_ms: int = 2500
    max_redirects: int = 3
    max_screenshot_bytes: int = 5242880
    max_full_page_height: int = 4096
    per_target_budget: int = 20
    per_execution_budget: int = 50
    storage_quota_mb: int = 250
    retention_days: int = 90
    similarity_threshold: float = 0.80
    ocr_language: str = "eng"
    ocr_max_chars: int = 20000
    ai_max_tokens: int = 512
    local_ai_model: str = "none"
    user_agent: str = "ReconX-VisualIntel/48.1"
    proxy_url: str = ""
    resolved_flags: Dict[str, ResolvedVisualFlag] = Field(default_factory=dict)
