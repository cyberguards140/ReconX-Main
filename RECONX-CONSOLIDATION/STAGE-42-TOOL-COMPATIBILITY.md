# STAGE 42 — Tool Compatibility Model

**Implementation:** [compatibility.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/compatibility.py) & [models.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/models.py)

---

## 1. Compatibility States (`CompatibilityState` Enum)

Stage 42 models explicit compatibility states instead of conflating installation with adapter readiness:

| State | Meaning | Real Host Count (`quick_local_health`) |
|---|---|---:|
| `fully_compatible_tested` | Installed & verified inside `[min_supported_version, max_tested_version]` or built-in/provider contract | `39` |
| `compatible_untested_recent` | Newer than `max_tested_version` without known breakage (e.g., host `openssl 3.5.7` > tested `3.4.0`) | `1` |
| `partially_compatible` | Preview/experimental binary whose adapter lacks Level-5 execution or has minor flag warnings | `5` |
| `unsupported` | Below `min_supported_version` (older unsupported branch) | `0` |
| `incompatible` | Foreign binary identity collision (`httpx` Python CLI) or `known_incompatible_versions` match | `1` |
| `compatibility_unknown` | Missing binary or version detection failure / timeout (`version_scheme in {unparseable, timeout}`) | `21` |
| `deprecated_adapter` | Retired under ReconX pure-recon policy (`nuclei`, `nikto`, `wpscan`, `searchsploit`, `vulners`) | `5` |

---

## 2. Explicit Policy Persistence (`th_compatibility_policies`)

Every tool entry syncs its declarative `CompatibilityPolicyRecord` on service startup to SQLite table `th_compatibility_policies`:
- `min_supported_version`, `max_tested_version`, `known_incompatible_versions`
- `deprecated_args` (mapping deprecated flags to replacement notes, e.g., `nmap`: `-P0 -> -Pn`)
- `changed_args` (mapping version-sensitive flags, e.g., `httpx`: `-tech-detect`, `naabu`: `-nmap-cli`)
- `release_notes_ref` linking official vendor documentation.
