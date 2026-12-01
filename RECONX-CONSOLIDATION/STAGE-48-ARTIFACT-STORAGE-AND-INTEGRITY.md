# STAGE 48 — Content-Addressed Artifact Storage & Integrity Controls

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Content-Addressed Layout & Safety Bounds

`VisualArtifactStore` (`src/reconx/core/visual_intel/storage.py`) stores image artifacts outside SQLite under `<root_dir>/<workspace_id>/<sha[:2]>/<sha>.<ext>` using `resolve_safe_artifact_file`:
- **Format Allowlist:** `png`, `jpeg`/`jpg`, `webp`. Images are decoded and re-serialized via Pillow (`Image.verify()` + pixel bound `_MAX_SAFE_PIXELS = 40,000,000` guarding decompression bombs).
- **Size & Quota Enforcement:** Rejects payloads over `max_screenshot_bytes` (default `5,242,880` bytes) and enforces `storage_quota_mb` per workspace (default `250 MB`).
- **Thumbnails:** Generates normalized `360x240` PNG gallery thumbnails when `enable_thumbnail_generation=True`.
- **Integrity Verification:** `verify_integrity` checks file existence via canonicalized root confinement and recomputes SHA-256 returning `verified`, `hash_mismatch`, or `missing`.
