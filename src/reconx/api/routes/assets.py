from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.api.dependencies import get_current_user
from reconx.core.database.models import Finding, Project, Scan, User
from reconx.core.database.session import get_db
from reconx.core.intelligence.intelligence_store import IntelligenceStore
from reconx.core.intelligence.risk_scoring import RiskScoring

router = APIRouter(tags=["intelligence"])


async def _resolve_project_scope(
    db: AsyncSession, current_user: User, project_id: str | None = None
) -> list[str] | None:
    """Resolve allowed project IDs for the current user."""
    if project_id:
        proj = await db.scalar(select(Project).where(Project.id == project_id))
        if not proj:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        if current_user.role != "admin" and proj.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access to project denied",
            )
        return [project_id]
    if current_user.role != "admin":
        user_projs = (
            await db.scalars(select(Project.id).where(Project.owner_id == current_user.id))
        ).all()
        return list(user_projs)
    return None


@router.get("/assets")
async def list_assets(
    project_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project_ids = await _resolve_project_scope(db, current_user, project_id)
    store = IntelligenceStore(db)
    return await store.get_assets(project_ids=project_ids)


@router.get("/assets/graph")
@router.get("/assets/{id}/graph")
async def get_asset_graph(
    id: str = "all",
    project_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project_ids: list[str] | None
    if id != "all":
        from reconx.core.database.models import Asset

        asset = await db.scalar(select(Asset).where(Asset.id == id))
        if not asset:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
        if current_user.role != "admin":
            proj = await db.scalar(select(Project).where(Project.id == asset.project_id))
            if not proj or proj.owner_id != current_user.id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Forbidden: You do not have access to this asset",
                )
        project_ids = [asset.project_id]
    else:
        project_ids = await _resolve_project_scope(db, current_user, project_id)

    store = IntelligenceStore(db)
    return await store.get_asset_graph(project_ids=project_ids)


@router.get("/findings")
async def list_findings(
    project_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project_ids = await _resolve_project_scope(db, current_user, project_id)
    if project_ids is not None and len(project_ids) == 0:
        return []

    query = (
        select(Finding)
        .join(Scan, Finding.scan_id == Scan.id)
        .join(Project, Scan.project_id == Project.id)
    )
    if project_ids is not None:
        query = query.where(Project.id.in_(project_ids))

    res = await db.execute(query.order_by(Finding.created_at.desc()))
    items = []
    for f in res.scalars().all():
        sev_val = f.severity.value if hasattr(f.severity, "value") else str(f.severity or "info")
        items.append(
            {
                "id": f.id,
                "scan_id": f.scan_id,
                "title": f.title,
                "description": f.description,
                "severity": sev_val,
                "evidence": f.evidence,
                "created_at": f.created_at.isoformat() if getattr(f, "created_at", None) else None,
            }
        )
    return items


@router.get("/risk")
async def risk_summary(
    project_id: str | None = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project_ids = await _resolve_project_scope(db, current_user, project_id)
    if project_ids is not None and len(project_ids) == 0:
        return {"project_risk_score": 0.0, "total_findings": 0}

    query = (
        select(Finding)
        .join(Scan, Finding.scan_id == Scan.id)
        .join(Project, Scan.project_id == Project.id)
    )
    if project_ids is not None:
        query = query.where(Project.id.in_(project_ids))

    res = await db.execute(query)
    findings = [
        {
            "severity": f.severity.name
            if hasattr(f.severity, "name")
            else str(f.severity or "INFO").upper()
        }
        for f in res.scalars().all()
    ]
    score = RiskScoring.calculate_project_score(findings)
    return {"project_risk_score": score, "total_findings": len(findings)}
