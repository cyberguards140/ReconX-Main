import os
import sysconfig
from pathlib import Path

# Paths relative to package
CORE_DIR = Path(__file__).resolve().parent
PACKAGE_DIR = CORE_DIR.parent
SRC_DIR = PACKAGE_DIR.parent
PRODUCT_DIR = SRC_DIR.parent

# When installed non-editably into site-packages/dist-packages, keep runtime data
# out of site-packages by honoring RECONX_HOME or ~/.local/share/reconx.
_IN_SITE_PACKAGES = any(
    part in ("site-packages", "dist-packages") for part in PACKAGE_DIR.parts
)
_ENV_HOME = os.environ.get("RECONX_HOME", "").strip()
if _ENV_HOME:
    BASE_DIR = Path(_ENV_HOME).expanduser().resolve()
elif _IN_SITE_PACKAGES:
    BASE_DIR = Path.home() / ".local" / "share" / "reconx"
else:
    BASE_DIR = PRODUCT_DIR

# Packaged read-only resources (wheel data-files live under <sys.prefix>/share/reconx)
_SHARE_CANDIDATES = [
    PRODUCT_DIR,
    Path(sysconfig.get_path("data")) / "share" / "reconx",
]
SHARE_DIR = next(
    (c for c in _SHARE_CANDIDATES if (c / "alembic.ini").exists() or (c / "config" / "config.yaml").exists()),
    PRODUCT_DIR,
)
DEFAULT_CONFIG_DIR = SHARE_DIR / "config"
DEFAULT_CONFIG_FILE = SHARE_DIR / "config.yaml"
ALEMBIC_INI_PATH = SHARE_DIR / "alembic.ini"
MIGRATIONS_DIR = SHARE_DIR / "migrations"

WORKFLOWS_DIR = PACKAGE_DIR / "workflows"
PLUGINS_DIR = PACKAGE_DIR / "plugins"
REPORTS_DIR = BASE_DIR / "reports"
OUTPUTS_DIR = BASE_DIR / "outputs"
LOGS_DIR = BASE_DIR / "logs"

def ensure_runtime_dirs() -> None:
    """Create default runtime output directories on demand."""
    for p in (REPORTS_DIR, OUTPUTS_DIR, LOGS_DIR):
        p.mkdir(parents=True, exist_ok=True)
