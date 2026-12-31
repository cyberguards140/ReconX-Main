# ReconX Installer & Runtime Troubleshooting Guide

## 1. `Python >= 3.10 is required` / Old System Python
- **Symptom:** `./install.sh --check` reports system Python `< 3.10` (common on older Enterprise Linux 9 or Debian 11 without backports).
- **Fix:**
  - On Rocky/RHEL/Alma 9: `sudo dnf install python3.12 python3.12-pip` and re-run `./install.sh --setup --skip-deps`.
  - On older Debian/Ubuntu: install `python3.11` / `python3.12` via distro repos or `pyenv`/`uv`, then ensure it is on `$PATH` before running `./install.sh --setup`.

## 2. `Root or passwordless sudo is required for --install-deps`
- **Symptom:** Running `--install-deps` or `--non-interactive` as an unprivileged user fails privilege check.
- **Fix:**
  - Run `sudo ./install.sh --install-deps` first, then run `./install.sh --setup --skip-deps` as your normal user so `.venv`, `reconx.db`, and `.env` remain user-owned; OR run interactively (`./install.sh`) so `sudo` can prompt once.

## 3. Wheel Build Errors (`lxml`, `cryptography`, `pillow`, `bcrypt`)
- **Symptom:** Pip attempts source compilation without binary wheels and fails on missing headers (`libxml/xmlversion.h`, `Python.h`, `openssl/evp.h`).
- **Fix:**
  - Run `./install.sh --install-deps` (installs `python3-dev`/`python3-devel`, `libxml2-dev`/`devel`, `libxslt1-dev`/`libxslt-devel`, `libffi-dev`/`devel`, `libssl-dev`/`openssl-devel`).
  - Ensure `pip`, `setuptools`, and `wheel` inside `.venv` are up to date (handled automatically by `./install.sh --setup`).

## 4. `./reconx` Fails With `ModuleNotFoundError`
- **Symptom:** Running `./reconx` picks up system `/usr/bin/python3` instead of ReconX's virtualenv.
- **Fix:**
  - Verify `.venv/bin/python -c "import typer, reconx"` succeeds.
  - `./reconx` searches `.venv/bin/python`, `$VIRTUAL_ENV/bin/python`, and `$HOME/.venv/bin/python` automatically; ensure one of those environments exists (`./install.sh --setup`).

## 5. Missing External Recon Binaries (`nmap`, `subfinder`, `dnsx`, `httpx`, `katana`)
- **Symptom:** `./reconx doctor` shows `WARN Missing — install: ...` for external Go/C scanners.
- **Explanation:** External third-party binaries are optional. ReconX provides native Python fallbacks for core DNS/HTTP/subdomain operations (`Subfinder`, `Dnsx`, `HTTPX`) and records `MISSING` cleanly when native tools are absent.
- **Fix:**
  - OS packages (`nmap`, `gobuster`, `sslscan`, `ffuf`, `masscan` where packaged): run `./install.sh --install-deps --with-optional-tools`.
  - ProjectDiscovery Go tools (`subfinder`, `dnsx`, `httpx`, `katana`, `naabu`, `gau`): install Go (`>= 1.22`) and follow upstream `go install ...` instructions listed in `./reconx doctor`.

## 6. Database Migration Issues (`alembic upgrade head`)
- **Symptom:** Pre-existing `reconx.db` fails migration or shows schema lock errors.
- **Fix:**
  - Before any migration, `./install.sh` creates a timestamped backup under `data/reconx.db.pre_install_<UTC>.bak`.
  - Check lock processes (`ps aux | grep uvicorn`) — stop running ReconX API servers before running migrations.
  - Inspect revision: `.venv/bin/python -m alembic current` and verify SQLite integrity: `sqlite3 -readonly reconx.db "PRAGMA integrity_check;"`.

## 7. Port `8000` Already In Use / Localhost Access
- **Symptom:** `./reconx dashboard start` fails with `Address already in use`.
- **Fix:**
  - Run on another loopback port: `./reconx dashboard start --host 127.0.0.1 --port 8080`.
  - Always bind to `127.0.0.1` for local research safety unless explicitly configuring an isolated authorized lab network.
