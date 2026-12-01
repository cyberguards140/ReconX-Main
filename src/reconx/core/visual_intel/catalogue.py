"""
ReconX Stage 48 — Visual Intelligence Profiles, Mandatory Guards & 58-Parameter Schema.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from reconx.core.parameters.definitions import (
    ParameterControl,
    ParameterDefinition,
    ParameterGroup,
    ParameterSerialization,
    ParameterType,
    ToolParameterSchema,
)
from reconx.core.visual_intel.models import (
    ResolvedVisualFlag,
    VISUAL_INTEL_VERSION,
    VisualIntelConfig,
)

MANDATORY_VISUAL_GUARDS = frozenset({
    "forbid_form_submission_or_login",
    "enforce_ssrf_and_scope_guard",
    "forbid_cloud_ai_upload",
    "forbid_ownership_claim_from_visual",
    "redact_secrets_and_pii_in_visual_text",
})

VISUAL_INTEL_PROFILES: Dict[str, Dict[str, Any]] = {
    "safe_headless_baseline": {
        "description": "Balanced bounded Chromium screenshot capture + perceptual hashing + deterministic content/login/brand classification.",
        "enable_chromium_capture": True,
        "full_page": False,
        "enable_ocr": False,
        "enable_local_ai": False,
        "per_target_budget": 20,
    },
    "high_res_fullpage_audit": {
        "description": "Higher DPR full-page bounded captures with diff overlay generation and cross-page similarity clustering.",
        "full_page": True,
        "device_scale_factor": 2.0,
        "generate_diff_overlay": True,
        "enable_similarity_clustering": True,
    },
    "login_portal_discovery": {
        "description": "Focused identification of authentication, MFA, VPN, webmail & admin interfaces with strict non-interaction.",
        "enable_login_portal_classifier": True,
        "enable_dashboard_classifier": True,
        "enable_brand_indicators": True,
    },
    "historical_visual_diff": {
        "description": "Compares captures against Stage 45 baselines detecting pixel, layout & visible text changes cleanly.",
        "enable_historical_comparison": True,
        "generate_diff_overlay": True,
        "enable_dom_text_fallback": True,
    },
    "offline_fixture_dry_run": {
        "description": "Zero-persistence dry-run analysis over offline images or local HTML fixtures.",
        "dry_run": True,
        "enable_chromium_capture": False,
    },
}


def _p(
    name: str,
    title: str,
    desc: str,
    ptype: ParameterType,
    control: ParameterControl,
    group: ParameterGroup,
    default: Any,
    flag: str,
    *,
    allowed: Optional[List[str]] = None,
    min_v: Optional[float] = None,
    max_v: Optional[float] = None,
) -> ParameterDefinition:
    ser = ParameterSerialization.BOOLEAN_SWITCH if ptype == ParameterType.BOOLEAN else ParameterSerialization.FLAG_VALUE_SPACE
    return ParameterDefinition(
        parameter_id=f"visual_intel.{name}",
        tool_id="visual_intel",
        name=title,
        description=desc,
        long_flag=flag,
        param_type=ptype,
        control=control,
        group=group,
        default=default,
        allowed_values=allowed,
        min_value=min_v,
        max_value=max_v,
        serialization=ser,
        risk_level="safe",
        is_supported=True,
    )


VISUAL_INTEL_PARAMETERS: List[ParameterDefinition] = [
    _p("profile", "Execution Profile", "Visual intelligence capture & analysis profile.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.GENERAL, "safe_headless_baseline", "--profile", allowed=list(VISUAL_INTEL_PROFILES.keys())),
    _p("target_scope", "Target Scope", "Authorized target domain or scope.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, "default", "--target"),
    _p("workspace_id", "Workspace ID", "Isolated workspace identifier.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.TARGET, "default", "--workspace"),
    # 40 Boolean parameters (35 configurable + 5 locked mandatory guards)
    _p("enable_chromium_capture", "Enable Headless Chromium Capture", "Use installed headless Chromium binary cleanly.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--chromium"),
    _p("full_page", "Full-Page Height Capture", "Capture tall page layout capped by max_full_page_height.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, False, "--full-page"),
    _p("hide_scrollbars", "Hide Browser Scrollbars", "Pass --hide-scrollbars to headless Chromium.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--hide-scrollbars"),
    _p("enable_fingerprint_phash", "Compute Perceptual pHash", "Compute 64-bit 2D-DCT pHash.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--phash"),
    _p("enable_fingerprint_dhash", "Compute Difference dHash", "Compute 64-bit gradient dHash.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--dhash"),
    _p("enable_fingerprint_ahash", "Compute Average aHash", "Compute 64-bit mean luminance aHash.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--ahash"),
    _p("enable_histogram_analysis", "Compute RGB Histogram & Palette", "Extract 48-bin RGB histogram and dominant colors.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--histogram"),
    _p("enable_layout_features", "Extract 4x4 Layout Signature", "Compute coarse structural grid luminance layout vector.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--layout-features"),
    _p("enable_thumbnail_generation", "Generate 360x240 Thumbnails", "Generate safe PNG thumbnails for Gallery view.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--thumbnails"),
    _p("deduplicate_artifact_blobs", "Deduplicate Identical Binary Blobs", "Store shared SHA-256 blobs once while keeping distinct capture events.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TIMING, True, "--dedup-blobs"),
    _p("enable_content_classification", "Classify Page Content Categories", "Run multi-signal rule classifier across 25 page categories.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--classify"),
    _p("enable_login_portal_classifier", "Classify Login, MFA & Remote Portals", "Identify login, SSO, MFA, VPN & webmail interfaces without interaction.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--login-classifier"),
    _p("enable_dashboard_classifier", "Classify Dashboards & Admin Consoles", "Identify dashboards, cloud panels & admin consoles with content corroboration.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--dashboard-classifier"),
    _p("enable_brand_indicators", "Detect Brand & Product Indicators", "Detect conservative product/brand indicators without ownership claims.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--brands"),
    _p("enable_false_positive_filter", "Suppress Weak Brand False Positives", "Filter low-score incidental mentions.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.FILTER, True, "--fp-filter"),
    _p("enable_ocr", "Enable Optional Local OCR", "Run Tesseract OCR if installed locally cleanly.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, False, "--ocr"),
    _p("enable_dom_text_fallback", "Enable Redacted DOM Text Fallback", "Extract safe visible DOM text when OCR is unavailable/disabled.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--dom-fallback"),
    _p("enable_ocr_redaction", "Redact Credentials/PII in OCR Text", "Apply secret & email/phone redaction to extracted text.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, True, "--ocr-redact"),
    _p("enable_similarity_clustering", "Build Visual Similarity Clusters", "Group visually similar captures cleanly across pages/hosts.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.DISCOVERY, True, "--cluster"),
    _p("enable_historical_comparison", "Compare Against Prior Captures", "Track Stage 45 visual diffs against prior captures/snapshots.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--history-compare"),
    _p("generate_diff_overlay", "Generate PNG Diff Overlay Images", "Produce highlight diff PNGs for visual comparisons.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--diff-overlay"),
    _p("enable_technical_correlation", "Correlate With Domains/Apps/Repos", "Link visual evidence to hosts, apps, API docs & Stage 47 repos.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--correlate"),
    _p("enable_graph_projection", "Expose Stage 46 Graph Projection", "Expose visual_intelligence projection in Graph Explorer.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--graph"),
    _p("enable_local_ai", "Enable Optional Local AI Assistant", "Enable local-only AI suggestions cleanly without cloud calls.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, False, "--local-ai"),
    _p("ai_deterministic_fallback", "Always Fall Back to Rules on AI Failure", "Use deterministic classification when local AI unavailable/errors.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--ai-fallback"),
    _p("allow_authenticated_capture", "Allow Authorized Authenticated Capture", "Keep OFF by default; public-only captures unless explicitly authorized.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.AUTHENTICATION, False, "--allow-auth"),
    _p("allow_local_harness", "Allow Local Test Harness Captures", "Permit loopback HTTP fixtures strictly during local harness tests.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, False, "--allow-local-harness"),
    _p("strict_scope_isolation", "Strict Target Scope Enforcement", "Block captures outside authorized target domain/host.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TARGET, True, "--strict-scope"),
    _p("validate_redirects", "Validate Multi-Hop Redirect Destinations", "Check every HTTP redirect hop against SSRF & target scope.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.TARGET, True, "--validate-redirects"),
    _p("dry_run", "Dry-Run Without Persistence", "Execute capture/analysis preview without DB writes.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.GENERAL, False, "--dry-run"),
    _p("output_json", "JSON Report Export", "Allow redacted JSON visual report export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-json"),
    _p("output_markdown", "Markdown Report Export", "Allow Markdown summary export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-md"),
    _p("output_csv", "CSV Formula-Safe Export", "Allow CSV visual capture/classification export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-csv"),
    _p("output_html", "Escaped HTML Export", "Allow XSS-safe HTML visual report export.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.OUTPUT, True, "--out-html"),
    _p("audit_operations", "Record Operations Audit Log", "Write capture/export actions to vis_audit_jobs.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--audit"),
    # 5 Locked mandatory safety guards
    _p("forbid_form_submission_or_login", "Guard: Forbid Form Submit & Auth Brute", "Locked guard forbidding form submission or credential interaction.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-no-form-submit"),
    _p("enforce_ssrf_and_scope_guard", "Guard: Mandatory SSRF & Scope Filter", "Locked guard enforcing anti-SSRF & scope validation.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-ssrf"),
    _p("forbid_cloud_ai_upload", "Guard: Forbid External Cloud AI Uploads", "Locked guard blocking transmission of screenshots to external cloud AI.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-local-ai-only"),
    _p("forbid_ownership_claim_from_visual", "Guard: Forbid Ownership Claims from Logos", "Locked guard ensuring brand indicators never assert ownership alone.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-no-ownership-claim"),
    _p("redact_secrets_and_pii_in_visual_text", "Guard: Mandatory Text Secret & PII Redaction", "Locked guard scrubbing tokens & PII from OCR/DOM captures.", ParameterType.BOOLEAN, ParameterControl.TOGGLE, ParameterGroup.ADVANCED, True, "--guard-redact"),
    # Non-boolean parameters
    _p("viewport_width", "Viewport Width (px)", "Browser viewport width in pixels.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.PROBE, 1280, "--width", min_v=320, max_v=3840),
    _p("viewport_height", "Viewport Height (px)", "Browser viewport height in pixels.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.PROBE, 720, "--height", min_v=240, max_v=2160),
    _p("device_scale_factor", "Device Scale Factor (DPR)", "Chromium --force-device-scale-factor value.", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.PROBE, 1.0, "--dpr", min_v=0.5, max_v=3.0),
    _p("wait_strategy", "Page Wait Strategy", "Chromium settle strategy.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.TIMING, "networkidle", "--wait-strategy", allowed=["load", "domcontentloaded", "networkidle"]),
    _p("screenshot_format", "Screenshot Format", "Output stored image format.", ParameterType.ENUM, ParameterControl.DROPDOWN, ParameterGroup.OUTPUT, "png", "--format", allowed=["png", "jpeg", "webp"]),
    _p("image_quality", "Image Quality (JPEG/WebP)", "Compression quality 10-100.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.OUTPUT, 85, "--quality", min_v=10, max_v=100),
    _p("page_load_timeout_seconds", "Page Load Timeout (s)", "Hard subprocess render timeout seconds.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 15, "--timeout", min_v=2, max_v=90),
    _p("navigation_timeout_seconds", "Preflight Nav Timeout (s)", "Preflight HTTP/redirect validation timeout.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 10, "--nav-timeout", min_v=1, max_v=60),
    _p("virtual_time_budget_ms", "Virtual Time Budget (ms)", "Chromium --virtual-time-budget wait ms.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 2500, "--virtual-time", min_v=100, max_v=15000),
    _p("max_redirects", "Max Redirect Hops", "Maximum allowed redirect hops before abort.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.NETWORK, 3, "--max-redirects", min_v=0, max_v=10),
    _p("max_screenshot_bytes", "Max Screenshot Bytes", "Reject artifacts larger than limit.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 5242880, "--max-bytes", min_v=10240, max_v=26214400),
    _p("max_full_page_height", "Max Full-Page Height (px)", "Upper height cap for full-page captures.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.PROBE, 4096, "--max-height", min_v=480, max_v=16384),
    _p("per_target_budget", "Per-Target Capture Budget", "Maximum captures per target per run.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 20, "--target-budget", min_v=1, max_v=250),
    _p("per_execution_budget", "Per-Execution Capture Budget", "Maximum total captures in a single run.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 50, "--exec-budget", min_v=1, max_v=500),
    _p("storage_quota_mb", "Workspace Artifact Quota (MB)", "Filesystem disk budget per workspace.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 250, "--quota-mb", min_v=5, max_v=10240),
    _p("retention_days", "Retention Window (Days)", "Artifact & metadata retention period.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.GENERAL, 90, "--retention-days", min_v=1, max_v=3650),
    _p("similarity_threshold", "Similarity Cluster Threshold", "Minimum composite similarity [0.0, 1.0] to group.", ParameterType.DECIMAL, ParameterControl.NUMBER, ParameterGroup.FILTER, 0.80, "--sim-threshold", min_v=0.3, max_v=1.0),
    _p("ocr_language", "OCR Language Code", "Tesseract OCR language pack code.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.DISCOVERY, "eng", "--ocr-lang"),
    _p("ocr_max_chars", "Max OCR Extracted Characters", "Bounded text length preserved per capture.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.TIMING, 20000, "--ocr-max-chars", min_v=200, max_v=100000),
    _p("ai_max_tokens", "Local AI Max Token Budget", "Max token limit when local AI enabled.", ParameterType.INTEGER, ParameterControl.NUMBER, ParameterGroup.ADVANCED, 512, "--ai-max-tokens", min_v=64, max_v=4096),
    _p("local_ai_model", "Local AI Model Name/URL", "Optional local model identifier (cloud URLs blocked).", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.ADVANCED, "none", "--ai-model"),
    _p("user_agent", "Headless Browser User-Agent", "HTTP/Browser User-Agent header.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.NETWORK, "ReconX-VisualIntel/48.1", "--user-agent"),
    _p("proxy_url", "Optional HTTP Proxy URL", "Proxy URL passed safely to Chromium.", ParameterType.STRING, ParameterControl.TEXT, ParameterGroup.NETWORK, "", "--proxy"),
]


def get_stage48_parameter_schema() -> ToolParameterSchema:
    params_dict = {d.parameter_id.split(".", 1)[1]: d for d in VISUAL_INTEL_PARAMETERS}
    b_cnt = sum(1 for d in VISUAL_INTEL_PARAMETERS if d.param_type == ParameterType.BOOLEAN)
    nb_cnt = len(VISUAL_INTEL_PARAMETERS) - b_cnt
    groups = sorted({d.group.value for d in VISUAL_INTEL_PARAMETERS})
    return ToolParameterSchema(
        tool_id="visual_intel",
        tool_name="Visual & Content Intelligence (Stage 48)",
        version=VISUAL_INTEL_VERSION,
        parameters=params_dict,
        groups=groups,
        total_parameters=len(VISUAL_INTEL_PARAMETERS),
        boolean_count=b_cnt,
        non_boolean_count=nb_cnt,
        supported_count=len(VISUAL_INTEL_PARAMETERS),
        unsupported_count=0,
    )


def resolve_visual_config(
    *,
    profile: Optional[str] = None,
    explicit_overrides: Optional[Dict[str, Any]] = None,
    persisted_config: Optional[Dict[str, Any]] = None,
) -> Tuple[VisualIntelConfig, Dict[str, ResolvedVisualFlag], List[str]]:
    schema = get_stage48_parameter_schema()
    resolved_flags: Dict[str, ResolvedVisualFlag] = {}
    warnings: List[str] = []
    values: Dict[str, Any] = {}

    prof_name = (profile or (explicit_overrides or {}).get("profile") or "safe_headless_baseline").strip()
    if prof_name not in VISUAL_INTEL_PROFILES:
        warnings.append(f"Unknown visual_intel profile '{prof_name}'; falling back to 'safe_headless_baseline'.")
        prof_name = "safe_headless_baseline"
    prof_vals = VISUAL_INTEL_PROFILES.get(prof_name, {})

    for key, pdef in schema.parameters.items():
        if key in ("profile", "target_scope", "workspace_id"):
            continue
        if key in MANDATORY_VISUAL_GUARDS:
            if explicit_overrides and (explicit_overrides.get(key) is False or explicit_overrides.get(f"visual_intel.{key}") is False):
                raise ValueError(f"Mandatory safety guard '{key}' cannot be disabled.")
            values[key] = True
            resolved_flags[key] = ResolvedVisualFlag(key=key, value=True, source="mandatory_guard", locked=True)
            continue

        if explicit_overrides and key in explicit_overrides and explicit_overrides[key] is not None:
            val = explicit_overrides[key]
            src = "explicit_override"
        elif explicit_overrides and f"visual_intel.{key}" in explicit_overrides and explicit_overrides[f"visual_intel.{key}"] is not None:
            val = explicit_overrides[f"visual_intel.{key}"]
            src = "explicit_override"
        elif key in prof_vals and prof_vals[key] is not None:
            val = prof_vals[key]
            src = "profile"
        elif persisted_config and key in persisted_config and persisted_config[key] is not None:
            val = persisted_config[key]
            src = "persisted_config"
        else:
            val = pdef.default
            src = "system_default"
        values[key] = val
        resolved_flags[key] = ResolvedVisualFlag(key=key, value=val, source=src, locked=False)

    values["profile"] = prof_name
    cfg = VisualIntelConfig(**values, resolved_flags=resolved_flags)
    return cfg, resolved_flags, warnings
