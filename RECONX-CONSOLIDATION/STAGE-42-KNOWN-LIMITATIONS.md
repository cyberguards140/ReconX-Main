# STAGE 42 — Known Limitations & Honest Verification Boundaries

In strict compliance with Stage 42 Section 27 honesty rules:

1. **External Release Lookups Tested via Mock Transports (`PARTIAL` on Live Network Feeds):**
   - Consent gating, URL SSRF validation, Stage 40 quota/circuit tracking, JSON normalization, and manual upgrade guidance were verified end-to-end against mocked GitHub (`v2.16.0`), `endoflife.date` (`200`), PyPI, and HTTP `401`/`429` responders; live internet polls of `api.github.com` / `pypi.org` were not executed in offline automated tests.
2. **Optional Recon Binaries Missing on Container Host:**
   - The evaluation host does not have external Go/apt recon packages installed (`subfinder`, `dnsx`, `naabu`, `nmap`, `masscan`, `gobuster`, `ffuf`, `katana`, `gau`, `waybackurls`, `amass`, etc.). Their healthy execution was tested cleanly via controlled script fixtures (`subfinder`, `nmap`, `gobuster`) and live host binaries (`alembic`, `curl`, `git`, `openssl`, `python3`, `node`, plus colliding Python `httpx`).
3. **Browser DOM Execution Not Run Under Headless Chromium:**
   - Dashboard V2 (`#view-toolhealth`, `#tab-toolhealth`, `TOOL_PARAMETER_CATALOG['tool_health']`) was validated via structural HTML/JS checks and `node --check` (`exit 0`), not an interactive browser engine click session.
4. **Wordlists Absent by Default:**
   - Standard host SecLists/wordlist paths are not populated on this test container; marked honestly under optional dependencies.
5. **Pre-Existing Non-Stage-42 Test Failures Remain Out of Scope:**
   - Pre-existing repository/host assertions outside Stage 42 (legacy CLI crawl/JS flags, stepwise `downgrade -1` table drops, and host `nmap` expectation) remain documented cleanly without altering unrelated legacy suites.
