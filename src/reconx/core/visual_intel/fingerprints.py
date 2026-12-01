"""
ReconX Stage 48 — Deterministic Visual Fingerprinting, Similarity Scoring & Diff Overlay Engine.

Pure-Python + Pillow implementation (zero external binary or cloud dependencies):
- pHash: 32x32 grayscale 2D-DCT top-left 8x8 frequency median bitmask (64-bit)
- dHash: 9x8 grayscale horizontal gradient comparison (64-bit)
- aHash: 8x8 grayscale mean luminance threshold (64-bit)
- Color Histogram: 48-bin normalized RGB distribution + Bhattacharyya similarity
- Dominant Palette: Top-5 quantized hex colors
- Structural Grid: 4x4 region mean luminance vector
- Visual Diff & Regions: Pillow ImageChops difference bounding grid regions & PNG diff overlay
"""

from __future__ import annotations

import io
import math
import time
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageChops

from reconx.core.visual_intel.models import (
    SimilarityLevel,
    VISUAL_INTEL_VERSION,
    VisualArtifact,
    VisualCaptureRecord,
    VisualChangeType,
    VisualComparisonResult,
    VisualFingerprint,
)
from reconx.core.visual_intel.storage import VisualArtifactStore

# Precompute 32x32 1D DCT cosine basis matrix once for fast deterministic pHash
_DCT_N = 32
_COS_TABLE: List[List[float]] = [
    [math.cos((math.pi * (2 * x + 1) * u) / (2.0 * _DCT_N)) for x in range(_DCT_N)]
    for u in range(_DCT_N)
]


def _dct_2d_top8x8(matrix: List[List[float]]) -> List[float]:
    """Compute top-left 8x8 2D-DCT coefficients cleanly over a 32x32 matrix."""
    temp: List[List[float]] = [[0.0] * 8 for _ in range(_DCT_N)]
    for y in range(_DCT_N):
        row = matrix[y]
        for u in range(8):
            cu = _COS_TABLE[u]
            temp[y][u] = sum(row[x] * cu[x] for x in range(_DCT_N))
    vals: List[float] = []
    for v in range(8):
        cv = _COS_TABLE[v]
        for u in range(8):
            vals.append(sum(temp[y][u] * cv[y] for y in range(_DCT_N)))
    return vals


def _bits_to_hex(bits: List[int]) -> str:
    val = 0
    for b in bits:
        val = (val << 1) | (1 if b else 0)
    return f"{val:016x}"


def hamming_distance_hex(hex_a: str, hex_b: str) -> int:
    try:
        return (int(hex_a, 16) ^ int(hex_b, 16)).bit_count()
    except ValueError:
        return 64


def _compute_phash(img: Image.Image) -> str:
    gray = img.convert("L").resize((_DCT_N, _DCT_N), Image.Resampling.BILINEAR)
    px = list(gray.tobytes())
    mat = [[float(px[y * _DCT_N + x]) for x in range(_DCT_N)] for y in range(_DCT_N)]
    dct = _dct_2d_top8x8(mat)
    # Exclude DC coefficient dct[0] for luminance-invariant comparison
    ac = dct[1:]
    med = sorted(ac)[len(ac) // 2]
    bits = [1 if v > med else 0 for v in dct]
    return _bits_to_hex(bits)


def _compute_dhash(img: Image.Image) -> str:
    gray = img.convert("L").resize((9, 8), Image.Resampling.BILINEAR)
    px = list(gray.tobytes())
    bits: List[int] = []
    for y in range(8):
        row_off = y * 9
        for x in range(8):
            bits.append(1 if px[row_off + x] > px[row_off + x + 1] else 0)
    return _bits_to_hex(bits)


def _compute_ahash(img: Image.Image) -> str:
    gray = img.convert("L").resize((8, 8), Image.Resampling.BILINEAR)
    px = list(gray.tobytes())
    avg = sum(px) / 64.0
    return _bits_to_hex([1 if p >= avg else 0 for p in px])


def _compute_histogram_48(img: Image.Image) -> List[float]:
    rgb = img.convert("RGB").resize((128, 128), Image.Resampling.BILINEAR)
    hist = rgb.histogram()  # 256*3 bins
    bins: List[float] = []
    for ch in range(3):
        base = ch * 256
        for b in range(16):
            bins.append(float(sum(hist[base + b * 16 : base + (b + 1) * 16])))
    total = sum(bins) or 1.0
    return [round(v / total, 6) for v in bins]


def _dominant_colors(img: Image.Image, k: int = 5) -> List[str]:
    q = img.convert("RGB").resize((64, 64), Image.Resampling.BILINEAR).quantize(colors=k)
    pal = q.getpalette() or []
    counts = sorted(q.getcolors() or [], reverse=True)
    out: List[str] = []
    for _cnt, idx in counts[:k]:
        r, g, b = pal[idx * 3 : idx * 3 + 3]
        out.append(f"#{r:02x}{g:02x}{b:02x}")
    return out


def _layout_signature(img: Image.Image) -> Dict[str, Any]:
    g = img.convert("L").resize((4, 4), Image.Resampling.BILINEAR)
    cells = [round(v / 255.0, 3) for v in g.tobytes()]
    return {"grid_4x4_luma": cells, "aspect_ratio": round(img.width / max(1, img.height), 3)}


def histogram_similarity(h1: List[float], h2: List[float]) -> float:
    if not h1 or not h2 or len(h1) != len(h2):
        return 0.0
    # Bhattacharyya coefficient averaged safely over normalized channels
    score = sum(math.sqrt(max(0.0, a * b)) for a, b in zip(h1, h2))
    return round(min(1.0, max(0.0, score)), 4)


def compute_visual_fingerprint(
    *,
    capture_id: str,
    artifact: VisualArtifact,
    image_bytes: bytes,
    enable_phash: bool = True,
    enable_dhash: bool = True,
    enable_ahash: bool = True,
    enable_histogram: bool = True,
    enable_layout: bool = True,
) -> VisualFingerprint:
    t0 = time.perf_counter()
    with Image.open(io.BytesIO(image_bytes)) as img:
        phash = _compute_phash(img) if enable_phash else "0000000000000000"
        dhash = _compute_dhash(img) if enable_dhash else "0000000000000000"
        ahash = _compute_ahash(img) if enable_ahash else "0000000000000000"
        hist = _compute_histogram_48(img) if enable_histogram else []
        colors = _dominant_colors(img) if enable_histogram else []
        layout = _layout_signature(img) if enable_layout else {}
    ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return VisualFingerprint(
        capture_id=capture_id,
        artifact_id=artifact.artifact_id,
        workspace_id=artifact.workspace_id,
        algorithm_name="reconx_perceptual_v1",
        algorithm_version=VISUAL_INTEL_VERSION,
        phash_hex=phash,
        dhash_hex=dhash,
        ahash_hex=ahash,
        histogram=hist,
        dominant_colors=colors,
        layout_signature=layout,
        params={"phash": enable_phash, "dhash": enable_dhash, "ahash": enable_ahash, "hist": enable_histogram, "layout": enable_layout},
        generation_ms=ms,
    )


def classify_similarity_level(score: float, *, comparable: bool = True) -> SimilarityLevel:
    if not comparable:
        return SimilarityLevel.NOT_COMPARABLE
    if score >= 0.995:
        return SimilarityLevel.EXACT_MATCH
    if score >= 0.90:
        return SimilarityLevel.VERY_HIGH_SIMILARITY
    if score >= 0.78:
        return SimilarityLevel.HIGH_SIMILARITY
    if score >= 0.58:
        return SimilarityLevel.MODERATE_SIMILARITY
    if score >= 0.35:
        return SimilarityLevel.LOW_SIMILARITY
    return SimilarityLevel.SIGNIFICANT_DIFFERENCE


def compare_visual_captures(
    *,
    cap_a: VisualCaptureRecord,
    fp_a: Optional[VisualFingerprint],
    bytes_a: Optional[bytes],
    cap_b: VisualCaptureRecord,
    fp_b: Optional[VisualFingerprint],
    bytes_b: Optional[bytes],
    artifact_store: Optional[VisualArtifactStore] = None,
    generate_diff_overlay: bool = True,
    workspace_id: str = "default",
    target_scope: str = "default",
) -> VisualComparisonResult:
    if not fp_a or not fp_b or not bytes_a or not bytes_b:
        return VisualComparisonResult(
            workspace_id=workspace_id,
            target_scope=target_scope,
            baseline_capture_id=cap_a.capture_id,
            current_capture_id=cap_b.capture_id,
            snapshot_baseline_id=cap_a.snapshot_id,
            snapshot_current_id=cap_b.snapshot_id,
            change_classification=VisualChangeType.INCOMPLETE_CAPTURE,
            comparable=False,
            evidence_summary="One or both captures missing artifact/fingerprint bytes.",
        )

    env_notes: List[str] = []
    if (cap_a.viewport_width, cap_a.viewport_height) != (cap_b.viewport_width, cap_b.viewport_height):
        env_notes.append(f"Viewport changed: {cap_a.viewport_width}x{cap_a.viewport_height} vs {cap_b.viewport_width}x{cap_b.viewport_height}")
    if cap_a.rendering_engine != cap_b.rendering_engine:
        env_notes.append(f"Engine changed: {cap_a.rendering_engine} vs {cap_b.rendering_engine}")

    p_dist = hamming_distance_hex(fp_a.phash_hex, fp_b.phash_hex)
    d_dist = hamming_distance_hex(fp_a.dhash_hex, fp_b.dhash_hex)
    h_sim = histogram_similarity(fp_a.histogram, fp_b.histogram)

    # Pixel-level normalized comparison over thumbnail-scaled aligned frames (256x256)
    changed_regions: List[Dict[str, int]] = []
    pixel_diff_ratio = 0.0
    diff_rel_path: Optional[str] = None
    with Image.open(io.BytesIO(bytes_a)) as ia, Image.open(io.BytesIO(bytes_b)) as ib:
        ra = ia.convert("RGB").resize((256, 256), Image.Resampling.BILINEAR)
        rb = ib.convert("RGB").resize((256, 256), Image.Resampling.BILINEAR)
        diff = ImageChops.difference(ra, rb)
        d_px = list(diff.convert("L").tobytes())
        changed_px = sum(1 for v in d_px if v > 18)
        pixel_diff_ratio = round(changed_px / float(len(d_px) or 1), 4)
        # 4x4 coarse changed region detection
        cell_w, cell_h = 64, 64
        for gy in range(4):
            for gx in range(4):
                crop = diff.crop((gx * cell_w, gy * cell_h, (gx + 1) * cell_w, (gy + 1) * cell_h)).convert("L")
                c_vals = crop.tobytes()
                ratio = sum(1 for v in c_vals if v > 18) / float(len(c_vals))
                if ratio >= 0.08:
                    changed_regions.append({"grid_x": gx, "grid_y": gy, "change_pct": int(round(ratio * 100))})

    # Calibrated composite similarity score: 0.40*pHash + 0.30*dHash + 0.15*hist + 0.15*(1 - pixel_diff)
    p_sim = max(0.0, 1.0 - (p_dist / 64.0))
    d_sim = max(0.0, 1.0 - (d_dist / 64.0))
    sim_score = round((0.40 * p_sim) + (0.30 * d_sim) + (0.15 * h_sim) + (0.15 * (1.0 - pixel_diff_ratio)), 4)

    if cap_a.artifact_id and cap_a.artifact_id == cap_b.artifact_id:
        sim_score = 1.0
        change_cls = VisualChangeType.UNCHANGED
    elif env_notes and sim_score < 0.70:
        change_cls = VisualChangeType.RENDERING_ENVIRONMENT_DIFF
    elif sim_score >= 0.97 and pixel_diff_ratio <= 0.02:
        change_cls = VisualChangeType.UNCHANGED
    elif sim_score >= 0.85:
        change_cls = VisualChangeType.MINOR_VISUAL_CHANGE
    elif len(changed_regions) >= 10:
        change_cls = VisualChangeType.LAYOUT_CHANGE
    else:
        change_cls = VisualChangeType.SIGNIFICANT_VISUAL_CHANGE

    res = VisualComparisonResult(
        workspace_id=workspace_id,
        target_scope=target_scope,
        baseline_capture_id=cap_a.capture_id,
        current_capture_id=cap_b.capture_id,
        snapshot_baseline_id=cap_a.snapshot_id,
        snapshot_current_id=cap_b.snapshot_id,
        similarity_score=sim_score,
        phash_distance=p_dist,
        dhash_distance=d_dist,
        histogram_similarity=h_sim,
        pixel_diff_ratio=pixel_diff_ratio,
        change_classification=change_cls,
        changed_regions=changed_regions,
        environment_diff_notes="; ".join(env_notes),
        comparable=not bool(env_notes and sim_score < 0.50),
        evidence_summary=(
            f"pHash_dist={p_dist}, dHash_dist={d_dist}, hist_sim={h_sim}, "
            f"pixel_diff={pixel_diff_ratio}, regions={len(changed_regions)}"
        ),
    )

    if generate_diff_overlay and artifact_store is not None:
        with Image.open(io.BytesIO(bytes_a)) as ia, Image.open(io.BytesIO(bytes_b)) as ib:
            ra = ia.convert("RGB").resize((480, 320), Image.Resampling.BILINEAR)
            rb = ib.convert("RGB").resize((480, 320), Image.Resampling.BILINEAR)
            diff_vis = ImageChops.difference(ra, rb)
            # Highlight difference intensity visibly in red tint over faint grayscale reference
            mask = diff_vis.convert("L").point(lambda v: 200 if v > 18 else 0)
            base_gray = ra.convert("L").convert("RGB")
            highlight = Image.new("RGB", ra.size, (220, 48, 48))
            overlay = Image.composite(highlight, base_gray, mask)
            diff_rel_path = artifact_store.save_diff_image(workspace_id=workspace_id, cmp_id=res.cmp_id, diff_image=overlay)
            res.diff_rel_path = diff_rel_path

    return res
