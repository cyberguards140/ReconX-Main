"""
ReconX Stage 48 — Content-Addressed Screenshot Artifact Storage, Thumbnails & Integrity Verification.

Never stores large binaries inside relational DB columns; enforces safe paths, decompression-bomb
pixel bounds, format validation, SHA-256 verification, deduplication reuse, and disk quota caps.
"""

from __future__ import annotations

import hashlib
import io
from pathlib import Path
from typing import Optional, Tuple

from PIL import Image, ImageOps

from reconx.core.visual_intel.models import VisualArtifact
from reconx.core.visual_intel.security import (
    VisualPathSafetyError,
    resolve_safe_artifact_file,
    sanitize_workspace_id,
)

# Guard against decompression-bomb PNG/JPEG payloads cleanly
_MAX_SAFE_PIXELS = 40_000_000
Image.MAX_IMAGE_PIXELS = _MAX_SAFE_PIXELS

ALLOWED_FORMATS = {"png": "PNG", "jpeg": "JPEG", "jpg": "JPEG", "webp": "WEBP"}


class VisualArtifactStore:
    """Safe content-addressed artifact repository on local filesystem."""

    def __init__(self, root_dir: Optional[Path] = None) -> None:
        self.root_dir = Path(root_dir or "var/visual_artifacts").resolve()
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def workspace_usage_bytes(self, workspace_id: str) -> int:
        ws_dir = self.root_dir / sanitize_workspace_id(workspace_id)
        if not ws_dir.exists():
            return 0
        return sum(p.stat().st_size for p in ws_dir.rglob("*") if p.is_file())

    def store_image_bytes(
        self,
        *,
        raw_bytes: bytes,
        workspace_id: str = "default",
        target_format: str = "png",
        quality: int = 85,
        max_bytes: int = 5_242_880,
        storage_quota_mb: int = 250,
        generate_thumbnail: bool = True,
        deduplicate: bool = True,
    ) -> VisualArtifact:
        ws = sanitize_workspace_id(workspace_id)
        if not raw_bytes:
            raise ValueError("Empty image payload rejected.")
        if len(raw_bytes) > max_bytes:
            raise ValueError(f"Image payload exceeds max_screenshot_bytes ({len(raw_bytes)} > {max_bytes}).")

        fmt_key = target_format.lower().strip()
        if fmt_key not in ALLOWED_FORMATS:
            raise ValueError(f"Unsupported image format '{target_format}'. Allowed: {sorted(ALLOWED_FORMATS)}")
        pil_fmt = ALLOWED_FORMATS[fmt_key]
        ext = "jpg" if fmt_key == "jpeg" else fmt_key

        # Validate real image decoding + guard pixel dimensions cleanly
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img_verify:
                img_verify.verify()
            with Image.open(io.BytesIO(raw_bytes)) as img:
                w, h = img.size
                if w <= 0 or h <= 0 or w * h > _MAX_SAFE_PIXELS:
                    raise ValueError(f"Image dimensions ({w}x{h}) unsafe or invalid.")
                out_buf = io.BytesIO()
                save_img = img.convert("RGB") if pil_fmt == "JPEG" and img.mode not in ("RGB", "L") else img
                save_kw = {"quality": max(10, min(100, int(quality)))} if pil_fmt in ("JPEG", "WEBP") else {}
                save_img.save(out_buf, format=pil_fmt, **save_kw)
                normalized_bytes = out_buf.getvalue()
        except Exception as exc:
            raise ValueError(f"Invalid or corrupt screenshot image payload: {exc}") from exc

        if len(normalized_bytes) > max_bytes:
            raise ValueError(f"Normalized image exceeds max_screenshot_bytes ({len(normalized_bytes)} > {max_bytes}).")

        sha = hashlib.sha256(normalized_bytes).hexdigest()
        rel_path = f"{ws}/{sha[:2]}/{sha}.{ext}"
        full_path = resolve_safe_artifact_file(self.root_dir, rel_path)

        # Enforce storage quota if writing new blob
        quota_bytes = max(1, int(storage_quota_mb)) * 1024 * 1024
        if not (deduplicate and full_path.exists()):
            cur_used = self.workspace_usage_bytes(ws)
            if cur_used + len(normalized_bytes) > quota_bytes:
                raise ValueError(f"Workspace '{ws}' storage quota exceeded ({cur_used} + {len(normalized_bytes)} > {quota_bytes}).")
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_bytes(normalized_bytes)

        thumb_rel: Optional[str] = None
        if generate_thumbnail:
            thumb_rel = f"{ws}/{sha[:2]}/{sha}_thumb.png"
            thumb_path = resolve_safe_artifact_file(self.root_dir, thumb_rel)
            if not thumb_path.exists():
                with Image.open(io.BytesIO(normalized_bytes)) as im:
                    thumb = ImageOps.contain(im.convert("RGB"), (360, 240))
                    thumb_path.parent.mkdir(parents=True, exist_ok=True)
                    thumb.save(thumb_path, format="PNG")

        return VisualArtifact(
            workspace_id=ws,
            content_sha256=sha,
            storage_rel_path=rel_path,
            thumb_rel_path=thumb_rel,
            image_format=ext,
            width=w,
            height=h,
            file_size_bytes=len(normalized_bytes),
            is_valid=True,
            integrity_status="verified",
        )

    def read_artifact_bytes(self, storage_rel_path: str) -> bytes:
        full = resolve_safe_artifact_file(self.root_dir, storage_rel_path)
        if not full.exists() or not full.is_file():
            raise FileNotFoundError(f"Artifact missing on disk: {storage_rel_path}")
        return full.read_bytes()

    def verify_integrity(self, artifact: VisualArtifact) -> str:
        try:
            data = self.read_artifact_bytes(artifact.storage_rel_path)
        except (FileNotFoundError, VisualPathSafetyError):
            return "missing"
        actual_sha = hashlib.sha256(data).hexdigest()
        if actual_sha != artifact.content_sha256:
            return "hash_mismatch"
        try:
            with Image.open(io.BytesIO(data)) as im:
                im.verify()
        except Exception:
            return "corrupt"
        return "verified"

    def save_diff_image(self, *, workspace_id: str, cmp_id: str, diff_image: Image.Image) -> str:
        ws = sanitize_workspace_id(workspace_id)
        safe_id = sanitize_workspace_id(cmp_id)
        rel = f"{ws}/diffs/{safe_id}_diff.png"
        full = resolve_safe_artifact_file(self.root_dir, rel)
        full.parent.mkdir(parents=True, exist_ok=True)
        diff_image.save(full, format="PNG")
        return rel
