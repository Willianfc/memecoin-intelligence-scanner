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


def _migrate(conn) -> None:
    """ALTER TABLE idempotente — create_all não evolui tabelas existentes."""
    from sqlalchemy import text

    def columns(table: str) -> set[str]:
        return {r[1] for r in conn.execute(text(f"PRAGMA table_info({table})"))}

    def add(table: str, col: str, ddl: str) -> None:
        if col not in columns(table):
            conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {ddl}"))

    # wallet_intel — monitoramento dedicado de carteiras
    add("wallets", "is_monitored", "is_monitored BOOLEAN DEFAULT 0")
    add("wallets", "source", "source VARCHAR(64)")
    add("wallets", "identity_confidence", "identity_confidence VARCHAR(32)")
    add("wallets", "notes", "notes VARCHAR(512)")
    add("wallet_transactions", "tx_type", "tx_type VARCHAR(32) DEFAULT 'swap'")
    add("wallet_transactions", "amount_token", "amount_token FLOAT")
    add("wallet_transactions", "tx_signature", "tx_signature VARCHAR(128)")
    add("wallet_transactions", "amount_sol", "amount_sol FLOAT")
    add(
        "wallet_transactions",
        "source",
        "source VARCHAR(32) DEFAULT 'pool_trades'",
    )
    conn.execute(
        text(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_wtx_sig "
            "ON wallet_transactions (wallet_id, tx_signature, token_id)"
        )
    )


async def init_db() -> None:
    """Cria tabelas se não existirem (MVP sem Alembic para SQLite)."""
    # Importa models para registrar metadados
    from app import models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(_migrate)
