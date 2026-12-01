# STAGE 42 — Tool Identity Verification & Multi-Path Discovery

**Implementation:** [discovery.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/discovery.py) & [versioning.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/versioning.py)

---

## 1. Multi-Path Discovery Architecture

`MultiPathExecutableDiscovery.discover_candidates(...)` enumerates **every** matching executable candidate across the system rather than stopping at the first `shutil.which` match:

1. **Explicit User Selection (`user_configured`):** Persisted path in SQLite `th_config_settings`.
2. **Active Virtual Environment / Python Prefix Bin (`venv_bin`):** `os.path.dirname(os.path.abspath(sys.executable))` and `Path(sys.prefix) / "bin"` — preserved **without** collapsing `.venv/bin/python3` symlinks before enumeration so venv tools such as `alembic` are discovered cleanly.
3. **Custom User Search Paths (`custom_search_paths`):** Per-tool or audit-wide directories.
4. **Go Toolchains (`go_bin`):** `$GOPATH/bin` and `~/go/bin`.
5. **System & User Local Paths (`path_env`, `system_standard`):** Ordered `$PATH` segments plus `/usr/local/bin`, `/usr/bin`, `/bin`, `~/.local/bin`, `~/.cargo/bin`.
6. **Fallback `shutil.which`:** Ensures parity even on non-standard wrappers.

Every discovered candidate records `candidate_path`, `resolved_path` (`os.path.realpath`), `discovery_source`, `priority_order`, `exists_flag`, `executable_flag`, `is_symlink`, `symlink_target`, `file_size`, `rejection_reason`, and `selected_flag`.

---

## 2. Binary Identity Verification (Solving Name Collisions)

Command-name equivalence never guarantees tool identity. Stage 42 enforces both:
- **`identity_marker`:** Regex required in diagnostic output for positive identity confirmation (e.g., `"Nmap version"` for `nmap`, `"projectdiscovery|current version"` for PD `httpx`).
- **`not_identity_marker`:** Regex rejecting known name-colliding foreign CLIs (e.g., `"Usage: httpx \\[OPTIONS\\] URL"` for Python's `python-httpx` CLI).

### Verified Real-Host Demonstration (`httpx`)

| Subsystem | Check Method | Result on `/data/home/.venv/bin/httpx` |
|---|---|---|
| Stage 4 `reconx doctor` | `shutil.which("httpx")` | **`PASS`** (false positive) |
| Stage 42 `ToolVersionDetector` | `-version` + `not_identity_marker` (`Usage: httpx \[OPTIONS\] URL`) | **`INCOMPATIBLE_VERSION`** (`identity_mismatch`, `execution_readiness = blocked`) |

This real container collision confirms why identity verification is mandatory before adapter execution.
