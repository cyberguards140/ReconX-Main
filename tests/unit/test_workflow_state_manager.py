"""Unit tests for Workflow StateManager."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from reconx.core.database.base import BaseModel
from reconx.core.workflow.state_manager import StateManager


async def get_test_db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    session_factory = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with engine.begin() as conn:
        await conn.run_sync(BaseModel.metadata.create_all)
    return engine, session_factory


@pytest.mark.asyncio
async def test_state_manager_create_and_get_execution():
    engine, session_factory = await get_test_db()
    async with session_factory() as session:
        manager = StateManager(session)
        record = await manager.create_execution(
            name="full_recon", target="example.com", user_id="user_123"
        )
        assert record.id is not None
        assert record.workflow_name == "full_recon"
        assert record.target == "example.com"
        assert record.user_id == "user_123"
        assert record.status == "RUNNING"
        assert record.started_at is not None

        fetched = await manager.get_execution(record.id)
        assert fetched is not None
        assert fetched.id == record.id
        assert fetched.workflow_name == "full_recon"
    await engine.dispose()


@pytest.mark.asyncio
async def test_state_manager_update_status_success_with_summary():
    engine, session_factory = await get_test_db()
    async with session_factory() as session:
        manager = StateManager(session)
        record = await manager.create_execution(
            name="web_recon", target="target.org", user_id="user_456"
        )
        await manager.update_status(record.id, "SUCCESS", result_summary="Discovered 15 assets")

        updated = await manager.get_execution(record.id)
        assert updated is not None
        assert updated.status == "SUCCESS"
        assert updated.result_summary == "Discovered 15 assets"
        assert updated.finished_at is not None
    await engine.dispose()


@pytest.mark.asyncio
async def test_state_manager_update_status_failed():
    engine, session_factory = await get_test_db()
    async with session_factory() as session:
        manager = StateManager(session)
        record = await manager.create_execution(
            name="vuln_scan", target="vulnerable.org", user_id="user_789"
        )
        await manager.update_status(record.id, "FAILED", result_summary="Crash")

        updated = await manager.get_execution(record.id)
        assert updated is not None
        assert updated.status == "FAILED"
        assert updated.result_summary == "Crash"
        assert updated.finished_at is not None
    await engine.dispose()


@pytest.mark.asyncio
async def test_state_manager_update_status_cancelled():
    engine, session_factory = await get_test_db()
    async with session_factory() as session:
        manager = StateManager(session)
        record = await manager.create_execution(
            name="port_scan", target="192.0.2.1", user_id="user_abc"
        )
        await manager.update_status(record.id, "CANCELLED")

        updated = await manager.get_execution(record.id)
        assert updated is not None
        assert updated.status == "CANCELLED"
        assert updated.finished_at is not None
    await engine.dispose()


@pytest.mark.asyncio
async def test_state_manager_update_status_intermediate_state():
    engine, session_factory = await get_test_db()
    async with session_factory() as session:
        manager = StateManager(session)
        record = await manager.create_execution(
            name="passive_recon", target="scanme.org", user_id="user_def"
        )
        await manager.update_status(record.id, "PAUSED")

        updated = await manager.get_execution(record.id)
        assert updated is not None
        assert updated.status == "PAUSED"
        assert updated.finished_at is None
    await engine.dispose()


@pytest.mark.asyncio
async def test_state_manager_update_status_nonexistent():
    engine, session_factory = await get_test_db()
    async with session_factory() as session:
        manager = StateManager(session)
        await manager.update_status("nonexistent-execution-id", "FAILED")
        result = await manager.get_execution("nonexistent-execution-id")
        assert result is None
    await engine.dispose()
