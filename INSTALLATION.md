# ReconX Installation Guide

ReconX v3.0.0 is a personal, local-first reconnaissance, asset correlation, historical evolution, and intelligence platform.

## 1. Prerequisites

- **Operating System:** Linux (tested on Debian, Ubuntu, Fedora, Arch Linux, openSUSE Tumbleweed, and derivative distros; WSL2/headless supported).
- **Python:** Python `>= 3.10` (`3.10`–`3.13` supported; tested on `3.13.5`, `3.12.x`, `3.11.x`).
- **System Tools:** `sqlite3`, `git`, `curl`, `openssl`, standard C compiler/headers for wheel fallback (`gcc`, `libxml2`, `libxslt`, `libffi`, `openssl` dev headers).
- **Disk Space:** `>= 800 MB` free space (`~450 MB` Python `.venv` + SQLite DB & evidence artifacts).
- **Optional Runtime Components:**
  - `node` / `npm` (`>= 18`): only required if building the optional React SPA under `src/reconx/dashboard/frontend/dist`. Primary Dashboard V2 at `/dashboard` works with zero Node.js installation.
  - External recon binaries (`subfinder`, `dnsx`, `httpx`, `nmap`, `gobuster`, `katana`, `ffuf`, `gau`, `sslscan`, etc.): native execution when installed on `$PATH`; fallback Python collectors operate automatically where configured.
  - Local AI (`ollama`) / OCR (`tesseract`): optional local enhancements; deterministic offline analysis works without them.

## 2. Quick Install

From the ReconX repository root:

```bash
chmod +x install.sh
./install.sh
```

What `./install.sh` performs in order:
1. **Pre-flight (`--check`)**: detects Linux distribution/package manager, verifies Python `>= 3.10`, checks disk space and write permissions, and protects any existing `.env` or `reconx.db`.
2. **OS dependencies (`--install-deps`)**: installs required Python venv/build headers, `sqlite3`, `git`, `curl`, `openssl` via `apt-get`, `dnf`/`yum`, `pacman`, or `zypper` when running as root or with `sudo`.
3. **Python & Database setup (`--setup`)**: creates an isolated `.venv/` virtualenv, installs pinned runtime dependencies (`requirements.txt` + `pip install --no-deps -e .`), initializes `.env` with a generated `JWT_SECRET` (mode `0600`) only if `.env` is absent, backs up any pre-existing `reconx.db` under `data/`, and applies Alembic migrations (`upgrade head` -> `p400_42`).
4. **Verification (`--verify`)**: imports `reconx.api.main` and `reconx.cli.main`, verifies SQLite `PRAGMA integrity_check = ok`, checks `./reconx --version`, and runs `./reconx doctor`.

## 3. Installer Flags & Modes

| Flag | Purpose |
|---|---|
| `./install.sh --check` | Read-only pre-flight check (no changes written) |
| `./install.sh --dry-run` | Print every planned action without modifying host/files |
| `./install.sh --install-deps` | Install system OS dependencies only |
| `./install.sh --setup` | Create/update `.venv`, Python packages, `.env`, DB migrations |
| `./install.sh --verify` | Validate existing environment, imports, DB, and CLI health |
| `./install.sh --update` | Idempotent update preserving `.env`, backups, and DB data |
| `./install.sh --uninstall` | Safe removal of `.venv` and caches (preserves DB/data/`.env`) |
| `--non-interactive`, `-y` | Accept defaults cleanly for automation/CI |
| `--venv PATH` | Specify an explicit virtualenv directory |
| `--skip-deps` | Skip OS package installation (for unprivileged/pre-provisioned hosts) |
| `--skip-frontend` | Skip optional React SPA `npm ci && npm run build` |
| `--skip-migrations` | Skip Alembic database migration step |
| `--with-optional-tools` | Also attempt distro-packaged recon binary installs (`nmap`, etc.) |

## 4. First Run & Basic Commands

```bash
# Verify system health and installed binaries
./reconx doctor

# Check CLI help and version
./reconx --version
./reconx --help

# Plan or run a workflow
./reconx workflow list
./reconx workflow plan domain_recon example.com

# Launch API + Dashboard V2 locally (loopback only by default)
./reconx dashboard start --host 127.0.0.1 --port 8000
# Open http://127.0.0.1:8000/dashboard in your browser
```

## 5. Non-Root Installation (Pre-Provisioned Host)

If your system already has Python `>= 3.10`, `sqlite3`, and C headers installed without `sudo`:

```bash
./install.sh --setup --skip-deps --non-interactive
./install.sh --verify
```
