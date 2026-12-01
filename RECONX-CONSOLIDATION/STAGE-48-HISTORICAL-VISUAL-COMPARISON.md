# STAGE 48 — Stage 45 Historical Visual Comparison & Diff Overlays

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Temporal Comparison (`VisualChangeType`)

When prior captured states exist for a normalized URL in `vis_captures`, `VisualIntelService` runs `compare_visual_captures(..., generate_diff_overlay=True)` and stores historical comparison rows in `vis_comparisons` plus red-highlighted diff PNG overlays in `VisualArtifactStore`.

## 2. Environment-Change & Non-Deletion Guards

- Explicitly compares `(viewport_width, viewport_height)` and `rendering_engine`; differing capture conditions emit `environment_diff_notes` and classify as `rendering_environment_diff` / `comparable=False` rather than claiming layout compromise.
- Missing artifacts return `incomplete_capture` (`comparable=False`) and never fabricate removed/deleted pages.
