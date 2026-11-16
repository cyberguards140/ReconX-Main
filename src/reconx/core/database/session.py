from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from reconx.config.settings import settings

db_url = settings.database.url
connect_args = {}
if "sqlite" in db_url:
    connect_args = {"timeout": 30.0}

import os
from sqlalchemy import create_engine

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

    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA busy_timeout=30000")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()

    @event.listens_for(sync_engine, "connect")
    def _set_sync_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA busy_timeout=30000")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()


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
