"""Database engine and session management for Atlas."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings


def build_engine(database_url: str, *, echo: bool = False) -> Engine:
    """Create a SQLAlchemy engine for the supplied database URL.

    SQLite uses a static pool for in-memory databases.  The function also
    enables foreign-key checks for SQLite connections.
    """

    connect_args: dict[str, object] = {}
    engine_kwargs: dict[str, object] = {"echo": echo, "pool_pre_ping": True}

    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        if ":memory:" in database_url:
            engine_kwargs["poolclass"] = StaticPool
    else:
        settings = get_settings()
        engine_kwargs["pool_size"] = settings.database_pool_size

    engine = create_engine(database_url, connect_args=connect_args, **engine_kwargs)

    if database_url.startswith("sqlite"):

        @event.listens_for(engine, "connect")
        def enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
            """Turn on foreign-key enforcement for each SQLite connection."""

            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


_settings = get_settings()
engine = build_engine(_settings.database_url, echo=_settings.sql_echo)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Yield one database session and close it after the request."""

    database = SessionLocal()
    try:
        yield database
    finally:
        database.close()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Provide a transaction scope for service code and scripts."""

    database = SessionLocal()
    try:
        yield database
        database.commit()
    except Exception:
        database.rollback()
        raise
    finally:
        database.close()
