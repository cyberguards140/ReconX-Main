import pytest

from reconx.core.jobs.queue import JobQueue


@pytest.mark.asyncio
async def test_job_queue_enqueue_and_priority():
    q = JobQueue(max_concurrency=2)
    events = []
    q.subscribe(lambda ev, data: events.append(ev))

    j1 = await q.enqueue("httpx", "example.com", "scan-1", priority=10)
    j2 = await q.enqueue("nmap", "example.com", "scan-1", priority=1)  # higher priority

    assert {j1.id, j2.id}.issubset({j.id for j in q.list_jobs()})
    assert len(events) == 2

    # Higher priority popped first
    next_job = await q.get_next_job()
    assert next_job.tool_id == "nmap"
    q.mark_task_done()

    next_job2 = await q.get_next_job()
    assert next_job2.tool_id == "httpx"
    q.mark_task_done()


@pytest.mark.asyncio
async def test_job_queue_cancellation():
    q = JobQueue(max_concurrency=2)
    j = await q.enqueue("subfinder", "example.com", "scan-1", priority=5)
    cancelled = await q.cancel_job(j.id)
    assert cancelled is True
    assert q.get_job(j.id).status == "CANCELLED"
