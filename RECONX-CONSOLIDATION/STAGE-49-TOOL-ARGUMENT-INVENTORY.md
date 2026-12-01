# STAGE 49 — Cross-Tool Argument & Binary Inspection Inventory

**Stage:** Stage 49 — Workflow Automation, Local AI Assistance, Evidence Management & Unified Reporting Integration  
**Date:** 2026-12-01  
**Engine Version:** `49.1.0`  
**Alembic Head:** `p400_40` (`10` `wf49_*` tables)  
**Certification Status:** `PASS`  

---

## 1. Host Executable Verification (Section 20 Actual Inspection)

- **Installed & `--help` Inspected on Host:**
  - `/usr/bin/chromium` (`Chromium 154.0.8037.57 built on Debian GNU/Linux 13 (trixie)`)
  - `/usr/bin/google-chrome` (`Google Chrome 158.0.8127.36`)
  - `/usr/bin/curl` (`curl 8.14.1`)
  - `/usr/bin/git` (`git version 2.47.3`)
  - `/data/home/.venv/bin/httpx` (Python HTTP CLI library `httpx 0.28.1`, distinct from Go ProjectDiscovery `httpx`)
- **Missing External Binaries on Host (Not Fabricated / Auto-Installed):** `subfinder`, `dnsx`, Go `httpx`, `nmap`, `masscan`, `naabu`, `katana`, `ffuf`, `gobuster`, `amass`, `assetfinder`, `findomain`, `waybackurls`, `gau`, `sslscan`, `nuclei`, `tesseract`, `ollama` (Stage 42 honors honest `MISSING` / fallback modes).

## 2. Complete 38-Schema Cross-Tool & Subsystem Inventory (`1,144` Parameters)

| Tool / Subsystem | Category / Scope | Total Params | Booleans | Non-Bools | Supported | Unsupported |
|---|---|---:|---:|---:|---:|---:|
| `amass` | External Binary / CLI | 4 | 3 | 1 | 4 | 0 |
| `assetfinder` | External Binary / CLI | 1 | 1 | 0 | 1 | 0 |
| `chaos` | External Binary / CLI | 2 | 2 | 0 | 2 | 0 |
| `dnsx` | External Binary / CLI | 40 | 27 | 13 | 39 | 1 |
| `ffuf` | External Binary / CLI | 26 | 7 | 19 | 25 | 1 |
| `findomain` | External Binary / CLI | 2 | 2 | 0 | 2 | 0 |
| `gau` | External Binary / CLI | 16 | 4 | 12 | 16 | 0 |
| `gobuster` | External Binary / CLI | 27 | 11 | 16 | 27 | 0 |
| `httpx` | External Binary / CLI | 41 | 26 | 15 | 39 | 2 |
| `katana` | External Binary / CLI | 36 | 21 | 15 | 33 | 3 |
| `masscan` | External Binary / CLI | 2 | 0 | 2 | 2 | 0 |
| `naabu` | External Binary / CLI | 3 | 2 | 1 | 3 | 0 |
| `nikto` | External Binary / CLI | 0 | 0 | 0 | 0 | 1 |
| `nmap` | External Binary / CLI | 36 | 21 | 15 | 35 | 1 |
| `nuclei` | External Binary / CLI | 0 | 0 | 0 | 0 | 1 |
| `searchsploit` | External Binary / CLI | 0 | 0 | 0 | 0 | 1 |
| `shodan` | External Binary / CLI | 1 | 1 | 0 | 1 | 0 |
| `sslscan` | External Binary / CLI | 2 | 2 | 0 | 2 | 0 |
| `subfinder` | External Binary / CLI | 30 | 13 | 17 | 29 | 1 |
| `theharvester` | External Binary / CLI | 2 | 0 | 2 | 2 | 0 |
| `vulners` | External Binary / CLI | 0 | 0 | 0 | 0 | 1 |
| `waybackurls` | External Binary / CLI | 1 | 1 | 0 | 1 | 0 |
| `wpscan` | External Binary / CLI | 0 | 0 | 0 | 0 | 1 |
| `api_parameters` | Internal Engine (Stages 35–49) | 42 | 31 | 11 | 42 | 0 |
| `api_schema` | Internal Engine (Stages 35–49) | 34 | 21 | 13 | 34 | 0 |
| `app_communication` | Internal Engine (Stages 35–49) | 53 | 34 | 19 | 53 | 0 |
| `correlation` | Internal Engine (Stages 35–49) | 67 | 46 | 21 | 67 | 0 |
| `deduplication` | Internal Engine (Stages 35–49) | 52 | 38 | 14 | 52 | 0 |
| `evolution` | Internal Engine (Stages 35–49) | 64 | 43 | 21 | 64 | 0 |
| `external_intel` | Internal Engine (Stages 35–49) | 75 | 53 | 22 | 75 | 0 |
| `graph_explorer` | Internal Engine (Stages 35–49) | 60 | 39 | 21 | 60 | 0 |
| `infra_intel` | Internal Engine (Stages 35–49) | 63 | 38 | 25 | 63 | 0 |
| `repo_intel` | Internal Engine (Stages 35–49) | 53 | 38 | 15 | 53 | 0 |
| `tech_intel` | Internal Engine (Stages 35–49) | 63 | 41 | 22 | 63 | 0 |
| `tech_lifecycle` | Internal Engine (Stages 35–49) | 52 | 38 | 14 | 52 | 0 |
| `tool_health` | Internal Engine (Stages 35–49) | 52 | 38 | 14 | 52 | 0 |
| `unified_workflow` | Internal Engine (Stages 35–49) | 76 | 52 | 24 | 76 | 0 |
| `visual_intel` | Internal Engine (Stages 35–49) | 66 | 40 | 26 | 66 | 0 |
| **TOTAL (`38` schemas)** | **23 External + 15 Subsystems** | **1144** | **734** | **410** | **1130** | **14** |

## 3. Stage 49 `unified_workflow` (`76` Parameters)

| Parameter ID | Type | Control | Group | CLI Flag | Default | Guard Lock |
|---|---|---|---|---|---|---|
| `unified_workflow.profile` | enum | dropdown | general | `--profile` | `balanced_passive_orchestration` | Configurable |
| `unified_workflow.enable_domain_discovery` | boolean | toggle | discovery | `--domain-discovery` | `True` | Configurable |
| `unified_workflow.enable_subdomain_enum` | boolean | toggle | discovery | `--subdomain-enum` | `True` | Configurable |
| `unified_workflow.enable_dns_intel` | boolean | toggle | discovery | `--dns-intel` | `True` | Configurable |
| `unified_workflow.enable_ip_asn_intel` | boolean | toggle | discovery | `--ip-asn-intel` | `True` | Configurable |
| `unified_workflow.enable_certificate_intel` | boolean | toggle | discovery | `--cert-intel` | `True` | Configurable |
| `unified_workflow.enable_port_discovery` | boolean | toggle | probe | `--port-discovery` | `False` | Configurable |
| `unified_workflow.enable_service_detection` | boolean | toggle | probe | `--service-detect` | `False` | Configurable |
| `unified_workflow.enable_tls_inspection` | boolean | toggle | discovery | `--tls-inspect` | `True` | Configurable |
| `unified_workflow.enable_http_probing` | boolean | toggle | probe | `--http-probe` | `True` | Configurable |
| `unified_workflow.enable_crawling` | boolean | toggle | discovery | `--crawl` | `False` | Configurable |
| `unified_workflow.enable_content_discovery` | boolean | toggle | discovery | `--content-discovery` | `False` | Configurable |
| `unified_workflow.enable_js_analysis` | boolean | toggle | discovery | `--js-analysis` | `True` | Configurable |
| `unified_workflow.enable_api_discovery` | boolean | toggle | discovery | `--api-discovery` | `True` | Configurable |
| `unified_workflow.enable_parameter_intel` | boolean | toggle | discovery | `--param-intel` | `True` | Configurable |
| `unified_workflow.enable_tech_fingerprinting` | boolean | toggle | discovery | `--tech-fingerprint` | `True` | Configurable |
| `unified_workflow.enable_waf_cdn_hosting` | boolean | toggle | discovery | `--waf-cdn-hosting` | `True` | Configurable |
| `unified_workflow.enable_external_providers` | boolean | toggle | network | `--external-providers` | `False` | Configurable |
| `unified_workflow.require_external_provider_consent` | boolean | toggle | authentication | `--require-provider-consent` | `True` | Configurable |
| `unified_workflow.enable_tech_lifecycle` | boolean | toggle | discovery | `--tech-lifecycle` | `True` | Configurable |
| `unified_workflow.enable_tool_health_preflight` | boolean | toggle | general | `--tool-health-preflight` | `True` | Configurable |
| `unified_workflow.enable_deduplication` | boolean | toggle | filter | `--dedup` | `True` | Configurable |
| `unified_workflow.enable_correlation` | boolean | toggle | discovery | `--correlate` | `True` | Configurable |
| `unified_workflow.enable_historical_comparison` | boolean | toggle | output | `--history-compare` | `True` | Configurable |
| `unified_workflow.enable_graph_projection` | boolean | toggle | output | `--graph-projection` | `True` | Configurable |
| `unified_workflow.enable_repo_intel` | boolean | toggle | discovery | `--repo-intel` | `True` | Configurable |
| `unified_workflow.enable_visual_intel` | boolean | toggle | discovery | `--visual-intel` | `True` | Configurable |
| `unified_workflow.enable_ocr` | boolean | toggle | discovery | `--ocr` | `False` | Configurable |
| `unified_workflow.enable_intelligence_synthesis` | boolean | toggle | output | `--synthesize` | `True` | Configurable |
| `unified_workflow.enable_evidence_indexing` | boolean | toggle | output | `--index-evidence` | `True` | Configurable |
| `unified_workflow.verify_evidence_hashes` | boolean | toggle | general | `--verify-hashes` | `True` | Configurable |
| `unified_workflow.enable_local_ai` | boolean | toggle | advanced | `--local-ai` | `False` | Configurable |
| `unified_workflow.ai_deterministic_fallback` | boolean | toggle | advanced | `--ai-fallback` | `True` | Configurable |
| `unified_workflow.enable_nl_assistant` | boolean | toggle | advanced | `--nl-assistant` | `True` | Configurable |
| `unified_workflow.ai_require_citation_validation` | boolean | toggle | advanced | `--ai-validate-citations` | `True` | Configurable |
| `unified_workflow.ai_strip_prompt_injection` | boolean | toggle | advanced | `--ai-strip-injection` | `True` | Configurable |
| `unified_workflow.auto_generate_report` | boolean | toggle | output | `--auto-report` | `True` | Configurable |
| `unified_workflow.enable_checkpointing` | boolean | toggle | timing | `--checkpointing` | `True` | Configurable |
| `unified_workflow.allow_step_reuse` | boolean | toggle | timing | `--allow-reuse` | `True` | Configurable |
| `unified_workflow.allow_partial_completion` | boolean | toggle | general | `--partial-ok` | `True` | Configurable |
| `unified_workflow.allow_retry_transient` | boolean | toggle | timing | `--retry-transient` | `True` | Configurable |
| `unified_workflow.allow_retry_billable_external` | boolean | toggle | timing | `--retry-billable` | `False` | Configurable |
| `unified_workflow.allow_local_harness` | boolean | toggle | advanced | `--allow-local-harness` | `False` | Configurable |
| `unified_workflow.dry_run` | boolean | toggle | general | `--dry-run` | `False` | Configurable |
| `unified_workflow.strict_scope_isolation` | boolean | toggle | target | `--strict-scope` | `True` | Configurable |
| `unified_workflow.audit_all_operations` | boolean | toggle | advanced | `--audit` | `True` | Configurable |
| `unified_workflow.redact_secrets_and_pii` | boolean | toggle | general | `--redact-secrets` | `True` | Configurable |
| `unified_workflow.redact_report_exports` | boolean | toggle | output | `--redact-exports` | `True` | Configurable |
| `unified_workflow.forbid_arbitrary_command_exec` | boolean | toggle | advanced | `--guard-no-exec` | `True` | Locked ON |
| `unified_workflow.enforce_authorized_scope_guard` | boolean | toggle | advanced | `--guard-scope` | `True` | Locked ON |
| `unified_workflow.forbid_cloud_ai_upload_by_default` | boolean | toggle | advanced | `--guard-local-ai-only` | `True` | Locked ON |
| `unified_workflow.forbid_unconfirmed_ai_execution` | boolean | toggle | advanced | `--guard-ai-confirm` | `True` | Locked ON |
| `unified_workflow.forbid_unverified_vuln_claims` | boolean | toggle | advanced | `--guard-no-vuln-claims` | `True` | Locked ON |
| `unified_workflow.max_concurrent_workflows` | integer | number | timing | `--max-workflows` | `2` | Configurable |
| `unified_workflow.max_concurrent_steps` | integer | number | timing | `--max-steps` | `4` | Configurable |
| `unified_workflow.per_tool_concurrency` | integer | number | timing | `--per-tool-conc` | `2` | Configurable |
| `unified_workflow.per_target_concurrency` | integer | number | timing | `--per-target-conc` | `2` | Configurable |
| `unified_workflow.network_request_budget` | integer | number | timing | `--net-budget` | `250` | Configurable |
| `unified_workflow.request_rate_limit_rps` | decimal | number | timing | `--rate-limit` | `5.0` | Configurable |
| `unified_workflow.execution_timeout_seconds` | integer | number | timing | `--exec-timeout` | `1800` | Configurable |
| `unified_workflow.step_timeout_seconds` | integer | number | timing | `--step-timeout` | `300` | Configurable |
| `unified_workflow.storage_budget_mb` | integer | number | timing | `--storage-mb` | `512` | Configurable |
| `unified_workflow.screenshot_budget` | integer | number | timing | `--screenshot-budget` | `25` | Configurable |
| `unified_workflow.ocr_budget` | integer | number | timing | `--ocr-budget` | `25` | Configurable |
| `unified_workflow.ai_inference_budget` | integer | number | advanced | `--ai-budget` | `20` | Configurable |
| `unified_workflow.ai_context_max_tokens` | integer | number | advanced | `--ai-ctx-tokens` | `2048` | Configurable |
| `unified_workflow.ai_output_max_tokens` | integer | number | advanced | `--ai-out-tokens` | `512` | Configurable |
| `unified_workflow.ai_timeout_seconds` | integer | number | advanced | `--ai-timeout` | `15` | Configurable |
| `unified_workflow.external_provider_quota_budget` | integer | number | network | `--ext-quota` | `50` | Configurable |
| `unified_workflow.freshness_ttl_seconds` | integer | number | timing | `--freshness-ttl` | `3600` | Configurable |
| `unified_workflow.retry_backoff_seconds` | decimal | number | timing | `--retry-backoff` | `1.5` | Configurable |
| `unified_workflow.max_retries` | integer | number | timing | `--max-retries` | `2` | Configurable |
| `unified_workflow.local_ai_endpoint` | string | text | advanced | `--ai-endpoint` | `http://127.0.0.1:11434` | Configurable |
| `unified_workflow.local_ai_model` | string | text | advanced | `--ai-model` | `auto` | Configurable |
| `unified_workflow.default_report_format` | enum | dropdown | output | `--report-format` | `json` | Configurable |
| `unified_workflow.default_report_type` | enum | dropdown | output | `--report-type` | `executive_intelligence` | Configurable |
