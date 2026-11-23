"""Local workflow scheduler service for ReconX Stage 8.

Supports:
- Standard 5-field cron expressions: "m h dom mon dow"
- Shorthand crons: "@hourly", "@daily", "@weekly", "@monthly"
- Interval syntax: "interval:30m", "interval:1h", "interval:120s"
- One-shot execution: "once" / "once:YYYY-MM-DDTHH:MM:SS"
- Persistent schedule storage in database (ExecutionSchedule)
- Timezone-aware UTC execution
- Missed-run recovery on startup
- Target scope and safety re-validation before planning and execution
"""

from __future__ import annotations

import asyncio
import datetime
import json
import logging
import uuid
from typing import Any, Optional

from sqlalchemy import delete, select, update

from reconx.core.database.models import ExecutionSchedule
from reconx.core.database.session import async_session_factory
from reconx.core.workflow.coordinator import workflow_coordinator
from reconx.core.workflow.models import WorkflowExecutionPlan
from reconx.core.workflow.planner import workflow_planner

logger = logging.getLogger("reconx.core.workflow.scheduler_service")


def _parse_field(field_str: str, min_val: int, max_val: int) -> set[int]:
    """Parse a single cron field (supports *, */step, a-b, a,b,c, number)."""
    field_str = field_str.strip()
    result: set[int] = set()

    for part in field_str.split(","):
        part = part.strip()
        if not part:
            continue
        if part == "*":
            result.update(range(min_val, max_val + 1))
        elif part.startswith("*/"):
            try:
                step = int(part[2:])
                if step > 0:
                    result.update(x for x in range(min_val, max_val + 1) if (x - min_val) % step == 0)
            except ValueError:
                pass
        elif "-" in part:
            try:
                start_s, end_s = part.split("-", 1)
                start, end = int(start_s), int(end_s)
                if start <= end:
                    result.update(range(max(min_val, start), min(max_val, end) + 1))
            except ValueError:
                pass
        else:
            try:
                val = int(part)
                if min_val <= val <= max_val:
                    result.add(val)
            except ValueError:
                pass

    return result or set(range(min_val, max_val + 1))


def compute_next_cron_run(
    expression: str,
    from_time: Optional[datetime.datetime] = None,
) -> datetime.datetime:
    """Calculate the next run time for a cron or interval expression in UTC."""
    now = from_time or datetime.datetime.now(datetime.timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=datetime.timezone.utc)

    expr = expression.strip().lower()

    # Handle shorthands
    if expr == "@hourly":
        expr = "0 * * * *"
    elif expr == "@daily":
        expr = "0 0 * * *"
    elif expr == "@weekly":
        expr = "0 0 * * 0"
    elif expr == "@monthly":
        expr = "0 0 1 * *"

    # Handle intervals: e.g. interval:30m, interval:2h, interval:300s
    if expr.startswith("interval:"):
        val_str = expr.split("interval:", 1)[1].strip()
        seconds = 3600
        if val_str.endswith("s"):
            seconds = max(10, int(val_str[:-1]))
        elif val_str.endswith("m"):
            seconds = max(60, int(val_str[:-1]) * 60)
        elif val_str.endswith("h"):
            seconds = max(3600, int(val_str[:-1]) * 3600)
        elif val_str.endswith("d"):
            seconds = max(86400, int(val_str[:-1]) * 86400)
        else:
            try:
                seconds = max(10, int(val_str))
            except ValueError:
                seconds = 3600
        return now + datetime.timedelta(seconds=seconds)

    # Handle one-shot: once or once:ISO
    if expr.startswith("once"):
        if ":" in expr:
            iso_part = expr.split("once:", 1)[1].strip()
            try:
                dt = datetime.datetime.fromisoformat(iso_part)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=datetime.timezone.utc)
                return dt
            except Exception:
                pass
        return now + datetime.timedelta(seconds=1)

    # 5-field cron: minute (0-59), hour (0-23), dom (1-31), month (1-12), dow (0-6, 0=Sun)
    parts = expr.split()
    if len(parts) != 5:
        # Fallback to 1 hour
        return now + datetime.timedelta(hours=1)

    min_set = _parse_field(parts[0], 0, 59)
    hour_set = _parse_field(parts[1], 0, 23)
    dom_set = _parse_field(parts[2], 1, 31)
    mon_set = _parse_field(parts[3], 1, 12)
    # python weekday(): Monday is 0, Sunday is 6. Cron: Sunday is 0, Monday is 1, Saturday is 6.
    dow_set = _parse_field(parts[4], 0, 6)

    # Start search from the next whole minute
    candidate = (now + datetime.timedelta(minutes=1)).replace(second=0, microsecond=0)

    # Limit search to 366 days
    for _ in range(527040):  # 366 * 24 * 60 minutes
        cron_dow = (candidate.weekday() + 1) % 7  # 0=Sunday
        if (
            candidate.month in mon_set
            and candidate.day in dom_set
            and cron_dow in dow_set
            and candidate.hour in hour_set
            and candidate.minute in min_set
        ):
            return candidate
        candidate += datetime.timedelta(minutes=1)

    return now + datetime.timedelta(days=1)


class LocalWorkflowScheduler:
    """Stage 8 Local Workflow Scheduler for persistent scheduled reconnaissance."""

    def __init__(self, check_interval_seconds: int = 15) -> None:
        self.check_interval_seconds = check_interval_seconds
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        """Start the background scheduling loop."""
        async with self._lock:
            if self._running:
                return
            self._running = True
            await self.recover_missed_schedules()
            self._task = asyncio.create_task(self._run_loop(), name="workflow_scheduler_loop")
            logger.info("LocalWorkflowScheduler started (interval=%ds)", self.check_interval_seconds)

    async def stop(self) -> None:
        """Stop the background scheduling loop."""
        async with self._lock:
            self._running = False
            if self._task and not self._task.done():
                self._task.cancel()
                try:
                    await self._task
                except asyncio.CancelledError:
                    pass
                self._task = None
            logger.info("LocalWorkflowScheduler stopped")

    async def _run_loop(self) -> None:
        """Periodic loop to find and execute due schedules."""
        while self._running:
            try:
                await self.run_due_schedules()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in scheduler run loop: %s", e, exc_info=True)
            await asyncio.sleep(self.check_interval_seconds)

    async def create_schedule(
        self,
        name: str,
        cron_expression: str,
        workflow_name: str,
        target: str,
        project_id: Optional[str] = None,
        organization_id: Optional[str] = None,
        priority: str = "normal",
        resource_class: str = "standard",
        parameters: Optional[dict[str, Any]] = None,
    ) -> ExecutionSchedule:
        """Create and persist a new execution schedule."""
        # Pre-validate target scope at schedule creation time
        workflow_planner.validate_target_scope(target)

        now = datetime.datetime.now(datetime.timezone.utc)
        next_run = compute_next_cron_run(cron_expression, from_time=now)

        payload = {
            "workflow_name": workflow_name,
            "target": target,
            "parameters": parameters or {},
        }

        schedule_id = f"sched_{uuid.uuid4().hex[:12]}"
        schedule = ExecutionSchedule(
            id=schedule_id,
            name=name,
            cron_expression=cron_expression,
            workload_type="workflow",
            project_id=project_id,
            organization_id=organization_id,
            priority=priority,
            resource_class=resource_class,
            payload_template_json=json.dumps(payload),
            is_active=True,
            last_run_at=None,
            next_run_at=next_run,
            consecutive_failures=0,
            created_at=now,
            updated_at=now,
        )

        async with async_session_factory() as db:
            db.add(schedule)
            await db.commit()

        logger.info(
            "Created schedule '%s' (%s) for workflow '%s' target '%s', next_run=%s",
            name,
            schedule_id,
            workflow_name,
            target,
            next_run.isoformat(),
        )
        return schedule

    async def list_schedules(
        self,
        is_active: Optional[bool] = None,
        project_id: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """List persisted execution schedules as dictionaries."""
        async with async_session_factory() as db:
            stmt = select(ExecutionSchedule)
            if is_active is not None:
                stmt = stmt.where(ExecutionSchedule.is_active == is_active)
            if project_id:
                stmt = stmt.where(ExecutionSchedule.project_id == project_id)
            stmt = stmt.order_by(ExecutionSchedule.created_at.desc())
            rows = (await db.scalars(stmt)).all()

            results = []
            for r in rows:
                payload = {}
                if r.payload_template_json:
                    try:
                        payload = json.loads(r.payload_template_json)
                    except Exception:
                        pass
                results.append({
                    "id": r.id,
                    "name": r.name,
                    "cron_expression": r.cron_expression,
                    "workload_type": r.workload_type,
                    "project_id": r.project_id,
                    "priority": r.priority,
                    "resource_class": r.resource_class,
                    "is_active": r.is_active,
                    "last_run_at": r.last_run_at.isoformat() if r.last_run_at else None,
                    "next_run_at": r.next_run_at.isoformat() if r.next_run_at else None,
                    "consecutive_failures": r.consecutive_failures,
                    "workflow_name": payload.get("workflow_name", ""),
                    "target": payload.get("target", ""),
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                })
            return results

    async def get_schedule(self, schedule_id: str) -> Optional[dict[str, Any]]:
        """Retrieve a specific schedule."""
        async with async_session_factory() as db:
            stmt = select(ExecutionSchedule).where(ExecutionSchedule.id == schedule_id)
            r = await db.scalar(stmt)
            if not r:
                return None
            payload = {}
            if r.payload_template_json:
                try:
                    payload = json.loads(r.payload_template_json)
                except Exception:
                    pass
            return {
                "id": r.id,
                "name": r.name,
                "cron_expression": r.cron_expression,
                "workload_type": r.workload_type,
                "project_id": r.project_id,
                "priority": r.priority,
                "resource_class": r.resource_class,
                "is_active": r.is_active,
                "last_run_at": r.last_run_at.isoformat() if r.last_run_at else None,
                "next_run_at": r.next_run_at.isoformat() if r.next_run_at else None,
                "consecutive_failures": r.consecutive_failures,
                "workflow_name": payload.get("workflow_name", ""),
                "target": payload.get("target", ""),
                "parameters": payload.get("parameters", {}),
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }

    async def delete_schedule(self, schedule_id: str) -> bool:
        """Delete an execution schedule."""
        async with async_session_factory() as db:
            stmt = delete(ExecutionSchedule).where(ExecutionSchedule.id == schedule_id)
            res = await db.execute(stmt)
            await db.commit()
            return (res.rowcount or 0) > 0

    async def set_active(self, schedule_id: str, is_active: bool) -> bool:
        """Pause or resume a schedule."""
        now = datetime.datetime.now(datetime.timezone.utc)
        async with async_session_factory() as db:
            stmt = select(ExecutionSchedule).where(ExecutionSchedule.id == schedule_id)
            sched = await db.scalar(stmt)
            if not sched:
                return False
            sched.is_active = is_active
            sched.updated_at = now
            if is_active:
                sched.next_run_at = compute_next_cron_run(sched.cron_expression or "* * * * *", from_time=now)
            await db.commit()
            return True

    async def run_due_schedules(self) -> list[str]:
        """Find active schedules whose next_run_at <= now, trigger execution, and advance next_run_at."""
        now = datetime.datetime.now(datetime.timezone.utc)
        dispatched: list[str] = []

        async with async_session_factory() as db:
            stmt = select(ExecutionSchedule).where(
                ExecutionSchedule.is_active.is_(True),
                ExecutionSchedule.next_run_at <= now,
            )
            due_schedules = (await db.scalars(stmt)).all()

            for sched in due_schedules:
                sched_id = sched.id
                payload: dict[str, Any] = {}
                if sched.payload_template_json:
                    try:
                        payload = json.loads(sched.payload_template_json)
                    except Exception:
                        pass

                workflow_name = payload.get("workflow_name")
                target = payload.get("target")

                if not workflow_name or not target:
                    logger.warning("Schedule %s has invalid payload, disabling", sched_id)
                    sched.is_active = False
                    continue

                # Safety check: re-validate target scope at trigger time
                try:
                    workflow_planner.validate_target_scope(target)
                except Exception as e:
                    logger.error(
                        "Schedule %s failed target scope re-validation at trigger time: %s",
                        sched_id,
                        e,
                    )
                    sched.consecutive_failures = (sched.consecutive_failures or 0) + 1
                    sched.updated_at = now
                    # Advance next_run_at anyway to prevent infinite retry loop
                    sched.next_run_at = compute_next_cron_run(sched.cron_expression, from_time=now)
                    continue

                # Trigger asynchronous execution
                logger.info(
                    "Scheduler triggering workflow '%s' for target '%s' (schedule=%s)",
                    workflow_name,
                    target,
                    sched_id,
                )

                try:
                    # Launch execution task in background
                    asyncio.create_task(
                        workflow_coordinator.execute_workflow(
                            definition_or_name=workflow_name,
                            target=target,
                            project_id=sched.project_id,
                            user_id="scheduler",
                            tool_parameters=payload.get("parameters"),
                        ),
                        name=f"sched_exec_{sched_id}_{int(now.timestamp())}",
                    )
                    dispatched.append(sched_id)
                    sched.last_run_at = now
                    sched.consecutive_failures = 0
                except Exception as ex:
                    logger.error("Failed to launch scheduled workflow %s: %s", sched_id, ex)
                    sched.consecutive_failures = (sched.consecutive_failures or 0) + 1

                # Advance next run time or deactivate if one-shot
                expr = (sched.cron_expression or "").strip().lower()
                if expr.startswith("once"):
                    sched.is_active = False
                    sched.next_run_at = None
                else:
                    sched.next_run_at = compute_next_cron_run(sched.cron_expression, from_time=now)
                sched.updated_at = now

            await db.commit()

        return dispatched

    async def recover_missed_schedules(self) -> int:
        """On startup, discover any active schedules that were missed during downtime and reschedule them."""
        now = datetime.datetime.now(datetime.timezone.utc)
        recovered_count = 0

        async with async_session_factory() as db:
            stmt = select(ExecutionSchedule).where(
                ExecutionSchedule.is_active.is_(True),
                ExecutionSchedule.next_run_at < now,
            )
            missed = (await db.scalars(stmt)).all()

            for sched in missed:
                # If it's a recurring cron, update next_run_at to the immediate next cycle from now
                logger.info(
                    "Recovering missed schedule %s (was scheduled for %s)",
                    sched.id,
                    sched.next_run_at,
                )
                sched.next_run_at = compute_next_cron_run(sched.cron_expression, from_time=now)
                sched.updated_at = now
                recovered_count += 1

            if recovered_count > 0:
                await db.commit()
                logger.info("Recovered %d missed schedules during startup", recovered_count)

        return recovered_count


# Singleton scheduler instance
scheduler_service = LocalWorkflowScheduler()
