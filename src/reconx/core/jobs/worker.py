import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, cast

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.database.models import Asset, Finding, Job, Scan, SeverityEnum, Target
from reconx.core.database.session import async_session_factory
from reconx.core.jobs.queue import QueuedJob, job_queue
from reconx.core.tools.registry import tool_registry

logger = logging.getLogger("horizon.core.jobs.worker")


class JobWorker:
    """Consumes jobs from the priority queue and executes them via tool adapters."""

    def __init__(self, worker_id: str = "worker-1"):
        self.worker_id = worker_id
        self.running = False
        self._loop_task: asyncio.Task | None = None

    async def recover_stuck_jobs(self) -> None:
        """Recover jobs left in RUNNING or STARTING status due to a worker or system crash."""
        try:
            async with async_session_factory() as session:
                stuck_jobs = (
                    await session.scalars(
                        select(Job).where(Job.status.in_(["RUNNING", "STARTING"]))
                    )
                ).all()
                if stuck_jobs:
                    logger.warning(
                        f"[{self.worker_id}] Recovering {len(stuck_jobs)} stuck jobs from previous crash"
                    )
                    affected_scan_ids = set()
                    now = datetime.now(timezone.utc)
                    for job in stuck_jobs:
                        job.status = "FAILED"
                        job.completed_at = now
                        job.error = "Process terminated unexpectedly (worker crash recovery)"
                        affected_scan_ids.add(job.scan_id)
                    await session.commit()

                    # Check if affected scans should be marked failed
                    for scan_id in affected_scan_ids:
                        scan = await session.scalar(select(Scan).where(Scan.id == scan_id))
                        if scan and scan.status in ("running", "queued"):
                            remaining = await session.scalar(
                                select(Job).where(
                                    Job.scan_id == scan_id,
                                    Job.status.in_(["QUEUED", "RUNNING", "STARTING"]),
                                )
                            )
                            if not remaining:
                                scan.status = "failed"
                                scan.error = "Scan failed due to worker termination"
                                scan.completed_at = now
                    await session.commit()
        except Exception as e:
            logger.error(f"[{self.worker_id}] Failed to recover stuck jobs: {e}", exc_info=True)

    async def start(self) -> None:
        """Start the background worker loop."""
        self.running = True
        logger.info(f"[{self.worker_id}] Worker started and listening for jobs...")

        # Perform startup crash recovery
        await self.recover_stuck_jobs()

        while self.running:
            try:
                # Wait up to 1 second for a job
                try:
                    job = await asyncio.wait_for(job_queue.get_next_job(), timeout=1.0)
                except asyncio.TimeoutError:
                    continue

                if job.status == "CANCELLED":
                    job_queue.mark_task_done()
                    continue

                # Run job with concurrency limit
                asyncio.create_task(self._safe_execute_job(job))

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(
                    f"[{self.worker_id}] Error in worker dispatch loop: {e}",
                    exc_info=True,
                )
                await asyncio.sleep(1.0)

        logger.info(f"[{self.worker_id}] Worker loop stopped.")

    async def claim_job(self, job_id: str) -> bool:
        """Atomically claim a job in the database.

        Returns True if this worker claimed the job, or False if another worker
        already claimed or executed it.
        """
        now = datetime.now(timezone.utc)
        try:
            async with async_session_factory() as session:
                db_job = await session.scalar(select(Job).where(Job.id == job_id))
                if not db_job:
                    # In-memory test job without DB record
                    return True

                # If job is already running or terminal, another worker has it
                if str(db_job.status).upper() in ("RUNNING", "COMPLETED", "CANCELLED", "FAILED"):
                    return False

                stmt = (
                    update(Job)
                    .where(
                        Job.id == job_id,
                        Job.status.in_(
                            ["QUEUED", "queued", "STARTING", "starting", "PENDING", "pending"]
                        ),
                    )
                    .values(
                        status="RUNNING",
                        worker_id=self.worker_id,
                        started_at=now,
                    )
                )
                result = await session.execute(stmt)
                claimed = (cast(Any, result).rowcount or 0) > 0
                if claimed and db_job.scan_id:
                    scan = await session.scalar(select(Scan).where(Scan.id == db_job.scan_id))
                    if scan and scan.status in ("queued", "QUEUED"):
                        scan.status = "running"
                        if not scan.started_at:
                            scan.started_at = now
                await session.commit()
                return claimed
        except Exception as e:
            logger.error(f"[{self.worker_id}] Error claiming job {job_id}: {e}")
            return False

    # Keep backward-compatible alias for tests/red-team
    _atomic_claim_job = claim_job

    async def _safe_execute_job(self, job: QueuedJob) -> None:
        """Execute a single job with semaphore concurrency limit."""
        task = asyncio.current_task()
        if task:
            job_queue.register_running_task(job.id, task)

        claimed = await self.claim_job(job.id)
        if not claimed:
            logger.info(
                f"[{self.worker_id}] Job {job.id} was already claimed by another worker or is not queued. Skipping duplicate execution."
            )
            job_queue.mark_task_done()
            if task:
                job_queue.unregister_running_task(job.id)
            return

        job.status = "RUNNING"
        job.started_at = datetime.now(timezone.utc)

        async with job_queue._semaphore:
            try:
                await self.process_job(job)
            except asyncio.CancelledError:
                logger.info(f"[{self.worker_id}] Job {job.id} cancelled during execution")
                await self._update_job_status(job, "CANCELLED", error="Job was cancelled")
            except Exception as e:
                logger.error(f"[{self.worker_id}] Job {job.id} failed: {e}", exc_info=True)
                await self._update_job_status(job, "FAILED", error=str(e))
            finally:
                job_queue.mark_task_done()
                job_queue.unregister_running_task(job.id)

    async def _verify_execution_scope(self, job: QueuedJob) -> bool:
        """Independently verify target against project scope rules right before execution."""
        from reconx.core.scope import (
            NormalizedTarget,
            TargetValidationError,
            is_restricted_target_address,
            normalize_target,
            scope_allows,
        )

        try:
            norm = normalize_target(job.target)
            if is_restricted_target_address(norm.value):
                return False
        except TargetValidationError:
            return False

        if not job.scan_id:
            return True

        try:
            async with async_session_factory() as session:
                scan = await session.scalar(select(Scan).where(Scan.id == job.scan_id))
                if not scan:
                    return False

                project_id = scan.project_id
                rules = (
                    await session.scalars(
                        select(Target).where(
                            Target.project_id == project_id, Target.is_scope_rule.is_(True)
                        )
                    )
                ).all()

                if not rules:
                    target_record = await session.scalar(
                        select(Target).where(
                            Target.project_id == project_id, Target.target == job.target
                        )
                    )
                    if target_record and not target_record.in_scope:
                        return False
                    return True

                includes: list[NormalizedTarget] = []
                excludes: list[NormalizedTarget] = []
                for rule in rules:
                    normalized_rule = normalize_target(
                        rule.normalized_value or rule.target or "",
                        rule.target_type,
                        allow_wildcard=True,
                    )
                    (includes if rule.in_scope else excludes).append(normalized_rule)

                return scope_allows(norm, includes, excludes)
        except Exception as e:
            logger.error(f"[{self.worker_id}] Scope verification error: {e}", exc_info=True)
            return False

    async def process_job(self, job: QueuedJob) -> None:
        """Execute the job, stream logs, parse output, and persist to database."""
        if job.status in ("QUEUED", "queued"):
            claimed = await self.claim_job(job.id)
            if not claimed:
                logger.info(
                    f"[{self.worker_id}] Job {job.id} was already claimed by another worker; skipping execution."
                )
                return

        logger.info(f"[{self.worker_id}] Processing Job {job.id} [{job.tool_id}] on {job.target}")
        job.started_at = datetime.now(timezone.utc)
        await self._update_job_status(job, "RUNNING")

        # Execution-boundary scope verification
        is_allowed = await self._verify_execution_scope(job)
        if not is_allowed:
            logger.warning(
                f"[{self.worker_id}] Scope violation: target '{job.target}' rejected at execution boundary"
            )
            job.execution_mode = "unavailable"
            job.capability_level = "none"
            job.fallback_reason = "Execution halted: target violates project scope rules"
            await self._update_job_status(
                job,
                "FAILED",
                exit_code=403,
                error="Scope policy violation: target is outside authorized project scope at execution boundary",
            )
            return

        # Stream callbacks for WebSocket
        async def on_stdout(line: str):
            await job_queue.emit_event(
                "job.output",
                {
                    "job_id": job.id,
                    "scan_id": job.scan_id,
                    "stream": "stdout",
                    "line": line.rstrip("\r\n"),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
            )

        async def on_stderr(line: str):
            await job_queue.emit_event(
                "job.output",
                {
                    "job_id": job.id,
                    "scan_id": job.scan_id,
                    "stream": "stderr",
                    "line": line.rstrip("\r\n"),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
            )

        adapter = tool_registry.get_adapter(job.tool_id)
        if not adapter:
            raise RuntimeError(f"Tool adapter '{job.tool_id}' not found in registry")

        # Execute the tool
        timeout = job.options.get("timeout", adapter.default_timeout)
        result = await adapter.run(
            target=job.target,
            options=job.options,
            timeout=timeout,
            on_stdout=on_stdout,
            on_stderr=on_stderr,
        )

        job.exit_code = result.exit_code
        job.output = result.stdout
        job.completed_at = result.completed_at
        job.execution_mode = getattr(result, "execution_mode", "native")
        job.capability_level = getattr(result, "capability_level", "full")
        job.fallback_reason = getattr(result, "fallback_reason", None)

        # Parse normalized output: if in-memory buffer was capped, read from file-backed raw log
        raw_to_parse = result.stdout
        if getattr(result, "is_truncated", False) and getattr(result, "raw_output_path", None):
            try:
                with open(result.raw_output_path, "r", encoding="utf-8", errors="replace") as f:
                    raw_to_parse = f.read()
            except Exception as read_err:
                logger.warning(f"Could not read full raw output file: {read_err}")

        parsed_assets = adapter.normalize_assets(raw_to_parse, target=job.target)
        parsed_findings = adapter.normalize_findings(raw_to_parse, target=job.target)

        # Attach raw evidence provenance to findings
        if getattr(result, "raw_output_path", None):
            for f in parsed_findings:
                f["raw_output_path"] = result.raw_output_path
                f["raw_output_sha256"] = getattr(result, "raw_output_sha256", None)
                f["is_truncated"] = getattr(result, "is_truncated", False)

        # Persist results in DB
        await self._persist_results(job, parsed_assets, parsed_findings)

        status = "COMPLETED" if result.exit_code == 0 else "FAILED"
        error_msg = result.stderr.strip() if result.exit_code != 0 else None
        raw_tool_ver = getattr(adapter.metadata, "version", None) if hasattr(adapter, "metadata") else None
        if raw_tool_ver is not None and not isinstance(raw_tool_ver, str):
            raw_tool_ver = "mock_version" if hasattr(raw_tool_ver, "_mock_name") else str(raw_tool_ver)
        job.tool_version = raw_tool_ver
        await self._update_job_status(job, status, exit_code=result.exit_code, error=error_msg, proc_result=result)

        logger.info(
            f"[{self.worker_id}] Job {job.id} finished with status {status} "
            f"({len(parsed_assets)} assets, {len(parsed_findings)} findings, mode: {job.execution_mode})"
        )

    async def _update_job_status(
        self,
        job: QueuedJob,
        status: str,
        exit_code: int | None = None,
        error: str | None = None,
        proc_result: Any = None,
    ) -> None:
        """Update job status in memory and in the database, preserving execution provenance."""
        job.status = status
        if exit_code is not None:
            job.exit_code = exit_code
        if error:
            job.error = error
        if status in {"COMPLETED", "FAILED", "CANCELLED"}:
            job.completed_at = datetime.now(timezone.utc)

        await job_queue.emit_event(
            "job.status",
            {
                "job_id": job.id,
                "scan_id": job.scan_id,
                "status": status,
                "exit_code": job.exit_code,
                "error": job.error,
                "execution_mode": getattr(job, "execution_mode", "native"),
                "capability_level": getattr(job, "capability_level", "full"),
                "fallback_reason": getattr(job, "fallback_reason", None),
            },
        )

        async with async_session_factory() as session:
            # Sync DB record if it exists
            db_job = await session.scalar(select(Job).where(Job.id == job.id))
            if db_job:
                db_job.status = status
                if hasattr(db_job, "worker_id"):
                    db_job.worker_id = self.worker_id
                if job.started_at:
                    db_job.started_at = job.started_at
                if job.completed_at:
                    db_job.completed_at = job.completed_at
                if job.exit_code is not None:
                    db_job.exit_code = job.exit_code
                if job.error:
                    db_job.error = job.error
                if hasattr(db_job, "execution_mode"):
                    db_job.execution_mode = getattr(job, "execution_mode", "native")
                if hasattr(db_job, "capability_level"):
                    db_job.capability_level = getattr(job, "capability_level", "full")
                if hasattr(db_job, "fallback_reason"):
                    db_job.fallback_reason = getattr(job, "fallback_reason", None)

                # Record execution provenance & chained audit trail
                try:
                    from reconx.core.scan.provenance import ExecutionProvenanceTracker
                    from reconx.core.audit.scan_audit_service import scan_audit_service

                    raw_path = getattr(proc_result, "raw_output_path", None)
                    raw_sha = getattr(proc_result, "raw_output_sha256", None)
                    raw_bytes = getattr(proc_result, "total_output_bytes", len(getattr(proc_result, "stdout", "") or ""))
                    is_trunc = getattr(proc_result, "is_truncated", False)
                    dur = getattr(proc_result, "duration_seconds", None)
                    cmd_str = " ".join(proc_result.command) if getattr(proc_result, "command", None) else job.tool_id

                    await ExecutionProvenanceTracker.record_job_provenance(
                        db=session,
                        job_id=job.id,
                        scan_id=job.scan_id,
                        tool_id=job.tool_id,
                        tool_version=getattr(job, "tool_version", None),
                        execution_mode=getattr(job, "execution_mode", "native"),
                        command_executed=cmd_str,
                        started_at=job.started_at,
                        completed_at=job.completed_at,
                        duration_seconds=dur,
                        exit_status=status,
                        exit_code=exit_code,
                        failure_reason=error,
                        raw_output_path=raw_path,
                        raw_output_sha256=raw_sha,
                        raw_output_bytes=raw_bytes,
                        is_truncated=is_trunc,
                    )

                    await scan_audit_service.record_event(
                        db=session,
                        scan_id=job.scan_id,
                        event_type=f"JOB_{status}",
                        actor=f"worker:{self.worker_id}",
                        target_object_id=job.id,
                        target_object_type="Job",
                        details={
                            "tool_id": job.tool_id,
                            "exit_code": exit_code,
                            "execution_mode": getattr(job, "execution_mode", "native"),
                            "raw_output_sha256": raw_sha,
                        },
                    )
                except Exception as prov_err:
                    logger.debug(f"Provenance recording skipped or handled: {prov_err}")

            # Check if all jobs in scan are done within the same transaction
            scan_event = await self._check_scan_completion(session, job.scan_id)
            await session.commit()

        if scan_event:
            await job_queue.emit_event("scan.completed", scan_event)

    async def _persist_results(
        self,
        job: QueuedJob,
        assets: list,
        findings: list,
    ) -> None:
        """Store discovered assets and findings in the database."""
        async with async_session_factory() as session:
            db_scan = await session.scalar(select(Scan).where(Scan.id == job.scan_id))
            if not db_scan:
                return

            project_id = db_scan.project_id

            # Ingest assets with deduplication
            for a in assets:
                val = a.get("value")
                atype = a.get("asset_type", "domain")
                src = a.get("source", job.tool_id)
                if not val:
                    continue

                existing = await session.scalar(
                    select(Asset).where(
                        Asset.project_id == project_id,
                        Asset.value == val,
                        Asset.asset_type == atype,
                    )
                )
                if not existing:
                    new_asset = Asset(
                        project_id=project_id,
                        asset_type=atype,
                        value=val,
                        source=src,
                    )
                    session.add(new_asset)
                    await session.flush()
                    await job_queue.emit_event(
                        "asset.discovered",
                        {
                            "project_id": project_id,
                            "scan_id": job.scan_id,
                            "asset": {
                                "id": new_asset.id,
                                "type": atype,
                                "value": val,
                                "source": src,
                            },
                        },
                    )

            # Ingest findings with deduplication and evidence provenance
            for f in findings:
                title = f.get("title", "Discovered Finding")
                desc = f.get("description", "")
                sev_str = f.get("severity", "info").lower()
                sev_enum = getattr(SeverityEnum, sev_str, SeverityEnum.info)
                evidence = f.get("evidence", "")

                # Include raw log evidence metadata if available
                if f.get("raw_output_path"):
                    trunc_note = " [TRUNCATED MEMORY LOG - FULL ON DISK]" if f.get("is_truncated") else ""
                    evidence_meta = (
                        f"\n\n[Evidence Provenance: {f.get('raw_output_path')} "
                        f"(SHA256: {f.get('raw_output_sha256')}){trunc_note}]"
                    )
                    evidence = f"{evidence}{evidence_meta}".strip()

                # Deduplicate repeated observations within the same scan
                existing_finding = await session.scalar(
                    select(Finding).where(
                        Finding.scan_id == job.scan_id,
                        Finding.title == title,
                        Finding.severity == sev_enum,
                    )
                )
                if existing_finding:
                    if evidence and evidence not in (existing_finding.evidence or ""):
                        existing_finding.evidence = f"{existing_finding.evidence or ''}\n---\n{evidence}".strip()
                    continue

                finding = Finding(
                    scan_id=job.scan_id,
                    title=title,
                    description=desc,
                    severity=sev_enum,
                    evidence=evidence,
                )
                session.add(finding)
                await session.flush()
                await job_queue.emit_event(
                    "finding.discovered",
                    {
                        "scan_id": job.scan_id,
                        "finding": {
                            "id": finding.id,
                            "title": title,
                            "severity": sev_enum.name,
                            "description": desc,
                        },
                    },
                )

            await session.commit()

    async def _check_scan_completion(
        self, session: AsyncSession, scan_id: str
    ) -> dict[str, Any] | None:
        """Check if all jobs for a scan are finished and mark scan completed within existing transaction."""
        db_scan = await session.scalar(select(Scan).where(Scan.id == scan_id))
        if not db_scan or db_scan.status in {"completed", "failed", "cancelled"}:
            return None

        db_jobs = (await session.scalars(select(Job).where(Job.scan_id == scan_id))).all()
        if not db_jobs:
            return None

        all_done = all(j.status in {"COMPLETED", "FAILED", "CANCELLED"} for j in db_jobs)
        if all_done:
            any_failed = any(j.status == "FAILED" for j in db_jobs)
            all_cancelled = all(j.status == "CANCELLED" for j in db_jobs)

            if all_cancelled:
                db_scan.status = "cancelled"
            elif any_failed:
                db_scan.status = "failed"
            else:
                db_scan.status = "completed"

            db_scan.completed_at = datetime.now(timezone.utc)
            logger.info(f"Scan {scan_id} marked as {db_scan.status}")
            return {
                "scan_id": scan_id,
                "project_id": db_scan.project_id,
                "status": db_scan.status,
            }
        return None

    def stop(self) -> None:
        """Signal the worker to stop."""
        self.running = False

    async def graceful_shutdown(self, timeout: float = 5.0) -> None:
        """Wait for active running jobs to finish, or cancel them cleanly after timeout."""
        logger.info(f"[{self.worker_id}] Graceful shutdown initiated (timeout={timeout}s)...")
        self.running = False

        running_tasks = list(job_queue._running_tasks.values())
        if running_tasks:
            logger.info(
                f"[{self.worker_id}] Waiting for {len(running_tasks)} active running tasks to drain..."
            )
            _done, pending = await asyncio.wait(running_tasks, timeout=timeout)
            if pending:
                logger.warning(
                    f"[{self.worker_id}] {len(pending)} tasks did not drain in {timeout}s; cancelling..."
                )
                for task in pending:
                    task.cancel()
                await asyncio.gather(*pending, return_exceptions=True)

        logger.info(f"[{self.worker_id}] Graceful shutdown complete.")

    def get_status(self) -> dict[str, Any]:
        """Return runtime worker health and telemetry."""
        return {
            "worker_id": self.worker_id,
            "running": self.running,
            "queue_stats": job_queue.get_stats(),
        }


# Default worker instance
job_worker = JobWorker("horizon-worker")
