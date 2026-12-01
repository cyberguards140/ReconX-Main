# STAGE 49 — GUI Boolean Toggle Control Audit

**Stage:** Stage 49 — Workflow Automation, Local AI Assistance, Evidence Management & Unified Reporting Integration  
**Date:** 2026-12-01  
**Engine Version:** `49.1.0`  
**Alembic Head:** `p400_40` (`10` `wf49_*` tables)  
**Certification Status:** `PASS`  

---

Verified 1:1 parity across `734` booleans across all `38` cataloged tools (`144` binary CLI booleans + `590` subsystem booleans), including all **`52` boolean controls** in `unified_workflow` (`47` interactive ON/OFF switches + `5` locked mandatory guards):

| Parameter ID | Label | Default | CLI Flag | Lock Policy | Parity |
|---|---|---|---|---|---|
| `unified_workflow.enable_domain_discovery` | Enable Domain Discovery Step | `True` | `--domain-discovery` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_subdomain_enum` | Enable Subdomain Enumeration | `True` | `--subdomain-enum` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_dns_intel` | Enable DNS Intelligence | `True` | `--dns-intel` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_ip_asn_intel` | Enable IP & ASN Intelligence | `True` | `--ip-asn-intel` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_certificate_intel` | Enable Certificate Intelligence | `True` | `--cert-intel` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_port_discovery` | Enable Port Discovery | `False` | `--port-discovery` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_service_detection` | Enable Service Detection | `False` | `--service-detect` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_tls_inspection` | Enable TLS Configuration Analysis | `True` | `--tls-inspect` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_http_probing` | Enable HTTP Probing | `True` | `--http-probe` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_crawling` | Enable Web Crawling | `False` | `--crawl` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_content_discovery` | Enable Content Discovery | `False` | `--content-discovery` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_js_analysis` | Enable JavaScript Asset Intelligence | `True` | `--js-analysis` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_api_discovery` | Enable API & Schema Intelligence | `True` | `--api-discovery` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_parameter_intel` | Enable API Parameter Intelligence | `True` | `--param-intel` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_tech_fingerprinting` | Enable Technology Fingerprinting | `True` | `--tech-fingerprint` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_waf_cdn_hosting` | Enable WAF/CDN/Hosting Intel | `True` | `--waf-cdn-hosting` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_external_providers` | Enable External Intel Providers | `False` | `--external-providers` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.require_external_provider_consent` | Require Explicit Provider Consent | `True` | `--require-provider-consent` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_tech_lifecycle` | Enable Tech Lifecycle Intelligence | `True` | `--tech-lifecycle` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_tool_health_preflight` | Run Stage 42 Tool Health Preflight | `True` | `--tool-health-preflight` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_deduplication` | Run Stage 43 Deduplication | `True` | `--dedup` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_correlation` | Run Stage 44 Cross-Source Correlation | `True` | `--correlate` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_historical_comparison` | Run Stage 45 Historical Comparison | `True` | `--history-compare` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_graph_projection` | Update Stage 46 Graph Explorer | `True` | `--graph-projection` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_repo_intel` | Run Stage 47 Repository Intelligence | `True` | `--repo-intel` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_visual_intel` | Run Stage 48 Visual Intelligence | `True` | `--visual-intel` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_ocr` | Enable Optional OCR in Visual Steps | `False` | `--ocr` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_intelligence_synthesis` | Run Deterministic Synthesis Engine | `True` | `--synthesize` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_evidence_indexing` | Index Unified Evidence & Lineage | `True` | `--index-evidence` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.verify_evidence_hashes` | Verify Evidence Cryptographic Hashes | `True` | `--verify-hashes` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_local_ai` | Enable Optional Local AI Assistant | `False` | `--local-ai` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.ai_deterministic_fallback` | Deterministic Fallback When AI Offline | `True` | `--ai-fallback` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_nl_assistant` | Enable Natural-Language Local Search | `True` | `--nl-assistant` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.ai_require_citation_validation` | Validate AI Citations Against DB IDs | `True` | `--ai-validate-citations` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.ai_strip_prompt_injection` | Neutralize Prompt Injection Payloads | `True` | `--ai-strip-injection` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.auto_generate_report` | Auto-Generate Report On Completion | `True` | `--auto-report` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.enable_checkpointing` | Persist Resumable Step Checkpoints | `True` | `--checkpointing` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.allow_step_reuse` | Reuse Fresh Existing Evidence | `True` | `--allow-reuse` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.allow_partial_completion` | Preserve Valid Results on Partial Fail | `True` | `--partial-ok` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.allow_retry_transient` | Retry Transient Step Failures | `True` | `--retry-transient` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.allow_retry_billable_external` | Allow Retrying Billable External Steps | `False` | `--retry-billable` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.allow_local_harness` | Allow Local Test Harness Scope | `False` | `--allow-local-harness` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.dry_run` | Dry-Run Plan Without Tool Execution | `False` | `--dry-run` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.strict_scope_isolation` | Enforce Authorized Scope On Every Step | `True` | `--strict-scope` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.audit_all_operations` | Record Immutable Workflow Audit Log | `True` | `--audit` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.redact_secrets_and_pii` | Redact Secrets & PII Before Storage | `True` | `--redact-secrets` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.redact_report_exports` | Scrub Exports & Neutralize Injection | `True` | `--redact-exports` | Functional GUI Toggle + API/CLI | `PASS` |
| `unified_workflow.forbid_arbitrary_command_exec` | Guard: Block Arbitrary AI/Shell Exec | `True` | `--guard-no-exec` | LOCKED ON (`mandatory_guard`) | `PASS` |
| `unified_workflow.enforce_authorized_scope_guard` | Guard: Block Private/Out-of-Scope Targets | `True` | `--guard-scope` | LOCKED ON (`mandatory_guard`) | `PASS` |
| `unified_workflow.forbid_cloud_ai_upload_by_default` | Guard: Block Cloud AI Data Transmission | `True` | `--guard-local-ai-only` | LOCKED ON (`mandatory_guard`) | `PASS` |
| `unified_workflow.forbid_unconfirmed_ai_execution` | Guard: Require Confirmation For AI Plans | `True` | `--guard-ai-confirm` | LOCKED ON (`mandatory_guard`) | `PASS` |
| `unified_workflow.forbid_unverified_vuln_claims` | Guard: No Unverified Vulnerability Claims | `True` | `--guard-no-vuln-claims` | LOCKED ON (`mandatory_guard`) | `PASS` |
