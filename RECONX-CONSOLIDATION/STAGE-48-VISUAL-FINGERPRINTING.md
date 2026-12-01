# STAGE 48 — Deterministic Visual Fingerprinting Engine

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Perceptual Feature Extraction (`src/reconx/core/visual_intel/fingerprints.py`)

Pure-Python + Pillow `13.0.0` implementation (`reconx_perceptual_v1`, version `48.1.0`):
1. **pHash (64-bit hex):** `32x32` grayscale bilinear downsample -> precomputed 2D-DCT top-left `8x8` coefficients -> AC median threshold (`dct[1:]`).
2. **dHash (64-bit hex):** `9x8` grayscale horizontal gradient comparison.
3. **aHash (64-bit hex):** `8x8` grayscale mean luminance threshold.
4. **RGB Histogram & Palette:** 48-bin normalized RGB distribution + top-5 quantized dominant hex colors.
5. **Structural Layout Signature:** 4x4 coarse spatial luminance grid (`tobytes()`, avoiding Pillow 13 deprecated `getdata()`).

## 2. Composite Similarity Scoring

`compare_visual_captures` evaluates `256x256` normalized frames and computes:
`similarity_score = 0.40 * (1 - pHash_dist/64) + 0.30 * (1 - dHash_dist/64) + 0.15 * bhattacharyya_hist_sim + 0.15 * (1 - pixel_diff_ratio)`.
`changed_regions` reports any 64x64 quadrant (`4x4` grid) where pixel intensity delta `> 18` covers `>= 8%` of cells.
