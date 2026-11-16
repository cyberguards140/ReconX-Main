import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

logger = logging.getLogger("reconx.core.jobs.queue")


class QueueBackpressureError(Exception):
    """Raised when job queue capacity limit is reached under heavy load."""
    pass


@dataclass(order=True)
class QueuedJob:
    priority: int
    id: str = field(compare=False)
    scan_id: str = field(compare=False)
    tool_id: str = field(compare=False)
    target: str = field(compare=False)
    options: dict[str, Any] = field(default_factory=dict, compare=False)
    status: str = field(default="QUEUED", compare=False)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc), compare=False)
    started_at: datetime | None = field(default=None, compare=False)
    completed_at: datetime | None = field(default=None, compare=False)
    exit_code: int | None = field(default=None, compare=False)
    error: str | None = field(default=None, compare=False)
    output: str | None = field(default=None, compare=False)
    execution_mode: str = field(default="native", compare=False)
    capability_level: str = field(default="full", compare=False)
    fallback_reason: str | None = field(default=None, compare=False)


class JobQueue:
    """Thread-safe and async priority queue for orchestrating tool jobs with backpressure support."""

    def __init__(self, max_concurrency: int = 4, max_queue_size: int = 1000):
        self._queue_instance: asyncio.PriorityQueue[QueuedJob] | None = None
        self._semaphore_instance: asyncio.Semaphore | None = None
        self._lock_instance: asyncio.Lock | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._jobs: dict[str, QueuedJob] = {}
        self._running_tasks: dict[str, asyncio.Task] = {}
        self._subscribers: list[Callable[[str, dict[str, Any]], Any]] = []
        self.max_concurrency = max_concurrency
        self.max_queue_size = max_queue_size

    def _ensure_loop(self) -> None:
        try:
            current_loop = asyncio.get_running_loop()
        except RuntimeError:
            current_loop = None

        if self._loop != current_loop or self._queue_instance is None:
            self._loop = current_loop
            self._queue_instance = asyncio.PriorityQueue()
            self._semaphore_instance = asyncio.Semaphore(self.max_concurrency)
            self._lock_instance = asyncio.Lock()
            for job in self._jobs.values():
                if job.status == "QUEUED":
                    try:
                        self._queue_instance.put_nowait(job)
                    except Exception:
                        pass

    @property
    def _queue(self) -> asyncio.PriorityQueue[QueuedJob]:
        self._ensure_loop()
        return self._queue_instance

    @property
    def _semaphore(self) -> asyncio.Semaphore:
        self._ensure_loop()
        return self._semaphore_instance

    @property
    def _lock(self) -> asyncio.Lock:
        self._ensure_loop()
        return self._lock_instance

    def subscribe(self, callback: Callable[[str, dict[str, Any]], Any]) -> None:
        """Register a callback for job state changes."""
        self._subscribers.append(callback)

    async def emit_event(self, event_type: str, data: dict[str, Any]) -> None:
        """Broadcast job state changes to all subscribers."""
        for sub in self._subscribers:
            try:
                if asyncio.iscoroutinefunction(sub):
                    await sub(event_type, data)
                else:
                    sub(event_type, data)
            except Exception as e:
                logger.debug(f"Error in subscriber callback: {e}")

    def qsize(self) -> int:
        """Return the current depth of the queued backlog."""
        return self._queue.qsize()

    def running_count(self) -> int:
        """Return the count of currently running asynchronous tasks."""
        return len(self._running_tasks)

    def get_stats(self) -> dict[str, Any]:
        """Return operational queue metrics."""
        return {
            "queue_depth": self.qsize(),
            "running_jobs": self.running_count(),
            "max_concurrency": self.max_concurrency,
            "max_queue_size": self.max_queue_size,
            "total_tracked_jobs": len(self._jobs),
        }

    async def enqueue(
        self,
        tool_id: str,
        target: str,
        scan_id: str,
        priority: int = 10,
        options: dict[str, Any] | None = None,
        job_id: str | None = None,
    ) -> QueuedJob:
        """Enqueue a new job for execution with backpressure guard."""
        jid = job_id or str(uuid4())
        async with self._lock:
            if self._queue.qsize() >= self.max_queue_size:
                logger.warning(
                    f"Job queue backpressure applied: backlog depth {self._queue.qsize()} >= {self.max_queue_size}"
                )
                raise QueueBackpressureError(
                    f"Job queue backlog capacity reached ({self.max_queue_size} jobs limit)"
                )

            if jid in self._jobs and self._jobs[jid].status in ("QUEUED", "STARTING", "RUNNING"):
                logger.warning(f"Duplicate job enqueue ignored for active job {jid}")
                return self._jobs[jid]

            job = QueuedJob(
                priority=priority,
                id=jid,
                scan_id=scan_id,
                tool_id=tool_id,
                target=target,
                options=options or {},
                status="QUEUED",
            )
            self._jobs[jid] = job
            await self._queue.put(job)
        await self.emit_event(
            "job.queued",
            {
                "job_id": jid,
                "scan_id": scan_id,
                "tool_id": tool_id,
                "target": target,
                "status": "QUEUED",
            },
        )
        logger.info(f"Enqueued job {jid} [{tool_id}] for scan {scan_id} (priority {priority})")
        return job

    async def get_next_job(self) -> QueuedJob:
        """Fetch the next highest-priority job."""
        return await self._queue.get()

    def mark_task_done(self) -> None:
        """Signal queue task completion."""
        self._queue.task_done()

    def get_job(self, job_id: str) -> QueuedJob | None:
        return self._jobs.get(job_id)

    def list_jobs(self, scan_id: str | None = None) -> list[QueuedJob]:
        if scan_id:
            return [j for j in self._jobs.values() if j.scan_id == scan_id]
        return list(self._jobs.values())

    def register_running_task(self, job_id: str, task: asyncio.Task) -> None:
        self._running_tasks[job_id] = task

    def unregister_running_task(self, job_id: str) -> None:
        self._running_tasks.pop(job_id, None)

    async def cancel_job(self, job_id: str) -> bool:
        job = self._jobs.get(job_id)
        if not job:
            return False

        if job.status in {"COMPLETED", "FAILED", "CANCELLED"}:
            return False

        job.status = "CANCELLED"
        job.completed_at = datetime.now(timezone.utc)

        task = self._running_tasks.get(job_id)
        if task and not task.done():
            task.cancel()

        await self.emit_event(
            "job.cancelled",
            {
                "job_id": job_id,
                "scan_id": job.scan_id,
                "status": "CANCELLED",
            },
        )
        logger.info(f"Job {job_id} cancelled.")
        return True


# Global shared instance
job_queue = JobQueue(max_concurrency=4)
