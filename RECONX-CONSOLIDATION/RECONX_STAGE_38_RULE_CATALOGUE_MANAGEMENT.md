# ReconX Stage 38 — Rule Catalogue Management

## 1. Manageable, Inspectable & Safe Rules (`src/reconx/core/tech_intel/rules.py`)

- **Indexed Compilation:** Built-in rules (`117`) and imported custom rules are validated via `validate_safe_regex` before indexing in `_by_header` (lowercase O(1) header map) and `_by_method`.
- **Enable / Disable Control:** `set_rule_enabled(rule_id, enabled)` rebuilds indexes immediately; disabled rules are excluded from scanning without mutating built-in rule definitions.
- **Safe JSON Rule Import (`import_rules_json`) & Policy (`ImportedRulePolicy`):**
  - Enforces `RuleValidationMode.STRICT_SAFE_REGEX` (blocks nested quantifiers `(a+)+`, excessive repetition `{2000}`, backreferences `(?P=...)`, lookbehind/lookahead bombs, and regex length > `400`).
  - Blocks code-execution markers (`__import__`, `eval(`, `exec(`, `os.system`, `subprocess`, `<script`) regardless of strictness.
  - Supports `ImportedRulePolicy.REJECT_ALL_IMPORTS` (explicit block) and `VALIDATE_SANDBOX_ONLY` (safe declarative regex compile only; zero dynamic eval).
  - Auto-increments `TechRuleCatalogue.version` (e.g., `3.8.0` -> `3.8.1`) and persists custom rules in SQLite `tech_intel_rules`.
- **Standalone Fixture Tester:** `test_rule_against_sample(rule_id, sample_text)` tests individual compiled rules offline via Python, CLI (`reconx tech-intel rule-test`), API (`POST /rules/{rule_id}/test`), and Dashboard V2 (`Rule Catalogue` sub-tab).
