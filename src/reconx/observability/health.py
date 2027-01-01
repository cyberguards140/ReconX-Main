from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import inspect as sa_inspect, text
from sqlalchemy.ext.asyncio import AsyncSession

from reconx.core.database.session import REQUIRED_CORE_TABLES, get_db

router = APIRouter(prefix="/api/health", tags=["health"])


async def _check_session_schema(db: AsyncSession) -> dict:
    from reconx.core.paths import ALEMBIC_INI_PATH

    remediation = (
        f"alembic -c {ALEMBIC_INI_PATH} upgrade head"
        if ALEMBIC_INI_PATH.exists()
        else "alembic upgrade head"
    )
    conn = await db.connection()
    existing = set(await conn.run_sync(lambda sc: sa_inspect(sc).get_table_names()))
    missing = [t for t in REQUIRED_CORE_TABLES if t not in existing]
    if missing:
        return {
            "status": "uninitialized",
            "missing_tables": missing,
            "current_revision": None,
            "remediation": remediation,
        }
    rev = (await db.execute(text("SELECT version_num FROM alembic_version LIMIT 1"))).scalar()
    return {
        "status": "initialized",
        "missing_tables": [],
        "current_revision": rev,
        "remediation": None,
    }


@router.get("")
async def detailed_health(response: Response, db: AsyncSession = Depends(get_db)):
    db_status = "ok"
    schema_info: dict = {}
    try:
        await db.execute(text("SELECT 1"))
        schema_info = await _check_session_schema(db)
        if schema_info.get("status") != "initialized":
            db_status = schema_info.get("status", "error")
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    except Exception:
        db_status = "error"
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    payload: dict = {
        "status": "healthy" if db_status == "ok" else "unhealthy",
        "database": db_status,
        "plugins": "ok",
    }
    if schema_info:
        payload["schema"] = schema_info
    return payload


@router.get("/live")
async def liveness():
    return {"status": "alive"}


@router.get("/ready")
async def readiness(response: Response, db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        schema_info = await _check_session_schema(db)
        if schema_info.get("status") != "initialized":
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            return {
                "status": "unready",
                "database": schema_info.get("status"),
                "missing_tables": schema_info.get("missing_tables", []),
                "remediation": schema_info.get("remediation"),
            }
        return {"status": "ready"}
    except Exception:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unready"}
