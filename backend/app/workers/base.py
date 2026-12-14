"""Base de workers periódicos com recuperação de falha e checkpoint."""

import asyncio

from sqlalchemy import select

from app.core.clock import utcnow
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.core import CollectorState

log = get_logger("workers")


class PeriodicWorker:
    """Loop periódico resiliente — falhas logadas, nunca derrubam o processo."""

    name: str = "worker"

    def __init__(self, interval_sec: int, initial_delay_sec: int = 0) -> None:
        self.interval_sec = interval_sec
        self.initial_delay_sec = initial_delay_sec
        self._task: asyncio.Task | None = None
        self._stop = asyncio.Event()
        self.last_run_at = None
        self.last_error: str | None = None
        self.run_count = 0

    async def run_once(self) -> None:
        """Implementado pela subclasse."""
        raise NotImplementedError

    async def _loop(self) -> None:
        log.info("worker_started", worker=self.name, interval=self.interval_sec)
        if self.initial_delay_sec > 0:
            # Espera inicial — evita contenda de lock no burst de startup
            try:
                await asyncio.wait_for(
                    self._stop.wait(), timeout=self.initial_delay_sec
                )
            except asyncio.TimeoutError:
                pass
        while not self._stop.is_set():
            try:
                await self.run_once()
                self.last_run_at = utcnow()
                self.last_error = None
                self.run_count += 1
            except asyncio.CancelledError:
                break
            except Exception as exc:
                self.last_error = str(exc)[:500]
                log.error("worker_iteration_failed", worker=self.name, error=str(exc))
            try:
                await asyncio.wait_for(
                    self._stop.wait(), timeout=self.interval_sec
                )
            except asyncio.TimeoutError:
                pass

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._stop.clear()
            self._task = asyncio.create_task(self._loop(), name=f"worker:{self.name}")

    async def stop(self) -> None:
        self._stop.set()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        log.info("worker_stopped", worker=self.name)

    def status(self) -> dict:
        return {
            "name": self.name,
            "interval_sec": self.interval_sec,
            "running": self._task is not None and not self._task.done(),
            "last_run_at": self.last_run_at.isoformat() if self.last_run_at else None,
            "last_error": self.last_error,
            "run_count": self.run_count,
        }


async def get_state(key: str, default: str = "") -> str:
    """Lê checkpoint persistido do worker."""
    async with SessionLocal() as session:
        row = await session.get(CollectorState, key)
        return row.value if row else default


async def set_state(key: str, value: str) -> None:
    """Persiste checkpoint do worker (idempotente)."""
    async with SessionLocal() as session:
        row = await session.get(CollectorState, key)
        if row is None:
            session.add(CollectorState(key=key, value=value, updated_at=utcnow()))
        else:
            row.value = value
            row.updated_at = utcnow()
        await session.commit()
