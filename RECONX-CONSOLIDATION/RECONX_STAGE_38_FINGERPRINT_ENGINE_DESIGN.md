# ReconX Stage 38 — Fingerprint Engine Design

## 1. Multi-Pass Execution Pipeline
1. **Configuration Resolution (`resolve_stage38_config`)**: Evaluates profile defaults (`passive_standard` baseline + profile deltas), overlays researcher explicit overrides, records `ConfigValueSource` provenance, and forcibly clamps all 4 mandatory privacy flags ON.
2. **Master Gate Check**: When `enable_tech_fingerprinting=False`, records `status="disabled"` with zero evaluations.
3. **Cancellation Checkpoints**: Checks `allow_cancellation` between response batches, HTML pages, and assets.
4. **Indexed Rule Evaluation (`ingestion.py`)**:
   - **O(1) Header Dispatch**: Only rules indexed for observed lowercase header names (`header_rules_for(hname)`) are evaluated.
   - **Cookie Name Dispatch**: Evaluates `RuleMatchingMethod.COOKIE_NAME` exclusively against cookie names (`c_raw.split("=", 1)[0]`), never values.
   - **HTML Body & Embedded Asset URL Extraction**: Scans `<meta name="generator">`, `HTML_STRUCTURAL_REGEX`, `RESPONSE_METADATA_MATCH`, plus up to 64 embedded `<script src>` / `<link href>` URLs via `ASSET_PATH_REGEX`.
   - **Byte-Bounded Execution**: Enforces `max_response_metadata_bytes` (default 512 KiB), `max_rules_per_run` (default 2,000), and `max_assets_processed` (default 2,000).
5. **Cross-Stage Reuse**: Consumes Stage 17 `CertificateDossier`, Stage 19 `ServiceObservation`, Stage 24 `HttpResponseObservation` + `technology_fingerprint_engine`, Stages 30–37 stores, and `HttpxAdapter`/external `tech` signals cleanly.
