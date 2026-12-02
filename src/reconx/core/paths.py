from pathlib import Path

# Paths relative to package
CORE_DIR = Path(__file__).resolve().parent
PACKAGE_DIR = CORE_DIR.parent
SRC_DIR = PACKAGE_DIR.parent
PRODUCT_DIR = SRC_DIR.parent

# Base directory for data, logs, reports, workflows
BASE_DIR = PRODUCT_DIR
WORKFLOWS_DIR = PACKAGE_DIR / "workflows"
PLUGINS_DIR = PACKAGE_DIR / "plugins"
REPORTS_DIR = PRODUCT_DIR / "reports"
OUTPUTS_DIR = PRODUCT_DIR / "outputs"
LOGS_DIR = PRODUCT_DIR / "logs"

def ensure_runtime_dirs() -> None:
    """Create default runtime output directories on demand."""
    for p in (REPORTS_DIR, OUTPUTS_DIR, LOGS_DIR):
        p.mkdir(parents=True, exist_ok=True)
