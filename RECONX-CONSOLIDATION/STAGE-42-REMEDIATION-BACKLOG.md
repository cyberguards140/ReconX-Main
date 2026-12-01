# STAGE 42 — Remediation & Follow-On Backlog

1. **Operator Host Action (Outside Codebase Scope):**
   - Replace or disambiguate `/data/home/.venv/bin/httpx` (`python-httpx` CLI) from ProjectDiscovery `httpx` (e.g., install PD `httpx` in `~/go/bin/httpx` and use `configured_then_go_then_path` or `reconx tool-health configure httpx --path ~/go/bin/httpx`).
   - Node.js `20.19.2` on host is flagged `unsupported_version` (`end_of_life`); upgrade manually to Node.js `22` / `24` LTS per vendor guidance when convenient.
   - Install optional Go/apt recon binaries (`subfinder`, `dnsx`, `naabu`, `nmap`, `ffuf`, etc.) via manual guidance surfaced in `reconx tool-health updates`.
2. **Optional Live-Environment CI Profile:**
   - Add an opt-in online smoke job (explicitly opted in via `RECONX_ALLOW_LIVE_PROVIDER_TESTS=1`) to verify live HTTP schema compatibility against `api.github.com` and `pypi.org` quarterly.
3. **Playwright / Browser E2E Coverage:**
   - Add automated Playwright click-through verification for `#tab-toolhealth`, `#stage42ToolHealthSection`, detail drawer saving, and toggle persistence in future UI hardening.
4. **Upstream Parameter Coverage Expansion:**
   - Populate `min_tool_version`/`max_tool_version` annotations progressively on additional Stage 5 binary schemas beyond the initial annotated set as new binary flags evolve.
5. **Proceed to Stage 43 When Authorized:**
   - Stage 42 is self-contained cleanly at Alembic `p400_33 (head)` ready for subsequent roadmap stages.
