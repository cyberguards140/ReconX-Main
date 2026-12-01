"""
ReconX Stage 48 — Optional Local OCR Engine & Redacted DOM-Text Fallback.

Never fabricates OCR execution when Tesseract is absent; applies secret & PII redaction cleanly.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from reconx.core.visual_intel.models import OcrExtractionResult, VisualIntelConfig
from reconx.core.visual_intel.security import redact_visual_text


def detect_ocr_binary() -> Tuple[Optional[str], Optional[str]]:
    path = shutil.which("tesseract")
    if not path:
        return None, None
    try:
        out = subprocess.check_output([path, "--version"], text=True, timeout=4, stderr=subprocess.STDOUT).splitlines()[0]
    except Exception:
        out = "unknown"
    return path, out


class OptionalOcrEngine:
    """Bounded local OCR wrapper with safe DOM-text fallback and secret/PII redaction."""

    def __init__(self, custom_runner: Optional[Callable[[bytes, str, int], Tuple[str, List[Dict[str, Any]], float]]] = None) -> None:
        self.tess_bin, self.tess_ver = detect_ocr_binary()
        self.custom_runner = custom_runner

    def extract(
        self,
        *,
        capture_id: str,
        workspace_id: str,
        image_bytes: Optional[bytes],
        dom_features: Dict[str, Any],
        config: VisualIntelConfig,
    ) -> OcrExtractionResult:
        raw_text = ""
        boxes: List[Dict[str, Any]] = []
        conf = 0.0
        eng_name = "none"
        eng_ver: Optional[str] = None
        mode = "unavailable"

        # 1. Pluggable / Real local OCR path
        if config.enable_ocr and image_bytes:
            if self.custom_runner is not None:
                try:
                    raw_text, boxes, conf = self.custom_runner(image_bytes, config.ocr_language, config.ocr_max_chars)
                    eng_name = "custom_ocr_adapter"
                    eng_ver = "48.1.0"
                    mode = "ocr"
                except Exception as exc:
                    raw_text = ""
                    eng_name = f"ocr_error:{type(exc).__name__}"
            elif self.tess_bin:
                try:
                    with tempfile.TemporaryDirectory(prefix="reconx_ocr_") as td:
                        img_p = Path(td) / "in.png"
                        img_p.write_bytes(image_bytes)
                        out_txt = subprocess.check_output(
                            [self.tess_bin, str(img_p), "stdout", "-l", config.ocr_language],
                            text=True,
                            timeout=max(3, config.page_load_timeout_seconds),
                            stderr=subprocess.DEVNULL,
                        )
                    raw_text = out_txt.strip()
                    eng_name = "tesseract"
                    eng_ver = self.tess_ver
                    conf = 0.72 if raw_text else 0.0
                    mode = "ocr"
                except Exception:
                    raw_text = ""
                    mode = "unavailable"

        # 2. Safe DOM-text fallback when OCR unavailable or disabled (clearly labeled as dom_text_fallback)
        if not raw_text and config.enable_dom_text_fallback and dom_features:
            parts = [
                str(dom_features.get("title") or ""),
                " ".join(dom_features.get("headings") or []),
                " ".join(dom_features.get("buttons") or []),
                str(dom_features.get("visible_text") or ""),
            ]
            raw_text = " ".join(p for p in parts if p).strip()
            if raw_text:
                eng_name = "dom_text_fallback"
                eng_ver = "48.1.0"
                mode = "dom_text_fallback"
                conf = 0.85

        truncated = len(raw_text) > config.ocr_max_chars
        bounded = raw_text[: config.ocr_max_chars]
        if config.enable_ocr_redaction or config.redact_secrets_and_pii_in_visual_text:
            clean_text, red_cnt = redact_visual_text(bounded, redact_pii=True)
        else:
            clean_text, red_cnt = redact_visual_text(bounded, redact_pii=False)

        return OcrExtractionResult(
            capture_id=capture_id,
            workspace_id=workspace_id,
            engine_name=eng_name,
            engine_version=eng_ver,
            source_mode=mode,
            extracted_text_redacted=clean_text,
            boxes=boxes[:200],
            detected_language=config.ocr_language if mode == "ocr" else None,
            confidence_score=conf,
            truncated=truncated,
            redactions_applied=red_cnt,
        )
