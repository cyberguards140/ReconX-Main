# STAGE 49 — Reusable Workflow Template Inventory (A–H)

**Stage:** Stage 49 — Workflow Automation, Local AI Assistance, Evidence Management & Unified Reporting Integration  
**Date:** 2026-12-01  
**Engine Version:** `49.1.0`  
**Alembic Head:** `p400_40` (`10` `wf49_*` tables)  
**Certification Status:** `PASS`  

---

- **`domain_intelligence_workflow` (A. Domain Intelligence Workflow)**: 9 steps — Domain validation -> subdomains -> permutations -> DNS -> IP/ASN -> certificates -> history -> evidence -> report.
- **`network_intelligence_workflow` (B. Network Intelligence Workflow)**: 9 steps — Authorized network scope -> IP/CIDR -> port discovery -> service ID -> versions -> TLS -> topology -> evidence -> report.
- **`web_application_workflow` (C. Web Application Intelligence Workflow)**: 11 steps — HTTP -> crawl -> content -> app mapping -> JS assets -> endpoints -> API -> params -> tech -> WAF/CDN -> visual -> evidence -> report.
- **`api_intelligence_workflow` (D. API Intelligence Workflow)**: 8 steps — API reference discovery -> OpenAPI/Swagger -> endpoint inventory -> parameter intel -> frontend/backend correlation -> history -> report.
- **`infrastructure_intelligence_workflow` (E. Infrastructure Intelligence Workflow)**: 7 steps — Domain & DNS -> IP/ASN -> certificates -> services -> cloud/hosting -> CDN/WAF -> graph mapping -> history -> report.
- **`repository_metadata_workflow` (F. Repository & Metadata Workflow)**: 6 steps — Public repo references -> metadata extraction -> manifests/lockfiles -> source maps -> tech correlation -> history -> evidence -> report.
- **`visual_content_workflow` (G. Visual & Content Workflow)**: 5 steps — Page selection -> headless screenshots -> classification -> perceptual hashing -> OCR fallback -> clustering -> visual diff -> evidence -> report.
- **`comprehensive_intelligence_workflow` (H. Comprehensive Intelligence Workflow)**: 14 steps — Unified end-to-end orchestration connecting domain, DNS, HTTP, JS/API, tech/lifecycle, repo, visual, dedup, correlation, history, synthesis & reporting.

Supports cloning (`clone_template`), step enable/disable overrides, immutable built-in preservation, and size-bounded safe YAML/JSON import/export.
