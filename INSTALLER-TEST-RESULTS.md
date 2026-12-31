# ReconX Installer Test Results (`install.sh`)

**Installer Target:** [install.sh](file:///data/home/Downloads/ReconX/install.sh) (`chmod +x`, `bash -n` exit `0`)  
**Launcher Target:** [reconx](file:///data/home/Downloads/ReconX/reconx)

## 1. Multi-Distro Container Matrix Results

All container runs used a fresh minimal OS image with a clean copy of the ReconX tree (`--non-interactive --skip-frontend`, no pre-existing `.venv`, `.env`, or `reconx.db`), verifying OS package installation, `.venv` creation, `requirements.txt` + `-e .`, `.env` generation (`0600` with generated `JWT_SECRET`), `alembic upgrade head` (`p400_41`), SQLite `PRAGMA integrity_check = ok`, `./reconx --version`, and `./reconx doctor`.

| Container Image | PKG Manager | Python | Outcome | Wall Time | Doctor Summary |
|---|---|---|---|---|---|
| `ubuntu:24.04` | `apt` | `3.12.3` | `PASS` (`rc=0`) | `108s` | `28 passed, 0 failed, 18 warnings` |
| `ubuntu:24.04 --with-optional-tools` | `apt` | `3.12.3` | `PASS` (`rc=0`) | `82s` | `33 passed, 0 failed, 13 warnings` (`nmap`, `gobuster`, `sslscan`, `ffuf`, `masscan` installed) |
| `debian:12-slim` | `apt` | `3.11.2` | `PASS` (`rc=0`) | `75s` | `28 passed, 0 failed, 18 warnings` |
| `fedora:41` | `dnf` | `3.13.9` | `PASS` (`rc=0`) | `77s` | `28 passed, 0 failed, 18 warnings` |
| `archlinux:latest` | `pacman` | `3.14.10` | `PASS` (`rc=0`) | `81s` | `28 passed, 0 failed, 18 warnings` |
| `opensuse/tumbleweed` | `zypper` | `3.13.18` | `PASS` (`rc=0`) | `71s` | `28 passed, 0 failed, 18 warnings` (after fixing barebones `awk` defect caught on run 1) |

## 2. Host Edge-Case & Preservation Tests (`Debian 13 trixie`)

| Test Case | Outcome | Observed Evidence |
|---|---|---|
| `bash -n install.sh`, `--help`, `--check`, `--dry-run` | `PASS` | Clean syntax, read-only check passes (`13404 MB` free), dry-run prints steps without writing files |
| Path with spaces (`/tmp/ReconX Installer Edge .../ReconX With Spaces`) | `PASS` | `--setup`, `--verify`, `./reconx doctor` (`28 passed, 0 failed`) exited `0` |
| Idempotent `--update` + DB/`.env` preservation | `PASS` | Custom `.env` SHA-256 identical before/after; SQLite `_sentinel` row `keep_me` preserved; timestamped `.bak` saved under `data/` |
| Non-destructive `--uninstall` | `PASS` | Deleted `.venv`, `.egg-info`, `.pytest_cache`; preserved `reconx.db` and `.env` |
| Read-only directory rejection | `PASS` | Exited cleanly with `[FAIL] Target directory ... is not writable` (`rc=1`) |
| Unprivileged non-root `--install-deps --non-interactive` (`ubuntu:24.04` `tester` user) | `PASS` | Exited cleanly with `[FAIL] Root or passwordless sudo is required` (`rc=1`) |
| Optional React SPA Vite build (`npm ci && npm run build`) | `PASS` | `201` packages installed (`4s`), `3,070` modules built in `2.21s` inside isolated `/tmp` copy |
