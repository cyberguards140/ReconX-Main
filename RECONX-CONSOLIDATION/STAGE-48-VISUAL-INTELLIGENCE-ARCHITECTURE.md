# STAGE 48 — Visual & Content Intelligence Architecture

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Modular Package Architecture (`src/reconx/core/visual_intel/`)

Stage 48 is implemented across `21` dedicated files totaling **`4,729` lines**:

| File | Lines |
|---|---:|
| `src/reconx/core/visual_intel/__init__.py` | 115 |
| `src/reconx/core/visual_intel/models.py` | 377 |
| `src/reconx/core/visual_intel/security.py` | 174 |
| `src/reconx/core/visual_intel/storage.py` | 151 |
| `src/reconx/core/visual_intel/capture.py` | 444 |
| `src/reconx/core/visual_intel/fingerprints.py` | 303 |
| `src/reconx/core/visual_intel/ocr.py` | 118 |
| `src/reconx/core/visual_intel/classifier.py` | 197 |
| `src/reconx/core/visual_intel/brands.py` | 110 |
| `src/reconx/core/visual_intel/clustering.py` | 179 |
| `src/reconx/core/visual_intel/local_ai.py` | 136 |
| `src/reconx/core/visual_intel/correlator.py` | 145 |
| `src/reconx/core/visual_intel/catalogue.py` | 240 |
| `src/reconx/core/visual_intel/exporter.py` | 87 |
| `src/reconx/core/visual_intel/persistence.py` | 274 |
| `src/reconx/core/visual_intel/service.py` | 449 |
| `src/reconx/cli/visual_intel.py` | 230 |
| `src/reconx/api/routes/visual_intel.py` | 249 |
| `migrations/versions/p400_39_stage48_visual_content_intelligence.py` | 242 |
| `tests/unit/test_stage48_visual_intel.py` | 321 |
| `tests/unit/test_stage48_security_and_scale.py` | 188 |
| **Total Stage 48 Dedicated Code & Tests (21 files)** | **4,729** |

## 2. strict Separation of Evidence Layers

1. `VisualArtifact` (`vis_artifacts`): Immutable binary image bytes stored on disk (`SHA-256`), thumbnails, dimensions, integrity state.
2. `VisualCaptureRecord` (`vis_captures`): Per-execution capture observation linking URL, final URL, scope, viewport, DPR, engine, HTTP status, and error taxonomy (`CaptureStatus`).
3. `VisualFingerprint` (`vis_fingerprints`): Versioned `reconx_perceptual_v1` vectors (`pHash`, `dHash`, `aHash`, 48-bin RGB histogram, dominant colors, 4x4 grid).
4. `PageClassificationResult` (`vis_classifications`): 25 `PageCategory` values + 11 `InterfaceSubtype` values with supporting/contradictory signals and reviewer state.
5. `OcrExtractionResult` (`vis_ocr_results`): Explicit `source_mode` (`ocr`, `dom_text_fallback`, `unavailable`), redaction counts, and secret-free text.
6. `BrandIndicatorResult` (`vis_brand_indicators`): Conservative interface hints (`ownership_claimed=False` enforced).
7. `VisualSimilarityCluster` (`vis_similarity_clusters`): Cross-page visual grouping with explainable scores while retaining distinct canonical identities.
8. `VisualComparisonResult` (`vis_comparisons`): Stage 45 temporal comparison & highlighted diff overlays.
9. `VisualCorrelationOrAiRecord` (`vis_correlations_ai`): Separates deterministic links (`ai_generated=False`) from optional local AI assessments (`ai_generated=True`, `reviewed_state='unreviewed'`).
