# STAGE 42 — Dependency, Package, Runtime & CA Trust Auditing

**Implementation:** [dependencies.py](file:///data/home/Downloads/ReconX/src/reconx/core/tool_health/dependencies.py) (`DependencyHealthAuditor`)

---

## 1. Audited Dependencies (`14` Checks Observed on Live Host)

`DependencyHealthAuditor.audit_all(...)` audits shared host runtime components, Python libraries via `importlib.metadata`, TLS CA trust bundles, and optional wordlists:

| Category | Checked Component(s) | Required? | Live Host Result |
|---|---|---:|---|
| **Runtime** | `python3` (`3.13.5`) | Required | `compatible` |
| **Core Python Packages** | `pydantic`, `sqlalchemy`, `alembic`, `fastapi`, `typer`, `httpx`, `rich`, `pyyaml`, `dnspython` | Required | `compatible` (`100%` present) |
| **System Cryptography & CA Trust** | `ssl` module + `ssl.get_default_verify_paths()` CA bundle / `certifi` | Required | `compatible` (CA file verified readable) |
| **Auxiliary Binaries / Wordlists** | `git`, `curl`, system SecLists/wordlist paths (`/usr/share/wordlists`, `~/.reconx/wordlists`) | Optional | `git` & `curl` `compatible`; missing wordlists handled under policy |

---

## 2. Configurable Missing-Dependency Policy (`dependency_policy`)

| Policy Value | Behavior on Required Dependency Missing | Behavior on Optional Dependency Missing |
|---|---|---|
| `warn_optional_block_required` *(default)* | Tool marked `DEPENDENCY_MISSING` (`blocked`) | Emits `warn` in `dependency` dimension without blocking healthy execution |
| `strict_block_any` | Marks tool `DEPENDENCY_MISSING` | Escalates missing optional dependencies to failure |
| `advisory_only` | Records warning cleanly without blocking | Records warning cleanly |

On this canonical host, all **`14/14`** audited runtime, package, and CA trust dependencies passed with `compatibility_state == "compatible"`.
