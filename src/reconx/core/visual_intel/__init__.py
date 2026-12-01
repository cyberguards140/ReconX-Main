"""
ReconX Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification.
"""

from reconx.core.visual_intel.brands import BrandAndProductIndicatorEngine
from reconx.core.visual_intel.capture import (
    SUPPORTED_CHROMIUM_FLAGS,
    ScreenshotCaptureEngine,
    detect_chromium_binary,
    extract_safe_dom_features,
)
from reconx.core.visual_intel.catalogue import (
    MANDATORY_VISUAL_GUARDS,
    VISUAL_INTEL_PROFILES,
    get_stage48_parameter_schema,
    resolve_visual_config,
)
from reconx.core.visual_intel.classifier import PageContentAndInterfaceClassifier
from reconx.core.visual_intel.clustering import VisualSimilarityAndHistoryEngine
from reconx.core.visual_intel.correlator import VisualCorrelationEngine
from reconx.core.visual_intel.exporter import VisualIntelExporter
from reconx.core.visual_intel.fingerprints import (
    classify_similarity_level,
    compare_visual_captures,
    compute_visual_fingerprint,
    hamming_distance_hex,
)
from reconx.core.visual_intel.local_ai import LocalVisionAiAssistant, check_local_ai_availability
from reconx.core.visual_intel.models import (
    VISUAL_INTEL_VERSION,
    BrandIndicatorResult,
    CaptureMode,
    CaptureStatus,
    EvidenceKind,
    InterfaceSubtype,
    OcrExtractionResult,
    PageCategory,
    PageClassificationResult,
    SimilarityLevel,
    VisualArtifact,
    VisualCaptureRecord,
    VisualChangeType,
    VisualComparisonResult,
    VisualCorrelationOrAiRecord,
    VisualFingerprint,
    VisualIntelConfig,
    VisualSimilarityCluster,
)
from reconx.core.visual_intel.ocr import OptionalOcrEngine, detect_ocr_binary
from reconx.core.visual_intel.persistence import VisualIntelRepository
from reconx.core.visual_intel.security import (
    VisualPathSafetyError,
    VisualScopeAndSsrfGuard,
    VisualScopeViolationError,
    VisualSsrfBlockedError,
    redact_visual_text,
    resolve_safe_artifact_file,
    safe_html,
    sanitize_csv_cell,
)
from reconx.core.visual_intel.service import VisualIntelService
from reconx.core.visual_intel.storage import VisualArtifactStore

__all__ = [
    "VISUAL_INTEL_VERSION",
    "MANDATORY_VISUAL_GUARDS",
    "VISUAL_INTEL_PROFILES",
    "SUPPORTED_CHROMIUM_FLAGS",
    "CaptureStatus",
    "CaptureMode",
    "SimilarityLevel",
    "VisualChangeType",
    "PageCategory",
    "InterfaceSubtype",
    "EvidenceKind",
    "VisualArtifact",
    "VisualCaptureRecord",
    "VisualFingerprint",
    "PageClassificationResult",
    "OcrExtractionResult",
    "BrandIndicatorResult",
    "VisualSimilarityCluster",
    "VisualComparisonResult",
    "VisualCorrelationOrAiRecord",
    "VisualIntelConfig",
    "VisualArtifactStore",
    "ScreenshotCaptureEngine",
    "PageContentAndInterfaceClassifier",
    "BrandAndProductIndicatorEngine",
    "OptionalOcrEngine",
    "LocalVisionAiAssistant",
    "VisualSimilarityAndHistoryEngine",
    "VisualCorrelationEngine",
    "VisualIntelExporter",
    "VisualIntelRepository",
    "VisualIntelService",
    "VisualScopeAndSsrfGuard",
    "VisualScopeViolationError",
    "VisualSsrfBlockedError",
    "VisualPathSafetyError",
    "detect_chromium_binary",
    "detect_ocr_binary",
    "check_local_ai_availability",
    "extract_safe_dom_features",
    "compute_visual_fingerprint",
    "compare_visual_captures",
    "classify_similarity_level",
    "hamming_distance_hex",
    "redact_visual_text",
    "resolve_safe_artifact_file",
    "sanitize_csv_cell",
    "safe_html",
    "get_stage48_parameter_schema",
    "resolve_visual_config",
]
