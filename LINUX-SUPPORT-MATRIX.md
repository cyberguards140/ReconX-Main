# ReconX Linux Distribution Support Matrix (`install.sh`)

All classifications follow strict empirical verification rules: only distributions actually executed end-to-end inside real environments or containers are marked `VERIFIED`; derivatives sharing an untested image/version are listed honestly as `UNVERIFIED` (best-effort package mapping via `ID` / `ID_LIKE`).

| Distro / Environment | Package Manager | Python Verified | Installer Mode Tested | Result | Notes |
|---|---|---|---|---|---|
| **Debian 13 (`trixie`, host)** | `apt` | `3.13.5` | `--check`, `--dry-run`, `--setup --skip-deps --skip-frontend`, `--verify`, `--update`, `--uninstall`, space path, read-only dir | `PASS` | Host workstation + isolated `ReconX With Spaces` directory verified |
| **Ubuntu 24.04 LTS (`ubuntu:24.04`)** | `apt` | `3.12.3` | Clean container full install (`--non-interactive --skip-frontend`) + `--with-optional-tools` + unprivileged non-root guard | `PASS` | `108s` clean (`28` doctor pass), `82s` w/ `nmap`/`gobuster`/`sslscan`/`ffuf`/`masscan` (`33` doctor pass); non-root `--install-deps` denied cleanly (`rc=1`) |
| **Debian 12 (`debian:12-slim`)** | `apt` | `3.11.2` | Clean container full install (`--non-interactive --skip-frontend`) | `PASS` | `75s`; `p400_41` head, `28 passed, 0 failed` in `./reconx doctor` |
| **Fedora 41 (`fedora:41`)** | `dnf` | `3.13.9` | Clean container full install (`--non-interactive --skip-frontend`) | `PASS` | `77s`; `p400_41` head, `28 passed, 0 failed` in `./reconx doctor` |
| **Arch Linux (`archlinux:latest`)** | `pacman` | `3.14.10` | Clean container full install (`--non-interactive --skip-frontend`) | `PASS` | `81s`; `p400_41` head, `28 passed, 0 failed` in `./reconx doctor` |
| **openSUSE Tumbleweed (`opensuse/tumbleweed`)** | `zypper` | `3.13.18` | Clean container full install (`--non-interactive --skip-frontend`) | `PASS` | `71s`; initial barebones run caught missing `awk` -> fixed in `install.sh` -> re-verified `PASS` |
| **Ubuntu 22.04 LTS / Debian 11 / Kali / Linux Mint** | `apt` | `>=3.10` required | Mapped (`apt` branch in `install.sh`) | `UNVERIFIED` | Shares Debian/Ubuntu package mappings; not launched in separate container images in this run |
| **Rocky Linux 9 / AlmaLinux 9 / RHEL 9** | `dnf`/`yum` | Requires `python3.12` module (`dnf` default is `3.9`) | Mapped (`dnf`/`yum` branch) | `UNVERIFIED` | Base EL9 `python3` (`3.9`) < `3.10`; requires explicit `python3.11`/`3.12` package first |
| **openSUSE Leap 15.x / Alpine Linux** | `zypper` / `apk` | `>=3.10` | Leap mapped (`zypper`); Alpine unsupported (`musl`) | `UNVERIFIED` / `UNSUPPORTED` | `apk`/musl is intentionally unsupported by standard `manylinux` wheel matrix without C toolchain |
