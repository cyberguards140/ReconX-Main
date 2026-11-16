import tempfile
from pathlib import Path

from alembic import command
from alembic.config import Config


def test_alembic_migrations_lifecycle(monkeypatch):
    """Verify that Alembic migrations apply cleanly to a fresh database and downgrade without errors."""
    with tempfile.TemporaryDirectory() as tmpdir:
        test_db_path = Path(tmpdir) / "migration_test.db"
        db_url = f"sqlite+aiosqlite:///{test_db_path}"

        monkeypatch.setenv("DATABASE_URL", db_url)

        alembic_ini_path = Path(__file__).resolve().parent.parent.parent / "alembic.ini"
        alembic_cfg = Config(str(alembic_ini_path))
        alembic_cfg.set_main_option("sqlalchemy.url", db_url)

        # 1. Upgrade from base to head
        command.upgrade(alembic_cfg, "head")
        assert test_db_path.exists()

        # 2. Downgrade from head back to base
        command.downgrade(alembic_cfg, "base")

        # 3. Upgrade back to head to verify idempotency
        command.upgrade(alembic_cfg, "head")
        assert test_db_path.exists()
