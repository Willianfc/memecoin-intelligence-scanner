"""Base para provedores HTTP externos.

Inclui: rate limiting (token bucket), retry com exponential backoff,
tratamento de HTTP 429, circuit breaker e registro de uso (api_usage).
"""

import asyncio
import time
from dataclasses import dataclass, field

import httpx

from app.core.clock import utcnow
from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.core import ApiUsage

log = get_logger("providers")

# Buffer de telemetria em memória — 1 commit por request gerava
# contenda de escrita (database is locked) com dezenas de workers.
# Um worker periódico faz flush de tudo em uma única transação.
_usage_buffer: list[dict] = []
_usage_lock = asyncio.Lock()
_USAGE_FLUSH_AT = 500  # backpressure: se DB cair, não deixar buffer crescer


async def flush_usage_buffer() -> int:
    """Grava telemetria acumulada em um único commit. Retorna qtde gravada."""
    async with _usage_lock:
        if not _usage_buffer:
            return 0
        rows = _usage_buffer[:]
        _usage_buffer.clear()
    try:
        async with SessionLocal() as session:
            session.add_all(ApiUsage(**d) for d in rows)
            await session.commit()
        return len(rows)
    except Exception as exc:
        # telemetria é descartável — loga e segue, nunca quebra coleta
        log.warning("api_usage_flush_failed", error=str(exc)[:200])
        return 0


class ProviderError(Exception):
    """Erro genérico de provedor externo."""


class ProviderRateLimited(ProviderError):
    """HTTP 429 recebido mesmo após retries."""


class CircuitOpen(ProviderError):
    """Circuit breaker aberto — provedor considerado indisponível."""


class TokenBucket:
    """Rate limiter token bucket thread-safe por provedor."""

    def __init__(self, rpm: int) -> None:
        self.capacity = max(rpm, 1)
        self.tokens = float(self.capacity)
        self.refill_per_sec = self.capacity / 60.0
        self.last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self.last_refill
            self.tokens = min(
                self.capacity, self.tokens + elapsed * self.refill_per_sec
            )
            self.last_refill = now
            if self.tokens >= 1.0:
                self.tokens -= 1.0
                return
            wait = (1.0 - self.tokens) / self.refill_per_sec
        await asyncio.sleep(wait)
        async with self._lock:
            self.tokens = max(0.0, self.tokens - 1.0)


@dataclass
class CircuitBreaker:
    """Abre após N falhas consecutivas; meia-abertura após cooldown."""

    failure_threshold: int = 5
    cooldown_sec: float = 60.0
    consecutive_failures: int = 0
    opened_at: float | None = None
    state: str = "closed"  # closed|open|half_open
    _field_lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    def is_open(self) -> bool:
        if self.state == "open":
            if (
                self.opened_at is not None
                and time.monotonic() - self.opened_at >= self.cooldown_sec
            ):
                self.state = "half_open"
                return False
            return True
        return False

    async def record_success(self) -> None:
        async with self._field_lock:
            self.consecutive_failures = 0
            self.state = "closed"
            self.opened_at = None

    async def record_failure(self) -> None:
        async with self._field_lock:
            self.consecutive_failures += 1
            if self.consecutive_failures >= self.failure_threshold:
                self.state = "open"
                self.opened_at = time.monotonic()


class BaseProvider:
    """Cliente HTTP async com resiliência embutida."""

    provider_name: str = "base"

    def __init__(
        self,
        base_url: str,
        rpm: int = 30,
        timeout: float = 15.0,
        max_retries: int = 4,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.bucket = TokenBucket(rpm)
        self.breaker = CircuitBreaker()
        self.max_retries = max_retries
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(timeout),
            headers={"Accept": "application/json"},
        )

    async def close(self) -> None:
        await self._client.aclose()

    def breaker_status(self) -> dict:
        return {
            "state": self.breaker.state,
            "consecutive_failures": self.breaker.consecutive_failures,
        }

    async def _record_usage(
        self,
        endpoint: str,
        status_code: int | None,
        duration_ms: float,
        success: bool,
        error: str | None = None,
    ) -> None:
        """Enfileira telemetria no buffer; flush por worker ou backpressure."""
        record = {
            "provider": self.provider_name,
            "endpoint": endpoint[:255],
            "status_code": status_code,
            "duration_ms": duration_ms,
            "success": success,
            "error": error[:255] if error else None,
            "created_at": utcnow(),
        }
        async with _usage_lock:
            _usage_buffer.append(record)
            should_flush = len(_usage_buffer) >= _USAGE_FLUSH_AT
        if should_flush:
            await flush_usage_buffer()

    async def get(
        self,
        path: str,
        params: dict | None = None,
    ) -> httpx.Response:
        """GET com rate limit, retry/backoff e circuit breaker."""
        if self.breaker.is_open():
            raise CircuitOpen(f"{self.provider_name}: circuit breaker aberto")

        last_error: Exception | None = None
        for attempt in range(self.max_retries + 1):
            await self.bucket.acquire()
            started = time.monotonic()
            status_code: int | None = None
            try:
                resp = await self._client.get(path, params=params)
                status_code = resp.status_code
                duration_ms = (time.monotonic() - started) * 1000

                if resp.status_code == 429:
                    retry_after = float(
                        resp.headers.get("Retry-After", 2.0 * (attempt + 1))
                    )
                    await self._record_usage(
                        path, status_code, duration_ms, False, "rate_limited"
                    )
                    log.warning(
                        "provider_rate_limited",
                        provider=self.provider_name,
                        attempt=attempt,
                        retry_after=retry_after,
                    )
                    await asyncio.sleep(min(retry_after, 60.0))
                    continue

                if resp.status_code >= 500:
                    await self._record_usage(
                        path, status_code, duration_ms, False, "server_error"
                    )
                    raise ProviderError(f"{self.provider_name} HTTP {resp.status_code}")

                resp.raise_for_status()
                await self._record_usage(path, status_code, duration_ms, True)
                await self.breaker.record_success()
                return resp

            except (httpx.HTTPError, ProviderError) as exc:
                duration_ms = (time.monotonic() - started) * 1000
                await self._record_usage(
                    path, status_code, duration_ms, False, str(exc)[:255]
                )
                last_error = exc
                await self.breaker.record_failure()
                backoff = min(2.0**attempt, 30.0)
                log.warning(
                    "provider_request_failed",
                    provider=self.provider_name,
                    endpoint=path,
                    attempt=attempt,
                    backoff=backoff,
                    error=str(exc)[:200],
                )
                await asyncio.sleep(backoff)

        await self.breaker.record_failure()
        raise ProviderError(
            f"{self.provider_name}: falha após {self.max_retries + 1} tentativas — {last_error}"
        )

    async def get_json(self, path: str, params: dict | None = None):
        resp = await self.get(path, params=params)
        try:
            return resp.json()
        except Exception as exc:
            raise ProviderError(
                f"{self.provider_name}: resposta não-JSON em {path}"
            ) from exc
