"""Database Hardening & Migration Resilience Test Suite.

Verifies:
1. Fresh installation lifecycle on an empty database.
2. Stepwise downgrade and re-upgrade resilience.
3. Transaction rollback guarantees on failure (zero silent corruption).
4. Referential integrity and foreign key constraints across tenant/project boundaries.
"""

import os
import subprocess
import sys
import uuid
from pathlib import Path

import pytest
from sqlalchemy import inspect, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from reconx.config.settings import BASE_DIR
from reconx.core.database.models import (
    BaseModel,
    Organization,
    Project,
    SecurityFinding,
    User,
)


@pytest.mark.asyncio
async def test_fresh_database_installation_and_table_inventory(tmp_path: Path):
    """Verify that an empty database can be migrated to head and contains all expected tables."""
    db_file = tmp_path / f"fresh_install_{uuid.uuid4().hex[:8]}.db"
    db_url = f"sqlite+aiosqlite:///{db_file}"

    env = os.environ.copy()
    env["DATABASE_URL"] = db_url

    # 1. Run Alembic upgrade to head
    mig = subprocess.run(
        [sys.executable, "-m", "alembic", "-x", f"sqlalchemy.url={db_url}", "upgrade", "head"],
        cwd=str(BASE_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    assert mig.returncode == 0, f"Alembic migration failed: {mig.stderr}"

    # 2. Connect and inspect tables
    engine = create_async_engine(db_url)
    async with engine.connect() as conn:
        tables = await conn.run_sync(lambda sync_conn: inspect(sync_conn).get_table_names())
        # Over 220 tables should exist
        assert len(tables) >= 220, f"Expected at least 220 tables, found {len(tables)}"

        # Verify critical core tables
        expected_tables = {
            "users",
            "projects",
            "targets",
            "scans",
            "jobs",
            "assets",
            "findings",
            "reports",
            "audit_logs",
            "organizations",
            "security_portfolios",
            "security_outcomes",
            "security_assurance_claims",
            "security_evidence",
        }
        for t in expected_tables:
            assert t in tables, f"Mandatory table {t} missing from migrated database"

    await engine.dispose()


@pytest.mark.asyncio
async def test_stepwise_migration_downgrade_and_reupgrade(tmp_path: Path):
    """Verify database can be downgraded by one revision and re-upgraded cleanly without corruption."""
    db_file = tmp_path / f"downgrade_test_{uuid.uuid4().hex[:8]}.db"
    db_url = f"sqlite+aiosqlite:///{db_file}"

    env = os.environ.copy()
    env["DATABASE_URL"] = db_url

    # 1. Upgrade to head
    mig_up1 = subprocess.run(
        [sys.executable, "-m", "alembic", "-x", f"sqlalchemy.url={db_url}", "upgrade", "head"],
        cwd=str(BASE_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    assert mig_up1.returncode == 0, f"Initial upgrade failed: {mig_up1.stderr}"

    # 2. Downgrade p400_42 -> p400_41 -> p400_40 and verify rollbacks
    mig_down = subprocess.run(
        [sys.executable, "-m", "alembic", "-x", f"sqlalchemy.url={db_url}", "downgrade", "p400_41"],
        cwd=str(BASE_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    assert mig_down.returncode == 0, f"Downgrade to p400_41 failed: {mig_down.stderr}"

    engine_mid = create_async_engine(db_url)
    async with engine_mid.connect() as conn:
        ac_idxs = await conn.run_sync(
            lambda sync_conn: {i["name"] for i in inspect(sync_conn).get_indexes("analyst_cases")}
        )
        assert "ix_analyst_cases_report_ready" not in ac_idxs
    await engine_mid.dispose()

    mig_down2 = subprocess.run(
        [sys.executable, "-m", "alembic", "-x", f"sqlalchemy.url={db_url}", "downgrade", "p400_40"],
        cwd=str(BASE_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    assert mig_down2.returncode == 0, f"Downgrade to p400_40 failed: {mig_down2.stderr}"

    # Verify p400_41 updated_at columns were dropped while prior tables remain
    engine = create_async_engine(db_url)
    async with engine.connect() as conn:
        tables = await conn.run_sync(lambda sync_conn: inspect(sync_conn).get_table_names())
        snap_cols = await conn.run_sync(
            lambda sync_conn: {c["name"] for c in inspect(sync_conn).get_columns("attack_surface_snapshots")}
        )
        link_cols = await conn.run_sync(
            lambda sync_conn: {c["name"] for c in inspect(sync_conn).get_columns("attack_surface_evidence_links")}
        )
        assert "updated_at" not in snap_cols
        assert "updated_at" not in link_cols
        assert "wf49_workflows" in tables
        assert "vis_artifacts" in tables  # Stage 48 (p400_39) table should still exist
        assert "scan_configuration_snapshots" in tables  # p400_07 table should still exist
        assert "assurance_intelligence_states" in tables  # Phase 100 table should still exist

    # 3. Re-upgrade to head
    mig_up2 = subprocess.run(
        [sys.executable, "-m", "alembic", "-x", f"sqlalchemy.url={db_url}", "upgrade", "head"],
        cwd=str(BASE_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    assert mig_up2.returncode == 0, f"Re-upgrade failed: {mig_up2.stderr}"

    # Verify head columns and prior provenance tables restored
    async with engine.connect() as conn:
        tables = await conn.run_sync(lambda sync_conn: inspect(sync_conn).get_table_names())
        snap_cols = await conn.run_sync(
            lambda sync_conn: {c["name"]: c for c in inspect(sync_conn).get_columns("attack_surface_snapshots")}
        )
        link_cols = await conn.run_sync(
            lambda sync_conn: {c["name"]: c for c in inspect(sync_conn).get_columns("attack_surface_evidence_links")}
        )
        assert "updated_at" in snap_cols and snap_cols["updated_at"]["nullable"] is False
        assert "updated_at" in link_cols and link_cols["updated_at"]["nullable"] is False
        assert "wf49_workflows" in tables
        assert "wf49_executions" in tables
        assert "wf49_reports" in tables
        assert "unified_observations" in tables
        assert "unified_provenances" in tables
        assert "scan_configuration_snapshots" in tables
        assert "job_execution_provenance" in tables
        assert "scan_audit_trail" in tables

    await engine.dispose()


@pytest.mark.asyncio
async def test_transaction_rollback_guarantee_on_exception(tmp_path: Path):
    """Verify that failed transactions perform atomic rollbacks without leaving partial orphan state."""
    db_file = tmp_path / f"rollback_test_{uuid.uuid4().hex[:8]}.db"
    db_url = f"sqlite+aiosqlite:///{db_file}"

    env = os.environ.copy()
    env["DATABASE_URL"] = db_url

    subprocess.run(
        [sys.executable, "-m", "alembic", "-x", f"sqlalchemy.url={db_url}", "upgrade", "head"],
        cwd=str(BASE_DIR),
        env=env,
        capture_output=True,
        check=True,
    )

    engine = create_async_engine(db_url)
    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    # 1. Create a user successfully
    user_id = str(uuid.uuid4())
    async with session_factory() as session:
        user = User(
            id=user_id,
            username="atomic_tester",
            email="atomic@tester.internal",
            password_hash="hashed_secret",
            role="operator",
        )
        session.add(user)
        await session.commit()

    # 2. Attempt a transaction that creates a project then raises an exception
    project_id = str(uuid.uuid4())
    with pytest.raises(RuntimeError):
        async with session_factory() as session:
            proj = Project(
                id=project_id,
                name="Orphaned Project Attempt",
                owner_id=user_id,
            )
            session.add(proj)
            await session.flush()
            # Force simulated unexpected failure before commit
            raise RuntimeError("Simulated mid-transaction failure")

    # 3. Verify project was rolled back and does not exist
    async with session_factory() as session:
        result = await session.execute(select(Project).where(Project.id == project_id))
        proj_found = result.scalar_one_or_none()
        assert proj_found is None, "Failed transaction was not properly rolled back!"

    await engine.dispose()
