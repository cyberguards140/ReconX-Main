# ReconX — Autonomous Security Reconnaissance & Intelligence Platform (v3.0.0)

ReconX is an enterprise-grade automated reconnaissance, asset discovery, and offensive intelligence platform designed for penetration testers, red teams, and bug bounty researchers.

---

## Features

- **Automated Workflow Orchestration**: Execute multi-phase reconnaissance flows (`full_recon`, `passive_recon`, `web_recon`, custom YAML definitions).
- **Comprehensive Tool Adapters**: Active reconnaissance adapters for Subfinder, Dnsx, Httpx, Nmap, Gobuster, and Katana (vulnerability scanners such as Nuclei are retired to preserve a pure reconnaissance boundary).
- **Unified Attack Surface & Asset Graph**: Asset relationship modeling, deduplication, confidence scoring, and correlation.
- **Extensible Security Plugin Architecture**: 900+ recon, scanning, OSINT, cloud, and API vulnerability plugins.
- **REST & WebSocket API**: Full FastAPI server with real-time event streaming and health observability.
- **Web Dashboard**: Interactive management cockpit for scans, targets, assets, findings, and reports.
- **Multi-Format Reporting**: Export executive summaries and technical findings to PDF, HTML, Markdown, JSON, and CSV.
- **Universal Scope Guard**: Fail-closed scope boundary protection preventing unauthorized or off-target scanning.

---

## Quick Start

### 1. Installation

```bash
# From the ReconX directory:
pip install -e .
```

Or install production requirements:
```bash
pip install -r requirements.txt
```

### 2. Verify System & Health Diagnostics

Run the integrated health and tool check:
```bash
reconx doctor
# or
python -m reconx.cli.main doctor
```

### 3. Usage Examples

#### Plan or Execute a Reconnaissance Workflow
```bash
reconx workflow list
reconx workflow plan domain_recon example.com
reconx workflow run domain_recon example.com
```

#### Quick Single-Tool Scan & Recent Scans
```bash
reconx scan list
reconx scan quick example.com --tool httpx
```

#### List Projects & Assets
```bash
reconx project list
reconx assets list
reconx assets risk
```

#### Launch API & Web Dashboard
```bash
# Check Web Dashboard server status
reconx dashboard status

# Launch Web Dashboard Server and REST API
reconx dashboard start --port 8000 --browser
# or launch only the FastAPI backend
reconx api --host 127.0.0.1 --port 8000
```

#### Manage Plugins
```bash
reconx plugins list
reconx plugins run subfinder example.com
```

---

## Configuration

ReconX looks for configuration in:
1. `config/development.yaml` (or active environment `config/{RECONX_ENV}.yaml`)
2. `config.yaml`
3. Environment variables (`.env` or system environment):
   - `DATABASE_URL`: Database connection string (default: `sqlite+aiosqlite:///reconx.db`)
   - `JWT_SECRET`: Minimum 32-character secret for authentication tokens
   - `LOG_LEVEL`: Logging verbosity (`DEBUG`, `INFO`, `WARNING`, `ERROR`)
   - `RECONX_CORS_ORIGINS`: Allowed origins for API / Web dashboard

---

## License

Proprietary / Internal Security Research.
