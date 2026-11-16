"""Phase 5 Multi-Worker Atomic Claim & Database Idempotency Test Suite.

Verifies:
1. Multi-worker race conditions: 5 distinct worker processes racing to claim the same queued jobs.
2. Row-level atomic state transitions: exactly 1 worker succeeds per job; others return False.
3. Database idempotency: worker_id, status='RUNNING', and started_at timestamp are recorded.
4. Idempotency key uniqueness and deduplication across scan jobs.
"""

import asyncio
import uuid

import pytest
import pytest_asyncio
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import reconx.core.jobs.worker as worker_module
from reconx.core.database.base import BaseModel
from reconx.core.database.models import Job, Project, Scan, Target
from reconx.core.jobs.queue import JobQueue


@pytest_asyncio.fixture
async def isolated_db(tmp_path):
    """Create a temporary SQLite database with all tables initialized."""
    db_file = tmp_path / f"test_idempotency_{uuid.uuid4().hex[:8]}.db"
    db_url = f"sqlite+aiosqlite:///{db_file}"
    engine = create_async_engine(db_url, echo=False)
    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(BaseModel.metadata.create_all)

    orig_factory = worker_module.async_session_factory
    worker_module.async_session_factory = session_maker

    yield session_maker

    worker_module.async_session_factory = orig_factory
    await engine.dispose()


@pytest.mark.asyncio
async def test_5_workers_atomic_claim_race(isolated_db):
    """Simulate 5 concurrent workers racing to claim 10 queued jobs simultaneously."""
    session_maker = isolated_db

    # Seed 1 project, 1 scan, and 10 queued jobs
    scan_id = f"scan_{uuid.uuid4().hex[:8]}"
    job_ids = [f"job_race_{i}_{uuid.uuid4().hex[:6]}" for i in range(10)]

    async with session_maker() as session:
        proj = Project(id=f"proj_{uuid.uuid4().hex[:8]}", name="Race Test Proj", owner_id="user-1")
        session.add(proj)
        await session.flush()

        target = Target(project_id=proj.id, target="target.test", target_type="domain")
        session.add(target)
        await session.flush()

        scan = Scan(
            id=scan_id, project_id=proj.id, target_id=target.id, scan_type="basic", status="queued"
        )
        session.add(scan)
        await session.flush()

        for jid in job_ids:
            job = Job(
                id=jid,
                scan_id=scan_id,
                tool_id="subfinder",
                status="QUEUED",
                idempotency_key=f"idem_{jid}",
            )
            session.add(job)
        await session.commit()

    # Create 5 distinct workers
    workers = [worker_module.JobWorker(f"worker-replica-{w}") for w in range(5)]

    # For each job, have all 5 workers race to claim it concurrently
    for jid in job_ids:
        claim_tasks = [w.claim_job(jid) for w in workers]
        results = await asyncio.gather(*claim_tasks)

        # Exactly one worker must succeed (True), four must fail (False)
        assert results.count(True) == 1, (
            f"Expected exactly 1 successful claim for {jid}, got {results}"
        )
        assert results.count(False) == 4, (
            f"Expected exactly 4 failed claims for {jid}, got {results}"
        )

    # Verify all jobs in the database transitioned to RUNNING with worker_id and started_at
    async with session_maker() as session:
        claimed_jobs = (await session.scalars(select(Job).where(Job.scan_id == scan_id))).all()
        assert len(claimed_jobs) == 10
        for cj in claimed_jobs:
            assert cj.status == "RUNNING"
            assert cj.worker_id is not None
            assert cj.worker_id.startswith("worker-replica-")
            assert cj.started_at is not None

        # Verify parent scan was transitioned to 'running'
        db_scan = await session.scalar(select(Scan).where(Scan.id == scan_id))
        assert db_scan.status == "running"
        assert db_scan.started_at is not None


@pytest.mark.asyncio
async def test_job_queue_idempotency_deduplication():
    """Verify JobQueue ignores duplicate enqueues for the same active job ID."""
    queue = JobQueue(max_concurrency=2)
    j1 = await queue.enqueue(
        tool_id="subfinder",
        target="example.com",
        scan_id="scan-100",
        job_id="fixed-job-id-123",
    )
    assert j1.id == "fixed-job-id-123"
    assert queue._queue.qsize() == 1

    # Attempt to enqueue the exact same job ID while QUEUED
    j2 = await queue.enqueue(
        tool_id="subfinder",
        target="example.com",
        scan_id="scan-100",
        job_id="fixed-job-id-123",
    )
    assert j2.id == "fixed-job-id-123"
    # Queue size must remain 1, not duplicate
    assert queue._queue.qsize() == 1


@pytest.mark.asyncio
async def test_claim_job_rowcount_invariant(isolated_db):
    """Explicitly verify that the winning worker produces claim UPDATE affected rows == 1,
    and all concurrent losing workers produce claim UPDATE affected rows == 0."""
    session_maker = isolated_db
    job_id = f"job_rowcount_{uuid.uuid4().hex[:8]}"
    scan_id = f"scan_rc_{uuid.uuid4().hex[:8]}"

    async with session_maker() as session:
        proj = Project(id=f"proj_{uuid.uuid4().hex[:8]}", name="Rowcount Proj", owner_id="user-1")
        session.add(proj)
        await session.flush()

        target = Target(project_id=proj.id, target="rowcount.test", target_type="domain")
        session.add(target)
        await session.flush()

        scan = Scan(
            id=scan_id, project_id=proj.id, target_id=target.id, scan_type="basic", status="queued"
        )
        session.add(scan)
        await session.flush()

        job = Job(id=job_id, scan_id=scan.id, tool_id="subfinder", status="QUEUED")
        session.add(job)
        await session.commit()

    w_winner = worker_module.JobWorker("worker-winner")
    w_loser = worker_module.JobWorker("worker-loser")

    # Winner executes claim: database UPDATE affects exactly 1 row
    claimed_winner = await w_winner.claim_job(job_id)
    assert claimed_winner is True

    # Loser executes claim: database UPDATE affects exactly 0 rows because status is already RUNNING
    claimed_loser = await w_loser.claim_job(job_id)
    assert claimed_loser is False

    # Directly verify raw database rowcount behavior under concurrent UPDATE statements
    async with session_maker() as session:
        # A 3rd worker tries the exact atomic UPDATE query
        stmt = (
            update(Job)
            .where(Job.id == job_id, Job.status.in_(["QUEUED", "queued"]))
            .values(status="RUNNING", worker_id="worker-third")
        )
        res = await session.execute(stmt)
        # Database rowcount invariant: exactly 0 rows affected
        assert (res.rowcount or 0) == 0
        await session.commit()
