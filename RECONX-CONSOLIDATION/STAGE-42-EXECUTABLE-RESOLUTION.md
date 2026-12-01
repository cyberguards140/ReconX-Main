# STAGE 42 — Executable Resolution Policies & Path Safety

**Implementation:** [discovery.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/discovery.py) & [security.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/security.py)

---

## 1. Configurable Resolution Policies (`path_resolution_policy`)

| Policy | Precedence Order | Intended Use Case |
|---|---|---|
| `configured_then_go_then_path` *(default)* | User-configured → Go bin → venv → custom → `$PATH` → system standard | Prefers explicit user overrides & compiled Go security binaries over distro packages |
| `prefer_system_path` | User-configured → `$PATH` / system → venv → Go bin | Honors standard OS package installations (`apt`/`dnf`) first |
| `configured_only` | User-configured path exclusively | Strict reproducible environments pinning exact verified binaries |

When multiple distinct executable targets exist (`len({c.resolved_path for c in candidates if c.executable_flag}) > 1`), Stage 42 flags `metadata.ambiguous_candidates = True` and emits deterministic collision warnings unless `allow_ambiguous_executable = True`. On this host, multiple executable paths were cleanly detected (`14` total candidates across `11` local binaries/utilities: e.g., `python3` had `3` candidates, `node` `3`, `curl` `2`, `git` `2`, `openssl` `2`).

---

## 2. Strict Path & Symlink Validation (`validate_safe_executable_path`)

Any user-configured or discovered path must satisfy every constraint:
1. Must be non-empty, absolute (`Path.is_absolute()`), and free of `..` parent traversal segments.
2. Rejected if null bytes or shell metacharacters (`[;|&\`$\n\r\x00'\"><]`) appear.
3. Symlink resolution checks `os.path.realpath` and confirms the resolved target exists and is a regular file (`is_file()`).
4. **Symlink Basename Anti-Substitution Check:** Both original basename **and** resolved symlink target basename must match the expected binary family (`python3 -> python3.13` and `node -> nodejs` permitted cleanly; arbitrary substitution such as `nmap -> sh` raises `ValueError`).
