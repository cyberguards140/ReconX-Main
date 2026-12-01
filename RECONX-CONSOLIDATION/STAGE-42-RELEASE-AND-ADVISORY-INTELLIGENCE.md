# STAGE 42 — Release Metadata & Advisory Intelligence

**Implementation:** [updates.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/updates.py) reusing Stage 41 [providers.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/providers.py) & Stage 40 security/quota controls.

---

## 1. Official Release Feed Allowlist

Outbound update metadata checks are restricted strictly to SSRF-validated official vendor endpoints:

| Feed ID | Allowed Hostname | Tool Families Covered |
|---|---|---|
| `github_releases` | `api.github.com` | ProjectDiscovery (`subfinder`, `httpx`, `dnsx`, `naabu`, `katana`, `chaos-client`), `nmap`, `ffuf`, `gobuster`, `gau`, `waybackurls`, `amass`, `assetfinder`, `findomain`, `rustscan`, `zgrab2`, `sslscan`, `testssl.sh`, `openssl` |
| `pypi_json` | `pypi.org` | `alembic`, `theHarvester`, `shodan`, Python ecosystem tooling |
| `nodejs_dist` | `nodejs.org` | Node.js LTS/Current streams |
| `python_devguide` | `peps.python.org` | Python release & security-fix branch metadata |
| `endoflife_date` | `endoflife.date` | Vendor lifecycle cycles reused seamlessly from Stage 41 |
| `npm_registry` | `registry.npmjs.org` | Node package metadata |

---

## 2. Untrusted Release Metadata Handling

Response bodies from external release APIs are treated strictly as untrusted data:
1. Bounded by `max_output_bytes` and HTTP `check_timeout_seconds`.
2. Excerpted & secret-redacted via `capture_redacted_excerpt(...)` (never passed to shell execution or CLI argument builders).
3. Highest stable non-prerelease version computed cleanly via Stage 41 `_ver_cmp` (prereleases filtered unless `release_channel_filter` opts in).
4. Major version bumps (`major > installed_major`) automatically flag `UpdateAvailabilityState.MAJOR_UPDATE_AVAILABLE` and surface `changed_args` breaking-change hints alongside manual backup advice.
