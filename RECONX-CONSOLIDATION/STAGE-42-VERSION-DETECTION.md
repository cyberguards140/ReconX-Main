# STAGE 42 — Version Detection & Normalization Engine

**Implementation:** [versioning.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/versioning.py) reusing Stage 41 [version_engine.py](file:///data/home/Downloads/ReconX/src/reconx/core/tech_lifecycle/version_engine.py)

---

## 1. Multi-Method Detection Strategy

`ToolVersionDetector.detect(...)` selects the safest appropriate detection method by tool type:
- **`native_builtin`:** Inspects `reconx.__version__` (`3.0.0`) directly without spawning a subprocess (`builtin_module_version`).
- **`external_provider`:** Resolves API contract version (`provider_registry_metadata`) from Stage 40/41 provider profiles.
- **`dry_run`:** Plans executable inspection without spawning processes (`dry_run_planned`).
- **Binaries & Supporting Utilities (`cli_version_flag`):** Executes strictly allowlisted harmless version flags (`--version`, `-version`, `-v`, `-V`, `version`) with `shell=False`, explicit timeout (`check_timeout_seconds`, default `3.0s`), and output byte cap (`max_output_bytes`, default `16384`), storing redacted + SHA-256 hashed diagnostic evidence.
- **Fallback Python Package Metadata:** Uses `importlib.metadata.version(...)` cleanly for `python_cli` tools when no standalone binary path is passed.

---

## 2. Failure Isolation (Timeout / Unparseable vs Identity Mismatch)

Stage 42 cleanly separates three distinct non-version outcomes so operators receive exact remediation guidance:

| Condition | `version_scheme` | `identity_verified` | Resulting Compatibility / Health State |
|---|---|---:|---|
| Matches `not_identity_marker` or lacks `identity_marker` | `"identity_mismatch"` | `False` | `INCOMPATIBLE` / `INCOMPATIBLE_VERSION` |
| Output contains identity marker, no version regex match | `"unparseable"` | `True` | `COMPATIBILITY_UNKNOWN` / `VERSION_DETECTION_FAILED` |
| Subprocess exceeds `check_timeout_seconds` | `"timeout"` | `True` | `COMPATIBILITY_UNKNOWN` / `VERSION_DETECTION_FAILED` (does not block sibling tools) |

## 3. Verified Real-Host Normalized Detections

- `alembic`: `1.20.1` (`semver`, `/data/home/.venv/bin/alembic`)
- `curl`: `8.14.1` (`semver`, `/usr/bin/curl`)
- `git`: `2.47.3` (`semver`, `/usr/bin/git`)
- `node`: `20.19.2` (`semver`, `/usr/bin/node`)
- `openssl`: `3.5.7` (`semver`, `/usr/bin/openssl`)
- `python3`: `3.13.5` (`semver`, `/usr/bin/python3.13`)
- `native_banner`, `native_service`, `native_socket`, `native_tls`: `3.0.0` (`semver`, `python:internal`)
