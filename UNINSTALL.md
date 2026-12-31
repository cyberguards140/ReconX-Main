# ReconX Safe Uninstall Guide

ReconX's uninstaller is **non-destructive by default** so reconnaissance databases, collected evidence artifacts, historical snapshots, and reports are never lost accidentally.

## 1. Standard Safe Uninstall (Preserves All Operator Data)

```bash
./install.sh --uninstall
```

Removes:
- Local Python virtualenv (`.venv/` or custom `--venv PATH`)
- Editable package metadata (`src/reconx.egg-info/`)
- Local pytest cache (`.pytest_cache/`)

Preserves untouched:
- `reconx.db` (SQLite database and migration state)
- `.env` and `config/` YAML profiles
- `data/evidence/`, `data/unified_evidence/`, `var/visual_artifacts/`
- `reports/`, `outputs/`, `logs/`
- Source code and Git history

## 2. Clean Frontend / Build Cache Purge

```bash
./install.sh --uninstall --purge
```

Adds removal of optional Node build directories (`src/reconx/dashboard/frontend/node_modules/` and `src/reconx/dashboard/frontend/dist/`). Interactive confirmation is required unless `--non-interactive` is explicitly passed. **Even with `--purge`, `reconx.db`, `.env`, `data/`, and `reports/` are NEVER deleted automatically.**

## 3. Manual Full Removal (Irreversible)

If you have backed up all intelligence you wish to keep and want complete removal:

```bash
./install.sh --uninstall --purge --non-interactive
rm -rf reconx.db reconx.db-* .env data/ var/ reports/ outputs/ logs/
```
