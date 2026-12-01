"""
ReconX Stage 48 — Optional Local AI Assistant Integration with Strict Deterministic Fallback.

Principles:
- Core Stage 48 system works 100% deterministically without AI.
- Cloud AI endpoints are forbidden (`forbid_cloud_ai_upload=True`).
- Never auto-downloads large models.
- AI outputs are stored separately with model/prompt versions & `ai_generated=True`, `reviewed_state='unreviewed'`.
"""

from __future__ import annotations

import shutil
from typing import Any, Callable, Dict, Optional
from urllib.parse import urlparse

from reconx.core.visual_intel.models import (
    EvidenceKind,
    PageClassificationResult,
    VisualCaptureRecord,
    VisualCorrelationOrAiRecord,
    VisualIntelConfig,
)
from reconx.core.visual_intel.security import redact_visual_text


def check_local_ai_availability() -> Dict[str, Any]:
    ollama_path = shutil.which("ollama")
    return {
        "available": bool(ollama_path),
        "ollama_binary": ollama_path,
        "cloud_uploads_allowed": False,
        "deterministic_fallback": True,
    }


class LocalVisionAiAssistant:
    """Safe optional local vision/content suggester that fails closed to deterministic rules."""

    def __init__(
        self,
        local_runner: Optional[Callable[[Dict[str, Any], int], Dict[str, Any]]] = None,
    ) -> None:
        self.local_runner = local_runner

    def assess_capture(
        self,
        *,
        capture: VisualCaptureRecord,
        deterministic_cls: PageClassificationResult,
        ocr_text_redacted: str,
        config: VisualIntelConfig,
        workspace_id: str = "default",
        target_scope: str = "default",
    ) -> VisualCorrelationOrAiRecord:
        # 1. Strict guard: forbid cloud endpoints unless loopback local AI
        model_ref = (config.local_ai_model or "none").strip()
        if model_ref.startswith("http://") or model_ref.startswith("https://"):
            host = (urlparse(model_ref).hostname or "").lower()
            if host not in ("127.0.0.1", "localhost", "::1"):
                raise ValueError(f"Blocked non-local AI endpoint '{host}' by forbid_cloud_ai_upload guard.")

        # 2. If AI disabled or no local model runner configured -> clean deterministic fallback record
        if not config.enable_local_ai or self.local_runner is None:
            return VisualCorrelationOrAiRecord(
                workspace_id=workspace_id,
                target_scope=target_scope,
                capture_id=capture.capture_id,
                record_kind="ai_assessment",
                entity_canonical_id=f"cls:{deterministic_cls.primary_category.value}",
                entity_type="page_classification",
                relationship_type="deterministic_fallback_summary",
                evidence_kind=EvidenceKind.DERIVED,
                model_name="deterministic_rules_fallback",
                model_version="48.1.0",
                prompt_version="n/a",
                ai_generated=False,
                confidence_score=deterministic_cls.confidence_score,
                explanation=(
                    f"AI disabled or unavailable; deterministic classification '{deterministic_cls.primary_category.value}' "
                    f"with {len(deterministic_cls.supporting_signals)} supporting signals."
                ),
                reviewed_state="not_required",
            )

        # 3. Execute local AI runner with pre-redacted input and strict error/timeout fallback
        clean_ocr, _ = redact_visual_text(ocr_text_redacted[:1500], redact_pii=True)
        payload = {
            "url": capture.url,
            "page_title": redact_visual_text(capture.page_title or "", redact_pii=True)[0],
            "deterministic_category": deterministic_cls.primary_category.value,
            "visible_text": clean_ocr,
            "model": model_ref,
        }
        try:
            res = self.local_runner(payload, config.ai_max_tokens) or {}
            suggested_cat = str(res.get("suggested_category") or deterministic_cls.primary_category.value)
            conf = float(res.get("confidence", 0.5))
            summary_raw = str(res.get("summary") or "Local AI suggestion recorded cleanly.")
            clean_summary, _ = redact_visual_text(summary_raw, redact_pii=True)
            return VisualCorrelationOrAiRecord(
                workspace_id=workspace_id,
                target_scope=target_scope,
                capture_id=capture.capture_id,
                record_kind="ai_assessment",
                entity_canonical_id=f"ai_cat:{suggested_cat}",
                entity_type="ai_suggestion",
                relationship_type="local_ai_page_suggestion",
                evidence_kind=EvidenceKind.AI_SUGGESTED,
                model_name=str(res.get("model_name") or model_ref),
                model_version=str(res.get("model_version") or "local-1"),
                prompt_version="s48-prompt-v1",
                ai_generated=True,
                confidence_score=min(0.85, max(0.1, conf)),  # Cap unverified AI confidence strictly
                explanation=f"[AI Suggestion — requires human review] {clean_summary}",
                reviewed_state="unreviewed",
            )
        except Exception as exc:
            # Fail safely to deterministic fallback without fabricated AI output
            return VisualCorrelationOrAiRecord(
                workspace_id=workspace_id,
                target_scope=target_scope,
                capture_id=capture.capture_id,
                record_kind="ai_assessment",
                entity_canonical_id=f"cls:{deterministic_cls.primary_category.value}",
                entity_type="page_classification",
                relationship_type="deterministic_fallback_on_ai_error",
                evidence_kind=EvidenceKind.DERIVED,
                model_name=model_ref,
                model_version="fallback",
                prompt_version="s48-prompt-v1",
                ai_generated=False,
                confidence_score=deterministic_cls.confidence_score,
                explanation=f"Local AI errored/timed out ({type(exc).__name__}); retained deterministic category '{deterministic_cls.primary_category.value}'.",
                reviewed_state="fallback",
            )
