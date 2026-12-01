# STAGE 43 — Multi-Strategy Duplicate Detection Engine

**Implementation:** [matcher.py](file:///data/home/Downloads/ReconX/src/reconx/core/deduplication/matcher.py) (`DuplicateMatcherEngine`)

| Strategy | Trigger & Lookup Mechanism | Auto-Associate? | Output |
|---|---|---|---|
| **1. Exact Key Matching** | Indexed $O(1)$ lookup on `(workspace_id, canonical_key)` + active alias table | Yes (if non-ambiguous & conflict-free) | `EXACT_IDENTITY_MATCH` (`1.00`) |
| **2. Structured Matching** | Scoped typed bucket comparison where **all** distinguishing fields are non-missing & identical | Yes (if `auto_associate_structured=True` & zero conflicts) | `STRONG_STRUCTURED_MATCH` (`0.94`) |
| **3. Source-Aware Host Matching** | Cross-tool host equivalents (`hostname`/`fqdn`/`subdomain`) resolving to same normalized host key | Yes (`enable_source_aware_matching`) | `EXACT` / `STRONG_STRUCTURED` |
| **4. Content-Hash Correlation** | Equal `content_hash` across distinct URLs/assets | **Never** auto-merges URLs | `DuplicateCandidateRecord` (`0.82`) |
| **5. Lexical Similarity Candidates** | Indexed prefix/suffix blocked trigram Jaccard similarity $\ge$ `similarity_threshold` (`0.78`) | **Never** auto-merges | `PROBABLE_MATCH` / `WEAK_SIMILARITY` pending candidate |
| **6. Conflict Guard** | Distinguishing field mismatch on colliding label/key | **Blocks merge cleanly** | `CONFLICTING_MATCH` + `IdentityConflictRecord` |
