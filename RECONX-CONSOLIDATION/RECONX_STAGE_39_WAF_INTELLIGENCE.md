# ReconX Stage 39 — WAF Intelligence Report

**Source:** [rules.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/rules.py#L61-L73), [correlator.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/correlator.py#L140-L157)

## 1. Passive WAF Product Identification & Posture States
Stage 39 covers `12` canonical WAF products via `19` passive metadata, cookie-name, header, and observed block-response pattern rules:
- Cloudflare WAF (`__cf_bm`, `cf_clearance`, block signatures), AWS WAF (`x-amzn-errortype`, AWS WAF response signatures), Azure WAF, Google Cloud Armor, Akamai App & API Protector (`_abck`, `ak_bmsc`, `bm_sz`, `x-akamai-session-info`), Imperva WAF (`visid_incap_*`, `incap_ses_*`, `nlbi_*`, incident templates), F5 Advanced WAF (`TS*`, `BIGipServer`, support ID block pages), Fortinet FortiWeb (`FORTIWAFSID`), Barracuda WAF, ModSecurity, Nginx App Protect, Sucuri WAF (`X-Sucuri-ID`, `Sucuri/Cloudproxy`).
- `waf_state` distinguishes `EXPLICITLY_IDENTIFIED_PRODUCT`, `WAF_BEHAVIOR_OBSERVED`, `STRONG_WAF_PROVIDER`, `SUSPECTED_WAF_PRESENCE`, `CDN_DETECTED_WAF_UNKNOWN`, `NO_WAF_EVIDENCE`, and `CONFLICTING_EVIDENCE`.
- `InfraIntelSession.summary_counts["waf_count"]` accurately counts `infra_role == InfraCategory.WAF` products (refined in Stage 39 core review).

## 2. Safety Boundary (Zero Active Evasion)
Stage 39 NEVER sends WAF bypass payloads, SQLi/XSS trigger probes, or active evasion tests (`prevent_waf_bypass_probes=True` mandatory guard).

## 3. Limitations
- Passive observation cannot detect silent WAF rulesets in monitor/log-only mode when no vendor headers, cookie names, or mitigation banners are present.
