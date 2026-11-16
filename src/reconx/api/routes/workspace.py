from datetime import datetime, timezone
from typing import NoReturn

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.api.dependencies import get_current_user, require_operator
from reconx.core.auth.roles import Role
from reconx.api.schemas.workspace import (
    JobRead,
    ProjectCreate,
    ProjectRead,
    ProjectUpdate,
    ScanCreate,
    ScanRead,
    TargetCreate,
    TargetRead,
    TargetUpdate,
)
from reconx.core.database.models import AuditLog, Job, Project, Scan, ScanTarget, Target, User
from reconx.core.database.session import get_db
from reconx.core.jobs.queue import job_queue
from reconx.core.scope import (
    NormalizedTarget,
    TargetValidationError,
    normalize_target,
    scope_allows,
)

router = APIRouter(tags=["workspace"])
PROFILES = {"basic", "medium", "deep", "custom", "passive", "web"}
PROFILE_TOOLS = {
    "basic": ["subfinder", "dnsx", "httpx"],
    "medium": ["subfinder", "dnsx", "httpx", "nmap"],
    "deep": ["subfinder", "dnsx", "httpx", "nmap", "katana", "gobuster", "nuclei"],
    "custom": ["subfinder", "httpx", "nmap"],
    "passive": ["subfinder", "dnsx"],
    "web": ["httpx", "katana"],
}


def api_error(code: str, message: str, http_status: int) -> NoReturn:
    raise HTTPException(
        status_code=http_status, detail={"error": {"code": code, "message": message}}
    )


async def project_for_user(db: AsyncSession, project_id: str, user: User) -> Project:
    project = await db.scalar(select(Project).where(Project.id == project_id))
    if project is None:
        api_error("PROJECT_NOT_FOUND", "Project was not found", status.HTTP_404_NOT_FOUND)
    user_role = getattr(user, "role", None)
    if user_role != "admin" and user_role != Role.ADMIN:
        if project.owner_id != user.id:
            api_error("FORBIDDEN", "You do not have permission to access this project", status.HTTP_403_FORBIDDEN)
    return project


async def target_for_project(db: AsyncSession, project_id: str, target_id: str) -> Target:
    target = await db.scalar(
        select(Target).where(Target.id == target_id, Target.project_id == project_id)
    )
    if target is None:
        api_error(
            "TARGET_NOT_FOUND", "Target was not found in this project", status.HTTP_404_NOT_FOUND
        )
    return target


def read_target(target: Target) -> TargetRead:
    return TargetRead(
        id=target.id,
        project_id=target.project_id,
        value=target.target,
        target_type=target.target_type,
        normalized_value=target.normalized_value or target.target,
        in_scope=target.in_scope,
        is_scope_rule=target.is_scope_rule,
        created_at=target.created_at,
        updated_at=target.updated_at,
    )


@router.get("/projects", response_model=list[ProjectRead])
async def list_projects(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    stmt = select(Project).order_by(Project.created_at.desc())
    user_role = getattr(user, "role", None)
    if user_role != "admin" and user_role != Role.ADMIN:
        stmt = stmt.where(Project.owner_id == user.id)
    return list((await db.scalars(stmt)).all())


@router.post("/projects", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    project = Project(name=payload.name.strip(), description=payload.description, owner_id=user.id)
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


@router.get("/projects/{project_id}", response_model=ProjectRead)
async def get_project(
    project_id: str, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
):
    return await project_for_user(db, project_id, user)


@router.patch("/projects/{project_id}", response_model=ProjectRead)
async def update_project(
    project_id: str,
    payload: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    project = await project_for_user(db, project_id, user)
    updates = payload.model_dump(exclude_unset=True)
    if updates.get("status") not in {None, "active", "archived"}:
        api_error(
            "PROJECT_INVALID",
            "Project status must be active or archived",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
    for field, value in updates.items():
        setattr(project, field, value.strip() if field == "name" else value)
    await db.commit()
    await db.refresh(project)
    return project


@router.delete("/projects/{project_id}", response_model=ProjectRead)
async def archive_project(
    project_id: str, db: AsyncSession = Depends(get_db), user: User = Depends(require_operator)
):
    project = await project_for_user(db, project_id, user)
    project.status = "archived"
    await db.commit()
    await db.refresh(project)
    return project


@router.get("/projects/{project_id}/targets", response_model=list[TargetRead])
async def list_targets(
    project_id: str, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
):
    await project_for_user(db, project_id, user)
    targets = (
        await db.scalars(
            select(Target).where(Target.project_id == project_id).order_by(Target.created_at)
        )
    ).all()
    return [read_target(target) for target in targets]


@router.post(
    "/projects/{project_id}/targets", response_model=TargetRead, status_code=status.HTTP_201_CREATED
)
async def create_target(
    project_id: str,
    payload: TargetCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    await project_for_user(db, project_id, user)
    try:
        normalized = normalize_target(
            payload.value, payload.target_type, allow_wildcard=payload.is_scope_rule
        )
    except TargetValidationError as exc:
        api_error("TARGET_INVALID", str(exc), status.HTTP_422_UNPROCESSABLE_CONTENT)
    duplicate = await db.scalar(
        select(Target).where(
            Target.project_id == project_id,
            Target.normalized_value == normalized.value,
            Target.is_scope_rule == payload.is_scope_rule,
            Target.in_scope == payload.in_scope,
        )
    )
    if duplicate is not None:
        api_error(
            "TARGET_ALREADY_EXISTS", "An equivalent target already exists", status.HTTP_409_CONFLICT
        )
    target = Target(
        project_id=project_id,
        target=payload.value.strip(),
        target_type=normalized.target_type,
        normalized_value=normalized.value,
        in_scope=payload.in_scope,
        is_scope_rule=payload.is_scope_rule,
    )
    db.add(target)
    await db.commit()
    await db.refresh(target)
    return read_target(target)


@router.post("/projects/{project_id}/targets/validate", response_model=TargetRead)
async def validate_target(
    project_id: str,
    payload: TargetCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    await project_for_user(db, project_id, user)
    try:
        normalized = normalize_target(
            payload.value, payload.target_type, allow_wildcard=payload.is_scope_rule
        )
    except TargetValidationError as exc:
        api_error("TARGET_INVALID", str(exc), status.HTTP_422_UNPROCESSABLE_CONTENT)
    now = datetime.now(timezone.utc)
    return TargetRead(
        id="",
        project_id=project_id,
        value=payload.value.strip(),
        target_type=normalized.target_type,
        normalized_value=normalized.value,
        in_scope=payload.in_scope,
        is_scope_rule=payload.is_scope_rule,
        created_at=now,
        updated_at=now,
    )


@router.get("/projects/{project_id}/targets/{target_id}", response_model=TargetRead)
async def get_target(
    project_id: str,
    target_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    await project_for_user(db, project_id, user)
    return read_target(await target_for_project(db, project_id, target_id))


@router.patch("/projects/{project_id}/targets/{target_id}", response_model=TargetRead)
async def update_target(
    project_id: str,
    target_id: str,
    payload: TargetUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    await project_for_user(db, project_id, user)
    target = await target_for_project(db, project_id, target_id)
    if payload.in_scope is not None:
        target.in_scope = payload.in_scope
    await db.commit()
    await db.refresh(target)
    return read_target(target)


@router.delete("/projects/{project_id}/targets/{target_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_target(
    project_id: str,
    target_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    await project_for_user(db, project_id, user)
    target = await target_for_project(db, project_id, target_id)
    await db.delete(target)
    await db.commit()


async def authorize_scope(
    db: AsyncSession, project_id: str, target: Target, scan_id: str | None = None
) -> None:
    rules = (
        await db.scalars(
            select(Target).where(Target.project_id == project_id, Target.is_scope_rule.is_(True))
        )
    ).all()
    if not rules:
        if not target.in_scope:
            db.add(
                AuditLog(
                    action="ScopeDenied",
                    resource=f"project={project_id};target={target.normalized_value};scan={scan_id or ''}",
                )
            )
            await db.commit()
            api_error(
                "TARGET_OUT_OF_SCOPE", "Target is marked out of scope", status.HTTP_403_FORBIDDEN
            )
        return

    includes: list[NormalizedTarget] = []
    excludes: list[NormalizedTarget] = []
    for rule in rules:
        normalized = NormalizedTarget(rule.normalized_value or rule.target or "", rule.target_type)
        (includes if rule.in_scope else excludes).append(normalized)
    candidate = NormalizedTarget(target.normalized_value or target.target or "", target.target_type)
    if not scope_allows(candidate, includes, excludes):
        db.add(
            AuditLog(
                action="ScopeDenied",
                resource=f"project={project_id};target={target.normalized_value};scan={scan_id or ''}",
            )
        )
        await db.commit()
        api_error(
            "TARGET_OUT_OF_SCOPE",
            "Target is outside the project's authorized scope",
            status.HTTP_403_FORBIDDEN,
        )


def scan_read(scan: Scan, target_ids: list[str], jobs: list[Job] | None = None) -> ScanRead:
    exec_mode = "native"
    cap_level = "full"
    reasons: list[str] = []
    if jobs:
        modes = {getattr(j, "execution_mode", "native") for j in jobs}
        if "unavailable" in modes:
            exec_mode = "unavailable"
            cap_level = "none"
        elif "fallback" in modes:
            exec_mode = "fallback"
            cap_level = "reduced"
        reasons = [
            str(getattr(j, "fallback_reason", None))
            for j in jobs
            if getattr(j, "fallback_reason", None)
        ]
    fallback_reason = "; ".join(reasons) if reasons else None

    return ScanRead(
        id=scan.id,
        project_id=scan.project_id,
        profile=scan.profile,
        status=scan.status,
        created_at=scan.created_at,
        started_at=scan.started_at,
        completed_at=scan.completed_at,
        error=scan.error,
        target_ids=target_ids,
        execution_mode=exec_mode,
        capability_level=cap_level,
        fallback_reason=fallback_reason,
    )


@router.get("/scans", response_model=list[ScanRead])
async def list_scans(
    target_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = select(Scan).join(Project)
    if user.role != "admin":
        query = query.where(Project.owner_id == user.id)
    if target_id:
        query = (
            query.join(ScanTarget, ScanTarget.scan_id == Scan.id)
            .where((ScanTarget.target_id == target_id) | (Scan.target_id == target_id))
            .distinct()
        )
    scans = (await db.scalars(query.order_by(Scan.created_at.desc()))).all()

    scan_ids = [scan.id for scan in scans]
    targets_map: dict[str, list[str]] = {sid: [] for sid in scan_ids}
    jobs_map: dict[str, list[Job]] = {sid: [] for sid in scan_ids}

    if scan_ids:
        all_targets = (
            await db.execute(
                select(ScanTarget.scan_id, ScanTarget.target_id).where(
                    ScanTarget.scan_id.in_(scan_ids)
                )
            )
        ).all()
        for sid, tid in all_targets:
            targets_map[sid].append(tid)

        all_jobs = (await db.scalars(select(Job).where(Job.scan_id.in_(scan_ids)))).all()
        for j in all_jobs:
            jobs_map[j.scan_id].append(j)

    return [
        scan_read(scan, targets_map.get(scan.id, []), jobs=jobs_map.get(scan.id, []))
        for scan in scans
    ]


@router.post("/scans", response_model=ScanRead, status_code=status.HTTP_201_CREATED)
async def create_scan(
    payload: ScanCreate, db: AsyncSession = Depends(get_db), user: User = Depends(require_operator)
):
    if not payload.target_ids:
        api_error(
            "TARGETS_REQUIRED",
            "At least one target_id is required",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
    if payload.profile not in PROFILES:
        api_error(
            "INVALID_SCAN_PROFILE",
            "Profile must be basic, medium, deep, custom, passive, or web",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
    project = await project_for_user(db, payload.project_id, user)
    if project.status != "active":
        api_error(
            "PROJECT_ARCHIVED", "Archived projects cannot create scans", status.HTTP_409_CONFLICT
        )
    targets = [
        await target_for_project(db, project.id, target_id)
        for target_id in dict.fromkeys(payload.target_ids)
    ]
    if not targets:
        api_error(
            "TARGETS_REQUIRED",
            "At least one valid target is required",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
    if any(target.is_scope_rule for target in targets):
        api_error(
            "TARGET_INVALID",
            "Scope rules cannot be scan targets",
            status.HTTP_422_UNPROCESSABLE_CONTENT,
        )
    for target in targets:
        await authorize_scope(db, project.id, target)
    # Store primary target on Scan for legacy single-target backward compatibility;
    # all targets are comprehensively stored and linked via ScanTarget junction table below.
    scan = Scan(
        project_id=project.id,
        target_id=targets[0].id,
        scan_type=payload.profile,
        profile=payload.profile,
        status="queued",
    )
    db.add(scan)
    await db.flush()

    # Build immutable configuration snapshot for the scan
    try:
        from reconx.core.scan.snapshot import ScanConfigurationSnapshotBuilder
        from reconx.core.audit.scan_audit_service import scan_audit_service

        await ScanConfigurationSnapshotBuilder.build_snapshot(
            db=db,
            scan_id=scan.id,
            target_str=targets[0].target,
            project_id=project.id,
            scan_type=payload.profile,
            profile=payload.profile,
            actor=user.username,
            execution_options={},
        )
        await scan_audit_service.record_event(
            db=db,
            scan_id=scan.id,
            event_type="SCAN_CREATED",
            actor=user.username,
            target_object_id=scan.id,
            target_object_type="Scan",
            details={
                "project_id": project.id,
                "profile": payload.profile,
                "primary_target": targets[0].target,
                "targets_count": len(targets),
            },
        )
    except Exception as snap_err:
        import logging
        logging.getLogger("reconx.workspace").warning(f"Snapshot creation warning: {snap_err}")

    tools_to_run = PROFILE_TOOLS.get(payload.profile, ["subfinder", "httpx"])
    for target in targets:
        db.add(ScanTarget(scan_id=scan.id, target_id=target.id))
        for tool_name in tools_to_run:
            job = Job(scan_id=scan.id, tool_id=tool_name, status="QUEUED")
            db.add(job)
            await db.flush()
            await job_queue.enqueue(
                tool_id=tool_name,
                target=target.target,
                scan_id=scan.id,
                job_id=job.id,
            )
    await db.commit()
    await db.refresh(scan)
    return scan_read(scan, [target.id for target in targets])


@router.get("/scans/{scan_id}", response_model=ScanRead)
async def get_scan(
    scan_id: str, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
):
    scan = await db.scalar(select(Scan).where(Scan.id == scan_id))
    if scan is not None and user.role != "admin":
        proj = await db.scalar(select(Project).where(Project.id == scan.project_id))
        if proj and proj.owner_id != user.id:
            api_error("SCAN_FORBIDDEN", "Access to scan denied", status.HTTP_403_FORBIDDEN)
        if not proj or proj.owner_id != user.id:
            scan = None
    if scan is None:
        api_error("SCAN_NOT_FOUND", "Scan was not found", status.HTTP_404_NOT_FOUND)
    target_ids = list(
        (await db.scalars(select(ScanTarget.target_id).where(ScanTarget.scan_id == scan.id))).all()
    )
    jobs = list((await db.scalars(select(Job).where(Job.scan_id == scan.id))).all())
    return scan_read(scan, target_ids, jobs=jobs)


@router.post("/scans/{scan_id}/cancel", response_model=ScanRead)
async def cancel_scan(
    scan_id: str, db: AsyncSession = Depends(get_db), user: User = Depends(require_operator)
):
    scan = await db.scalar(select(Scan).where(Scan.id == scan_id))
    if scan is not None and user.role != "admin":
        proj = await db.scalar(select(Project).where(Project.id == scan.project_id))
        if proj and proj.owner_id != user.id:
            api_error("SCAN_FORBIDDEN", "Access to scan denied", status.HTTP_403_FORBIDDEN)
        if not proj or proj.owner_id != user.id:
            scan = None
    if scan is None:
        api_error("SCAN_NOT_FOUND", "Scan was not found", status.HTTP_404_NOT_FOUND)
    if scan.status not in {"queued", "starting", "running"}:
        api_error(
            "INVALID_STATE_TRANSITION",
            "Only active scans may be cancelled",
            status.HTTP_409_CONFLICT,
        )
    scan.status, scan.completed_at = "cancelled", datetime.now(timezone.utc)
    cancelled_jobs = (
        await db.scalars(
            select(Job).where(
                Job.scan_id == scan.id, Job.status.in_(["QUEUED", "STARTING", "RUNNING"])
            )
        )
    ).all()
    for job in cancelled_jobs:
        job.status, job.completed_at = "CANCELLED", scan.completed_at
        await job_queue.cancel_job(job.id)

    try:
        from reconx.core.audit.scan_audit_service import scan_audit_service
        await scan_audit_service.record_event(
            db=db,
            scan_id=scan.id,
            event_type="SCAN_CANCELLED",
            actor=user.username,
            target_object_id=scan.id,
            target_object_type="Scan",
            details={"cancelled_jobs_count": len(cancelled_jobs)},
        )
    except Exception as audit_err:
        import logging
        logging.getLogger("reconx.workspace").debug(f"Audit record warning: {audit_err}")

    await db.commit()
    target_ids = list(
        (await db.scalars(select(ScanTarget.target_id).where(ScanTarget.scan_id == scan.id))).all()
    )
    jobs = list((await db.scalars(select(Job).where(Job.scan_id == scan.id))).all())
    return scan_read(scan, target_ids, jobs=jobs)


@router.get("/scans/{scan_id}/jobs", response_model=list[JobRead])
async def list_jobs(
    scan_id: str, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
):
    await get_scan(scan_id, db, user)
    return list(
        (await db.scalars(select(Job).where(Job.scan_id == scan_id).order_by(Job.created_at))).all()
    )


@router.get("/jobs/{job_id}", response_model=JobRead)
async def get_job(
    job_id: str, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)
):
    job = await db.scalar(select(Job).where(Job.id == job_id))
    if job is not None and user.role != "admin":
        scan = await db.scalar(select(Scan).where(Scan.id == job.scan_id))
        if scan:
            proj = await db.scalar(select(Project).where(Project.id == scan.project_id))
            if proj and proj.owner_id != user.id:
                api_error("JOB_FORBIDDEN", "Access to job denied", status.HTTP_403_FORBIDDEN)
            if not proj or proj.owner_id != user.id:
                job = None
        else:
            job = None
    if job is None:
        api_error("JOB_NOT_FOUND", "Job was not found", status.HTTP_404_NOT_FOUND)
    return job


@router.post("/jobs/{job_id}/cancel", response_model=JobRead)
async def cancel_job(
    job_id: str, db: AsyncSession = Depends(get_db), user: User = Depends(require_operator)
):
    job = await get_job(job_id, db, user)
    if job.status not in {"QUEUED", "STARTING", "RUNNING"}:
        api_error(
            "INVALID_STATE_TRANSITION",
            "Job cannot be cancelled in its current state",
            status.HTTP_409_CONFLICT,
        )
    job.status, job.completed_at = "CANCELLED", datetime.now(timezone.utc)
    await job_queue.cancel_job(job.id)
    await db.commit()
    await db.refresh(job)
    return job


@router.get("/dashboard")
async def get_dashboard_metrics(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Aggregated assessment platform metrics and attack surface summary."""
    from reconx.reporting.dashboard_service import DashboardService

    project_ids = None
    if user.role != "admin":
        user_projs = (await db.scalars(select(Project.id).where(Project.owner_id == user.id))).all()
        project_ids = list(user_projs)

    service = DashboardService(db)
    return await service.get_metrics(project_ids=project_ids)


# ==============================================================================
# Stage 400.7: Scan Reproducibility, Configuration Snapshots & Audit Trail APIs
# ==============================================================================

from pydantic import BaseModel as PyBaseModel
from typing import Any, Optional


class ScanCompareRequest(PyBaseModel):
    scan_id_a: str
    scan_id_b: str


class ScanReproduceRequest(PyBaseModel):
    project_id: str
    target: Optional[str] = None
    profile: Optional[str] = None
    parameter_overrides: Optional[dict[str, Any]] = None


@router.get("/scans/{scan_id}/configuration")
async def get_scan_configuration(
    scan_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Retrieve immutable effective configuration snapshot for a scan."""
    await get_scan(scan_id, db, user)
    from reconx.core.scan.reproducibility import ScanReproducibilityService
    try:
        return await ScanReproducibilityService.get_scan_configuration(db, scan_id)
    except ValueError as e:
        api_error("SCAN_NOT_FOUND", str(e), status.HTTP_404_NOT_FOUND)


@router.post("/scans/compare")
async def compare_scans(
    payload: ScanCompareRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Compare configuration snapshots between two scans and identify drift."""
    await get_scan(payload.scan_id_a, db, user)
    await get_scan(payload.scan_id_b, db, user)
    from reconx.core.scan.reproducibility import ScanReproducibilityService
    try:
        return await ScanReproducibilityService.compare_scans(db, payload.scan_id_a, payload.scan_id_b)
    except ValueError as e:
        api_error("SCAN_NOT_FOUND", str(e), status.HTTP_404_NOT_FOUND)


@router.get("/scans/{scan_id}/reproduction-readiness")
async def get_reproduction_readiness(
    scan_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Assess whether a historical scan can be reproduced in current environment."""
    await get_scan(scan_id, db, user)
    from reconx.core.scan.reproducibility import ScanReproducibilityService
    try:
        return await ScanReproducibilityService.check_reproduction_readiness(db, scan_id)
    except ValueError as e:
        api_error("SCAN_NOT_FOUND", str(e), status.HTTP_404_NOT_FOUND)


@router.post("/scans/{scan_id}/reproduce")
async def reproduce_scan(
    scan_id: str,
    payload: ScanReproduceRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_operator),
):
    """Reproduce a scan as a NEW scan with strict fresh authorization checks."""
    await get_scan(scan_id, db, user)
    from reconx.core.scan.reproducibility import ScanReproducibilityService
    try:
        return await ScanReproducibilityService.reproduce_scan(
            db=db,
            scan_id=scan_id,
            project_id=payload.project_id,
            actor=user,
            parameter_overrides=payload.parameter_overrides,
        )
    except ValueError as e:
        api_error("INVALID_PARAMETERS", str(e), status.HTTP_422_UNPROCESSABLE_CONTENT)
    except PermissionError as e:
        api_error("FORBIDDEN", str(e), status.HTTP_403_FORBIDDEN)
    except RuntimeError as e:
        api_error("REPRODUCTION_FAILED", str(e), status.HTTP_409_CONFLICT)


@router.get("/scans/{scan_id}/provenance")
async def get_scan_provenance(
    scan_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Retrieve execution provenance and raw evidence digests for a scan and its jobs."""
    await get_scan(scan_id, db, user)
    from reconx.core.scan.provenance import ExecutionProvenanceTracker
    try:
        return await ExecutionProvenanceTracker.get_scan_provenance(db, scan_id)
    except ValueError as e:
        api_error("SCAN_NOT_FOUND", str(e), status.HTTP_404_NOT_FOUND)


@router.get("/scans/{scan_id}/audit-trail")
async def get_scan_audit_trail(
    scan_id: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Retrieve chronological, cryptographically chained audit trail for a scan."""
    await get_scan(scan_id, db, user)
    from reconx.core.audit.scan_audit_service import scan_audit_service
    events = await scan_audit_service.get_scan_audit_trail(db, scan_id)
    verification = await scan_audit_service.verify_audit_trail_integrity(db, scan_id)
    return {
        "scan_id": scan_id,
        "event_count": len(events),
        "integrity": verification,
        "events": events,
    }
