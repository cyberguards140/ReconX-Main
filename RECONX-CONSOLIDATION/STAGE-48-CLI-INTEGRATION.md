# STAGE 48 — CLI Command Group (`reconx visual`)

**Stage:** Stage 48 — Visual Intelligence, Screenshot Analysis, Brand Identification & Web Content Classification  
**Date:** 2026-12-01  
**Engine Version:** `48.1.0`  
**Alembic Head:** `p400_39` (`10` `vis_*` tables)  
**Certification Status:** `PASS`  

---

## 1. CLI Registration (`src/reconx/cli/visual_intel.py` -> `src/reconx/cli/main.py`)

Registered under primary command `reconx visual` with aliases `visual-intel` and `screenshots`:
- `reconx visual profiles [--json-out]`
- `reconx visual capture [-u URL] [--workspace WS] [--target SCOPE] [--profile NAME] [--snapshot ID] [--set KEY=VAL] [--dry-run] [--json-out]`
- `reconx visual captures [--workspace WS] [--status ST] [--json-out]`
- `reconx visual inspect <capture_id> [--workspace WS] [--json-out]`
- `reconx visual compare <baseline_id> <current_id> [--workspace WS] [--json-out]`
- `reconx visual verify-integrity [--workspace WS] [--json-out]`
- `reconx visual export [--workspace WS] [--format json|csv|markdown|html] [--out PATH]`

JSON output is consistently scrubbed through `SecretSafeRedactor.redact_text`.
