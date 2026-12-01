# ReconX Stage 40 — Reputation & Threat Intelligence Providers Report

**Primary Category:** `ProviderCategory.REPUTATION_THREAT` (`reputation_threat`)  
**Source:** [adapters.py](file:///data/home/Downloads/ReconX/src/reconx/core/external_intel/providers/adapters.py#L125-L228) (`alienvault_otx`) & `#L1154-1350` (`virustotal`, `abuseipdb`, `urlhaus`, `threatfox`)

---

## 1. Integrated Providers & Strict Separation from Vulnerabilities
ReconX keeps third-party reputation/threat verdicts strictly advisory (`native_stage="advisory_reputation_only"`): a malicious detection verdict is NEVER classified as target vulnerability or exploitation proof.
1. **`virustotal`** (`VirusTotalAdapter`, `x-apikey`): Enforces free-tier documented limits (`default_rpm_limit=4`, `default_daily_limit=500`). Normalizes engine breakdown (`malicious`, `harmless`), preserving original counts in `provider_confidence_raw` & `provider_confidence_semantics`.
2. **`abuseipdb`** (`AbuseIpdbAdapter`, `Key` header): Enforces free daily budget (`default_daily_limit=1000`); preserves `abuseConfidenceScore` semantics cleanly.
3. **`alienvault_otx`** (`AlienVaultOtxBridgeAdapter`, *Existing Reuse*): Preserves `pulse_count` and passive DNS/URL observations.
4. **`urlhaus`** (`UrlhausAdapter`, `Auth-Key` header) & **`threatfox`** (`ThreatFoxAdapter`, `Auth-Key` header): Updated from legacy anonymous access to abuse.ch's authenticated `Auth-Key` header contract per current official documentation.

## 2. Verification & Limitations
- Reputation queries are **disabled by default** in `passive_keyless_public` profile (`enable_reputation_providers=False`), preventing unnecessary leakage of target identifiers until explicitly enabled (`threat_and_reputation_triage` or explicit flag).
- Multi-provider reputation disagreements (`virustotal` flagged vs `alienvault_otx` clean) passed verification in `test_stage40_cross_stage_correlation_conflicts_history_and_stage22_graph` (`ConflictKind.CONFIDENCE_DISAGREEMENT`).
