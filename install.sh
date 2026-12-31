#!/usr/bin/env bash
# ==============================================================================
# ReconX Universal Linux Installer (v3.0.0 — Final Stage 50 Consolidation)
# Supports Debian, Ubuntu, Kali, Linux Mint, Fedora/RHEL/Rocky, Arch/Manjaro,
# and openSUSE. Designed for safe local-first, idempotent, non-destructive setup.
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd -P "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
APP_VERSION="3.0.0"

MODE="install"
DRY_RUN=false
NON_INTERACTIVE=false
WITH_OPTIONAL_TOOLS=false
SKIP_DEPS=false
SKIP_FRONTEND=false
SKIP_MIGRATIONS=false
PURGE_UNINSTALL=false
VENV_DIR="${SCRIPT_DIR}/.venv"
MIN_DISK_MB=800

DISTRO_ID="unknown"
DISTRO_LIKE=""
DISTRO_PRETTY="Unknown Linux"
PKG_MANAGER="unknown"
HOST_ARCH="$(uname -m 2>/dev/null || echo unknown)"
HOST_OS="$(uname -s 2>/dev/null || echo unknown)"
SUDO_CMD=""

# ── Formatting helpers ───────────────────────────────────────────────────────
if [ -t 1 ]; then
    C_RESET=$'\033[0m'; C_BOLD=$'\033[1m'; C_RED=$'\033[0;31m'
    C_GREEN=$'\033[0;32m'; C_YELLOW=$'\033[0;33m'; C_CYAN=$'\033[0;36m'
else
    C_RESET=""; C_BOLD=""; C_RED=""; C_GREEN=""; C_YELLOW=""; C_CYAN=""
fi

log_info()  { printf "%s[INFO]%s %s\n" "${C_CYAN}" "${C_RESET}" "$*"; }
log_ok()    { printf "%s[PASS]%s %s\n" "${C_GREEN}" "${C_RESET}" "$*"; }
log_warn()  { printf "%s[WARN]%s %s\n" "${C_YELLOW}" "${C_RESET}" "$*" >&2; }
log_err()   { printf "%s[FAIL]%s %s\n" "${C_RED}" "${C_RESET}" "$*" >&2; }
log_step()  { printf "\n%s==> %s%s\n" "${C_BOLD}" "$*" "${C_RESET}"; }

die() {
    log_err "$*"
    exit 1
}

usage() {
    cat <<EOF
ReconX Universal Linux Installer (v${APP_VERSION})

Usage:
  ./install.sh [OPTIONS]

Modes (default: full local installation + setup + verify):
  --check                 Non-destructive pre-flight OS, Python, storage & DB check
  --install-deps          Install required Linux OS packages only (requires root or sudo)
  --setup                 Create/update .venv, install Python deps, init .env & DB migrations
  --verify                Verify existing ReconX installation, CLI, DB & imports
  --update                Idempotent update: re-sync deps, backup DB, run migrations, verify
  --uninstall             Safe non-destructive removal (.venv & caches only; preserves DB/data)
  --dry-run               Print actions without modifying packages, files, or database
  --help, -h              Show this help text and exit

Options:
  --non-interactive, -y   Run without interactive confirmation prompts
  --venv PATH             Custom virtualenv path (default: <repo>/.venv)
  --skip-deps             Skip OS package manager installation step
  --skip-frontend         Skip optional Node/Vite frontend build step
  --skip-migrations       Skip Alembic database migration step
  --with-optional-tools   Attempt OS repo install of optional recon binaries (nmap, gobuster, etc.)
  --purge                 Used with --uninstall to also remove logs/build artifacts (still requires
                          confirmation unless --non-interactive is also passed; preserves reconx.db
                          and .env unless manually deleted by the operator)
EOF
}

MODE_FLAG=""
set_mode() {
    local new_mode="$1"
    local flag="$2"
    if [ -n "${MODE_FLAG}" ] && [ "${MODE_FLAG}" != "${flag}" ]; then
        die "Contradictory mode flags: '${MODE_FLAG}' and '${flag}' cannot be combined (choose one mode)."
    fi
    MODE="${new_mode}"
    MODE_FLAG="${flag}"
}

validate_args() {
    if [ "${PURGE_UNINSTALL}" = true ] && [ "${MODE}" != "uninstall" ]; then
        die "Invalid flag combination: --purge can only be used with --uninstall."
    fi

    if [ "${MODE}" = "install-deps" ] && [ "${SKIP_DEPS}" = true ]; then
        die "Contradictory flags: --install-deps and --skip-deps cannot be used together."
    fi

    if [ "${MODE}" = "uninstall" ]; then
        local bad=""
        [ "${WITH_OPTIONAL_TOOLS}" = true ] && bad="${bad} --with-optional-tools"
        [ "${SKIP_DEPS}" = true ] && bad="${bad} --skip-deps"
        [ "${SKIP_FRONTEND}" = true ] && bad="${bad} --skip-frontend"
        [ "${SKIP_MIGRATIONS}" = true ] && bad="${bad} --skip-migrations"
        if [ -n "${bad}" ]; then
            die "Contradictory flags: --uninstall cannot be combined with:${bad}."
        fi
    fi

    if [ "${MODE}" = "check" ]; then
        local bad=""
        [ "${WITH_OPTIONAL_TOOLS}" = true ] && bad="${bad} --with-optional-tools"
        [ "${SKIP_DEPS}" = true ] && bad="${bad} --skip-deps"
        [ "${SKIP_FRONTEND}" = true ] && bad="${bad} --skip-frontend"
        [ "${SKIP_MIGRATIONS}" = true ] && bad="${bad} --skip-migrations"
        if [ -n "${bad}" ]; then
            die "Contradictory flags: --check is read-only and cannot be combined with:${bad}."
        fi
    fi

    if [ "${MODE}" = "verify" ]; then
        local bad=""
        [ "${WITH_OPTIONAL_TOOLS}" = true ] && bad="${bad} --with-optional-tools"
        [ "${SKIP_DEPS}" = true ] && bad="${bad} --skip-deps"
        [ "${SKIP_FRONTEND}" = true ] && bad="${bad} --skip-frontend"
        if [ -n "${bad}" ]; then
            die "Contradictory flags: --verify cannot be combined with:${bad}."
        fi
    fi

    if [ "${SKIP_DEPS}" = true ] && [ "${WITH_OPTIONAL_TOOLS}" = true ]; then
        die "Contradictory flags: --skip-deps and --with-optional-tools cannot be used together."
    fi

    if [ -z "${VENV_DIR}" ]; then
        die "--venv path must not be empty."
    fi
}

parse_args() {
    while [ "$#" -gt 0 ]; do
        case "$1" in
            --help|-h)
                usage
                exit 0
                ;;
            --check)
                set_mode "check" "--check"
                ;;
            --install-deps)
                set_mode "install-deps" "--install-deps"
                ;;
            --setup)
                set_mode "setup" "--setup"
                ;;
            --verify)
                set_mode "verify" "--verify"
                ;;
            --update)
                set_mode "update" "--update"
                ;;
            --uninstall)
                set_mode "uninstall" "--uninstall"
                ;;
            --dry-run)
                DRY_RUN=true
                ;;
            --non-interactive|-y)
                NON_INTERACTIVE=true
                ;;
            --with-optional-tools)
                WITH_OPTIONAL_TOOLS=true
                ;;
            --skip-deps)
                SKIP_DEPS=true
                ;;
            --skip-frontend)
                SKIP_FRONTEND=true
                ;;
            --skip-migrations)
                SKIP_MIGRATIONS=true
                ;;
            --purge)
                PURGE_UNINSTALL=true
                ;;
            --venv)
                [ "$#" -ge 2 ] || die "--venv requires a path argument"
                VENV_DIR="$2"
                shift
                ;;
            --venv=*)
                VENV_DIR="${1#*=}"
                ;;
            *)
                die "Unknown argument: $1 (see --help)"
                ;;
        esac
        shift
    done
    validate_args
}

run_cmd() {
    if [ "${DRY_RUN}" = true ]; then
        printf "  [DRY-RUN] %s\n" "$*"
        return 0
    fi
    "$@"
}

detect_os_and_pkg_manager() {
    if [ "${HOST_OS}" != "Linux" ]; then
        log_warn "Detected host OS '${HOST_OS}'. ReconX installer targets Linux environments."
    fi
    if [ -r /etc/os-release ]; then
        # shellcheck disable=SC1091
        . /etc/os-release
        DISTRO_ID="$(printf '%s' "${ID:-unknown}" | tr '[:upper:]' '[:lower:]')"
        DISTRO_LIKE="$(printf '%s' "${ID_LIKE:-}" | tr '[:upper:]' '[:lower:]')"
        DISTRO_PRETTY="${PRETTY_NAME:-$DISTRO_ID}"
    fi

    if command -v apt-get >/dev/null 2>&1; then
        PKG_MANAGER="apt"
    elif command -v dnf >/dev/null 2>&1; then
        PKG_MANAGER="dnf"
    elif command -v yum >/dev/null 2>&1; then
        PKG_MANAGER="yum"
    elif command -v pacman >/dev/null 2>&1; then
        PKG_MANAGER="pacman"
    elif command -v zypper >/dev/null 2>&1; then
        PKG_MANAGER="zypper"
    else
        PKG_MANAGER="unknown"
    fi

    if [ "$(id -u)" -eq 0 ]; then
        SUDO_CMD=""
    elif command -v sudo >/dev/null 2>&1; then
        if [ "${NON_INTERACTIVE}" = true ]; then
            if sudo -n true >/dev/null 2>&1; then
                SUDO_CMD="sudo -n"
            else
                SUDO_CMD="NONE"
            fi
        else
            SUDO_CMD="sudo"
        fi
    else
        SUDO_CMD="NONE"
    fi
}

find_python_ge_310() {
    local cand ver maj min
    for cand in python3.13 python3.12 python3.11 python3.10 python3 python; do
        if command -v "${cand}" >/dev/null 2>&1; then
            ver="$("${cand}" -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")' 2>/dev/null || true)"
            maj="${ver%%.*}"
            min="${ver#*.}"
            if [ -n "${maj}" ] && [ -n "${min}" ] && [ "${maj}" -eq 3 ] && [ "${min}" -ge 10 ] 2>/dev/null; then
                command -v "${cand}"
                return 0
            fi
        fi
    done
    return 1
}

check_disk_space() {
    local avail_mb df_line _fs _blocks _used
    df_line="$(df -Pm "${SCRIPT_DIR}" 2>/dev/null | tail -n 1 || true)"
    read -r _fs _blocks _used avail_mb _ <<< "${df_line}"
    if [ -z "${avail_mb}" ] || ! [ "${avail_mb}" -ge 0 ] 2>/dev/null || [ "${avail_mb}" -lt "${MIN_DISK_MB}" ] 2>/dev/null; then
        log_warn "Low available disk space at ${SCRIPT_DIR}: ${avail_mb:-0} MB (recommended >= ${MIN_DISK_MB} MB)"
        return 1
    fi
    log_ok "Available disk space: ${avail_mb} MB (>= ${MIN_DISK_MB} MB required)"
    return 0
}

check_preflight() {
    log_step "Phase 1 — Pre-Flight System & Environment Check"
    log_info "Install target: ${SCRIPT_DIR}"
    log_info "Distro: ${DISTRO_PRETTY} (id=${DISTRO_ID}, arch=${HOST_ARCH}, pkg=${PKG_MANAGER})"

    if [ ! -f "${SCRIPT_DIR}/pyproject.toml" ] || [ ! -d "${SCRIPT_DIR}/src/reconx" ]; then
        die "Missing pyproject.toml or src/reconx under ${SCRIPT_DIR}. Run install.sh from the ReconX repository root."
    fi

    if [ ! -w "${SCRIPT_DIR}" ]; then
        die "Target directory '${SCRIPT_DIR}' is not writable by user '$(id -un)'."
    fi
    log_ok "Repository structure and write permissions verified"

    check_disk_space || die "Insufficient disk space for safe installation."

    local py_bin
    if py_bin="$(find_python_ge_310)"; then
        log_ok "Python >= 3.10 found: ${py_bin} ($("${py_bin}" --version 2>&1))"
    else
        log_warn "Python >= 3.10 not found in PATH (will require OS package installation if supported)"
    fi

    if command -v sqlite3 >/dev/null 2>&1; then
        local sq_ver _rest
        read -r sq_ver _rest <<< "$(sqlite3 --version)"
        log_ok "sqlite3 CLI found: ${sq_ver}"
    else
        log_warn "sqlite3 CLI not in PATH (Python aiosqlite/sqlite3 stdlib works, CLI recommended)"
    fi

    if command -v node >/dev/null 2>&1 && command -v npm >/dev/null 2>&1; then
        log_ok "Node.js found: $(node --version) / npm $(npm --version)"
    else
        log_warn "Node.js/npm not found (optional frontend SPA dist build will be skipped; Dashboard V2 at /dashboard requires no build step)"
    fi

    if [ -e "${SCRIPT_DIR}/.env" ]; then
        log_ok "Existing .env preserved (${SCRIPT_DIR}/.env)"
    else
        log_info ".env not present yet (will initialize safely during --setup)"
    fi

    if [ -e "${SCRIPT_DIR}/reconx.db" ]; then
        log_ok "Existing database preserved (${SCRIPT_DIR}/reconx.db)"
    else
        log_info "No existing reconx.db found (Alembic will initialize fresh schema during --setup)"
    fi
}

install_os_dependencies() {
    log_step "Phase 2 — OS System Dependency Installation (${PKG_MANAGER})"
    if [ "${SKIP_DEPS}" = true ]; then
        log_info "Skipping OS package installation (--skip-deps)."
        return 0
    fi
    if [ "${PKG_MANAGER}" = "unknown" ]; then
        if [ "${MODE}" = "install-deps" ]; then
            die "Unsupported or unrecognized package manager on '${DISTRO_PRETTY}'. Install Python >= 3.10, venv, sqlite3, gcc, libxml2/libxslt/libffi/openssl dev headers manually, then re-run with --skip-deps."
        fi
        log_warn "Unsupported or unrecognized package manager; skipping automatic OS package installation."
        return 0
    fi
    if [ "${SUDO_CMD}" = "NONE" ]; then
        if [ "${MODE}" = "install-deps" ]; then
            die "Root or passwordless sudo is required for --install-deps on '${PKG_MANAGER}'."
        fi
        log_warn "Insufficient privileges for system package installation (no root or passwordless sudo). Continuing with existing host packages."
        return 0
    fi

    local -a pkgs=()
    local -a opt_pkgs=()
    case "${PKG_MANAGER}" in
        apt)
            pkgs=(python3 python3-venv python3-pip python3-dev sqlite3 git curl openssl gcc make pkg-config ca-certificates libsqlite3-dev libxml2-dev libxslt1-dev libffi-dev libssl-dev zlib1g-dev)
            opt_pkgs=(nmap gobuster sslscan ffuf masscan)
            run_cmd ${SUDO_CMD} env DEBIAN_FRONTEND=noninteractive apt-get update -y
            run_cmd ${SUDO_CMD} env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${pkgs[@]}"
            if [ "${WITH_OPTIONAL_TOOLS}" = true ]; then
                for op in "${opt_pkgs[@]}"; do
                    run_cmd ${SUDO_CMD} env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${op}" || log_warn "Optional package '${op}' unavailable in apt repositories."
                done
            fi
            ;;
        dnf|yum)
            pkgs=(python3 python3-pip python3-devel sqlite git curl openssl gcc make pkgconf-pkg-config ca-certificates libxml2-devel libxslt-devel libffi-devel openssl-devel zlib-devel)
            opt_pkgs=(nmap)
            run_cmd ${SUDO_CMD} "${PKG_MANAGER}" install -y "${pkgs[@]}"
            if [ "${WITH_OPTIONAL_TOOLS}" = true ]; then
                for op in "${opt_pkgs[@]}"; do
                    run_cmd ${SUDO_CMD} "${PKG_MANAGER}" install -y "${op}" || log_warn "Optional package '${op}' unavailable in ${PKG_MANAGER} repositories."
                done
            fi
            ;;
        pacman)
            pkgs=(python python-pip sqlite git curl openssl base-devel libxml2 libxslt pkgconf ca-certificates)
            opt_pkgs=(nmap gobuster ffuf masscan)
            run_cmd ${SUDO_CMD} pacman -Sy --noconfirm --needed "${pkgs[@]}"
            if [ "${WITH_OPTIONAL_TOOLS}" = true ]; then
                for op in "${opt_pkgs[@]}"; do
                    run_cmd ${SUDO_CMD} pacman -S --noconfirm --needed "${op}" || log_warn "Optional package '${op}' unavailable in pacman repositories."
                done
            fi
            ;;
        zypper)
            pkgs=(python3 python3-pip python3-devel sqlite3 git curl openssl gcc make pkg-config ca-certificates libxml2-devel libxslt-devel libffi-devel libopenssl-devel zlib-devel)
            opt_pkgs=(nmap)
            run_cmd ${SUDO_CMD} zypper --non-interactive install -y "${pkgs[@]}"
            if [ "${WITH_OPTIONAL_TOOLS}" = true ]; then
                for op in "${opt_pkgs[@]}"; do
                    run_cmd ${SUDO_CMD} zypper --non-interactive install -y "${op}" || log_warn "Optional package '${op}' unavailable in zypper repositories."
                done
            fi
            ;;
    esac
    log_ok "OS dependency phase finished (${PKG_MANAGER})"
}

setup_python_and_app() {
    log_step "Phase 3 — Virtualenv, Dependencies, Configuration & Database Setup"
    local py_bin
    py_bin="$(find_python_ge_310)" || die "Python >= 3.10 is required. Run with --install-deps on a supported distro or install Python >= 3.10 manually."

    if [ ! -x "${VENV_DIR}/bin/python" ]; then
        log_info "Creating isolated Python virtual environment at '${VENV_DIR}'..."
        run_cmd "${py_bin}" -m venv "${VENV_DIR}"
    else
        log_ok "Reusing existing virtual environment at '${VENV_DIR}'"
    fi

    local venv_py="${VENV_DIR}/bin/python"
    if [ "${DRY_RUN}" = false ]; then
        # Upgrade packaging tooling cleanly, then install pinned manifest and editable package
        "${venv_py}" -m pip install --upgrade pip setuptools wheel
        if [ -f "${SCRIPT_DIR}/requirements.txt" ]; then
            "${venv_py}" -m pip install -r "${SCRIPT_DIR}/requirements.txt"
        fi
        "${venv_py}" -m pip install --no-deps -e "${SCRIPT_DIR}"
    else
        printf "  [DRY-RUN] %s -m pip install --upgrade pip setuptools wheel\n" "${venv_py}"
        printf "  [DRY-RUN] %s -m pip install -r %s/requirements.txt && pip install --no-deps -e %s\n" "${venv_py}" "${SCRIPT_DIR}" "${SCRIPT_DIR}"
    fi
    log_ok "Python dependencies installed cleanly inside '${VENV_DIR}'"

    # Optional Vite SPA dist build cleanly without failing core install if Node/network omitted
    if [ "${SKIP_FRONTEND}" = false ] && [ -f "${SCRIPT_DIR}/src/reconx/dashboard/frontend/package-lock.json" ]; then
        if command -v node >/dev/null 2>&1 && command -v npm >/dev/null 2>&1; then
            log_info "Building optional React frontend bundle (src/reconx/dashboard/frontend/dist)..."
            if [ "${DRY_RUN}" = true ]; then
                printf "  [DRY-RUN] (cd %s/src/reconx/dashboard/frontend && npm ci && npm run build)\n" "${SCRIPT_DIR}"
            else
                if (cd "${SCRIPT_DIR}/src/reconx/dashboard/frontend" && npm ci --no-audit --no-fund --silent && npm run build); then
                    log_ok "Optional frontend bundle built cleanly"
                else
                    log_warn "Optional frontend bundle build failed; primary Dashboard V2 (/dashboard) remains fully functional"
                fi
            fi
        else
            log_info "Node.js/npm absent; skipping optional React SPA build (primary Dashboard V2 needs no Node build)"
        fi
    fi

    # Safe directory initialization with private permissions on sensitive dirs
    for d in data data/evidence logs outputs reports; do
        if [ ! -d "${SCRIPT_DIR}/${d}" ]; then
            run_cmd mkdir -p "${SCRIPT_DIR}/${d}"
        fi
    done
    if [ "${DRY_RUN}" = false ]; then
        chmod 700 "${SCRIPT_DIR}/data" "${SCRIPT_DIR}/data/evidence" 2>/dev/null || true
    fi

    # Initialize .env ONLY if missing, injecting strong random JWT_SECRET instead of placeholder
    if [ ! -e "${SCRIPT_DIR}/.env" ]; then
        if [ "${DRY_RUN}" = true ]; then
            printf "  [DRY-RUN] Initialize %s/.env with secure generated JWT_SECRET (0600)\n" "${SCRIPT_DIR}"
        else
            local gen_secret
            gen_secret="$("${venv_py}" -c 'import secrets; print(secrets.token_urlsafe(48))')"
            if [ -f "${SCRIPT_DIR}/.env.example" ]; then
                "${venv_py}" - "${SCRIPT_DIR}/.env.example" "${SCRIPT_DIR}/.env" "${gen_secret}" <<'PY'
import sys
src, dst, sec = sys.argv[1], sys.argv[2], sys.argv[3]
lines = open(src, encoding="utf-8").read().splitlines()
out, replaced = [], False
for line in lines:
    if line.startswith("JWT_SECRET="):
        out.append(f'JWT_SECRET="{sec}"')
        replaced = True
    else:
        out.append(line)
if not replaced:
    out.append(f'JWT_SECRET="{sec}"')
with open(dst, "w", encoding="utf-8") as fh:
    fh.write("\n".join(out) + "\n")
PY
            else
                cat > "${SCRIPT_DIR}/.env" <<ENVEOF
RECONX_APP_NAME="ReconX"
RECONX_APP_ENV="development"
JWT_SECRET="${gen_secret}"
DATABASE_URL="sqlite+aiosqlite:///reconx.db"
ENVEOF
            fi
            chmod 600 "${SCRIPT_DIR}/.env"
            log_ok "Initialized ${SCRIPT_DIR}/.env with generated 384-bit JWT_SECRET (mode 0600)"
        fi
    else
        log_ok "Preserved existing ${SCRIPT_DIR}/.env untouched"
    fi

    # Backup existing database before running Alembic migrations
    if [ "${SKIP_MIGRATIONS}" = false ]; then
        if [ -f "${SCRIPT_DIR}/reconx.db" ] && [ "${DRY_RUN}" = false ]; then
            local ts backup_path
            ts="$(date -u +%Y%m%dT%H%M%SZ)"
            backup_path="${SCRIPT_DIR}/data/reconx.db.pre_install_${ts}.bak"
            cp -p "${SCRIPT_DIR}/reconx.db" "${backup_path}"
            chmod 600 "${backup_path}"
            log_ok "Backed up existing database to ${backup_path}"
        fi
        log_info "Applying Alembic migrations (upgrade head)..."
        if [ "${DRY_RUN}" = true ]; then
            printf "  [DRY-RUN] (cd %s && %s/bin/alembic upgrade head)\n" "${SCRIPT_DIR}" "${VENV_DIR}"
        else
            (cd "${SCRIPT_DIR}" && PYTHONPATH=src "${venv_py}" -m alembic upgrade head)
            if [ -f "${SCRIPT_DIR}/reconx.db" ]; then
                chmod 600 "${SCRIPT_DIR}/reconx.db" 2>/dev/null || true
            fi
            log_ok "Database migrated to Alembic head"
        fi
    else
        log_info "Skipping database migrations (--skip-migrations)."
    fi

    if [ -f "${SCRIPT_DIR}/reconx" ] && [ "${DRY_RUN}" = false ]; then
        chmod +x "${SCRIPT_DIR}/reconx"
    fi
}

verify_installation() {
    log_step "Phase 4 — Post-Install Runtime, DB & Security Verification"
    if [ "${DRY_RUN}" = true ]; then
        printf "  [DRY-RUN] Verify %s/bin/python imports, alembic current==head, sqlite integrity_check, reconx --version & doctor\n" "${VENV_DIR}"
        return 0
    fi
    local venv_py="${VENV_DIR}/bin/python"
    [ -x "${venv_py}" ] || die "Virtualenv Python missing at '${venv_py}'. Run --setup first."

    local py_ver
    py_ver="$("${venv_py}" -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}.{sys.version_info[2]}")')"
    log_ok "Virtualenv Python verified: ${py_ver}"

    # Verify clean import of API & CLI modules
    (cd "${SCRIPT_DIR}" && PYTHONPATH=src "${venv_py}" -c "import reconx.api.main, reconx.cli.main; print('IMPORTS_OK')")
    log_ok "Core API and CLI modules imported cleanly"

    # Verify launcher version
    local cli_ver
    cli_ver="$("${SCRIPT_DIR}/reconx" --version 2>&1)"
    log_ok "CLI launcher verified: ${cli_ver}"

    # Verify Alembic head & DB integrity when SQLite default is in place
    if [ "${SKIP_MIGRATIONS}" = false ] && [ -f "${SCRIPT_DIR}/reconx.db" ]; then
        local db_res
        db_res="$("${venv_py}" - "${SCRIPT_DIR}/reconx.db" <<'PY'
import sqlite3, sys
conn = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
rev = conn.execute("SELECT version_num FROM alembic_version").fetchone()
integ = conn.execute("PRAGMA integrity_check").fetchone()
tbls = conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()
conn.close()
print(f"rev={rev[0] if rev else 'NONE'} integ={integ[0] if integ else 'ERR'} tables={tbls[0] if tbls else 0}")
assert integ and integ[0] == "ok", f"SQLite integrity failed: {integ}"
PY
)"
        log_ok "SQLite database check passed: ${db_res}"
    fi

    # Verify Dashboard V2 HTML asset exists
    [ -f "${SCRIPT_DIR}/src/reconx/dashboard/reconx-dashboard-v2.html" ] || die "Dashboard V2 HTML file missing!"
    log_ok "Dashboard V2 asset present: src/reconx/dashboard/reconx-dashboard-v2.html"

    # Run reconx doctor and summarize optional external tools clearly
    (cd "${SCRIPT_DIR}" && "${SCRIPT_DIR}/reconx" doctor) || log_warn "reconx doctor reported warnings (see table above for optional external binaries)"

    cat <<SUMMARY

==============================================================================
ReconX v${APP_VERSION} Installation Summary
==============================================================================
  Repository Root : ${SCRIPT_DIR}
  Virtualenv      : ${VENV_DIR}
  CLI Launcher    : ${SCRIPT_DIR}/reconx
  Start CLI       : ./reconx --help
  Start Dashboard : ./reconx dashboard start --host 127.0.0.1 --port 8000
  Health Check    : ./reconx doctor

Optional External Recon Binaries Note:
  Go-based tools (subfinder, dnsx, httpx, katana, naabu, gau) require Go toolchain
  if you want native binary execution instead of ReconX built-in Python fallbacks.
  Vulnerability/exploit tools (nuclei, nikto, searchsploit, vulners, wpscan) remain
  intentionally retired under ReconX pure-reconnaissance policy.
==============================================================================
SUMMARY
}

uninstall_reconx() {
    log_step "Safe Uninstall (Non-Destructive Default)"
    if [ "${PURGE_UNINSTALL}" = true ]; then
        log_warn "Uninstall --purge removes '${VENV_DIR}', build artifacts, and frontend node_modules/dist."
        log_warn "Operator data ('reconx.db', '.env', 'data/', 'reports/') is NEVER auto-deleted."
        if [ "${NON_INTERACTIVE}" = false ] && [ "${DRY_RUN}" = false ]; then
            printf "Continue with purge of venv/caches? [y/N]: "
            read -r ans
            case "${ans}" in
                y|Y|yes|YES) ;;
                *) log_info "Uninstall cancelled."; exit 0 ;;
            esac
        fi
    else
        log_info "Removing virtualenv ('${VENV_DIR}') and Python egg-info only. All DBs, configs, evidence, and reports remain untouched."
    fi

    if [ -d "${VENV_DIR}" ]; then
        run_cmd rm -rf "${VENV_DIR}"
        log_ok "Removed virtualenv: ${VENV_DIR}"
    else
        log_info "Virtualenv not present at '${VENV_DIR}'"
    fi

    for p in "${SCRIPT_DIR}/src/reconx.egg-info" "${SCRIPT_DIR}/.pytest_cache"; do
        if [ -e "${p}" ]; then
            run_cmd rm -rf "${p}"
            log_ok "Removed cache/metadata: ${p}"
        fi
    done

    if [ "${PURGE_UNINSTALL}" = true ]; then
        for p in "${SCRIPT_DIR}/src/reconx/dashboard/frontend/node_modules" "${SCRIPT_DIR}/src/reconx/dashboard/frontend/dist"; do
            if [ -e "${p}" ]; then
                run_cmd rm -rf "${p}"
                log_ok "Removed frontend build artifact: ${p}"
            fi
        done
    fi
    log_ok "Uninstall completed cleanly (user database, .env, evidence, and reports preserved)."
}

main() {
    parse_args "$@"
    detect_os_and_pkg_manager

    case "${MODE}" in
        check)
            check_preflight
            ;;
        install-deps)
            check_preflight
            install_os_dependencies
            ;;
        setup)
            check_preflight
            setup_python_and_app
            ;;
        verify)
            check_preflight
            verify_installation
            ;;
        update)
            check_preflight
            install_os_dependencies
            setup_python_and_app
            verify_installation
            ;;
        uninstall)
            uninstall_reconx
            ;;
        install)
            check_preflight
            install_os_dependencies
            setup_python_and_app
            verify_installation
            ;;
    esac
}

main "$@"
