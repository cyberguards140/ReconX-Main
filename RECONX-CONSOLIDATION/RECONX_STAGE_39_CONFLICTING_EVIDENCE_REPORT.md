# ReconX Stage 39 — Conflicting Evidence Report

**Source:** [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/correlator.py#L184-L227), [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/models.py#L127-L135)

## 1. Conflict Taxonomy & Preservation Policy
Default `conflicting_evidence_policy = preserve_conflicting_candidates` retains contradictory signals instead of silently discarding one:
- `provider_contradiction`: Multiple competing CDN providers detected on the same domain (e.g., `CF-Ray` + `Fastly X-Served-By` + CloudFront CNAME), downgrading `confidence_band` to `CONFLICTING`.
- `origin_edge_ambiguity`: Same domain exhibits both `EDGE_STRONGLY_INDICATED` and `HOSTING_INDICATED` IPs; sets `origin_edge_state = CONFLICTING_EVIDENCE` without asserting an origin IP.
- `spoof_suspicion`: Single HTTP banner (`Server: nginx`, `Server: cloudflare`, etc.) with zero DNS/ASN/TLS corroboration.
- Schema types also defined for `cdn_without_waf_split`, `cname_ip_mismatch`, and `tls_edge_mismatch`.

## 2. Verification & Limitations
- Conflict retention and non-collapse verified in `test_stage39_conflicts_overrides_optin_validation_and_history_diff` (CloudFront + Cloudflare + Fastly signals on `api.drift.example.com`), persisted in `infra_intel_conflicts`, and exposed in CLI `conflicts`, REST `/conflicts`, and Dashboard V2 `Conflicts & Overrides`.
- Explicit resolution requires human analyst review via `add_override` (`REJECT_CLASSIFICATION`, `CORRECT_PROVIDER`, `CORRECT_ROLE`, `ADJUST_CONFIDENCE`, `MARK_ORIGIN_CONFIRMED`).
