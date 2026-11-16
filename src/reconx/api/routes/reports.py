from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.api.dependencies import get_current_user
from reconx.core.database.models import Project, User
from reconx.core.database.session import get_db
from reconx.reporting.dashboard_service import DashboardService
from reconx.reporting.report_engine import ReportEngine

router = APIRouter()


@router.post("/reports/generate")
async def generate_report(
    format: str = "json",
    project_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if project_id:
        proj = await db.scalar(select(Project).where(Project.id == project_id))
        if not proj:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        if current_user.role != "admin" and proj.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Forbidden: You do not have access to this project",
            )
        project_ids = [project_id]
    elif current_user.role != "admin":
        project_ids = list(
            (await db.scalars(select(Project.id).where(Project.owner_id == current_user.id))).all()
        )
    else:
        project_ids = None

    engine = ReportEngine(db)
    try:
        path = await engine.export_report(format, project_ids=project_ids)
        return {"status": "success", "path": path}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/dashboard")
async def dashboard_summary(
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)
):
    project_ids = None
    if current_user.role != "admin":
        project_ids = list(
            (await db.scalars(select(Project.id).where(Project.owner_id == current_user.id))).all()
        )
    service = DashboardService(db)
    return await service.get_metrics(project_ids=project_ids)
