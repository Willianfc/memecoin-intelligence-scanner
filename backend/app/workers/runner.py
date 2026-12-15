"""Registry de workers — instancia e gerencia todos os loops periódicos."""

from app.collectors.snapshots import (
    CandleCollector, SnapshotCollector, TradeCollector,
)
from app.core.config import settings
from app.core.logging import get_logger
from app.discovery.engine import TokenDiscoveryEngine
from app.paper_trading.engine import manage_open_positions
from app.security.engine import TokenSecurityEngine, run_security_cycle
from app.providers.base import flush_usage_buffer
from app.providers.helius import HeliusProvider
from app.wallet_intel.service import (
    monitor_cycle,
    resume_pending_syncs,
)
from app.services.maintenance import run_maintenance
from app.services.scoring_service import compute_scores_for_active_tokens
from app.services.strategy_service import (
    execute_pending_signals, run_strategy_cycle,
)
from app.smart_money.service import (
    ingest_transactions_to_wallets,
    recompute_wallet_performance,
    update_token_smart_counts,
)
from app.workers.base import PeriodicWorker

log = get_logger("workers.runner")


class _FuncWorker(PeriodicWorker):
    """Adapta função async para PeriodicWorker."""

    def __init__(
        self, name: str, interval_sec: int, fn, initial_delay_sec: int = 0
    ) -> None:
        super().__init__(interval_sec, initial_delay_sec)
        self.name = name
        self._fn = fn

    async def run_once(self) -> None:
        await self._fn()


class WorkerRegistry:
    """Todos os workers do sistema em um ponto único."""

    def __init__(self) -> None:
        self.discovery_engine = TokenDiscoveryEngine()
        self.snapshot_collector = SnapshotCollector()
        self.trade_collector = TradeCollector()
        self.candle_collector = CandleCollector()
        self.helius = HeliusProvider()
        self.security_engine = TokenSecurityEngine()

        self.workers: list[PeriodicWorker] = [
            _FuncWorker(
                "discovery",
                settings.discovery_interval_sec,
                self.discovery_engine.run_cycle,
            ),
            _FuncWorker(
                "snapshots",
                settings.snapshot_interval_sec,
                self.snapshot_collector.run_cycle,
            ),
            _FuncWorker(
                "trades",
                120,  # GT trades — limite de API restrito
                self.trade_collector.run_cycle,
            ),
            _FuncWorker(
                "candles",
                180,
                self.candle_collector.run_cycle,
            ),
            _FuncWorker(
                "scoring",
                settings.score_interval_sec,
                lambda: compute_scores_for_active_tokens(200),
            ),
            _FuncWorker(
                "strategies",
                settings.strategy_interval_sec,
                lambda: run_strategy_cycle(150),
            ),
            _FuncWorker(
                "paper_execute",
                settings.paper_interval_sec,
                execute_pending_signals,
            ),
            _FuncWorker(
                "paper_manage",
                settings.paper_interval_sec,
                manage_open_positions,
            ),
            _FuncWorker(
                "security",
                settings.security_interval_sec,
                lambda: run_security_cycle(self.security_engine),
            ),
            _FuncWorker(
                "smart_money_ingest",
                120,
                ingest_transactions_to_wallets,
            ),
            _FuncWorker(
                "smart_money_perf",
                600,
                recompute_wallet_performance,
            ),
            _FuncWorker(
                "smart_money_counts",
                300,
                update_token_smart_counts,
            ),
            _FuncWorker(
                "api_usage_flush",
                15,
                flush_usage_buffer,
            ),
            _FuncWorker(
                "wallet_monitor",
                settings.wallet_monitor_interval_sec,
                lambda: monitor_cycle(self.helius),
            ),
            _FuncWorker(
                "wallet_sync_resume",
                300,
                lambda: resume_pending_syncs(self.helius),
            ),
            _FuncWorker(
                "maintenance",
                settings.maintenance_interval_sec,
                run_maintenance,
                initial_delay_sec=600,  # poda pesada não compete no boot
            ),
        ]

    def start_all(self) -> None:
        for w in self.workers:
            w.start()
        log.info("all_workers_started", count=len(self.workers))

    async def stop_all(self) -> None:
        for w in self.workers:
            await w.stop()
        await flush_usage_buffer()  # não perder telemetria pendente
        await self.helius.close()
        await self.discovery_engine.dex.close()
        await self.discovery_engine.gt.close()
        await self.snapshot_collector.dex.close()
        await self.trade_collector.gt.close()
        await self.candle_collector.gt.close()
        await self.security_engine.close()
        log.info("all_workers_stopped")

    def status(self) -> list[dict]:
        return [w.status() for w in self.workers]


registry = WorkerRegistry()
