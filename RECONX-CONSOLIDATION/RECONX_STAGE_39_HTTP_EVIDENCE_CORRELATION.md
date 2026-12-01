# ReconX Stage 39 — HTTP Evidence Correlation Report

**Source:** [ingestion.py](file:///data/home/Downloads/ReconX/src/reconx/core/infra_intel/ingestion.py#L547-L689)

## 1. Correlated HTTP Metadata & Redaction
Consumes Stage 24 `HttpResponseObservation` objects, raw `--http-json` responses, and strictly opt-in bounded `HEAD`/`GET` validation outputs:
- **Headers (`sanitize_header_pair`):** Evaluates `Server`, `Via`, `CF-Ray`, `CF-Cache-Status`, `X-Amz-Cf-Id`, `X-Amz-Cf-Pop`, `X-Azure-Ref`, `X-Served-By`, `X-Fastly-Request-ID`, `X-Akamai-Transformed`, `X-Envoy-Upstream-Service-Time`, `X-Varnish`, `X-Vercel-Id`, `X-Nf-Request-Id`, `Fly-Request-Id`, `X-Sucuri-ID`, while redacting `Authorization`, `Cookie`, `Set-Cookie`, `X-API-Key`, tokens, and secrets BEFORE rule evaluation.
- **Cookies (Names Only):** Inspects only cookie names (e.g., `__cf_bm`, `cf_clearance`, `incap_ses_*`, `_abck`, `FORTIWAFSID`, `AWSALB`, `HAPROXY_*`, `SERVERID`) and discards all cookie values.
- **WAF Response Signatures:** Correlates mitigation/challenge body snippets (bounded to 64KB) into `WAF_BEHAVIOR_OBSERVED` / `EXPLICITLY_IDENTIFIED_PRODUCT`.

## 2. Verification & Limitations
- Verified across `HttpResponseObservation` and raw JSON inputs in `test_stage39_dns_cname_loop_and_multi_cdn_waf_separation`, `test_stage39_multi_stage_reuse_and_conservative_origin_edge`, and `test_stage39_redaction_xss_csv_traversal_and_fk_cascade`.
- HTTP headers marked `spoofable=True` alone are discounted cleanly (`<= 0.72`) and flagged with `SPOOF_SUSPICION` without multi-source corroboration.
