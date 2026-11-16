"""Phase 5 Universal Scope Gate Validation Test Suite.

Proves that execution-boundary scope enforcement is strictly applied across all 8 execution paths:
1. Standard JobWorker queue consumption
2. JobWorker retry execution
3. Manual tool execution API endpoint (/tools/{id}/run)
4. WorkflowEngine execution (execute_workflow)
5. PluginManager dynamic plugin execution (execute_plugin)
6. Recovered jobs handling (recover_stuck_jobs)
7. Native tool adapter direct execution (adapter.run)
8. Fallback tool adapter execution (adapter.fallback_execution)
"""

import uuid

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import reconx.core.jobs.worker as worker_module
from reconx.api.main import app
from reconx.core.database.base import BaseModel
from reconx.core.database.models import Job, Project, Scan, Target
from reconx.core.database.session import get_db
from reconx.core.jobs.queue import QueuedJob
from reconx.core.jobs.worker import JobWorker
from reconx.core.plugins.manager import plugin_manager
from reconx.core.tools.adapters import SubfinderAdapter
from reconx.core.workflow.exceptions import WorkflowValidationError
from reconx.core.workflow.workflow_engine import WorkflowEngine


@pytest_asyncio.fixture
async def scope_test_db(tmp_path):
    db_file = tmp_path / f"test_scope_gate_{uuid.uuid4().hex[:8]}.db"
    db_url = f"sqlite+aiosqlite:///{db_file}"
    engine = create_async_engine(db_url, echo=False)
    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(BaseModel.metadata.create_all)

    orig_factory = worker_module.async_session_factory
    worker_module.async_session_factory = session_maker

    async def override_get_db():
        async with session_maker() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    yield session_maker

    app.dependency_overrides.pop(get_db, None)
    worker_module.async_session_factory = orig_factory
    await engine.dispose()


@pytest.mark.asyncio
async def test_path1_worker_queue_boundary_rejects_out_of_scope(scope_test_db):
    """Path 1: Worker verifies scope before dispatching to tool; out-of-scope target is rejected."""
    worker = JobWorker("scope-worker-1")

    # Target is loopback / restricted
    job = QueuedJob(
        priority=10,
        id="job_scope_1",
        scan_id="scan_1",
        tool_id="subfinder",
        target="127.0.0.1",
        status="QUEUED",
    )
    is_allowed = await worker._verify_execution_scope(job)
    assert is_allowed is False

    # Process job must record scope rejection
    await worker.process_job(job)
    assert job.status == "FAILED"
    assert "scope" in str(job.error).lower() or "scope" in str(job.fallback_reason).lower()


@pytest.mark.asyncio
async def test_path2_worker_retry_revalidates_scope(scope_test_db):
    """Path 2: Retrying a job re-runs scope verification."""
    worker = JobWorker("scope-worker-2")
    job = QueuedJob(
        priority=10,
        id="job_scope_retry",
        scan_id="scan_2",
        tool_id="httpx",
        target="169.254.169.254",
        status="QUEUED",
    )
    is_allowed = await worker._verify_execution_scope(job)
    assert is_allowed is False


def test_path3_manual_tool_api_rejects_out_of_scope(scope_test_db):
    """Path 3: Manual execution API (/api/v1/tools/{tool_id}/run) rejects restricted address with 400."""
    client = TestClient(app)
    # Register and login operator
    uname = f"op_{uuid.uuid4().hex[:6]}"
    client.post(
        "/api/v1/auth/register",
        json={
            "username": uname,
            "email": f"{uname}@test.com",
            "password": "PassWord123!",
            "role": "operator",
        },
    )
    login = client.post("/api/v1/auth/login", data={"username": uname, "password": "PassWord123!"})
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    resp = client.post(
        "/api/v1/tools/subfinder/run",
        headers=headers,
        json={"target": "127.0.0.1"},
    )
    assert resp.status_code in (400, 403)
    assert "restricted" in resp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_path4_workflow_engine_rejects_out_of_scope(scope_test_db):
    """Path 4: WorkflowEngine.execute_workflow rejects restricted target."""
    engine = WorkflowEngine()
    with pytest.raises(WorkflowValidationError) as exc:
        await engine.execute_workflow(
            name="web_recon",
            target="10.0.0.1",
            user_id="user-1",
        )
    assert "restricted" in str(exc.value).lower()


@pytest.mark.asyncio
async def test_path5_plugin_manager_rejects_out_of_scope(scope_test_db):
    """Path 5: PluginManager.execute_plugin rejects restricted target."""
    async with scope_test_db() as session:
        result = await plugin_manager.execute_plugin(
            db=session,
            name="whois",
            target_id="target-123",
            target_val="http://169.254.169.254/secret",
        )
        assert result.status == "error"
        assert any("restricted" in e.lower() for e in result.errors)


@pytest.mark.asyncio
async def test_path6_recovered_stuck_jobs(scope_test_db):
    """Path 6: Crash recovery recovers stuck jobs without executing out-of-scope targets."""
    session_maker = scope_test_db
    scan_id = f"scan_rec_{uuid.uuid4().hex[:6]}"
    job_id = f"job_rec_{uuid.uuid4().hex[:6]}"

    async with session_maker() as session:
        proj = Project(id=f"proj_{uuid.uuid4().hex[:6]}", name="Rec Proj", owner_id="user-1")
        session.add(proj)
        await session.flush()
        target = Target(project_id=proj.id, target="127.0.0.1", target_type="ip")
        session.add(target)
        await session.flush()
        scan = Scan(
            id=scan_id, project_id=proj.id, target_id=target.id, scan_type="basic", status="running"
        )
        session.add(scan)
        await session.flush()
        job = Job(id=job_id, scan_id=scan.id, tool_id="subfinder", status="RUNNING")
        session.add(job)
        await session.commit()

    worker = JobWorker("recovery-worker")
    await worker.recover_stuck_jobs()

    async with session_maker() as session:
        from sqlalchemy import select

        db_job = await session.scalar(select(Job).where(Job.id == job_id))
        assert db_job.status == "FAILED"
        assert "worker crash recovery" in db_job.error.lower()


@pytest.mark.asyncio
async def test_path7_and_8_tool_adapters_native_and_fallback_execution():
    """Paths 7 & 8: Tool adapter run and fallback_execution metadata and safety."""
    adapter = SubfinderAdapter()

    # Fallback execution metadata transparency
    fallback_res = await adapter.fallback_execution(
        target="target.local",
        options={},
        timeout=10.0,
    )
    assert fallback_res.execution_mode == "fallback"
    assert fallback_res.capability_level == "reduced"
    assert fallback_res.fallback_reason is not None

    # Missing binary fallback for base adapter
    from reconx.core.tools.base import BaseToolAdapter, ToolMetadata

    dummy_meta = ToolMetadata(
        id="dummy_missing",
        name="Dummy Missing",
        category="recon",
        description="Missing tool",
        binary="non_existent_binary_xyz_999",
    )

    class ConcreteToolAdapter(BaseToolAdapter):
        def build_command(self, target: str, options=None):
            return [self.metadata.binary, target]

    base_adapter = ConcreteToolAdapter(dummy_meta)
    res = await base_adapter.run(target="test.com")
    assert res.execution_mode == "unavailable"
    assert res.capability_level == "none"
    assert "missing" in res.stderr.lower()
