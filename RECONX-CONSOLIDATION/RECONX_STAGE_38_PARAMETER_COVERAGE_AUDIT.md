# ReconX Stage 38 — Parameter Coverage Audit

| Integration Surface | Schema Key | Total Parameters | Booleans | Non-Booleans | Status |
|---|---|---:|---:|---:|---|
| Core Parameter Registry (`registry.py`) | `tech_intel` | 63 | 41 | 22 | PASS |
| Pydantic Config & Tri-State Resolver (`catalogue.py`) | `TechIntelConfig` | 63 | 41 | 22 | PASS |
| CLI Option Surface (`cli/tech_intel.py scan`) | `reconx tech-intel scan` | 63 (+ input/out options) | 41 (`--flag/--no-flag`) | 22 | PASS |
| REST API Schema Endpoint (`GET /api/v1/tech-intel/profiles`) | `parameter_schema` | 63 | 41 | 22 | PASS |
| Dashboard V2 Catalog (`TOOL_PARAMETER_CATALOG['tech_intel']`) | `tech_intel` | 63 | 41 | 22 | PASS |

**Coverage:** `63 / 63` (`100.0%`) registered, supported (`supported_count = 63`, `unsupported_count = 0`), exposed across core config, CLI, REST API, and Dashboard V2.
