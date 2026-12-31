from datetime import datetime
import os
import threading
from sqlalchemy import create_engine, event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from reconx.config.settings import settings

_LISTENER_LOCK = threading.Lock()


def _apply_sqlite_fk_pragma(dbapi_connection, _connection_record):
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


def _iso_datetime_params(conn, cursor, statement, parameters, context, executemany):
    if isinstance(parameters, dict):
        parameters = {
            k: (v.isoformat() if isinstance(v, datetime) else v)
            for k, v in parameters.items()
        }
    elif isinstance(parameters, tuple):
        parameters = tuple(v.isoformat() if isinstance(v, datetime) else v for v in parameters)
    return statement, parameters


def ensure_sqlite_listeners(target_engine, *, iso_datetimes: bool = False) -> None:
    """Thread-safely attach SQLite FK/WAL and optional ISO datetime listeners once per engine."""
    if target_engine is None:
        return
    with _LISTENER_LOCK:
        is_sqlite = "sqlite" in getattr(getattr(target_engine, "dialect", None), "name", "")
        if is_sqlite and not getattr(target_engine, "_reconx_fk_listener_bound", False):
            event.listen(target_engine, "connect", _apply_sqlite_fk_pragma)
            target_engine._reconx_fk_listener_bound = True
        if iso_datetimes and not getattr(target_engine, "_reconx_iso_dt_listener_bound", False):
            event.listen(target_engine, "before_cursor_execute", _iso_datetime_params, retval=True)
            target_engine._reconx_iso_dt_listener_bound = True


db_url = settings.database.url
connect_args = {}
if "sqlite" in db_url:
    connect_args = {"timeout": 30.0}

sync_db_url = db_url.replace("+aiosqlite", "").replace("+asyncpg", "")
sync_connect_args = {}
if "sqlite" in sync_db_url:
    sync_connect_args = {"timeout": 30.0}

sync_engine = create_engine(
    sync_db_url,
    echo=os.getenv("SQL_ECHO", "0") in ("1", "true"),
    connect_args=sync_connect_args,
)

engine = create_async_engine(
    db_url,
    echo=os.getenv("SQL_ECHO", "0") in ("1", "true"),
    future=True,
    connect_args=connect_args,
)

if "sqlite" in db_url:
    ensure_sqlite_listeners(engine.sync_engine, iso_datetimes=False)
    ensure_sqlite_listeners(sync_engine, iso_datetimes=True)
else:
    ensure_sqlite_listeners(sync_engine, iso_datetimes=True)


async_session_factory = async_sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
    class_=AsyncSession,
)


async def get_db():
    async with async_session_factory() as session:
        yield session
