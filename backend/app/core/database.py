"""Sessão e engine do banco (SQLAlchemy async + SQLite por padrão)."""

from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import DateTime, TypeDecorator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


class Base(DeclarativeBase):
    pass


class UTCDateTime(TypeDecorator):
    """DateTime que sempre retorna timezone-aware UTC.

    SQLite armazena datetimes sem tz; este tipo garante que valores lidos
    sejam UTC-aware (evita erros naive vs aware) e que valores escritos
    sejam normalizados para UTC.
    """

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect):
        if value is not None:
            if value.tzinfo is None:
                value = value.replace(tzinfo=timezone.utc)
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value

    def process_result_value(self, value: datetime | None, dialect):
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


def _ensure_sqlite_dir(url: str) -> None:
    if url.startswith("sqlite"):
        # extrai o path do arquivo depois de 'sqlite+aiosqlite:///'
        db_path = url.split("///", 1)[-1]
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)


_ensure_sqlite_dir(settings.database_url)

engine = create_async_engine(
    settings.database_url,
    echo=False,
    future=True,
    connect_args={"check_same_thread": False, "timeout": 30}
    if settings.is_sqlite
    else {},
)

if settings.is_sqlite:
    # WAL + busy_timeout: reduz "database is locked" com workers concorrentes
    from sqlalchemy import event

    @event.listens_for(engine.sync_engine, "connect")
    def _sqlite_pragmas(dbapi_conn, _record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.close()


SessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_session() -> AsyncSession:
    """Dependency FastAPI — fornece sessão async por request."""
    async with SessionLocal() as session:
        yield session


async def init_db() -> None:
    """Cria tabelas se não existirem (MVP sem Alembic para SQLite)."""
    # Importa models para registrar metadados
    from app import models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
