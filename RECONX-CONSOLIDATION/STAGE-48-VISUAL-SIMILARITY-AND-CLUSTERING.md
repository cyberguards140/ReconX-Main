# STAGE 48 — Visual Similarity Clustering & Canonical Identity Preservation

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Clustering Mechanics (`src/reconx/core/visual_intel/clustering.py`)

`VisualSimilarityAndHistoryEngine.build_clusters` computes pairwise visual similarity via `compare_visual_captures` across valid workspace captures and builds connected-component BFS clusters whenever `similarity_score >= threshold` (default `0.80`).

## 2. Canonical Identity Rule

Clustering groups visual observations for human inspection (`VisualSimilarityCluster.member_capture_ids` and `member_hosts`) with explainable `feature_explanation` (`similarity_level`: `exact_match`, `very_high_similarity`, `high_similarity`, `moderate_similarity`, `low_similarity`, `significant_difference`, `not_comparable`) **without** merging distinct hosts, applications, or canonical IDs (`test_fingerprinting_classifier_brands_ocr_clustering_history_and_local_ai` verified 2 distinct hosts/canonical pages preserved inside 1 shared Grafana cluster).
